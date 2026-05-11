import streamlit as st
from streamlit_cookies_manager import EncryptedCookieManager
from services.auth_service import login, register, logout, get_current_user, is_logged_in
from database.firebase_config import db
from database.schema import USERS_COL, DOCTORS_COL
from utils.constants import AZERBAIJAN_CITIES, BAKU_DISTRICTS, GENDER_OPTIONS
from utils.helpers import DISCLAIMER_TEXT, validate_phone, validate_email
import os

st.set_page_config(page_title="MedAssist AZ", page_icon="🏥", layout="wide")

# ── COOKİE MANAGER ──
cookies = EncryptedCookieManager(
    prefix="medassist_",
    password=os.getenv("GEMINI_API_KEY", "medassist-secret-key-2024"),
)
if not cookies.ready():
    st.stop()

st.markdown("""
<style>
.disc{background:#FAEEDA;border-left:4px solid #BA7517;padding:8px 14px;
      border-radius:4px;font-size:13px;color:#633806;margin-bottom:12px;}
.stButton>button{width:100%;}
</style>
""", unsafe_allow_html=True)


def restore_session_from_cookie():
    if is_logged_in():
        return True
    uid = cookies.get("uid")
    if not uid:
        return False
    try:
        doctor_doc = db.collection(DOCTORS_COL).document(uid).get()
        if doctor_doc.exists:
            data = doctor_doc.to_dict()
            data["rol"] = "hekim"
            data["uid"] = uid
            st.session_state["user"] = data
            st.session_state["uid"]  = uid
            st.session_state["rol"]  = "hekim"
            return True
        doc = db.collection(USERS_COL).document(uid).get()
        if doc.exists:
            user = doc.to_dict()
            st.session_state["user"] = user
            st.session_state["uid"]  = uid
            st.session_state["rol"]  = user.get("rol", "xeste")
            return True
    except Exception:
        pass
    return False


def save_session_to_cookie(uid: str):
    cookies["uid"] = uid
    cookies.save()


def clear_cookie():
    cookies["uid"] = ""
    cookies.save()


def render_sidebar():
    with st.sidebar:
        st.markdown("## 🏥 MedAssist AZ")
        st.markdown("---")
        if is_logged_in():
            user = get_current_user()
            ad   = user.get("ad_soyad", "İstifadəçi")
            rol  = user.get("rol", "xeste")
            st.markdown(f"👤 **{ad}**")
            st.markdown(f"_{'Həkim' if rol == 'hekim' else 'Xəstə'}_")
            st.markdown("---")
            if rol == "xeste":
                st.page_link("pages/01_chatbot.py",   label="🤖 AI Həkim Köməkçisi")
                st.page_link("pages/02_simptom.py",   label="📋 Simptom Analizi")
                st.page_link("pages/03_tarixce.py",   label="📊 Tarixçəm")
                st.page_link("pages/04_hekim_tap.py", label="👨‍⚕️ Həkim Tap")
                st.page_link("pages/05_aptek.py",     label="💊 Aptek Məsləhəti")
            else:
                st.page_link("pages/06_hekim_paneli.py", label="⚕️ Həkim Paneli")
            st.markdown("---")
            if st.button("🚪 Çıxış"):
                clear_cookie()
                logout()
                st.rerun()
        else:
            st.info("Daxil olmaq üçün giriş edin.")


