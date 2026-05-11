import sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database.firebase_config import db
from database.schema import DOCTORS_COL

DEFAULT_AVAILABILITY = {
    "bazar_ertesi": {"gun": "bazar_ertesi", "aktiv": True,  "baslama": "09:00", "bitme": "18:00", "fasileler": []},
    "cerse":        {"gun": "cerse",        "aktiv": True,  "baslama": "09:00", "bitme": "18:00", "fasileler": []},
    "cersebe":      {"gun": "cersebe",      "aktiv": True,  "baslama": "09:00", "bitme": "18:00", "fasileler": []},
    "cemse":        {"gun": "cemse",        "aktiv": True,  "baslama": "09:00", "bitme": "18:00", "fasileler": []},
    "cume":         {"gun": "cume",         "aktiv": True,  "baslama": "09:00", "bitme": "17:00", "fasileler": []},
    "senbe":        {"gun": "senbe",        "aktiv": False, "baslama": "",      "bitme": "",      "fasileler": []},
    "bazar":        {"gun": "bazar",        "aktiv": False, "baslama": "",      "bitme": "",      "fasileler": []},
}

docs = db.collection(DOCTORS_COL).stream()
for doc in docs:
    doc_ref = db.collection(DOCTORS_COL).document(doc.id)
    for gun, data in DEFAULT_AVAILABILITY.items():
        doc_ref.collection("availability").document(gun).set(data)
    print(f"✓ {doc.to_dict().get('ad_soyad', doc.id)}")

print("Tamamlandı!")