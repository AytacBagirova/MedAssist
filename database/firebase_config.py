import os
import firebase_admin
from firebase_admin import credentials, firestore, auth

def _initialize_firebase():
    if not firebase_admin._apps:
        base_dir  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        json_path = os.path.join(base_dir, "serviceAccountKey.json")
        cred = credentials.Certificate(json_path)
        firebase_admin.initialize_app(cred)

_initialize_firebase()

db            = firestore.client()
firebase_auth = auth