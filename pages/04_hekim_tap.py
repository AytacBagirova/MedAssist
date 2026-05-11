import streamlit as st
from datetime import datetime, timedelta
import pytz
from services.auth_service import require_login, get_current_user, get_current_uid
from services.doctor_service import get_all_doctors, get_doctors_by_specialty, get_available_slots
from services.appointment_service import create_appointment
from utils.constants import AZERBAIJAN_CITIES, BAKU_DISTRICTS, MEDICAL_SPECIALTIES
from utils.helpers import DISCLAIMER_TEXT

BAKU_TZ = pytz.timezone("Asia/Baku")
st.set_page_config(page_title="Həkim Tap — MedAssist AZ", page_icon="👨‍⚕️", layout="wide")
require_login()

user = get_current_user()
uid  = get_current_uid()

st.title("👨‍⚕️ Həkim Tap")
st.markdown(
    f'<div style="background:#FAEEDA;border-left:4px solid #BA7517;padding:8px 14px;'
    f'border-radius:4px;font-size:12px;color:#633806;margin-bottom:12px;">⚠️ {DISCLAIMER_TEXT}</div>',
    unsafe_allow_html=True,
)

# ── FİLTR ──
col1, col2, col3 = st.columns(3)
with col1:
    seher = st.selectbox(
        "Şəhər", AZERBAIJAN_CITIES,
        index=AZERBAIJAN_CITIES.index(user.get("seher", "Bakı"))
        if user and user.get("seher") in AZERBAIJAN_CITIES else 0,
    )
with col2:
    ixtisas_list = ["Hamısı"] + list(MEDICAL_SPECIALTIES.keys())
    default_ix   = "Hamısı"
    if st.session_state.get("ixtisas_filter"):
        for az, en in MEDICAL_SPECIALTIES.items():
            if en == st.session_state.ixtisas_filter:
                default_ix = az
                break
    ix_idx  = ixtisas_list.index(default_ix) if default_ix in ixtisas_list else 0
    ixtisas = st.selectbox("İxtisas", ixtisas_list, index=ix_idx)
with col3:
    rayon = st.selectbox("Rayon", ["Hamısı"] + BAKU_DISTRICTS) if seher == "Bakı" \
            else st.selectbox("Rayon", ["Hamısı"])

# ── HƏKİMLƏRİ YÜKLƏYİR ──
with st.spinner("Axtarılır..."):
    if ixtisas == "Hamısı":
        doctors = get_all_doctors(seher=seher)
    else:
        doctors = get_doctors_by_specialty(MEDICAL_SPECIALTIES.get(ixtisas, ""), seher=seher)
    if rayon != "Hamısı":
        doctors = [d for d in doctors if d.get("rayon") == rayon]

st.markdown(f"**{len(doctors)} həkim tapıldı**")
st.markdown("---")

if not doctors:
    st.info("Filtrlərə uyğun həkim tapılmadı.")
else:
    for doc in doctors:
        doc_id = doc.get("doc_id", "")

        col_i, col_b = st.columns([3, 1])
        with col_i:
            st.markdown(f"#### 👤 {doc.get('ad_soyad', '—')}")
            st.markdown(f"🏥 **{doc.get('xestexana', '—')}** · {doc.get('rayon', '—')}, {doc.get('seher', '—')}")
            st.markdown(f"🩺 {doc.get('ixtisas', '—').capitalize()}  |  📞 {doc.get('telefon', '—')}")
            if doc.get("bio"):
                st.caption(doc["bio"])

            # Calendar bağlı olub-olmadığını göstər
            from services.calendar_service import get_doctor_token
            cal_token = get_doctor_token(doc_id)
            if cal_token:
                st.caption("📅 Google Calendar bağlıdır — randevu avtomatik əlavə olunacaq")
            else:
                st.caption("📅 Google Calendar bağlı deyil — yalnız email bildirişi göndəriləcək")

        with col_b:
            if st.button("📅 Randevu yarat", key=f"r_{doc_id}", type="primary"):
                st.session_state["randevu_open"] = doc_id
        st.markdown("---")

        # ── RANDEVU FORMASI ──
        if st.session_state.get("randevu_open") == doc_id:
            st.markdown(f"#### 📅 {doc.get('ad_soyad', '—')} ilə Randevu")

            with st.form(f"form_{doc_id}"):
                min_d = datetime.now(BAKU_TZ).date() + timedelta(days=1)
                max_d = datetime.now(BAKU_TZ).date() + timedelta(days=30)
                tarix = st.date_input("Tarix seçin", min_value=min_d, max_value=max_d)

                # Boş slotları yüklə
                dt_for_slots = BAKU_TZ.localize(datetime.combine(tarix, datetime.min.time()))
                slots        = get_available_slots(doc_id, dt_for_slots)

                if slots:
                    saat = st.selectbox("Saat seçin", slots)
                else:
                    st.warning("Bu tarixdə boş randevu yeri yoxdur. Başqa tarix seçin.")
                    saat = None

                email       = st.text_input(
                    "Email (bildiriş üçün)",
                    value=user.get("email", "") if user else "",
                )
                symptom_txt = st.text_input("Simptomlarınız (vergüllə ayırın)")
                sub         = st.form_submit_button("✅ Randevu yarat", type="primary")

            if sub:
                if not saat:
                    st.error("Zəhmət olmasa boş saat olan tarix seçin.")
                elif not email:
                    st.error("Email daxil edin.")
                else:
                    tarix_dt = BAKU_TZ.localize(
                        datetime.combine(tarix, datetime.strptime(saat, "%H:%M").time())
                    )
                    s_list = [x.strip() for x in symptom_txt.split(",") if x.strip()]

                    with st.spinner("Randevu yaradılır..."):
                        res = create_appointment(
                            xeste_id=uid or "",
                            xeste_ad=user.get("ad_soyad", "") if user else "",
                            xeste_email=email,
                            xeste_telefon=user.get("telefon", "") if user else "",
                            hekim_id=doc_id,
                            hekim_ad=doc.get("ad_soyad", ""),
                            hekim_ixtisas=doc.get("ixtisas", ""),
                            xestexana=doc.get("xestexana", ""),
                            tarix=tarix_dt,
                            saat=saat,
                            simptomlar=s_list,
                        )

                    if res.get("success"):
                        cal_connected = get_doctor_token(doc_id) is not None
                        if cal_connected:
                            st.success(
                                f"✅ Randevu yaradıldı! **{tarix}** — **{saat}**\n\n"
                                f"📅 Həkimin Google Calendar-ına əlavə edildi.\n"
                                f"📧 Həm sizə, həm həkimə email bildirişi göndərildi."
                            )
                        else:
                            st.success(
                                f"✅ Randevu yaradıldı! **{tarix}** — **{saat}**\n\n"
                                f"📧 Həm sizə, həm həkimə email bildirişi göndərildi."
                            )
                        st.session_state["randevu_open"] = None
                        st.rerun()
                    else:
                        st.error(res.get("error", "Randevu yaradıla bilmədi."))