import os
import streamlit as st
import requests
from google.cloud.firestore_v1 import SERVER_TIMESTAMP
from database.firebase_config import db, firebase_auth
from database.schema import USERS_COL, UserFields
from dotenv import load_dotenv

load_dotenv()

FIREBASE_WEB_API_KEY = os.getenv("FIREBASE_WEB_API_KEY", "")

DEFAULT_AVAILABILITY = {
    "bazar_ertesi": {"gun": "bazar_ertesi", "aktiv": True,  "baslama": "09:00", "bitme": "18:00", "fasileler": [{"baslama": "13:00", "bitme": "14:00"}]},
    "cerse":        {"gun": "cerse",        "aktiv": True,  "baslama": "09:00", "bitme": "18:00", "fasileler": [{"baslama": "13:00", "bitme": "14:00"}]},
    "cersebe":      {"gun": "cersebe",      "aktiv": True,  "baslama": "09:00", "bitme": "18:00", "fasileler": [{"baslama": "13:00", "bitme": "14:00"}]},
    "cemse":        {"gun": "cemse",        "aktiv": True,  "baslama": "09:00", "bitme": "18:00", "fasileler": [{"baslama": "13:00", "bitme": "14:00"}]},
    "cume":         {"gun": "cume",         "aktiv": True,  "baslama": "09:00", "bitme": "17:00", "fasileler": [{"baslama": "13:00", "bitme": "14:00"}]},
    "senbe":        {"gun": "senbe",        "aktiv": False, "baslama": "",      "bitme": "",      "fasileler": []},
    "bazar":        {"gun": "bazar",        "aktiv": False, "baslama": "",      "bitme": "",      "fasileler": []},
}


def _rest_login(email: str, password: str) -> dict:
    url  = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={FIREBASE_WEB_API_KEY}"
    resp = requests.post(url, json={"email": email, "password": password, "returnSecureToken": True})
    data = resp.json()
    if "error" in data:
        raise ValueError(data["error"].get("message", "Giriş xətası"))
    return data


def _rest_register(email: str, password: str) -> dict:
    url  = f"https://identitytoolkit.googleapis.com/v1/accounts:signUp?key={FIREBASE_WEB_API_KEY}"
    resp = requests.post(url, json={"email": email, "password": password, "returnSecureToken": True})
    data = resp.json()
    if "error" in data:
        raise ValueError(data["error"].get("message", "Qeydiyyat xətası"))
    return data


def register(email, password, ad_soyad, telefon, seher, rayon, yas, cins, rol="xeste") -> dict:
    try:
        auth_data = _rest_register(email, password)
        uid       = auth_data["localId"]

        # users/ collection-a yaz
        user_doc = {
            UserFields.UID:       uid,
            UserFields.EMAIL:     email,
            UserFields.AD_SOYAD:  ad_soyad,
            UserFields.TELEFON:   telefon,
            UserFields.SEHER:     seher,
            UserFields.RAYON:     rayon,
            UserFields.YAS:       yas,
            UserFields.CİNS:      cins,
            UserFields.ROL:       rol,
            UserFields.YARADILMA: SERVER_TIMESTAMP,
            UserFields.SON_GIRIS: SERVER_TIMESTAMP,
        }
        db.collection(USERS_COL).document(uid).set(user_doc)

        # Həkim rolundursa doctors/ collection-a da əlavə et
        if rol == "hekim":
            from database.schema import DOCTORS_COL
            doctor_doc = {
                "uid":                uid,
                "email":              email,
                "ad_soyad":           ad_soyad,
                "telefon":            telefon,
                "ixtisas":            "ümumi praktika",
                "ixtisas_en":         "general practice",
                "xestexana":          "",
                "seher":              seher,
                "rayon":              rayon if rayon != "—" else "",
                "unvan":              "",
                "bio":                "",
                "foto_url":           "",
                "randevu_interval":   30,
                "calendar_id":        "",
                "calendar_token":     "",
                "calendar_connected": False,
                "aktiv":              True,
                "yaradilma_tarixi":   SERVER_TIMESTAMP,
            }
            doc_ref = db.collection(DOCTORS_COL).document(uid)
            doc_ref.set(doctor_doc)

            # Default iş saatları əlavə et
            for gun, data in DEFAULT_AVAILABILITY.items():
                doc_ref.collection("availability").document(gun).set(data)

        return {"success": True, "user": user_doc, "uid": uid}

    except ValueError as e:
        return {"success": False, "error": _translate_error(str(e))}
    except Exception as e:
        return {"success": False, "error": str(e)}


