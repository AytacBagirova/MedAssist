# test_create_appt.py
import sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import pytz
from datetime import datetime, timedelta

BAKU_TZ  = pytz.timezone("Asia/Baku")
now      = datetime.now(BAKU_TZ)
tarix_dt = now.replace(hour=10, minute=0, second=0, microsecond=0) + timedelta(days=2)

from services.appointment_service import create_appointment

result = create_appointment(
    xeste_id="F5Bu4qjI5bXaQ7nUITzp7wOrs893",
    xeste_ad="Aynur",
    xeste_email="aylibujiteri@gmail.com",
    xeste_telefon="+994559926684",
    hekim_id="21Qra9E0atf1qDaT2dk56fJYDh33",
    hekim_ad="AYTAC BAĞIROVA",
    hekim_ixtisas="pediatriya",
    xestexana="Real Klinikasi",
    tarix=tarix_dt,
    saat="10:00",
    simptomlar=["test simptom"],
    diaqnoz="test diaqnoz",
)

print(f"Nəticə: {result}")