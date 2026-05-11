from database.firebase_config import db
from database.schema import DOCTORS_COL, APPOINTMENTS_COL, AppointmentFields
from utils.helpers import generate_time_slots, get_weekday_key
from google.cloud.firestore_v1 import SERVER_TIMESTAMP


def get_doctors_by_specialty(ixtisas_en: str, seher: str = None, rayon: str = None) -> list:
    try:
        query = db.collection(DOCTORS_COL).where("aktiv", "==", True)
        if ixtisas_en:
            query = query.where("ixtisas_en", "==", ixtisas_en.lower())
        if seher:
            query = query.where("seher", "==", seher)
        result = []
        for doc in query.stream():
            d = doc.to_dict()
            d["doc_id"] = doc.id
            if rayon and d.get("rayon") != rayon:
                continue
            result.append(d)
        return result
    except Exception as e:
        print(f"[doctor_service] get_doctors_by_specialty: {e}")
        return []


def get_all_doctors(seher: str = None) -> list:
    try:
        query = db.collection(DOCTORS_COL).where("aktiv", "==", True)
        if seher:
            query = query.where("seher", "==", seher)
        result = []
        for doc in query.stream():
            d = doc.to_dict()
            d["doc_id"] = doc.id
            result.append(d)
        return result
    except Exception as e:
        print(f"[doctor_service] get_all_doctors: {e}")
        return []


def get_doctor_by_id(doctor_id: str) -> dict | None:
    try:
        doc = db.collection(DOCTORS_COL).document(doctor_id).get()
        if doc.exists:
            d = doc.to_dict()
            d["doc_id"] = doc.id
            return d
        return None
    except Exception:
        return None


def get_doctor_by_uid(uid: str) -> dict | None:
    try:
        for doc in db.collection(DOCTORS_COL).where("uid", "==", uid).limit(1).stream():
            d = doc.to_dict()
            d["doc_id"] = doc.id
            return d
        return None
    except Exception:
        return None


def get_doctor_availability(doctor_id: str) -> dict:
    try:
        result = {}
        for doc in db.collection(DOCTORS_COL).document(doctor_id)\
                     .collection("availability").stream():
            result[doc.id] = doc.to_dict()
        return result
    except Exception:
        return {}


def get_available_slots(doctor_id: str, date) -> list:
    try:
        from datetime import datetime
        import pytz
        BAKU_TZ = pytz.timezone("Asia/Baku")

        # date-i düzgün datetime-a çevir
        if isinstance(date, datetime):
            dt = date
            if dt.tzinfo is None:
                dt = BAKU_TZ.localize(dt)
        else:
            # date.date() obyektidirsə
            dt = datetime(date.year, date.month, date.day, 0, 0, 0)
            dt = BAKU_TZ.localize(dt)

        weekday_key = get_weekday_key(dt)
        print(f"[slots] doctor_id={doctor_id}, weekday={weekday_key}, date={dt.date()}")

        avail_doc = db.collection(DOCTORS_COL).document(doctor_id)\
                      .collection("availability").document(weekday_key).get()

        if not avail_doc.exists:
            print(f"[slots] availability document yoxdur: {weekday_key}")
            return []

        avail = avail_doc.to_dict()
        print(f"[slots] avail={avail}")

        if not avail.get("aktiv", False):
            print(f"[slots] {weekday_key} aktiv deyil")
            return []

        baslama = avail.get("baslama", "")
        bitme   = avail.get("bitme", "")

        if not baslama or not bitme:
            print(f"[slots] baslama/bitme boşdur")
            return []

        doctor   = get_doctor_by_id(doctor_id)
        interval = doctor.get("randevu_interval", 30) if doctor else 30

        all_slots = generate_time_slots(
            start=baslama,
            end=bitme,
            interval_min=interval,
            breaks=avail.get("fasileler", []),
        )
        print(f"[slots] all_slots={all_slots}")

        booked = _get_booked_slots(doctor_id, dt)
        print(f"[slots] booked={booked}")

        free = [s for s in all_slots if s not in booked]
        print(f"[slots] free={free}")
        return free

    except Exception as e:
        print(f"[doctor_service] get_available_slots xətası: {e}")
        import traceback
        traceback.print_exc()
        return []


def _get_booked_slots(doctor_id: str, date) -> list:
    try:
        from datetime import datetime
        import pytz
        BAKU_TZ  = pytz.timezone("Asia/Baku")
        date_str = date.strftime("%Y-%m-%d") if hasattr(date, "strftime") else str(date)[:10]
        booked   = []

        for doc in db.collection(APPOINTMENTS_COL)\
                     .where(AppointmentFields.HEKIM_ID, "==", doctor_id)\
                     .where(AppointmentFields.STATUS, "in", ["gozlenir", "tesdiq"])\
                     .stream():
            d  = doc.to_dict()
            ts = d.get(AppointmentFields.TARIX)
            if ts:
                try:
                    if hasattr(ts, "to_datetime"):
                        dt = ts.to_datetime(BAKU_TZ)
                    elif hasattr(ts, "astimezone"):
                        dt = ts.astimezone(BAKU_TZ)
                    else:
                        dt = ts
                    if dt.strftime("%Y-%m-%d") == date_str:
                        booked.append(d.get(AppointmentFields.SAAT, ""))
                except Exception:
                    pass
        return booked
    except Exception as e:
        print(f"[doctor_service] _get_booked_slots xətası: {e}")
        return []


def update_doctor_profile(doctor_id: str, data: dict) -> dict:
    try:
        allowed = [
            "ad_soyad", "bio", "telefon", "xestexana", "rayon",
            "seher", "unvan", "foto_url", "randevu_interval",
            "ixtisas", "ixtisas_en",
        ]
        db.collection(DOCTORS_COL).document(doctor_id).update(
            {k: v for k, v in data.items() if k in allowed}
        )
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


def update_doctor_availability(doctor_id: str, gun: str, data: dict) -> dict:
    try:
        db.collection(DOCTORS_COL).document(doctor_id)\
          .collection("availability").document(gun).set(data, merge=True)
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


def get_doctor_appointments(doctor_id: str, status: str = None) -> list:
    try:
        query = db.collection(APPOINTMENTS_COL)\
                  .where(AppointmentFields.HEKIM_ID, "==", doctor_id)
        if status:
            query = query.where(AppointmentFields.STATUS, "==", status)
        result = []
        for doc in query.stream():
            d = doc.to_dict()
            d["doc_id"] = doc.id
            result.append(d)
        result.sort(key=lambda x: x.get("tarix") or "", reverse=True)
        return result
    except Exception as e:
        print(f"[doctor_service] get_doctor_appointments: {e}")
        return []


def get_doctor_stats(doctor_id: str) -> dict:
    try:
        from collections import Counter
        all_appts    = get_doctor_appointments(doctor_id)
        top_symptoms = Counter(
            s for a in all_appts for s in a.get("simptomlar", [])
        ).most_common(5)
        return {
            "total":        len(all_appts),
            "tesdiq":       sum(1 for a in all_appts if a.get("status") == "tesdiq"),
            "legv":         sum(1 for a in all_appts if a.get("status") == "legv"),
            "tamamlandi":   sum(1 for a in all_appts if a.get("status") == "tamamlandi"),
            "top_symptoms": top_symptoms,
        }
    except Exception:
        return {"total": 0, "tesdiq": 0, "legv": 0, "tamamlandi": 0, "top_symptoms": []}