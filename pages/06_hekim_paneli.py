import streamlit as st
import pandas as pd
import plotly.express as px
import pytz
from services.auth_service import require_doctor, get_current_user, get_current_uid
from services.doctor_service import (
    get_doctor_by_uid, update_doctor_profile, update_doctor_availability,
    get_doctor_appointments, get_doctor_stats, get_doctor_availability,
)
from services.appointment_service import confirm_appointment, cancel_appointment, complete_appointment
from services.calendar_service import (
    get_auth_url, exchange_code_for_token,
    save_doctor_token, get_doctor_token,
)
from utils.constants import WEEKDAYS_AZ, BAKU_DISTRICTS, AZERBAIJAN_CITIES, MEDICAL_SPECIALTIES
from utils.helpers import format_datetime

BAKU_TZ = pytz.timezone("Asia/Baku")
st.set_page_config(page_title="Həkim Paneli — MedAssist AZ", page_icon="⚕️", layout="wide")
require_doctor()

user   = get_current_user()
uid    = get_current_uid()
doctor = get_doctor_by_uid(uid) if uid else None

if not doctor:
    st.error("Həkim profili tapılmadı.")
    st.stop()

doc_id = doctor.get("doc_id", "")
st.title(f"⚕️ Həkim Paneli — {doctor.get('ad_soyad', '')}")
st.markdown("---")

# ── OAuth2 CALLBACK — səhifə yüklənəndə URL-də code varmı yoxla ──
qp = st.query_params
if "code" in qp:
    code = qp.get("code", "")
    if code:
        with st.spinner("Google Calendar bağlanır..."):
            result = exchange_code_for_token(code)
        if result["success"]:
            save_doctor_token(doc_id, result["token"])
            st.success("✅ Google Calendar uğurla bağlandı!")
        else:
            st.error(f"Xəta: {result.get('error', '')}")
        st.query_params.clear()
        st.rerun()

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📅 Randevular", "👤 Profil", "🕐 İş Saatları", "📊 Statistika", "🗒️ Xəstələr"
])

# ================================================================
#  TAB 1 — RANDEVULAR
# ================================================================
with tab1:
    sf = st.selectbox(
        "Status", ["Hamısı", "gozlenir", "tesdiq", "legv", "tamamlandi"],
        format_func=lambda x: {
            "Hamısı": "Hamısı", "gozlenir": "Gözlənilir",
            "tesdiq": "Təsdiqləndi", "legv": "Ləğv edildi",
            "tamamlandi": "Tamamlandı",
        }.get(x, x),
    )
    appts = get_doctor_appointments(doc_id, status=None if sf == "Hamısı" else sf)

    if not appts:
        st.info("Randevu tapılmadı.")

    for a in appts:
        appt_id = a.get("doc_id", "")
        status  = a.get("status", "gozlenir")
        clr = {
            "gozlenir":   "#BA7517",
            "tesdiq":     "#0F6E56",
            "legv":       "#A32D2D",
            "tamamlandi": "#185FA5",
        }.get(status, "#888")
        lbl = {
            "gozlenir":   "Gözlənilir",
            "tesdiq":     "Təsdiqləndi",
            "legv":       "Ləğv edildi",
            "tamamlandi": "Tamamlandı",
        }.get(status, status)

        with st.expander(f"👤 {a.get('xeste_ad', '—')} — {a.get('saat', '—')} [{lbl}]"):
            ca, cb = st.columns(2)
            with ca:
                st.markdown(f"**{format_datetime(a.get('tarix'), '%d.%m.%Y')} — {a.get('saat', '—')}**")
                st.markdown(f"Xəstə: {a.get('xeste_ad', '—')} · {a.get('xeste_telefon', '—')}")
            with cb:
                s = a.get("simptomlar", [])
                st.markdown(f"Simptomlar: {', '.join(s) if s else '—'}")
                if a.get("diaqnoz"):
                    st.markdown(f"Diaqnoz: {a['diaqnoz']}")
                if a.get("calendar_event_id"):
                    st.caption("📅 Calendar-da qeydə alınıb")

            st.markdown(
                f"<span style='color:{clr};font-weight:600'>● {lbl}</span>",
                unsafe_allow_html=True,
            )

            if status == "gozlenir":
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("✅ Təsdiq", key=f"t_{appt_id}"):
                        confirm_appointment(appt_id)
                        st.rerun()
                with c2:
                    sb = st.text_input("Ləğv səbəbi", key=f"sb_{appt_id}")
                    if st.button("❌ Ləğv", key=f"l_{appt_id}"):
                        cancel_appointment(
                            appt_id, sebeb=sb,
                            hekim_ad=doctor.get("ad_soyad", ""),
                        )
                        st.rerun()

            if status == "tesdiq":
                qeyd = st.text_area("Həkim qeydi", key=f"q_{appt_id}", height=60)
                if st.button("🏁 Tamamlandı", key=f"tm_{appt_id}"):
                    complete_appointment(appt_id, hekim_qeyd=qeyd)
                    st.rerun()

