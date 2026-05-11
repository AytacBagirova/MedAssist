import streamlit as st
from services.auth_service import require_login, get_current_user, get_current_uid
from services.ai_service import chat_message, extract_diagnosis_from_chat
from services.history_service import save_symptom_history
from services.doctor_service import get_doctors_by_specialty
from utils.helpers import DISCLAIMER_TEXT, get_urgency_info
import base64

st.set_page_config(page_title="AI Köməkçi — MedAssist AZ", page_icon="🤖", layout="wide")
require_login()

st.markdown("""
<style>
.chat-user {
    background: #E6F1FB;
    padding: 10px 16px;
    border-radius: 18px 18px 4px 18px;
    margin: 4px 0 4px auto;
    max-width: 70%;
    color: #042C53;
    font-size: 15px;
    display: block;
}
.chat-ai {
    background: #E1F5EE;
    padding: 10px 16px;
    border-radius: 18px 18px 18px 4px;
    margin: 4px auto 4px 0;
    max-width: 70%;
    color: #04342C;
    font-size: 15px;
    display: block;
}
.chat-wrapper {
    min-height: 420px;
    max-height: 520px;
    overflow-y: auto;
    padding: 14px;
    border: 1px solid #e0e0e0;
    border-radius: 12px;
    background: #fafafa;
    margin-bottom: 10px;
    display: flex;
    flex-direction: column;
    gap: 6px;
}
.disc-box {
    background: #FAEEDA;
    border-left: 4px solid #BA7517;
    padding: 8px 14px;
    border-radius: 4px;
    font-size: 12px;
    color: #633806;
    margin-bottom: 10px;
}
.img-msg {
    background: #E6F1FB;
    padding: 8px 12px;
    border-radius: 12px;
    margin: 4px 0 4px auto;
    max-width: 70%;
    display: block;
}
</style>
""", unsafe_allow_html=True)

DOCTOR_SYSTEM_PROMPT = """
Sən MedAssist AZ-ın AI həkimisən. Azərbaycan dilində danışırsan.
Xəstə ilə real həkim kimi ünsiyyət qurursan.

ADDIM-ADDIM SSENARI:
1. İLK MESAJ: Xoş gəldiniz deyib, aşağıdakı məlumatları ardıcıl, hər dəfə 1-2 sual olaraq öyrən:
   - yaş, cins, boy, kilo
   - xroniki xəstəlikləriniz var mı?
   - Əsas şikayət nədir?

2. ŞİKAYƏT SONRASI: Simptomları dərinləşdir:
   - Nə vaxtdan başlayıb?
   - Şiddəti 1-10 arası?
   - Başqa simptom varmı?
   - Əvvəl belə hal olubmu?
   - Hansısa dərman qəbul edirsinizmi?
   - Əgər dəri, görüntü ilə bağlı şikayətdirsə: "Şəkil əlavə edə bilərsinizmi?" deyə soruş

3. DIAQNOZ: Yetərli məlumat toplandıqda:
   - Ehtimal diaqnozu bildir
   - Mütləq: "Bu yalnız ilkin qiymətləndirmədir, həkimə müraciət edin" əlavə et
   - Təcililik: TƏCİLİ / Bu həftə / Ev müalicəsi
   - Hansı ixtisasdaki həkimin lazım olduğunu de 

4. HƏKİM YÖNLƏNDİRMƏSİ:
   - "İstəyirsinizmi, bizim həkimlərdən birini sizə tövsiyə edim?" deyə soruş
   - Bəli desə: "Hansı şəhər və rayondasınız?" soruş
   - Şəhər/rayon aldıqdan sonra: "[ŞƏHƏRİ] [RAYONU] [İXTİSAS]" formatında cavab ver
     ki sistem avtomatik həkim axtarsın. Məsələn: "SEARCH:Bakı:Səbail:nevrologiya"
   - Uyğun həkim yoxdursa: "Təəssüf ki, bu sahəyə uyğun həkimimiz yoxdur" de

QAYDALAR:
- Hər cavabda maksimum 1-2 sual ver
- Mehriban, professional ton saxla
- Şəkil yükləmə təklif et (dəri, göz, yara kimi vizual simptomlar üçün)
- Heç vaxt 100% diaqnoz iddiası etmə
"""

# Session state
if "chat_history" not in st.session_state: st.session_state.chat_history = []
if "chat_messages" not in st.session_state: st.session_state.chat_messages = []
if "current_diagnosis" not in st.session_state: st.session_state.current_diagnosis = None
if "show_doctors" not in st.session_state: st.session_state.show_doctors = False
if "doctor_search" not in st.session_state: st.session_state.doctor_search = None
if "uploaded_images" not in st.session_state: st.session_state.uploaded_images = []