def login(email: str, password: str) -> dict:
    try:
        auth_data = _rest_login(email, password)
        uid       = auth_data["localId"]

        # Əvvəlcə doctors/ collection-da yoxla
        from database.schema import DOCTORS_COL
        doctor_doc = db.collection(DOCTORS_COL).document(uid).get()
        if doctor_doc.exists:
            doctor_data = doctor_doc.to_dict()
            doctor_data["rol"] = "hekim"
            doctor_data["uid"] = uid

            # Email yoxdursa əlavə et
            if not doctor_data.get("email"):
                db.collection(DOCTORS_COL).document(uid).update({"email": email})
                doctor_data["email"] = email

            # users/ collection-da yoxdursa yarat
            user_doc = db.collection(USERS_COL).document(uid).get()
            if not user_doc.exists:
                db.collection(USERS_COL).document(uid).set({
                    UserFields.UID:       uid,
                    UserFields.EMAIL:     email,
                    UserFields.AD_SOYAD:  doctor_data.get("ad_soyad", ""),
                    UserFields.TELEFON:   doctor_data.get("telefon", ""),
                    UserFields.SEHER:     doctor_data.get("seher", "Bakı"),
                    UserFields.RAYON:     doctor_data.get("rayon", ""),
                    UserFields.YAS:       0,
                    UserFields.CİNS:      "",
                    UserFields.ROL:       "hekim",
                    UserFields.YARADILMA: SERVER_TIMESTAMP,
                    UserFields.SON_GIRIS: SERVER_TIMESTAMP,
                })
            else:
                db.collection(USERS_COL).document(uid).update({
                    UserFields.SON_GIRIS: SERVER_TIMESTAMP,
                    UserFields.ROL:       "hekim",
                })

            return {"success": True, "user": doctor_data, "uid": uid}

        # users/ collection-da yoxla (xəstə)
        doc = db.collection(USERS_COL).document(uid).get()
        if not doc.exists:
            return {"success": False, "error": "İstifadəçi profili tapılmadı."}

        user_data = doc.to_dict()
        db.collection(USERS_COL).document(uid).update({
            UserFields.SON_GIRIS: SERVER_TIMESTAMP
        })
        return {"success": True, "user": user_data, "uid": uid}

    except ValueError as e:
        return {"success": False, "error": _translate_error(str(e))}
    except Exception as e:
        return {"success": False, "error": str(e)}


def logout():
    for key in ["user", "uid", "rol", "chat_history", "current_diagnosis"]:
        st.session_state.pop(key, None)


def get_current_user() -> dict | None:
    return st.session_state.get("user")


def get_current_uid() -> str | None:
    return st.session_state.get("uid")


def get_current_role() -> str | None:
    user = get_current_user()
    return user.get(UserFields.ROL) if user else None


def is_logged_in() -> bool:
    return get_current_uid() is not None


def is_doctor() -> bool:
    return get_current_role() == "hekim"


def require_login():
    if not is_logged_in():
        st.warning("Bu səhifəyə daxil olmaq üçün giriş etməlisiniz.")
        st.stop()


def require_doctor():
    require_login()
    if not is_doctor():
        st.error("Bu səhifəyə yalnız həkimlər daxil ola bilər.")
        st.stop()


def get_user_by_uid(uid: str) -> dict | None:
    try:
        doc = db.collection(USERS_COL).document(uid).get()
        return doc.to_dict() if doc.exists else None
    except Exception:
        return None


def _translate_error(msg: str) -> str:
    t = {
        "EMAIL_EXISTS":                "Bu email artıq qeydiyyatdan keçib.",
        "INVALID_EMAIL":               "Email formatı düzgün deyil.",
        "WEAK_PASSWORD":               "Şifrə çox sadədir (min. 6 simvol).",
        "EMAIL_NOT_FOUND":             "Bu email ilə istifadəçi tapılmadı.",
        "INVALID_PASSWORD":            "Şifrə yanlışdır.",
        "INVALID_LOGIN_CREDENTIALS":   "Email və ya şifrə yanlışdır.",
        "TOO_MANY_ATTEMPTS_TRY_LATER": "Çox cəhd edildi. Bir az sonra yenidən cəhd edin.",
    }
    for k, v in t.items():
        if k in msg:
            return v
    return "Giriş xətası baş verdi."