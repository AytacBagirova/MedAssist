import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.firebase_config import db
from database.schema import DOCTORS_COL
from google.cloud.firestore_v1 import SERVER_TIMESTAMP

DOCTORS = [
    {
        "uid": "", "ad_soyad": "Dr. Nigar Əliyeva",
        "ixtisas": "kardiologiya", "ixtisas_en": "cardiology",
        "xestexana": "Şəhər Klinik Xəstəxanası №1",
        "seher": "Bakı", "rayon": "Nəsimi",
        "unvan": "Neftçilər pr. 4, Nəsimi r-nu, Bakı",
        "telefon": "+994501234567", "bio": "10 illik təcrübəli kardioloq.",
        "foto_url": "", "randevu_interval": 30, "calendar_id": "",
        "aktiv": True, "yaradilma_tarixi": SERVER_TIMESTAMP,
    },
    {
        "uid": "", "ad_soyad": "Dr. Rauf Hüseynov",
        "ixtisas": "nevrologiya", "ixtisas_en": "neurology",
        "xestexana": "Respublika Klinik Xəstəxanası",
        "seher": "Bakı", "rayon": "Səbail",
        "unvan": "S. Vurğun küç. 3, Səbail r-nu, Bakı",
        "telefon": "+994557654321", "bio": "Baş ağrısı və miqren üzrə mütəxəssis.",
        "foto_url": "", "randevu_interval": 30, "calendar_id": "",
        "aktiv": True, "yaradilma_tarixi": SERVER_TIMESTAMP,
    },
    {
        "uid": "", "ad_soyad": "Dr. Leyla Məmmədova",
        "ixtisas": "qastroentorologiya", "ixtisas_en": "gastroenterology",
        "xestexana": "Mərkəzi Klinik Xəstəxana",
        "seher": "Bakı", "rayon": "Xətai",
        "unvan": "Hüsü Hacıyev küç. 23, Xətai r-nu, Bakı",
        "telefon": "+994709998877", "bio": "Mədə-bağırsaq sistemi üzrə həkim.",
        "foto_url": "", "randevu_interval": 20, "calendar_id": "",
        "aktiv": True, "yaradilma_tarixi": SERVER_TIMESTAMP,
    },
    {
        "uid": "", "ad_soyad": "Dr. Əli Quliyev",
        "ixtisas": "ümumi praktika", "ixtisas_en": "general practice",
        "xestexana": "Nərimanov Rayon Poliklinikası",
        "seher": "Bakı", "rayon": "Nərimanov",
        "unvan": "Əliağa Vahid küç. 11, Nərimanov r-nu, Bakı",
        "telefon": "+994513332211", "bio": "Ümumi praktika həkimi.",
        "foto_url": "", "randevu_interval": 20, "calendar_id": "",
        "aktiv": True, "yaradilma_tarixi": SERVER_TIMESTAMP,
    },
    {
        "uid": "", "ad_soyad": "Dr. Samirə Babayeva",
        "ixtisas": "pulmonologiya", "ixtisas_en": "pulmonology",
        "xestexana": "Ağciyər Xəstəlikləri Mərkəzi",
        "seher": "Bakı", "rayon": "Binəqədi",
        "unvan": "Binəqədi şos. 87, Binəqədi r-nu, Bakı",
        "telefon": "+994776665544", "bio": "Tənəffüs yolu xəstəlikləri üzrə mütəxəssis.",
        "foto_url": "", "randevu_interval": 30, "calendar_id": "",
        "aktiv": True, "yaradilma_tarixi": SERVER_TIMESTAMP,
    },
    {
        "uid": "", "ad_soyad": "Dr. Kamran Rzayev",
        "ixtisas": "ortopediya", "ixtisas_en": "orthopedics",
        "xestexana": "Travmatologiya və Ortopediya Mərkəzi",
        "seher": "Bakı", "rayon": "Yasamal",
        "unvan": "Cavadxan küç. 14, Yasamal r-nu, Bakı",
        "telefon": "+994501112233", "bio": "Oynaq və sümük xəstəlikləri üzrə cərrah.",
        "foto_url": "", "randevu_interval": 30, "calendar_id": "",
        "aktiv": True, "yaradilma_tarixi": SERVER_TIMESTAMP,
    },
]

DEFAULT_AVAILABILITY = {
    "bazar_ertesi": {"gun": "bazar_ertesi", "aktiv": True,  "baslama": "09:00", "bitme": "18:00", "fasileler": [{"baslama": "13:00", "bitme": "14:00"}]},
    "cerse":        {"gun": "cerse",        "aktiv": True,  "baslama": "09:00", "bitme": "18:00", "fasileler": [{"baslama": "13:00", "bitme": "14:00"}]},
    "cersebe":      {"gun": "cersebe",      "aktiv": True,  "baslama": "09:00", "bitme": "18:00", "fasileler": [{"baslama": "13:00", "bitme": "14:00"}]},
    "cemse":        {"gun": "cemse",        "aktiv": True,  "baslama": "09:00", "bitme": "18:00", "fasileler": [{"baslama": "13:00", "bitme": "14:00"}]},
    "cume":         {"gun": "cume",         "aktiv": True,  "baslama": "09:00", "bitme": "17:00", "fasileler": [{"baslama": "13:00", "bitme": "14:00"}]},
    "senbe":        {"gun": "senbe",        "aktiv": False, "baslama": "",      "bitme": "",      "fasileler": []},
    "bazar":        {"gun": "bazar",        "aktiv": False, "baslama": "",      "bitme": "",      "fasileler": []},
}

def seed():
    print("Həkim datası yüklənir...")
    for doctor in DOCTORS:
        doc_ref   = db.collection(DOCTORS_COL).document()
        doc_ref.set(doctor)
        doctor_id = doc_ref.id
        print(f"  ✓ {doctor['ad_soyad']} → ID: {doctor_id}")
        for gun, data in DEFAULT_AVAILABILITY.items():
            doc_ref.collection("availability").document(gun).set(data)
    print(f"\nTamamlandı! {len(DOCTORS)} həkim əlavə edildi.")

if __name__ == "__main__":
    seed()