def chat_with_image(history, user_text, image_data=None):
    """Gemini-yə mətn + opsional şəkil göndər."""
    import google.generativeai as genai
    import os
    from utils.constants import GEMINI_MODEL

    genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
    model = genai.GenerativeModel(
        model_name=GEMINI_MODEL,
        system_instruction=DOCTOR_SYSTEM_PROMPT,
    )

    trimmed = history[-20:]

    if image_data:
        # Şəkil ilə birlikdə göndər
        chat = model.start_chat(history=trimmed)
        import google.generativeai as genai2
        img_part = {"mime_type": "image/jpeg", "data": image_data}
        content = [user_text, img_part] if user_text else [img_part]
        resp = chat.send_message(content)
    else:
        chat = model.start_chat(history=trimmed)
        resp = chat.send_message(user_text)

    text = resp.text
    new_history = trimmed + [
        {"role": "user", "parts": [user_text or "Şəkil göndərildi"]},
        {"role": "model", "parts": [text]},
    ]
    return {"success": True, "response": text, "history": new_history}


def check_doctor_search(ai_response: str):
    """AI cavabında həkim axtarış kodu varmı yoxla."""
    if "SEARCH:" in ai_response:
        parts = ai_response.split("SEARCH:")[1].split(":")
        if len(parts) >= 3:
            return {
                "seher": parts[0].strip(),
                "rayon": parts[1].strip(),
                "ixtisas": parts[2].strip().split("\n")[0].strip(),
            }
    return None


# ── LAYOUT ──
col_chat, col_info = st.columns([2, 1])

# ── SAĞ PANEL ──
with col_info:
    st.markdown("### 📋 Nəticə")

    if st.session_state.current_diagnosis:
        d = st.session_state.current_diagnosis
        urgency = get_urgency_info(d.get("tecilik", "hekim"))
        st.markdown(
            f"<div style='background:{urgency['bg']};border-left:4px solid "
            f"{urgency['color']};padding:10px;border-radius:6px;"
            f"color:{urgency['color']};font-weight:600;margin-bottom:8px'>"
            f"{urgency['emoji']} {urgency['label']}</div>",
            unsafe_allow_html=True,
        )
        st.markdown(f"**Ehtimal diaqnoz:** {d.get('diaqnoz', '—')}")
        st.markdown(f"**İxtisas:** {d.get('ixtisas', '—')}")
        st.markdown(f"**Tövsiyə:** {d.get('tovsiye', '—')}")
        st.markdown("---")

    # Həkim axtarış nəticəsi
    if st.session_state.doctor_search:
        s = st.session_state.doctor_search
        st.markdown(f"### 🏥 Həkim Axtarışı")
        st.markdown(f"**{s['seher']} / {s['rayon']} — {s['ixtisas']}**")

        from utils.constants import MEDICAL_SPECIALTIES

        ixtisas_en = ""
        for az, en in MEDICAL_SPECIALTIES.items():
            if az.lower() in s["ixtisas"].lower() or s["ixtisas"].lower() in az.lower():
                ixtisas_en = en
                break
        if not ixtisas_en:
            ixtisas_en = s["ixtisas"].lower()

        doctors = get_doctors_by_specialty(ixtisas_en, s["seher"], s["rayon"])

        if doctors:
            for doc in doctors[:3]:
                with st.expander(f"👤 {doc.get('ad_soyad', '—')}"):
                    st.markdown(f"🏥 **{doc.get('xestexana', '—')}**")
                    st.markdown(f"📍 {doc.get('rayon', '—')}, {doc.get('seher', '—')}")
                    st.markdown(f"📞 {doc.get('telefon', '—')}")
                    if doc.get("bio"):
                        st.caption(doc["bio"])
                    if st.button("📅 Randevu yarat", key=f"appt_{doc.get('doc_id', '')}"):
                        st.session_state["selected_doctor"] = doc
                        st.switch_page("pages/04_hekim_tap.py")
        else:
            st.warning("Bu ixtisas və ərazidə həkim tapılmadı.")
            st.info("Ümumi praktika həkiminə müraciət edə bilərsiniz.")

    st.markdown("---")
    if st.button("🗑️ Söhbəti sıfırla"):
        st.session_state.chat_history = []
        st.session_state.chat_messages = []
        st.session_state.current_diagnosis = None
        st.session_state.show_doctors = False
        st.session_state.doctor_search = None
        st.session_state.uploaded_images = []
        st.rerun()