# ================================================================
#  TAB 2 — PROFİL + GOOGLE CALENDAR
# ================================================================
with tab2:
    with st.form("profil_form"):
        p_ad  = st.text_input("Ad Soyad",  value=doctor.get("ad_soyad", ""))
        p_ix  = st.selectbox(
            "İxtisas", list(MEDICAL_SPECIALTIES.keys()),
            index=list(MEDICAL_SPECIALTIES.keys()).index(
                doctor.get("ixtisas", "ümumi praktika").capitalize()
            ) if doctor.get("ixtisas", "").capitalize() in MEDICAL_SPECIALTIES else 0,
        )
        p_xes = st.text_input("Xəstəxana", value=doctor.get("xestexana", ""))
        p_shr = st.selectbox(
            "Şəhər", AZERBAIJAN_CITIES,
            index=AZERBAIJAN_CITIES.index(doctor.get("seher", "Bakı"))
            if doctor.get("seher") in AZERBAIJAN_CITIES else 0,
        )
        p_ray = st.selectbox(
            "Rayon", ["—"] + BAKU_DISTRICTS,
            index=(["—"] + BAKU_DISTRICTS).index(doctor.get("rayon", "—"))
            if doctor.get("rayon") in BAKU_DISTRICTS else 0,
        )
        p_unv = st.text_input("Ünvan",   value=doctor.get("unvan", ""))
        p_tel = st.text_input("Telefon", value=doctor.get("telefon", ""))
        p_bio = st.text_area("Bio",      value=doctor.get("bio", ""), height=80)
        p_int = st.selectbox(
            "Randevu intervalı (dəq)", [20, 30, 45],
            index=[20, 30, 45].index(doctor.get("randevu_interval", 30)),
        )
        if st.form_submit_button("💾 Saxla", type="primary"):
            res = update_doctor_profile(doc_id, {
                "ad_soyad":         p_ad,
                "ixtisas":          p_ix.lower(),
                "ixtisas_en":       MEDICAL_SPECIALTIES.get(p_ix, "general practice"),
                "xestexana":        p_xes,
                "seher":            p_shr,
                "rayon":            p_ray if p_ray != "—" else "",
                "unvan":            p_unv,
                "telefon":          p_tel,
                "bio":              p_bio,
                "randevu_interval": p_int,
            })
            if res.get("success"):
                st.success("Profil saxlandı!")
            else:
                st.error(res.get("error", "Xəta baş verdi."))

    # ── GOOGLE CALENDAR ──
    st.markdown("---")
    st.markdown("### 📅 Google Calendar")

    cal_token = get_doctor_token(doc_id)

    if cal_token:
        st.success("✅ Google Calendar bağlıdır — randevular avtomatik əlavə olunur")
        if st.button("🔄 Yenidən bağla", key="rebind_cal"):
            auth_url = get_auth_url(state=doc_id)
            st.markdown(
                f'<a href="{auth_url}" target="_self" '
                f'style="background:#185FA5;color:white;padding:10px 20px;'
                f'border-radius:6px;text-decoration:none;font-weight:600;'
                f'display:inline-block;margin-top:8px">'
                f'🔗 Google ilə yenidən bağla</a>',
                unsafe_allow_html=True,
            )
    else:
        st.warning("⚠️ Google Calendar hələ bağlı deyil")
        st.markdown("Bağladıqdan sonra xəstələrin randevuları avtomatik kalendarınıza əlavə olunacaq.")

        auth_url = get_auth_url(state=doc_id)
        st.markdown(
            f'<a href="{auth_url}" target="_self" '
            f'style="background:#0F6E56;color:white;padding:12px 24px;'
            f'border-radius:8px;text-decoration:none;font-weight:600;'
            f'display:inline-block;margin-top:8px;font-size:15px">'
            f'📅 Google Calendar-ı Bağla</a>',
            unsafe_allow_html=True,
        )
        st.caption("Yuxarıdakı düyməyə klik et, Google hesabınla icazə ver.")

