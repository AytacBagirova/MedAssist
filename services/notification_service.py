import os
from datetime import datetime
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from dotenv import load_dotenv

load_dotenv()

SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY","")
FROM_EMAIL       = os.getenv("SENDGRID_FROM_EMAIL","bagirovaaytac02102004@gmail.com")
FROM_NAME        = os.getenv("SENDGRID_FROM_NAME","MedAssist")


def _send(to_email: str, subject: str, html: str) -> dict:
    if not SENDGRID_API_KEY:
        print(f"[notification] API key yoxdur: {subject}"); return {"success": False}
    try:
        msg  = Mail(from_email=(FROM_EMAIL, FROM_NAME), to_emails=to_email,
                    subject=subject, html_content=html)
        resp = SendGridAPIClient(SENDGRID_API_KEY).send(msg)
        return {"success": True, "status": resp.status_code}
    except Exception as e:
        print(f"[notification] Xəta: {e}"); return {"success": False, "error": str(e)}


def send_appointment_confirmation(to_email, xeste_ad, hekim_ad,
                                  hekim_ixtisas, xestexana, tarix, saat) -> dict:
    tarix_str = tarix.strftime("%d.%m.%Y") if isinstance(tarix, datetime) else str(tarix)
    return _send(to_email, "MedAssist AZ — Randevu Təsdiqi", f"""
<div style="font-family:Arial,sans-serif;max-width:600px;padding:20px">
<h2 style="color:#0F6E56">Randevunuz Təsdiqləndi</h2>
<p>Hörmətli <b>{xeste_ad}</b>,</p>
<table style="width:100%;border-collapse:collapse;margin:16px 0">
  <tr><td style="padding:8px;background:#E1F5EE"><b>Həkim</b></td><td style="padding:8px">{hekim_ad} ({hekim_ixtisas})</td></tr>
  <tr><td style="padding:8px;background:#E1F5EE"><b>Xəstəxana</b></td><td style="padding:8px">{xestexana}</td></tr>
  <tr><td style="padding:8px;background:#E1F5EE"><b>Tarix</b></td><td style="padding:8px">{tarix_str} — {saat}</td></tr>
</table>
<p style="color:#666;font-size:12px">⚠️ Bu tətbiq tibbi diaqnoz qoymur.</p>
</div>""")


def send_cancellation_notice(to_email, xeste_ad, hekim_ad, sebeb="") -> dict:
    return _send(to_email, "MedAssist AZ — Randevu Ləğv Edildi", f"""
<div style="font-family:Arial,sans-serif;max-width:600px;padding:20px">
<h2 style="color:#A32D2D">Randevunuz Ləğv Edildi</h2>
<p>Hörmətli <b>{xeste_ad}</b>, <b>{hekim_ad}</b> ilə randevunuz ləğv edildi.</p>
{"<p>Səbəb: "+sebeb+"</p>" if sebeb else ""}
<p>Yeni randevu üçün tətbiqə daxil olun.</p>
</div>""")


def send_doctor_new_appointment(to_email, hekim_ad, xeste_ad, tarix, saat, simptomlar) -> dict:
    tarix_str = tarix.strftime("%d.%m.%Y") if isinstance(tarix, datetime) else str(tarix)
    s_list    = ", ".join(simptomlar) if simptomlar else "Qeyd edilməyib"
    return _send(to_email, "MedAssist AZ — Yeni Randevu", f"""
<div style="font-family:Arial,sans-serif;max-width:600px;padding:20px">
<h2 style="color:#0F6E56">Yeni Randevu</h2>
<p>Hörmətli <b>{hekim_ad}</b>, yeni randevu yaradıldı:</p>
<table style="width:100%;border-collapse:collapse;margin:16px 0">
  <tr><td style="padding:8px;background:#E1F5EE"><b>Xəstə</b></td><td style="padding:8px">{xeste_ad}</td></tr>
  <tr><td style="padding:8px;background:#E1F5EE"><b>Tarix/Saat</b></td><td style="padding:8px">{tarix_str} — {saat}</td></tr>
  <tr><td style="padding:8px;background:#E1F5EE"><b>Simptomlar</b></td><td style="padding:8px">{s_list}</td></tr>
</table>
</div>""")