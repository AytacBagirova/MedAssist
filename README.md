# MedAssist AZ - AI-Powered Medical Assistant

> This application does not provide medical diagnosis. All information is
> intended for preliminary guidance only. Always consult a qualified
> healthcare professional for medical advice.

---

## Overview

MedAssist AZ is an AI-powered medical assistant web application built for
Azerbaijani-speaking users. Patients describe their symptoms through a
conversational interface, receive a preliminary AI-generated assessment,
find suitable doctors filtered by city and specialty, and book appointments
that are automatically synchronized to the doctor's Google Calendar.

The application is built with Streamlit, backed by Python service layer,
Firebase Firestore as the cloud database, and Google Gemini 2.5 Flash Lite
as the AI engine for diagnosis, chatbot conversations, and natural language
processing in Azerbaijani.

---

## What It Does

**For Patients**
Users can chat with an AI assistant that conducts a medical interview in
Azerbaijani, asking follow-up questions about symptoms, duration, and
severity — similar to an initial doctor consultation. Visual symptoms can
be submitted via image upload. The system also offers a faster checkbox-based
symptom selector for quick assessments. All consultations are saved to a
personal history dashboard with monthly charts, statistics, and automatic
warnings for recurring symptoms. Users can search for doctors by city,
district, and specialty, select an available time slot, and confirm a
booking. Confirmation emails are sent automatically to both the patient
and the doctor.

**For Doctors**
Doctors register through the same interface and gain access to a dedicated
management panel. From there they configure their profile, specialty,
hospital, and weekly working hours. Connecting Google Calendar via OAuth2
enables automatic event creation whenever a patient books an appointment.
The panel also provides appointment management with confirm, cancel, and
complete actions, a patient history view, and a statistics dashboard.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit 1.35 |
| AI Engine | Google Gemini 2.5 Flash Lite |
| Database | Firebase Firestore |
| Authentication | Firebase Auth REST API |
| Appointments | Google Calendar API v3 with OAuth2 |
| Email | SendGrid |
| PDF Reports | fpdf2 with Arial Unicode font |
| Charts | Plotly |
| Session | streamlit-cookies-manager |
| Environment | python-dotenv |

---

## Setup

```bash
# Clone and install
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# Add .env file with your API keys, then run
set OAUTHLIB_INSECURE_TRANSPORT=1
streamlit run app.py
```

Required API keys: Google Gemini, Firebase (Firestore + Auth),
Google Calendar, Google Places, SendGrid.