def render_login():
    _, col, _ = st.columns([1, 2, 1])
    with col:
        st.markdown("# 🏥 MedAssist AZ")
        st.markdown("*AI əsaslı tibbi köməkçi*")
        st.markdown("---")
        st.markdown(f'<div class="disc">⚠️ {DISCLAIMER_TEXT}</div>', unsafe_allow_html=True)
        tab1, tab2 = st.tabs(["🔑 Giriş", "📝 Qeydiyyat"])

        with tab1:
            with st.form("lf"):
                em  = st.text_input("Email")
                pw  = st.text_input("Şifrə", type="password")
                sub = st.form_submit_button("Daxil ol", type="primary")
            if sub:
                if not em or not pw:
                    st.error("Email və şifrə daxil edin.")
                else:
                    with st.spinner("Yüklənir..."):
                        r = login(em, pw)
                    if r["success"]:
                        u = r["user"]
                        st.session_state.update({
                            "user": u,
                            "uid":  r["uid"],
                            "rol":  u.get("rol", "xeste"),
                        })
                        save_session_to_cookie(r["uid"])
                        st.rerun()
                    else:
                        st.error(r.get("error", "Xəta."))

        with tab2:
            with st.form("rf"):
                r_ad  = st.text_input("Ad Soyad *")
                r_em  = st.text_input("Email *")
                r_pw  = st.text_input("Şifrə * (min.6)", type="password")
                r_tel = st.text_input("Telefon * (+994XXXXXXXXX)")
                ca, cb = st.columns(2)
                with ca: r_shr = st.selectbox("Şəhər *", AZERBAIJAN_CITIES)
                with cb: r_ray = st.selectbox("Rayon", ["—"] + BAKU_DISTRICTS)
                cc, cd = st.columns(2)
                with cc: r_yas = st.number_input("Yaş *", min_value=1, max_value=120, value=25)
                with cd: r_cin = st.selectbox("Cins *", GENDER_OPTIONS)
                r_rol = st.selectbox("Rol", ["Xəstə", "Həkim"])
                sub2  = st.form_submit_button("Qeydiyyatdan keç", type="primary")

            if sub2:
                errs = []
                if not r_ad:                  errs.append("Ad Soyad daxil edin.")
                if not validate_email(r_em):  errs.append("Email düzgün deyil.")
                if len(r_pw) < 6:             errs.append("Şifrə min.6 simvol.")
                if not validate_phone(r_tel): errs.append("Telefon +994XXXXXXXXX formatında.")
                if errs:
                    for e in errs: st.error(e)
                else:
                    with st.spinner("Qeydiyyat aparılır..."):
                        r = register(
                            email=r_em, password=r_pw, ad_soyad=r_ad,
                            telefon=r_tel, seher=r_shr,
                            rayon=r_ray if r_ray != "—" else "",
                            yas=int(r_yas), cins=r_cin,
                            rol="hekim" if r_rol == "Həkim" else "xeste",
                        )
                    if r["success"]:
                        if r_rol == "Həkim":
                            st.success(
                                "✅ Qeydiyyat tamamlandı! "
                                "Daxil olun və Profil bölməsindən "
                                "ixtisas, xəstəxana məlumatlarınızı doldurun."
                            )
                        else:
                            st.success("✅ Qeydiyyat tamamlandı! Daxil olun.")
                    else:
                        st.error(r.get("error", "Xəta."))


def render_home():
    user = get_current_user()
    ad   = user.get("ad_soyad", "İstifadəçi")
    rol  = user.get("rol", "xeste")
    st.markdown(f"# Xoş gəldiniz, {ad}! 👋")
    st.markdown("---")
    st.markdown(f'<div class="disc">⚠️ {DISCLAIMER_TEXT}</div>', unsafe_allow_html=True)

    if rol == "xeste":
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown("#### 🤖 AI Həkim Köməkçisi")
            st.markdown("Simptomlarınızı danışıq formasında izah edin.")
            st.page_link("pages/01_chatbot.py", label="Başla →")
        with c2:
            st.markdown("#### 📋 Sürətli Analiz")
            st.markdown("Simptomları seçin, dərhal nəticə alın.")
            st.page_link("pages/02_simptom.py", label="Seç →")
        with c3:
            st.markdown("#### 👨‍⚕️ Həkim Tap")
            st.markdown("Uyğun həkim tapın, randevu yaradın.")
            st.page_link("pages/04_hekim_tap.py", label="Tap →")
        st.markdown("---")
        c4, c5 = st.columns(2)
        with c4:
            st.markdown("#### 📊 Tarixçəm")
            st.page_link("pages/03_tarixce.py", label="Bax →")
        with c5:
            st.markdown("#### 💊 Aptek Məsləhəti")
            st.page_link("pages/05_aptek.py", label="Məsləhət al →")
    else:
        st.markdown("### ⚕️ Həkim Paneli")
        st.markdown("Profil bölməsindən ixtisas və xəstəxana məlumatlarınızı doldurmağı unutmayın.")
        st.page_link("pages/06_hekim_paneli.py", label="Paneli aç →")


# ================================================================
#  ANA AXIN
# ================================================================

# OAuth2 Google Calendar callback — redirect URI app.py-a düşür
_qp = st.query_params
if "code" in _qp:
    _code  = _qp.get("code", "")
    _state = _qp.get("state", "")
    if _code and _state and _state not in ("medassist", ""):
        # state = doctor doc_id
        try:
            from services.calendar_service import exchange_code_for_token, save_doctor_token
            with st.spinner("Google Calendar bağlanır..."):
                _result = exchange_code_for_token(_code)
            if _result["success"]:
                save_doctor_token(_state, _result["token"])
                st.success("✅ Google Calendar uğurla bağlandı! Həkim panelinə qayıdın.")
                st.balloons()
            else:
                st.error(f"Calendar bağlama xətası: {_result.get('error', '')}")
        except Exception as _e:
            st.error(f"Xəta: {_e}")
        st.query_params.clear()
        st.rerun()

restore_session_from_cookie()
render_sidebar()

if not is_logged_in():
    render_login()
else:
    render_home()