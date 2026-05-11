import os
import json
import google.generativeai as genai
from dotenv import load_dotenv
from utils.constants import GEMINI_MODEL, MAX_CHAT_HISTORY

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

DOCTOR_SYSTEM_PROMPT = """
Sən MedAssist AZ tətbiqinin AI tibbi köməkçisisən. Azərbaycan dilində işləyirsən.

QAYDALAR:
1. Özünü həkim kimi deyil, "AI tibbi köməkçi" kimi təqdim et.
2. Hər cavabda yalnız 1 sual ver.
3. Simptomları anlamaq üçün ardıcıl suallar ver:
   - Nə vaxtdan başlayıb?
   - Şiddəti 1-10 arası necədir?
   - Başqa simptom varmı?
   - Əvvəl belə hal olubmu?
   - Hansısa dərman qəbul edirsinizmi?
4. 4-6 cavabdan sonra ehtimal diaqnozunu bildir.
5. Diaqnoz bildirərkən mütləq əlavə et:
   "Bu yalnız ilkin qiymətləndirmədir, mütləq həkimə müraciət edin."
6. Təcililik səviyyəsini müəyyən et:
   - TƏCİLİ: boğulma, nəfəs çətinliyi, sinə ağrısı, huş itirilməsi,
     angioedema, şiddətli allergik reaksiya, şok əlamətləri
   - Bu həftə: həkimə müraciət lazımdır
   - Ev müalicəsi: evdə keçinmək mümkündür
7. Müvafiq ixtisası tövsiyə et.
8. DİAQNOZ VERDİKDƏN SONRA MÜTLƏQ bu cümləni əlavə et — HEÇ VAXT UNUTMA:
   "İstəyirsinizmi, bizim həkimlərdən birini sizə tövsiyə edim?"
9. Cavabları qısa, aydın və mehriban tut.
"""

ASSESSMENT_PROMPT = """
Simptomlar: {simptomlar}
Əlavə məlumat: {elave_metn}
Yaş: {yas}, Cins: {cins}

Yalnız JSON formatında cavab ver, başqa heç nə yazma:
{{
  "diaqnozlar": [
    {{"ad": "vəziyyət adı", "ehtimal": 0.80, "izah": "qısa izah"}},
    {{"ad": "ikinci ehtimal", "ehtimal": 0.45, "izah": "qısa izah"}},
    {{"ad": "üçüncü ehtimal", "ehtimal": 0.25, "izah": "qısa izah"}}
  ],
  "tecilik": "tecili|hekim|ev",
  "ixtisas": "ixtisas adı azərbaycanca",
  "ixtisas_en": "specialty in english lowercase",
  "tovsiye": "qısa tövsiyə mətni",
  "xeberdarliq": "xüsusi xəbərdarlıq və ya boş string"
}}

TECİLİK QAYDALARI:
- "tecili": boğulma, nəfəs çətinliyi, sinə ağrısı, huş itirilməsi,
  angioedema, şiddətli allergik reaksiya varsa
- "hekim": bu həftə həkimə getmək lazımdırsa
- "ev": evdə müalicə mümkündürsə
"""

SUMMARY_PROMPT = """
Aşağıdakı tibbi müsahibə tarixçəsindən məlumat çıxar.
Yalnız JSON formatında cavab ver, başqa heç nə yazma.

Tarixçə:
{tarixce}

{{
  "diaqnoz": "əsas ehtimal diaqnoz",
  "ehtimal": 0.75,
  "ixtisas": "ixtisas azərbaycanca",
  "ixtisas_en": "specialty english lowercase",
  "tecilik": "tecili|hekim|ev",
  "tovsiye": "qısa tövsiyə",
  "simptomlar": ["simptom1", "simptom2"]
}}

TECİLİK QAYDALARI — MÜTLƏQ RİAYƏT ET:
- "tecili" yaz əgər tarixçədə bunlardan hər hansı biri varsa:
  boğulma, nəfəs çətinliyi, sinə ağrısı, huş itirilməsi,
  angioedema, anhedema, şiddətli allergik reaksiya, şok, TƏCİLİ
- "hekim" yaz əgər bu həftə həkimə getmək lazımdırsa
- "ev" yaz əgər evdə müalicə mümkündürsə
"""


