import streamlit as st
import pandas as pd
import plotly.express as px
from services.auth_service import require_login, get_current_user, get_current_uid
from services.history_service import get_user_history, get_history_summary, get_monthly_chart_data
from services.pdf_service import generate_symptom_report
from utils.helpers import DISCLAIMER_TEXT, format_datetime, get_urgency_info

st.set_page_config(page_title="Tarixçəm — MedAssist AZ", page_icon="📊", layout="wide")
require_login()

user = get_current_user()
uid  = get_current_uid()

st.title("📊 Simptom Tarixçəm")
st.markdown(f'<div style="background:#FAEEDA;border-left:4px solid #BA7517;padding:8px 14px;border-radius:4px;font-size:12px;color:#633806;margin-bottom:12px;">⚠️ {DISCLAIMER_TEXT}</div>', unsafe_allow_html=True)

with st.spinner("Yüklənir..."):
    summary = get_history_summary(uid)
    records = get_user_history(uid, limit=50)
    chart   = get_monthly_chart_data(uid)

for w in summary.get("xeberdarliqlar",[]): st.warning(w)

st.markdown("### Xülasə")
c1,c2,c3,c4 = st.columns(4)
with c1: st.metric("Ümumi müraciət", summary.get("umumi_muraciet",0))
with c2: st.metric("Bu ay", summary.get("bu_ay",0))
with c3:
    top = summary.get("en_cox_simptomlar",[])
    st.metric("Ən çox simptom", top[0][0] if top else "—")
with c4:
    son = summary.get("son_muraciet_tarixi")
    st.metric("Son müraciət", format_datetime(son,"%d.%m.%Y") if son else "—")

if chart:
    st.markdown("### Aylıq Müraciət")
    df  = pd.DataFrame(chart)
    fig = px.bar(df, x="ay", y="sayi", color_discrete_sequence=["#1D9E75"],
                 labels={"ay":"Ay","sayi":"Müraciət sayı"})
    fig.update_layout(showlegend=False, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, use_container_width=True)

if top:
    df2  = pd.DataFrame(top, columns=["Simptom","Say"])
    fig2 = px.bar(df2, x="Say", y="Simptom", orientation="h", color_discrete_sequence=["#534AB7"])
    fig2.update_layout(showlegend=False, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig2, use_container_width=True)

st.markdown("### Detallı Müraciətlər")
if not records:
    st.info("Hələ heç bir müraciətiniz yoxdur.")
else:
    for i, r in enumerate(records, 1):
        ts        = r.get("tarix")
        t_str     = format_datetime(ts) if ts else "—"
        urgency   = get_urgency_info(r.get("tecilik","hekim"))
        with st.expander(f"#{i} — {t_str}  {urgency['emoji']}"):
            ca, cb = st.columns(2)
            with ca:
                s = r.get("simptomlar",[])
                st.markdown(f"**Simptomlar:** {', '.join(s) if s else '—'}")
            with cb:
                d = r.get("diaqnozlar",[])
                if d:
                    pct = int(d[0].get("ehtimal",0)*100)
                    st.markdown(f"**Diaqnoz:** {d[0].get('ad','—')} ({pct}%)")
                st.markdown(f"<span style='color:{urgency['color']};font-weight:600'>{urgency['emoji']} {urgency['label']}</span>", unsafe_allow_html=True)
            if r.get("tovsiye"): st.caption(f"Tövsiyə: {r['tovsiye']}")

st.markdown("---")
if records and st.button("📥 PDF Hesabat Yüklə"):
    with st.spinner("PDF hazırlanır..."):
        pdf_bytes = generate_symptom_report(user or {}, records, summary)
    st.download_button("⬇️ PDF-i yüklə", data=pdf_bytes,
                       file_name="medassist_tarixce.pdf", mime="application/pdf")