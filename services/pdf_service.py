from datetime import datetime
from fpdf import FPDF
import pytz
import os
from utils.helpers import format_datetime, DISCLAIMER_TEXT

BAKU_TZ    = pytz.timezone("Asia/Baku")
ARIAL_PATH = "C:/Windows/Fonts/arial.ttf"
ARIAL_BOLD = "C:/Windows/Fonts/arialbd.ttf"
ARIAL_ITAL = "C:/Windows/Fonts/ariali.ttf"


class MedAssistPDF(FPDF):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.add_font("Arial", fname=ARIAL_PATH)
        self.add_font("Arial", fname=ARIAL_BOLD, style="B")
        self.add_font("Arial", fname=ARIAL_ITAL, style="I")
        self.set_font("Arial", size=10)

    def header(self):
        self.set_font("Arial", style="B", size=16)
        self.set_text_color(15, 110, 86)
        self.cell(0, 12, "MedAssist AZ", align="L")
        self.ln(6)
        self.set_font("Arial", size=9)
        self.set_text_color(120, 120, 120)
        self.cell(0, 6, "medassistaz.com", align="L", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(15, 110, 86)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Arial", style="I", size=7)
        self.set_text_color(160, 160, 160)
        self.cell(0, 5, "Bu tedbiq tibbi diaqnoz qoymur. Yalniz ilkin melumatliq ucundur.", align="C")

    def section_title(self, title):
        self.set_font("Arial", style="B", size=11)
        self.set_text_color(15, 110, 86)
        self.set_fill_color(225, 245, 238)
        self.cell(0, 8, "  " + title, fill=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(2)
        self.set_text_color(0, 0, 0)

    def key_value(self, key, value):
        self.set_font("Arial", style="B", size=10)
        self.set_text_color(60, 60, 60)
        text = key + ": " + (str(value) if value else "-")
        self.cell(0, 7, text, new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)


def generate_symptom_report(
    user_data: dict,
    history_records: list,
    summary: dict,
) -> bytes:
    pdf = MedAssistPDF(orientation="P", unit="mm", format="A4")
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    # Xeste melumatlari
    pdf.section_title("Xeste Melumatlari")
    pdf.key_value("Ad Soyad",       user_data.get("ad_soyad", "-"))
    pdf.key_value("Email",          user_data.get("email", "-"))
    pdf.key_value("Telefon",        user_data.get("telefon", "-"))
    pdf.key_value("Seher",          user_data.get("seher", "-"))
    pdf.key_value("Hesabat tarixi", format_datetime(datetime.now(BAKU_TZ)))
    pdf.ln(4)

    # Xulase statistika
    pdf.section_title("Xulase Statistika")
    pdf.key_value("Umumi muraciet", str(summary.get("umumi_muraciet", 0)))
    pdf.key_value("Bu ay",          str(summary.get("bu_ay", 0)))
    top = summary.get("en_cox_simptomlar", [])
    if top:
        top_str = ", ".join(f"{s}({n}x)" for s, n in top)
        pdf.key_value("En cox simptomlar", top_str)
    tecilik = summary.get("tecilik_sayi", {})
    if tecilik:
        t_str = " | ".join(f"{k}: {v}" for k, v in tecilik.items())
        pdf.key_value("Tecilik bolgusu", t_str)
    pdf.ln(4)

    # Xeberdarliqlar
    warnings = summary.get("xeberdarliqlar", [])
    if warnings:
        pdf.section_title("Xeberdarliqlar")
        for w in warnings:
            pdf.set_font("Arial", size=9)
            pdf.set_text_color(186, 117, 23)
            pdf.cell(0, 6, "! " + w, new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)
        pdf.ln(2)

    # Detalli tarixce
    pdf.section_title("Detalli Muraciet Tarixcesi")

    for i, r in enumerate(history_records[:30], 1):
        ts    = r.get("tarix")
        t_str = format_datetime(ts) if ts else "-"

        # Sətir başlığı
        pdf.set_font("Arial", style="B", size=10)
        pdf.set_fill_color(245, 245, 245)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(0, 7, f"  #{i}  {t_str}",
                 fill=True, new_x="LMARGIN", new_y="NEXT")

        # Simptomlar
        simptomlar = r.get("simptomlar", [])
        if simptomlar:
            pdf.set_font("Arial", size=9)
            pdf.set_text_color(60, 60, 60)
            pdf.cell(0, 6, "Simptomlar: " + ", ".join(simptomlar),
                     new_x="LMARGIN", new_y="NEXT")

        # Diaqnoz
        diaqnozlar = r.get("diaqnozlar", [])
        if diaqnozlar:
            d   = diaqnozlar[0]
            pct = int(d.get("ehtimal", 0) * 100)
            pdf.set_font("Arial", style="B", size=9)
            pdf.set_text_color(0, 0, 0)
            pdf.cell(0, 6, f"Diaqnoz: {d.get('ad', '-')} ({pct}%)",
                     new_x="LMARGIN", new_y="NEXT")

        # Tovsiye
        tovsiye = r.get("tovsiye", "")
        if tovsiye:
            pdf.set_font("Arial", style="I", size=8)
            pdf.set_text_color(100, 100, 100)
            pdf.cell(0, 5, "Tovsiye: " + tovsiye,
                     new_x="LMARGIN", new_y="NEXT")

        pdf.set_text_color(0, 0, 0)
        pdf.ln(3)

    return bytes(pdf.output())


def generate_single_visit_report(
    user_data: dict,
    record: dict,
    hekim_data: dict | None = None,
) -> bytes:
    pdf = MedAssistPDF(orientation="P", unit="mm", format="A4")
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    # Xeste
    pdf.section_title("Xeste Melumatlari")
    pdf.key_value("Ad Soyad", user_data.get("ad_soyad", "-"))
    pdf.key_value("Yas",      str(user_data.get("yas", "-")))
    pdf.key_value("Cins",     user_data.get("cins", "-"))
    pdf.ln(4)

    # Simptomlar
    pdf.section_title("Simptomlar")
    simptomlar = record.get("simptomlar", [])
    if simptomlar:
        for s in simptomlar:
            pdf.set_font("Arial", size=10)
            pdf.cell(0, 6, "  - " + s, new_x="LMARGIN", new_y="NEXT")
    if record.get("elave_metn"):
        pdf.ln(2)
        pdf.key_value("Elave qeyd", record["elave_metn"])
    pdf.ln(4)

    # Diaqnoz
    pdf.section_title("AI Qiymətlendirmesi")
    for d in record.get("diaqnozlar", [])[:3]:
        pct = int(d.get("ehtimal", 0) * 100)
        pdf.set_font("Arial", style="B", size=10)
        pdf.cell(0, 6, f"  {d.get('ad', '-')} - {pct}%",
                 new_x="LMARGIN", new_y="NEXT")
    if record.get("tovsiye"):
        pdf.set_font("Arial", style="I", size=9)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(0, 6, "Tovsiye: " + record["tovsiye"],
                 new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(0, 0, 0)
    pdf.ln(4)

    # Hekim
    if hekim_data:
        pdf.section_title("Tovsiye Edilen Hekim")
        pdf.key_value("Ad Soyad",  hekim_data.get("ad_soyad", "-"))
        pdf.key_value("Ixtisas",   hekim_data.get("ixtisas", "-"))
        pdf.key_value("Xestexana", hekim_data.get("xestexana", "-"))
        pdf.key_value("Unvan",     hekim_data.get("unvan", "-"))
        pdf.key_value("Telefon",   hekim_data.get("telefon", "-"))

    return bytes(pdf.output())