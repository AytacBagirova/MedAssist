import streamlit as st
from services.auth_service import require_login, get_current_user, get_current_uid
from services.ai_service import assess_symptoms
from services.history_service import save_symptom_history
from utils.constants import COMMON_SYMPTOMS_AZ, GENDER_OPTIONS
from utils.helpers import DISCLAIMER_TEXT, get_urgency_info

st.set_page_config(page_title="Simptom Analizi — MedAssist AZ", page_icon="📋", layout="wide")
require_login()

user = get_current_user()
uid  = get_current_uid()

st.title("📋 Sürətli Simptom Analizi")
st.markdown(f'<div style="background:#FAEEDA;border-left:4px solid #BA7517;padding:8px 14px;border-radius:4px;font-size:12px;color:#633806;margin-bottom:12px;">⚠️ {DISCLAIMER_TEXT}</div>', unsafe_allow_html=True)

col_left, col_right = st.columns(2)

with col_left:
    st.markdown("### Simptomlarınızı seçin")
    secilmis = st.multiselect("Simptomlar", COMMON_SYMPTOMS_AZ, placeholder="Simptom seçin...")
    elave    = st.text_area("Əlavə məlumat (opsional)", placeholder="Əlavə məlumat...", height=80)
    col_a, col_b = st.columns(2)
    with col_a:
        yas = st.number_input("Yaş", min_value=1, max_value=120, value=user.get("yas",25) if user else 25)
    with col_b:
        default_cins = user.get("cins","Kişi") if user else "Kişi"
        cins_idx     = GENDER_OPTIONS.index(default_cins) if default_cins in GENDER_OPTIONS else 0
        cins         = st.selectbox("Cins", GENDER_OPTIONS, index=cins_idx)
    analiz_btn = st.button("🔍 Analiz et", type="primary", disabled=len(secilmis)==0)

with col_right:
    st.markdown("### Nəticə")
    if "simptom_result" not in st.session_state:
        st.session_state.simptom_result = None

    if analiz_btn and secilmis:
        with st.spinner("Analiz edilir..."):
            result = assess_symptoms(simptomlar=secilmis, yas=int(yas), cins=cins, elave_metn=elave)
        if result.get("success"):
            st.session_state.simptom_result = result
            if uid:
                save_symptom_history(
                    user_id=uid, simptomlar=secilmis, elave_metn=elave,
                    yas=int(yas), cins=cins,
                    diaqnozlar=[{"ad":d.get("ad",""),"ehtimal":d.get("ehtimal",0)}
                                for d in result.get("diaqnozlar",[])],
                    tecilik=result.get("tecilik","hekim"),
                    tovsiye=result.get("tovsiye",""), ixtisas=result.get("ixtisas",""),
                )
        else:
            st.error(result.get("error","Analiz uğursuz oldu."))

    if st.session_state.simptom_result:
        r       = st.session_state.simptom_result
        urgency = get_urgency_info(r.get("tecilik","hekim"))
        st.markdown(
            f"<div style='background:{urgency['bg']};border-left:4px solid {urgency['color']};"
            f"padding:12px;border-radius:6px;color:{urgency['color']};font-size:16px;font-weight:600'>"
            f"{urgency['emoji']} {urgency['label']}</div>", unsafe_allow_html=True)
        st.markdown("")
        st.markdown("**Ehtimal olunan vəziyyətlər:**")
        for d in r.get("diaqnozlar",[]):
            pct = int(d.get("ehtimal",0)*100)
            st.markdown(f"**{d.get('ad','—')}** — {pct}%")
            st.progress(d.get("ehtimal",0))
            if d.get("izah"): st.caption(d["izah"])
        st.markdown("---")
        st.markdown(f"**Tövsiyə edilən ixtisas:** {r.get('ixtisas','—')}")
        st.markdown(f"**Tövsiyə:** {r.get('tovsiye','—')}")
        if r.get("xeberdarliq"): st.warning(r["xeberdarliq"])
        if st.button("👨‍⚕️ Həkim tap", type="primary"):
            st.session_state["ixtisas_filter"] = r.get("ixtisas_en","")
            st.switch_page("pages/04_hekim_tap.py")
    else:
        st.info("Simptomlarınızı seçib 'Analiz et' düyməsinə basın.")