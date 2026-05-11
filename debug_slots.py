import sys, os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database.firebase_config import db
from database.schema import DOCTORS_COL

docs = db.collection(DOCTORS_COL).stream()
for doc in docs:
    d = doc.to_dict()
    print(f"\nHəkim: {d.get('ad_soyad')}")
    print(f"  doc.id = {doc.id}")
    print(f"  uid    = {d.get('uid')}")

    avail = db.collection(DOCTORS_COL).document(doc.id).collection("availability").stream()
    avail_list = list(avail)
    print(f"  availability sayı = {len(avail_list)}")
    for a in avail_list:
        print(f"    {a.id}: aktiv={a.to_dict().get('aktiv')}")