import streamlit as st
from services.auth_service import require_login, get_current_user
from services.places_service import find_nearby_pharmacies
from services.ai_service import get_pharmacy_advice
from utils.constants import AZERBAIJAN_CITIES, BAKU_DISTRICTS
from utils.helpers import DISCLAIMER_TEXT

st.set_page_config(page_title="Aptek Məsləhəti — MedAssist AZ", page_icon="💊", layout="wide")
require_login()

user = get_current_user()

st.title("💊 Yaxın Apteklər")
st.markdown(
    f'<div style="background:#FAEEDA;border-left:4px solid #BA7517;padding:8px 14px;'
    f'border-radius:4px;font-size:12px;color:#633806;margin-bottom:12px;">⚠️ {DISCLAIMER_TEXT}</div>',
    unsafe_allow_html=True,
)

col1, col2 = st.columns(2)
with col1:
    seher = st.selectbox(
        "Şəhər", AZERBAIJAN_CITIES,
        index=AZERBAIJAN_CITIES.index(user.get("seher", "Bakı"))
        if user and user.get("seher") in AZERBAIJAN_CITIES else 0,
    )
with col2:
    if seher == "Bakı":
        rayon = st.selectbox("Rayon", ["—"] + BAKU_DISTRICTS)
    else:
        rayon = st.text_input("Rayon (opsional)")

col_btn1, col_btn2 = st.columns(2)
with col_btn1:
    search_btn = st.button("🔍 Aptekləri tap", type="primary", use_container_width=True)
with col_btn2:
    advice_btn = st.button("🤖 AI Məsləhəti", use_container_width=True)

# ── APTEK AXTARIŞI ──
if search_btn:
    rayon_val = rayon if rayon and rayon != "—" else ""
    with st.spinner("Apteklər axtarılır..."):
        result = find_nearby_pharmacies(seher, rayon_val, limit=8)

    if result.get("success") and result.get("places"):
        places = result["places"]
        st.markdown(f"### 💊 {len(places)} aptek tapıldı")
        st.markdown("---")

        for p in places:
            col_info, col_map = st.columns([3, 1])
            with col_info:
                # Aptek adı
                st.markdown(f"#### 🏪 {p.get('name', '—')}")

                # Ünvan
                st.markdown(f"📍 {p.get('address', '—')}")

                # Reytinq
                rating = p.get("rating")
                if rating:
                    stars = "⭐" * int(rating)
                    st.markdown(f"{stars} **{rating}** ({p.get('rating_count', 0)} rəy)")

                # Açıq/Bağlı
                open_now = p.get("open_now")
                if open_now is True:
                    st.markdown("🟢 **İndi açıqdır**")
                elif open_now is False:
                    st.markdown("🔴 **İndi bağlıdır**")

            with col_map:
                lat = p.get("lat")
                lng = p.get("lng")
                if lat and lng:
                    maps_url = f"https://www.google.com/maps/search/?api=1&query={lat},{lng}"
                    st.markdown(f"[🗺️ Xəritədə gör]({maps_url})")
                    st.markdown(f"[🧭 Yol göstər](https://www.google.com/maps/dir/?api=1&destination={lat},{lng})")

            st.markdown("---")

    elif result.get("success") and not result.get("places"):
        st.info("Bu ərazidə aptek tapılmadı. Axtarış sahəsini genişləndirin.")
    else:
        err = result.get("error", "")
        if "API key" in err or "REQUEST_DENIED" in err:
            st.error("Google Places API key tapılmadı və ya səhvdir. `.env` faylını yoxlayın.")
        else:
            # API key yoxdursa Gemini ilə məsləhət ver
            st.warning("Places API əlçatmaz. AI məsləhəti göstərilir.")
            rayon_val = rayon if rayon and rayon != "—" else ""
            with st.spinner("AI məsləhət hazırlayır..."):
                advice = get_pharmacy_advice(seher, rayon_val)
            st.markdown(
                f'<div style="background:#E1F5EE;border-left:4px solid #1D9E75;'
                f'padding:14px;border-radius:6px;">{advice}</div>',
                unsafe_allow_html=True,
            )

# ── AI MƏSLƏHƏTİ ──
if advice_btn:
    rayon_val = rayon if rayon and rayon != "—" else ""
    with st.spinner("AI məsləhət hazırlayır..."):
        advice = get_pharmacy_advice(seher, rayon_val)
    st.markdown(
        f'<div style="background:#E1F5EE;border-left:4px solid #1D9E75;'
        f'padding:14px;border-radius:6px;">{advice}</div>',
        unsafe_allow_html=True,
    )

# ── FAYDALIQLAR ──
st.markdown("---")
col_a, col_b = st.columns(2)
with col_a:
    st.markdown("### 📍 Faydalı Nömrələr")
    st.markdown("**🚑 Təcili Yardım:** 103")
    st.markdown("**👮 Polis:** 102")
    st.markdown("**☎️ Arayış:** 109")
    st.markdown("**🏥 DOST:** 142")
with col_b:
    st.markdown("### 🗺️ Google Maps-da Axtarış")
    seher_enc = seher.replace(" ", "+")
    rayon_enc = rayon.replace(" ", "+") if rayon and rayon != "—" else ""
    query     = f"aptek+{rayon_enc}+{seher_enc}" if rayon_enc else f"aptek+{seher_enc}"
    st.markdown(f"[💊 Apteklər]( https://www.google.com/maps/search/{query})")
    st.markdown(f"[🏥 Xəstəxanalar](https://www.google.com/maps/search/xestexana+{seher_enc})")