import os
import json
from datetime import datetime, timedelta
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from dotenv import load_dotenv
import pytz

load_dotenv()

BAKU_TZ = pytz.timezone("Asia/Baku")
SCOPES  = ["https://www.googleapis.com/auth/calendar.events"]

CLIENT_CONFIG = {
    "web": {
        "client_id":     os.getenv("GOOGLE_CLIENT_ID", ""),
        "client_secret": os.getenv("GOOGLE_CLIENT_SECRET", ""),
        "redirect_uris": ["http://localhost:8501"],
        "auth_uri":      "https://accounts.google.com/o/oauth2/auth",
        "token_uri":     "https://oauth2.googleapis.com/token",
    }
}


def get_auth_url(state: str = "medassist") -> str:
    """Həkim üçün Google OAuth2 URL qaytarır."""
    flow = Flow.from_client_config(CLIENT_CONFIG, scopes=SCOPES)
    flow.redirect_uri = "http://localhost:8501"
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
        state=state,
    )
    return auth_url


def exchange_code_for_token(code: str, state: str = "") -> dict:
    """OAuth2 kodunu token-a çevirir."""
    try:
        import os
        flow = Flow.from_client_config(CLIENT_CONFIG, scopes=SCOPES)
        flow.redirect_uri = "http://localhost:8501"

        # state olmadan token al
        os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"
        flow.fetch_token(code=code)

        creds = flow.credentials
        token = {
            "access_token": creds.token,
            "refresh_token": creds.refresh_token,
            "token_uri": creds.token_uri,
            "client_id": creds.client_id,
            "client_secret": creds.client_secret,
            "scopes": list(creds.scopes or SCOPES),
        }
        return {"success": True, "token": token}
    except Exception as e:
        return {"success": False, "error": str(e)}


def _build_service(token_dict: dict):
    """Token-dən Google Calendar service qurur."""
    creds = Credentials(
        token=token_dict.get("access_token"),
        refresh_token=token_dict.get("refresh_token"),
        token_uri=token_dict.get("token_uri", "https://oauth2.googleapis.com/token"),
        client_id=token_dict.get("client_id",  os.getenv("GOOGLE_CLIENT_ID")),
        client_secret=token_dict.get("client_secret", os.getenv("GOOGLE_CLIENT_SECRET")),
        scopes=token_dict.get("scopes", SCOPES),
    )
    return build("calendar", "v3", credentials=creds)


def create_appointment_event(
    doctor_token: dict,
    doctor_email: str,
    patient_name: str,
    patient_email: str,
    appointment_datetime: datetime,
    duration_min: int = 30,
    symptoms: list = None,
    diagnosis: str = "",
    notes: str = "",
) -> dict:
    """Həkimin Google Calendar-ında randevu yaradır."""
    try:
        service  = _build_service(doctor_token)
        start_dt = appointment_datetime.astimezone(BAKU_TZ)
        end_dt   = start_dt + timedelta(minutes=duration_min)

        desc_lines = [f"Xəstə: {patient_name}", f"Email: {patient_email}"]
        if symptoms:
            desc_lines.append(f"Simptomlar: {', '.join(symptoms)}")
        if diagnosis:
            desc_lines.append(f"Ehtimal diaqnoz: {diagnosis}")
        if notes:
            desc_lines.append(f"Qeyd: {notes}")
        desc_lines.append("\nMedAssist AZ tərəfindən yaradıldı.")

        event_body = {
            "summary":     f"Randevu: {patient_name}",
            "description": "\n".join(desc_lines),
            "start": {"dateTime": start_dt.isoformat(), "timeZone": "Asia/Baku"},
            "end":   {"dateTime": end_dt.isoformat(),   "timeZone": "Asia/Baku"},
            "attendees": [
                {"email": doctor_email},
                {"email": patient_email},
            ],
            "reminders": {
                "useDefault": False,
                "overrides": [
                    {"method": "email",  "minutes": 60},
                    {"method": "popup",  "minutes": 15},
                ],
            },
            "status": "confirmed",
        }

        created = service.events().insert(
            calendarId="primary",
            body=event_body,
            sendUpdates="all",
        ).execute()

        return {
            "success":    True,
            "event_id":   created["id"],
            "event_link": created.get("htmlLink", ""),
        }

    except HttpError as e:
        return {"success": False, "error": f"Calendar xətası: {e}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def cancel_appointment_event(
    doctor_token: dict,
    event_id: str,
    reason: str = "",
) -> dict:
    """Randevu event-ini ləğv edir."""
    try:
        service = _build_service(doctor_token)
        service.events().patch(
            calendarId="primary",
            eventId=event_id,
            body={
                "status":      "cancelled",
                "description": f"Ləğv edilib. Səbəb: {reason}" if reason else "Ləğv edilib.",
            },
            sendUpdates="all",
        ).execute()
        return {"success": True}
    except HttpError as e:
        return {"success": False, "error": f"Calendar xətası: {e}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def save_doctor_token(doctor_id: str, token: dict):
    """Həkimin token-ini Firestore-a saxla."""
    from database.firebase_config import db
    from database.schema import DOCTORS_COL
    db.collection(DOCTORS_COL).document(doctor_id).update({
        "calendar_token":     json.dumps(token),
        "calendar_connected": True,
    })


def get_doctor_token(doctor_id: str) -> dict | None:
    """
    Firestore-dan həkimin Calendar token-ini al.
    doctor_id həm UID, həm doc_id ola bilər — hər ikisini yoxla.
    """
    try:
        from database.firebase_config import db
        from database.schema import DOCTORS_COL

        # Birbaşa document ID ilə yoxla
        doc = db.collection(DOCTORS_COL).document(doctor_id).get()
        if doc.exists:
            data  = doc.to_dict()
            token = data.get("calendar_token")
            if token and token != "":
                return json.loads(token) if isinstance(token, str) else token

        # UID ilə axtarış (əgər doc_id fərqlidirsə)
        docs = db.collection(DOCTORS_COL).where("uid", "==", doctor_id).limit(1).stream()
        for d in docs:
            data  = d.to_dict()
            token = data.get("calendar_token")
            if token and token != "":
                return json.loads(token) if isinstance(token, str) else token

    except Exception as e:
        print(f"[calendar] get_doctor_token xətası: {e}")
    return None