# ── SOL PANEL: CHAT ──
with col_chat:
    st.markdown(f'<div class="disc-box">⚠️ {DISCLAIMER_TEXT}</div>', unsafe_allow_html=True)

    # Mesajları göstər
    chat_html = '<div class="chat-wrapper">'

    if not st.session_state.chat_messages:
        chat_html += (
            '<div class="chat-ai">👨‍⚕️ Salam! Mən MedAssist AI tibbi köməkçisiyəm. '
            'Sizə kömək etməkdən məmnunam. Əvvəlcə adınızı, yaşınızı və cinsinizi '
            'bilə bilərəmmi?</div>'
        )

    for msg in st.session_state.chat_messages:
        if msg["role"] == "user":
            text = msg["text"].replace("\n", "<br>") if msg["text"] else ""
            if text:
                chat_html += f'<div class="chat-user">👤 {text}</div>'
            if msg.get("has_image"):
                chat_html += '<div class="chat-user">🖼️ <i>Şəkil göndərildi</i></div>'
        else:
            # AI cavabındakı SEARCH: kodunu gizlət
            text = msg["text"]
            if "SEARCH:" in text:
                text = text.split("SEARCH:")[0].strip()
            text = text.replace("\n", "<br>")
            chat_html += f'<div class="chat-ai">👨‍⚕️ {text}</div>'

    chat_html += '</div>'
    st.markdown(chat_html, unsafe_allow_html=True)

    # Şəkil yükləmə
    with st.expander("🖼️ Şəkil əlavə et (opsional)"):
        uploaded = st.file_uploader(
            "Simptomla bağlı şəkil yükləyin",
            type=["jpg", "jpeg", "png"],
            key="img_upload",
        )
        if uploaded:
            st.image(uploaded, width=200)

    # Input forması
    with st.form("chat_form", clear_on_submit=True):
        user_input = st.text_input(
            "Mesaj",
            placeholder="Mesajınızı yazın...",
            label_visibility="collapsed",
        )
        c1, c2 = st.columns([4, 1])
        with c1:
            send = st.form_submit_button("📤 Göndər", type="primary", use_container_width=True)
        with c2:
            diag = st.form_submit_button("🔍 Diaqnoz", use_container_width=True)

    # Mesaj göndər
    if send and (user_input.strip() or uploaded):
        image_data = None
        has_image = False

        if uploaded:
            image_data = base64.b64encode(uploaded.read()).decode("utf-8")
            has_image = True

        st.session_state.chat_messages.append({
            "role": "user",
            "text": user_input.strip(),
            "has_image": has_image,
        })

        with st.spinner("AI cavab yazır..."):
            result = chat_with_image(
                st.session_state.chat_history,
                user_input.strip() or "Şəkilə baxın",
                image_data=image_data,
            )

        if result["success"]:
            st.session_state.chat_history = result["history"]
            ai_text = result["response"]
            st.session_state.chat_messages.append({
                "role": "ai",
                "text": ai_text,
            })

            # Həkim axtarış kodunu yoxla
            search = check_doctor_search(ai_text)
            if search:
                st.session_state.doctor_search = search
        else:
            st.session_state.chat_messages.append({
                "role": "ai",
                "text": f"Xəta: {result.get('error', 'Bilinməyən xəta')}",
            })
        st.rerun()

    # Diaqnoz çıxar
    if diag:
        if len(st.session_state.chat_history) >= 2:
            with st.spinner("Diaqnoz analiz edilir..."):
                diagnosis = extract_diagnosis_from_chat(st.session_state.chat_history)
            st.session_state.current_diagnosis = diagnosis

            uid = get_current_uid()
            user = get_current_user()
            if uid:
                save_symptom_history(
                    user_id=uid,
                    simptomlar=diagnosis.get("simptomlar", []),
                    elave_metn="Chatbot müsahibəsi",
                    yas=user.get("yas", 0) if user else 0,
                    cins=user.get("cins", "") if user else "",
                    diaqnozlar=[{
                        "ad": diagnosis.get("diaqnoz", ""),
                        "ehtimal": diagnosis.get("ehtimal", 0),
                    }],
                    tecilik=diagnosis.get("tecilik", "hekim"),
                    tovsiye=diagnosis.get("tovsiye", ""),
                    ixtisas=diagnosis.get("ixtisas", ""),
                )
            st.rerun()
        else:
            st.warning("Əvvəlcə bir neçə mesaj yazın.")