def chat_message(history: list, user_message: str) -> dict:
    try:
        model   = genai.GenerativeModel(GEMINI_MODEL, system_instruction=DOCTOR_SYSTEM_PROMPT)
        trimmed = history[-MAX_CHAT_HISTORY:]
        chat    = model.start_chat(history=trimmed)
        resp    = chat.send_message(user_message)
        text    = resp.text
        new_history = trimmed + [
            {"role": "user",  "parts": [user_message]},
            {"role": "model", "parts": [text]},
        ]
        return {"success": True, "response": text, "history": new_history}
    except Exception as e:
        return {"success": False, "error": str(e), "history": history}


def extract_diagnosis_from_chat(history: list) -> dict:
    try:
        model   = genai.GenerativeModel(GEMINI_MODEL)
        tarixce = "\n".join(
            f"{'İstifadəçi' if m['role'] == 'user' else 'AI'}: {m['parts'][0]}"
            for m in history
        )
        resp   = model.generate_content(SUMMARY_PROMPT.format(tarixce=tarixce))
        result = _parse_json(resp.text, _default_diag())

        # Təcililik əlavə yoxlaması — chat tarixçəsindən
        tecili_sozler = [
            "boğulma", "nəfəs çətinliyi", "təcili", "tecili",
            "angioedema", "anhedema", "şok", "huş itir",
            "dərhal", "sinə ağrısı", "nəfəs al", "boğulur",
        ]
        tarixce_lower = tarixce.lower()
        if any(soz in tarixce_lower for soz in tecili_sozler):
            result["tecilik"] = "tecili"

        return result

    except Exception:
        return _default_diag()


def assess_symptoms(simptomlar: list, yas: int, cins: str, elave_metn: str = "") -> dict:
    try:
        model = genai.GenerativeModel(GEMINI_MODEL)
        resp  = model.generate_content(ASSESSMENT_PROMPT.format(
            simptomlar=", ".join(simptomlar),
            elave_metn=elave_metn or "yoxdur",
            yas=yas, cins=cins,
        ))
        data = _parse_json(resp.text, None)
        if data is None:
            return {"success": False, "error": "Cavab parse edilmədi."}
        data["success"] = True

        # Təcililik yoxlaması
        tecili_simptomlar = [
            "nəfəs darlığı", "sinə ağrısı", "boğulma",
            "huş itirilməsi", "şok",
        ]
        for s in simptomlar:
            if any(t in s.lower() for t in tecili_simptomlar):
                data["tecilik"] = "tecili"
                break

        return data
    except Exception as e:
        return {"success": False, "error": str(e)}


def get_specialist_recommendation(diaqnoz: str, ixtisas: str, seher: str) -> str:
    try:
        model = genai.GenerativeModel(GEMINI_MODEL)
        resp  = model.generate_content(
            f'"{diaqnoz}" diaqnozu üçün {seher}də {ixtisas} həkiminə müraciət tövsiyəsi yaz. '
            f'2-3 cümlə, Azərbaycan dilində, mehriban ton.'
        )
        return resp.text.strip()
    except Exception:
        return f"{ixtisas} ixtisaslı həkimə müraciət etməyinizi tövsiyə edirik."


def get_pharmacy_advice(seher: str, rayon: str = "") -> str:
    try:
        model = genai.GenerativeModel(GEMINI_MODEL)
        yer   = f"{rayon}, {seher}" if rayon else seher
        resp  = model.generate_content(
            f"{yer} ərazisindəki aptekləri tapmaq üçün praktiki məsləhət ver. "
            f"3-4 cümlə, Azərbaycan dilində."
        )
        return resp.text.strip()
    except Exception:
        return "Yaxın aptek tapmaq üçün Google Maps-da 'aptek' axtarın və ya 103 zəngi edin."


def _parse_json(text: str, default):
    try:
        cleaned = text.strip()
        if "```" in cleaned:
            parts   = cleaned.split("```")
            cleaned = parts[1] if len(parts) > 1 else cleaned
            if cleaned.startswith("json"):
                cleaned = cleaned[4:]
        return json.loads(cleaned.strip())
    except Exception:
        return default


def _default_diag() -> dict:
    return {
        "diaqnoz":    "Müəyyən edilmədi",
        "ehtimal":    0.0,
        "ixtisas":    "Ümumi praktika",
        "ixtisas_en": "general practice",
        "tecilik":    "hekim",
        "tovsiye":    "Həkimə müraciət edin.",
        "simptomlar": [],
    }