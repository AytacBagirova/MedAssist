import uuid
from datetime import datetime
from google.cloud.firestore_v1 import SERVER_TIMESTAMP
from database.firebase_config import db
from database.schema import APPOINTMENTS_COL, AppointmentFields
from services.notification_service import (
    send_appointment_confirmation,
    send_cancellation_notice,
    send_doctor_new_appointment,
)


def create_appointment(
    xeste_id, xeste_ad, xeste_email, xeste_telefon,
    hekim_id, hekim_ad, hekim_ixtisas, xestexana,
    tarix, saat, simptomlar, diaqnoz="", calendar_event_id="",
) -> dict:
    try:
        appt_id   = str(uuid.uuid4())
        appt_data = {
            AppointmentFields.ID:             appt_id,
            AppointmentFields.XESTE_ID:       xeste_id,
            AppointmentFields.XESTE_AD:       xeste_ad,
            AppointmentFields.XESTE_TELEFON:  xeste_telefon,
            AppointmentFields.HEKIM_ID:       hekim_id,
            AppointmentFields.HEKIM_AD:       hekim_ad,
            AppointmentFields.HEKIM_IXTISAS:  hekim_ixtisas,
            AppointmentFields.XESTEXANA:      xestexana,
            AppointmentFields.TARIX:          tarix,
            AppointmentFields.SAAT:           saat,
            AppointmentFields.STATUS:         "gozlenir",
            AppointmentFields.SIMPTOMLAR:     simptomlar,
            AppointmentFields.DIAQNOZ:        diaqnoz,
            AppointmentFields.HEKIM_QEYD:     "",
            AppointmentFields.CALENDAR_EVENT: calendar_event_id,
            AppointmentFields.YARADILMA:      SERVER_TIMESTAMP,
        }
        db.collection(APPOINTMENTS_COL).document(appt_id).set(appt_data)

        # Xəstəyə email
        if xeste_email:
            send_appointment_confirmation(
                to_email=xeste_email, xeste_ad=xeste_ad, hekim_ad=hekim_ad,
                hekim_ixtisas=hekim_ixtisas, xestexana=xestexana,
                tarix=tarix, saat=saat,
            )

        # Həkimə email + Calendar
        _notify_doctor_and_calendar(
            hekim_id=hekim_id, hekim_ad=hekim_ad,
            xeste_ad=xeste_ad, xeste_email=xeste_email,
            tarix=tarix, saat=saat, simptomlar=simptomlar,
            diaqnoz=diaqnoz, appt_id=appt_id,
        )

        return {"success": True, "appt_id": appt_id}
    except Exception as e:
        return {"success": False, "error": str(e)}


def _notify_doctor_and_calendar(
    hekim_id, hekim_ad, xeste_ad, xeste_email,
    tarix, saat, simptomlar, diaqnoz, appt_id,
):
    """Həkimə email göndər + Calendar-a əlavə et."""
    try:
        from services.doctor_service import get_doctor_by_id
        from services.calendar_service import get_doctor_token, create_appointment_event

        doctor = get_doctor_by_id(hekim_id)
        if not doctor:
            return

        hekim_email = doctor.get("email", "")

        # Həkimə email bildirişi
        if hekim_email:
            send_doctor_new_appointment(
                to_email=hekim_email,
                hekim_ad=hekim_ad,
                xeste_ad=xeste_ad,
                tarix=tarix,
                saat=saat,
                simptomlar=simptomlar,
            )

        # Google Calendar-a əlavə et
        token = get_doctor_token(hekim_id)
        if token:
            import pytz
            from datetime import datetime as dt

            BAKU_TZ  = pytz.timezone("Asia/Baku")
            tarix_dt = tarix if hasattr(tarix, "hour") else dt.combine(
                tarix, dt.strptime(saat, "%H:%M").time()
            )
            if tarix_dt.tzinfo is None:
                tarix_dt = BAKU_TZ.localize(tarix_dt)

            cal_result = create_appointment_event(
                doctor_token=token,
                doctor_email=hekim_email,
                patient_name=xeste_ad,
                patient_email=xeste_email,
                appointment_datetime=tarix_dt,
                duration_min=doctor.get("randevu_interval", 30),
                symptoms=simptomlar,
                diagnosis=diaqnoz,
            )

            # Calendar event ID-ni Firestore-a yaz
            if cal_result.get("success"):
                db.collection(APPOINTMENTS_COL).document(appt_id).update({
                    AppointmentFields.CALENDAR_EVENT: cal_result.get("event_id", ""),
                })

    except Exception as e:
        print(f"[appointment] notify xətası: {e}")


def get_patient_appointments(xeste_id: str) -> list:
    try:
        result = []
        for doc in db.collection(APPOINTMENTS_COL)\
                     .where(AppointmentFields.XESTE_ID, "==", xeste_id).stream():
            d = doc.to_dict()
            d["doc_id"] = doc.id
            result.append(d)
        result.sort(key=lambda x: x.get("tarix") or "", reverse=True)
        return result
    except Exception:
        return []


def cancel_appointment(appt_id, sebeb="", xeste_email="", xeste_ad="", hekim_ad="") -> dict:
    try:
        db.collection(APPOINTMENTS_COL).document(appt_id).update({
            AppointmentFields.STATUS:     "legv",
            AppointmentFields.HEKIM_QEYD: sebeb,
        })
        if xeste_email:
            send_cancellation_notice(xeste_email, xeste_ad, hekim_ad, sebeb)
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


def confirm_appointment(appt_id: str) -> dict:
    try:
        db.collection(APPOINTMENTS_COL).document(appt_id).update(
            {AppointmentFields.STATUS: "tesdiq"}
        )
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


def complete_appointment(appt_id: str, hekim_qeyd: str = "") -> dict:
    try:
        db.collection(APPOINTMENTS_COL).document(appt_id).update({
            AppointmentFields.STATUS:     "tamamlandi",
            AppointmentFields.HEKIM_QEYD: hekim_qeyd,
        })
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}