# ================================================================
#  TAB 3 — İŞ SAATLARI
# ================================================================
with tab3:
    st.markdown("### Həftəlik İş Cədvəli")
    avail = get_doctor_availability(doc_id)

    for gun_key, gun_label in WEEKDAYS_AZ.items():
        gd = avail.get(gun_key, {
            "aktiv": False, "baslama": "09:00",
            "bitme": "18:00", "fasileler": [],
        })
        with st.expander(gun_label):
            ca, cb, cc = st.columns([1, 2, 2])
            with ca:
                aktiv = st.checkbox("Aktiv", value=gd.get("aktiv", False), key=f"a_{gun_key}")
            with cb:
                bas = st.text_input("Başlama", value=gd.get("baslama", "09:00"), key=f"b_{gun_key}")
            with cc:
                bit = st.text_input("Bitmə", value=gd.get("bitme", "18:00"), key=f"e_{gun_key}")
            if st.button("💾 Saxla", key=f"s_{gun_key}"):
                update_doctor_availability(doc_id, gun_key, {
                    "gun":       gun_key,
                    "aktiv":     aktiv,
                    "baslama":   bas,
                    "bitme":     bit,
                    "fasileler": gd.get("fasileler", []),
                })
                st.success(f"{gun_label} saxlandı!")

# ================================================================
#  TAB 4 — STATİSTİKA
# ================================================================
with tab4:
    st.markdown("### Statistika")
    stats = get_doctor_stats(doc_id)

    c1, c2, c3, c4 = st.columns(4)
    with c1: st.metric("Ümumi",       stats["total"])
    with c2: st.metric("Təsdiqləndi", stats["tesdiq"])
    with c3: st.metric("Ləğv edildi", stats["legv"])
    with c4: st.metric("Tamamlandı",  stats["tamamlandi"])

    top = stats.get("top_symptoms", [])
    if top:
        st.markdown("### Ən Çox Simptomlar")
        df  = pd.DataFrame(top, columns=["Simptom", "Say"])
        fig = px.bar(
            df, x="Say", y="Simptom", orientation="h",
            color_discrete_sequence=["#1D9E75"],
        )
        fig.update_layout(
            showlegend=False,
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Hələ statistika yoxdur.")

# ================================================================
#  TAB 5 — XƏSTƏLƏR
# ================================================================
with tab5:
    st.markdown("### Xəstə Siyahısı")
    all_appts = get_doctor_appointments(doc_id)
    seen, uniq = set(), []
    for a in all_appts:
        xid = a.get("xeste_id", "")
        if xid and xid not in seen:
            seen.add(xid)
            uniq.append(a)

    if not uniq:
        st.info("Hələ xəstəniz yoxdur.")

    for p in uniq:
        with st.expander(f"👤 {p.get('xeste_ad', '—')} · {p.get('xeste_telefon', '—')}"):
            pa = [a for a in all_appts if a.get("xeste_id") == p.get("xeste_id")]
            st.markdown(f"**Ümumi müraciət:** {len(pa)}")
            for xa in pa[:5]:
                tarix_str = format_datetime(xa.get("tarix"), "%d.%m.%Y")
                cal_icon  = "📅" if xa.get("calendar_event_id") else ""
                st.markdown(
                    f"- {tarix_str} {xa.get('saat', '—')} — "
                    f"{xa.get('status', '—')} {cal_icon}"
                )
                if xa.get("hekim_qeyd"):
                    st.caption(f"Qeyd: {xa['hekim_qeyd']}")