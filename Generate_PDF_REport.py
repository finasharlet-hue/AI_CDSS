"""
Generate_PDF_REport.py
CDSS — Professional Clinical Diagnosis Report Generator
Obsidian + Amber theme · Digital stamp · No silhouette
All public function signatures are unchanged from the original.
"""

import os
import io
import re
import math
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import Flowable
from reportlab.graphics.barcode import code128

PAGE_W, PAGE_H = A4
MARGIN = 18 * mm


def _esc(value) -> str:
    """Escape text so ReportLab Paragraph markup does not break on special chars."""
    if value is None:
        return ""
    return (str(value)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;"))

# ── Brand palette — Obsidian + Amber ─────────────────────────────
OBSIDIAN      = colors.HexColor("#1C1917")
OBSIDIAN_MID  = colors.HexColor("#292524")
AMBER         = colors.HexColor("#D97706")
AMBER_DARK    = colors.HexColor("#B45309")
AMBER_LIGHT   = colors.HexColor("#FDF0DF")
AMBER_MID     = colors.HexColor("#F59E0B")
STONE_50      = colors.HexColor("#FAF7F2")
STONE_100     = colors.HexColor("#F5F5F4")
STONE_200     = colors.HexColor("#E7E5E4")
STONE_400     = colors.HexColor("#A8A29E")
STONE_600     = colors.HexColor("#78716C")
STONE_800     = colors.HexColor("#292524")
WHITE         = colors.white
BLACK         = colors.HexColor("#1C1917")

# Semantic colours
RED           = colors.HexColor("#DC2626")
RED_LIGHT     = colors.HexColor("#FEE2E2")
ORANGE        = colors.HexColor("#EA580C")
ORANGE_LIGHT  = colors.HexColor("#FFEDD5")
GREEN         = colors.HexColor("#059669")
GREEN_LIGHT   = colors.HexColor("#D1FAE5")
WARN_RED      = colors.HexColor("#B91C1C")

# Legacy aliases so subprocess wrapper still works
DARK_NAVY  = OBSIDIAN
HEADER_BG  = OBSIDIAN
BG_LIGHT   = AMBER_LIGHT
RULE_GREY  = STONE_200
LABEL_GREY = STONE_600
BODY_BLACK = OBSIDIAN
GOLD_RULE  = AMBER


# ── Typography ────────────────────────────────────────────────────
def make_styles():
    return {
        "report_title": ParagraphStyle(
            "report_title", fontName="Helvetica-Bold",
            fontSize=15, textColor=WHITE, leading=19, alignment=TA_LEFT,
        ),
        "report_sub": ParagraphStyle(
            "report_sub", fontName="Helvetica",
            fontSize=8.5, textColor=colors.HexColor("#FCD34D"),
            leading=12, alignment=TA_LEFT,
        ),
        "field_label": ParagraphStyle(
            "field_label", fontName="Helvetica-Bold",
            fontSize=7, textColor=STONE_400, leading=10, spaceAfter=1,
            letterSpacing=0.4,
        ),
        "field_value": ParagraphStyle(
            "field_value", fontName="Helvetica",
            fontSize=9.5, textColor=OBSIDIAN, leading=13,
        ),
        "section_label": ParagraphStyle(
            "section_label", fontName="Helvetica-Bold",
            fontSize=7.5, textColor=AMBER, leading=10,
            spaceBefore=8, spaceAfter=2, letterSpacing=0.5,
        ),
        "body": ParagraphStyle(
            "body", fontName="Helvetica",
            fontSize=9, textColor=colors.HexColor("#292524"), leading=14,
            alignment=TA_JUSTIFY,
        ),
        "bullet": ParagraphStyle(
            "bullet", fontName="Helvetica",
            fontSize=9, textColor=colors.HexColor("#292524"), leading=13,
            leftIndent=12,
        ),
        "drug_name": ParagraphStyle(
            "drug_name", fontName="Helvetica",
            fontSize=8.5, textColor=OBSIDIAN, leading=12,
        ),
        "disease_num": ParagraphStyle(
            "disease_num", fontName="Helvetica",
            fontSize=8, textColor=colors.HexColor("#FCD34D"), leading=10,
        ),
        "disease_title": ParagraphStyle(
            "disease_title", fontName="Helvetica-Bold",
            fontSize=14, textColor=WHITE, leading=18,
        ),
        "footer": ParagraphStyle(
            "footer", fontName="Helvetica",
            fontSize=7, textColor=STONE_400, leading=10, alignment=TA_CENTER,
        ),
        "disclaimer": ParagraphStyle(
            "disclaimer", fontName="Helvetica",
            fontSize=7.5, textColor=WARN_RED, leading=11, alignment=TA_CENTER,
        ),
        "toc_item": ParagraphStyle(
            "toc_item", fontName="Helvetica",
            fontSize=9, textColor=OBSIDIAN, leading=14,
        ),
        "toc_num": ParagraphStyle(
            "toc_num", fontName="Helvetica-Bold",
            fontSize=9, textColor=AMBER, leading=14,
        ),
        "stamp_text": ParagraphStyle(
            "stamp_text", fontName="Helvetica-Bold",
            fontSize=7, textColor=AMBER_DARK, leading=9,
            alignment=TA_CENTER,
        ),
        "reg_head": ParagraphStyle(
            "reg_head", fontName="Helvetica-Bold", fontSize=7.5,
            textColor=AMBER, leading=11, spaceAfter=3, letterSpacing=0.5,
        ),
        "idx_head": ParagraphStyle(
            "idx_head", fontName="Helvetica-Bold", fontSize=7.5,
            textColor=AMBER, leading=11, spaceAfter=4, letterSpacing=0.5,
        ),
    }


# ── Medical cross logo ────────────────────────────────────────────
class MedicalLogoFlowable(Flowable):
    """Obsidian-ring medical cross — replaces the old teal cross."""
    def __init__(self, size=16 * mm):
        Flowable.__init__(self)
        self.size   = size
        self.width  = size
        self.height = size

    def draw(self):
        c  = self.canv
        s  = self.size
        r  = s / 2
        cx, cy = r, r
        # Outer ring — obsidian on banner so use amber ring
        c.setFillColor(AMBER)
        c.setStrokeColor(AMBER)
        c.setLineWidth(0)
        c.circle(cx, cy, r, fill=1, stroke=0)
        # Inner white circle
        c.setFillColor(OBSIDIAN)
        c.circle(cx, cy, r - 1.5, fill=1, stroke=0)
        # Amber cross arms
        arm_w = s * 0.20
        arm_l = s * 0.52
        c.setFillColor(AMBER)
        c.rect(cx - arm_w / 2, cy - arm_l / 2, arm_w, arm_l, fill=1, stroke=0)
        c.rect(cx - arm_l / 2, cy - arm_w / 2, arm_l, arm_w, fill=1, stroke=0)


# ── Digital verification stamp ────────────────────────────────────
class DigitalStampFlowable(Flowable):
    """
    Renders a circular 'AI VERIFIED' stamp with inner ring, cross,
    facility text and generation timestamp. Purely canvas-drawn.
    """
    def __init__(self, facility="Nairobi General Hospital",
                 generated="", diameter=38 * mm):
        Flowable.__init__(self)
        self.facility   = facility
        self.generated  = generated or datetime.now().strftime("%d %b %Y  %H:%M")
        self.diameter   = diameter
        self.width      = diameter
        self.height     = diameter

    def _arc_text(self, c, text, cx, cy, radius, start_angle, char_spacing_deg=13):
        """Draw text curved along an arc (top arc = counterclockwise)."""
        import math
        n   = len(text)
        total_deg = char_spacing_deg * (n - 1)
        angle = start_angle + total_deg / 2

        c.setFont("Helvetica-Bold", 5.5)
        c.setFillColor(AMBER_DARK)

        for ch in text:
            rad = math.radians(angle)
            x   = cx + radius * math.cos(rad)
            y   = cy + radius * math.sin(rad)
            c.saveState()
            c.translate(x, y)
            c.rotate(angle - 90)
            c.drawCentredString(0, 0, ch)
            c.restoreState()
            angle -= char_spacing_deg

    def draw(self):
        import math
        c  = self.canv
        d  = self.diameter
        r  = d / 2
        cx, cy = r, r

        # Outer filled amber ring
        c.setFillColor(AMBER_LIGHT)
        c.setStrokeColor(AMBER)
        c.setLineWidth(1.2)
        c.circle(cx, cy, r - 0.5, fill=1, stroke=1)

        # Inner border ring
        c.setFillColor(colors.Color(0, 0, 0, 0))
        c.setStrokeColor(AMBER)
        c.setLineWidth(0.6)
        c.circle(cx, cy, r - 3.5, fill=0, stroke=1)

        # Central obsidian disc
        c.setFillColor(OBSIDIAN)
        c.setStrokeColor(AMBER_DARK)
        c.setLineWidth(0.5)
        c.circle(cx, cy, r * 0.42, fill=1, stroke=1)

        # Amber cross in centre disc
        carm_w = r * 0.14
        carm_l = r * 0.46
        c.setFillColor(AMBER)
        c.rect(cx - carm_w / 2, cy - carm_l / 2, carm_w, carm_l, fill=1, stroke=0)
        c.rect(cx - carm_l / 2, cy - carm_w / 2, carm_l, carm_w, fill=1, stroke=0)

        # "AI VERIFIED" curved along top arc
        self._arc_text(c, "AI  VERIFIED", cx, cy,
                        radius=r - 6.5, start_angle=90, char_spacing_deg=11.5)

        # Facility name curved along bottom arc (upside down arc)
        facility_short = self.facility[:22]  # truncate if needed
        n   = len(facility_short)
        total_deg = 10 * (n - 1)
        angle = 270 - total_deg / 2
        c.setFont("Helvetica", 4.8)
        c.setFillColor(STONE_600)
        for ch in facility_short:
            rad = math.radians(angle)
            x   = cx + (r - 6.8) * math.cos(rad)
            y   = cy + (r - 6.8) * math.sin(rad)
            c.saveState()
            c.translate(x, y)
            c.rotate(angle + 90)
            c.drawCentredString(0, 0, ch)
            c.restoreState()
            angle += 10



# ── Page canvas decoration ────────────────────────────────────────
def on_page(canvas, doc):
    canvas.saveState()

    # Amber top stripe (every page)
    canvas.setFillColor(AMBER)
    canvas.rect(0, PAGE_H - 3.5, PAGE_W, 3.5, fill=1, stroke=0)

    # Footer bar — obsidian
    canvas.setFillColor(OBSIDIAN)
    canvas.rect(0, 0, PAGE_W, 10 * mm, fill=1, stroke=0)

    # Left amber accent block in footer
    canvas.setFillColor(AMBER)
    canvas.rect(0, 0, 5, 10 * mm, fill=1, stroke=0)

    canvas.setFont("Helvetica", 6.5)
    canvas.setFillColor(STONE_400)
    canvas.drawString(MARGIN, 3.5 * mm,
                      "AI Clinical Decision Support System  |  CONFIDENTIAL")
    canvas.drawRightString(PAGE_W - MARGIN, 3.5 * mm,
                           f"Page {doc.page}")

    canvas.restoreState()


# ── Cover / patient header ────────────────────────────────────────
def patient_header(patient_info: dict, s: dict,
                   content_width: float, disease_names: list) -> list:
    story = []

    # ── Banner ───────────────────────────────────────────────────
    ref = patient_info.get("patient_ref", "PT0000000")

    try:
        bc = code128.Code128(
            ref.replace("-", ""), barWidth=0.85,
            barHeight=9 * mm, humanReadable=False
        )
    except Exception:
        bc = Paragraph(ref, s["field_value"])

    ref_label = Paragraph(ref, ParagraphStyle(
        "ref_bc", fontName="Helvetica", fontSize=7,
        textColor=colors.HexColor("#FCD34D"),
        alignment=TA_RIGHT, leading=10,
    ))

    logo = MedicalLogoFlowable(size=14 * mm)

    title_block = Table(
        [
            [Paragraph("CLINICAL DECISION SUPPORT SYSTEM", s["report_title"])],
            [Paragraph("AI-Assisted Differential Diagnosis Report", s["report_sub"])],
        ],
        colWidths=[content_width * 0.60 - 18 * mm],
    )
    title_block.setStyle(TableStyle([
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
        ("TOPPADDING",    (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))

    left_cell = Table(
        [[logo, title_block]],
        colWidths=[16 * mm, content_width * 0.60 - 16 * mm],
    )
    left_cell.setStyle(TableStyle([
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 4),
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))

    right_cell = Table(
        [[bc], [ref_label]],
        colWidths=[content_width * 0.33 - 6 * mm],
    )
    right_cell.setStyle(TableStyle([
        ("ALIGN",         (0, 0), (-1, -1), "RIGHT"),
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))

    banner = Table(
        [[left_cell, right_cell]],
        colWidths=[content_width * 0.62 + 5 * mm,
                   content_width * 0.33],
    )
    banner.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), OBSIDIAN),
        ("TOPPADDING",    (0, 0), (-1, -1), 13),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 13),
        ("LEFTPADDING",   (0, 0), (-1, -1), 14),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 14),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(banner)

    # Amber rule below banner
    story.append(HRFlowable(
        width=content_width, thickness=3, color=AMBER,
        spaceAfter=0, spaceBefore=0,
    ))

    # ── Visit / generated strip ──────────────────────────────────
    visit_date = patient_info.get("visit_date",
                                  datetime.now().strftime("%d %B %Y"))
    gen_date   = patient_info.get("date",
                                  datetime.now().strftime("%d %b %Y, %H:%M"))

    lbl_s = ParagraphStyle("vl", fontName="Helvetica",
                           fontSize=8, textColor=STONE_600, leading=11)
    val_s = ParagraphStyle("vv", fontName="Helvetica-Bold",
                           fontSize=8.5, textColor=OBSIDIAN, leading=11)

    visit_strip = Table(
        [[
            Paragraph("VISIT DATE", lbl_s),
            Paragraph(visit_date, val_s),
            Paragraph("", s["body"]),
            Paragraph("GENERATED", lbl_s),
            Paragraph(gen_date, val_s),
        ]],
        colWidths=[22 * mm, 36 * mm,
                   content_width - 22 * mm - 36 * mm - 26 * mm - 46 * mm,
                   26 * mm, 46 * mm],
    )
    visit_strip.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), STONE_50),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (0, 0), 14),
        ("LEFTPADDING",   (1, 0), (-1, -1), 6),
        ("RIGHTPADDING",  (0, 0), (0, 0), 4),
        ("RIGHTPADDING",  (1, 0), (-1, -1), 4),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW",     (0, 0), (-1, -1), 0.5, STONE_200),
    ]))
    story.append(visit_strip)
    story.append(Spacer(1, 5 * mm))

    # ── Patient + clinician details ──────────────────────────────
    def field_pair(label, value):
        return [
            Paragraph(label.upper(), s["field_label"]),
            Paragraph(_esc(value) if value else "\u2014", s["field_value"]),
        ]

    half = (content_width - 8 * mm) / 2

    left_fields = [
        field_pair("Family name",   patient_info.get("last_name", "")),
        field_pair("Given names",   patient_info.get("first_name", "")),
        field_pair("Gender",        patient_info.get("gender", "")),
        field_pair("Date of birth", patient_info.get("dob", "")),
        field_pair("Age",           patient_info.get("age", "")),
    ]
    right_fields = [
        field_pair("Patient reference", patient_info.get("patient_ref", "")),
        field_pair("National ID",       patient_info.get("nid", "")),
        field_pair("Clinician",         patient_info.get("clinician", "")),
        field_pair("Department",        patient_info.get("department", "")),
        field_pair("Facility",          patient_info.get("facility", "")),
    ]

    def detail_col(fields, col_width):
        rows = []
        for lp, vp in fields:
            rows.append([lp])
            rows.append([vp])
        t = Table(rows, colWidths=[col_width])
        t.setStyle(TableStyle([
            ("LEFTPADDING",   (0, 0), (-1, -1), 0),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
            ("TOPPADDING",    (0, 0), (-1, -1), 1),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ]))
        return t

    details = Table(
        [[detail_col(left_fields, half), detail_col(right_fields, half)]],
        colWidths=[half + 4 * mm, half + 4 * mm],
    )
    details.setStyle(TableStyle([
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("LINEAFTER",     (0, 0), (0, -1),  0.5, STONE_200),
        ("LEFTPADDING",   (1, 0), (1, -1),  10),
    ]))
    story.append(details)
    story.append(Spacer(1, 4 * mm))

    # ── Extended registration details ────────────────────────────
    story.append(Paragraph(
        "PATIENT REGISTRATION & CLINICAL HISTORY", s["reg_head"]))

    ext_data = [
        [Paragraph("CONTACT INFO",     s["field_label"]),
         Paragraph(_esc(f"{patient_info.get('phone','N/A')}  |  "
                        f"{patient_info.get('email','N/A')}"), s["field_value"])],
        [Paragraph("ADDRESS",          s["field_label"]),
         Paragraph(_esc(patient_info.get("address", "N/A")), s["field_value"])],
        [Paragraph("EMERGENCY CONTACT", s["field_label"]),
         Paragraph(_esc(patient_info.get("emergency_contact", "N/A")), s["field_value"])],
        [Paragraph("INSURANCE",        s["field_label"]),
         Paragraph(_esc(patient_info.get("insurance", "N/A")), s["field_value"])],
        [Paragraph("BLOOD TYPE",       s["field_label"]),
         Paragraph(_esc(patient_info.get("blood_type", "N/A")), s["field_value"])],
        [Paragraph("ALLERGIES",        s["field_label"]),
         Paragraph(_esc(patient_info.get("allergies", "None recorded")), s["field_value"])],
        [Paragraph("GENETIC CONDITIONS", s["field_label"]),
         Paragraph(_esc(patient_info.get("genetic_condition", "None recorded")), s["field_value"])],
        [Paragraph("PAST DIAGNOSES",   s["field_label"]),
         Paragraph(_esc(patient_info.get("past_diagnosis", "None recorded")), s["field_value"])],
    ]
    ext_table = Table(ext_data,
                      colWidths=[36 * mm, content_width - 36 * mm])
    ext_table.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW",     (0, 0), (-1, -2), 0.3, STONE_200),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING",    (0, 0), (-1, -1), 3),
        ("BACKGROUND",    (0, 0), (0, -1),  STONE_50),
        ("LEFTPADDING",   (0, 0), (0, -1),  6),
        ("RIGHTPADDING",  (0, 0), (0, -1),  6),
    ]))
    story.append(ext_table)
    story.append(Spacer(1, 4 * mm))

    # ── Presenting symptoms & clinical notes ─────────────────────
    symptoms = str(patient_info.get("symptoms") or "").strip()
    notes = str(patient_info.get("clinical_notes") or "").strip()
    if symptoms or notes:
        story.append(Paragraph(
            "PRESENTING COMPLAINT & CLINICAL NOTES", s["reg_head"]))
        clinical_rows = []
        if symptoms:
            clinical_rows.append([
                Paragraph("PRESENTING SYMPTOMS", s["field_label"]),
                Paragraph(_esc(symptoms), s["field_value"]),
            ])
        if notes:
            clinical_rows.append([
                Paragraph("CLINICAL NOTES", s["field_label"]),
                Paragraph(_esc(notes), s["field_value"]),
            ])
        clinical_table = Table(
            clinical_rows,
            colWidths=[36 * mm, content_width - 36 * mm])
        clinical_table.setStyle(TableStyle([
            ("VALIGN",        (0, 0), (-1, -1), "TOP"),
            ("LINEBELOW",     (0, 0), (-1, -2), 0.3, STONE_200),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING",    (0, 0), (-1, -1), 5),
            ("BACKGROUND",    (0, 0), (0, -1),  STONE_50),
            ("LEFTPADDING",   (0, 0), (0, -1),  6),
            ("RIGHTPADDING",  (0, 0), (0, -1),  6),
            ("LEFTPADDING",   (1, 0), (1, -1),  8),
            ("RIGHTPADDING",  (1, 0), (1, -1),  8),
        ]))
        story.append(clinical_table)
        story.append(Spacer(1, 4 * mm))

    story.append(HRFlowable(
        width=content_width, thickness=0.5,
        color=STONE_200, spaceAfter=4 * mm))

    # ── Conditions index (TOC) ───────────────────────────────────
    story.append(Paragraph("PREDICTED DIFFERENTIAL CONDITIONS", s["idx_head"]))

    toc_rows = []
    for i, name in enumerate(disease_names, 1):
        num_cell = Table(
            [[Paragraph(f"{i:02d}", s["toc_num"])]],
            colWidths=[10 * mm],
        )
        num_cell.setStyle(TableStyle([
            ("LEFTPADDING",   (0, 0), (-1, -1), 0),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 4),
            ("TOPPADDING",    (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        name_cell = Paragraph(
            f"{_esc(name.upper())}  \u2014  see page {i + 1}", s["toc_item"])
        toc_rows.append([num_cell, name_cell])

    toc = Table(toc_rows,
                colWidths=[12 * mm, content_width - 12 * mm])
    toc_style_cmds = [
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]
    for i in range(len(toc_rows)):
        bg = AMBER_LIGHT if i % 2 == 0 else WHITE
        toc_style_cmds.append(("BACKGROUND", (0, i), (-1, i), bg))
    if len(toc_rows) > 1:
        toc_style_cmds.append(
            ("LINEBELOW", (0, 0), (-1, -2), 0.3, STONE_200))
    toc.setStyle(TableStyle(toc_style_cmds))
    story.append(toc)
    story.append(Spacer(1, 5 * mm))

    # ── Disclaimer ───────────────────────────────────────────────
    story.append(HRFlowable(
        width=content_width, thickness=0.5,
        color=STONE_200, spaceAfter=3 * mm))
    story.append(Paragraph(
        "<b>DISCLAIMER:</b> This report is generated by an AI system and is intended to support "
        "clinical decision-making only. It does not constitute a diagnosis. Always verify with "
        "current clinical guidelines and professional judgement.",
        s["disclaimer"],
    ))
    story.append(PageBreak())
    return story


# ── RAG output parser (handles structured and markdown output) ──────────
def parse_rag_output(raw: str) -> dict:
    result = {
        "title":                "",
        "introduction":         "",
        "diagnosis":            "",
        "treatment":            "",
        "drugs":                [],
        "differential":         "",
        "epidemiology":         "",
        "etiology":             "",
        "clinical_presentation": "",
        "risk_factors":         "",
        "complications":        "",
        "prognosis":            "",
    }

    header_map = [
        (r"disease", "title"),
        (r"introduction(\s*&\s*pathophysiology)?|pathophysiology", "introduction"),
        (r"clinical diagnosis|diagnosis", "diagnosis"),
        (r"comprehensive treatment strategy|treatment( strategy| and management)?|management", "treatment"),
        (r"pharmacotherapy(\s*&\s*drugs)?|drugs|medications|pharmaceutical", "drugs"),
        (r"differential consideration|differential diagnosis|differential", "differential"),
        (r"epidemiology", "epidemiology"),
        (r"etiology(\s*&\s*causes)?|causes", "etiology"),
        (r"clinical presentation|symptoms(\s*&\s*clinical presentation)?|presentation", "clinical_presentation"),
        (r"risk factors", "risk_factors"),
        (r"complications", "complications"),
        (r"prognosis", "prognosis"),
    ]

    def flush(key, buf):
        if key == "drugs":
            cleaned = []
            for line in buf:
                clean = line.strip().lstrip("-*\u2022").strip()
                if clean and len(clean) > 2:
                    cleaned.append(clean)
            result["drugs"] = cleaned
        elif key and key in result:
            text = "\n".join(buf).strip()
            result[key] = re.sub(r"[*#]", "", text).strip()

    current_key = None
    buffer = []

    for raw_line in raw.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            continue

        # Remove markdown decoration but keep the original letter case
        clean = stripped.lstrip("#").strip().replace("**", "")
        matched_key = None
        remainder = ""

        # Header lines look like "Label: content" (label up to 60 chars)
        m = re.match(r"^([A-Za-z][A-Za-z &/,\-]{2,60}?)\s*:\s*(.*)$", clean)
        if m:
            label = re.sub(r"\s+", " ", m.group(1).strip().lower())
            for pattern, key in header_map:
                if re.fullmatch(pattern, label):
                    matched_key = key
                    remainder = m.group(2).strip()
                    break

        if matched_key:
            flush(current_key, buffer)
            current_key = matched_key
            buffer = [remainder] if remainder else []
        elif current_key:
            buffer.append(clean)

    flush(current_key, buffer)
    return result


# ── Text → paragraph helpers ──────────────────────────────────────
def body_paragraphs(text: str, s: dict) -> list:
    elements = []
    if not text or text.strip() == "":
        return [Paragraph(
            "Detailed information not found in the current clinical database.",
            s["body"])]
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("-"):
            elements.append(
                Paragraph(f"\u2022  {_esc(stripped.lstrip('-').strip())}", s["bullet"]))
        else:
            elements.append(Paragraph(_esc(stripped), s["body"]))
    return elements


def section_block(label: str, items: list,
                  s: dict, content_width: float) -> list:
    out = []
    lbl_row = Table(
        [[Paragraph(label.upper(), s["section_label"])]],
        colWidths=[content_width],
    )
    lbl_row.setStyle(TableStyle([
        ("LINEBELOW",     (0, 0), (-1, -1), 1.2, AMBER),
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    out.append(lbl_row)
    out.append(Spacer(1, 3))
    out.extend(items)
    out.append(Spacer(1, 6))
    return out


def drug_table_items(drugs: list, s: dict, content_width: float) -> list:
    if not drugs:
        return [Paragraph(
            "No specific pharmacotherapy listed in the clinical database.",
            s["body"])]

    col_w  = content_width / 2
    paired = []
    for i in range(0, len(drugs), 2):
        left  = drugs[i]
        right = drugs[i + 1] if i + 1 < len(drugs) else ""
        paired.append([
            Paragraph(f"\u2022  {_esc(left)}", s["drug_name"]),
            Paragraph(f"\u2022  {_esc(right)}" if right else "", s["drug_name"]),
        ])

    cmds = [
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("GRID",          (0, 0), (-1, -1), 0.3, STONE_200),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]
    for i in range(len(paired)):
        bg = AMBER_LIGHT if i % 2 == 0 else WHITE
        cmds.append(("BACKGROUND", (0, i), (1, i), bg))

    t = Table(paired, colWidths=[col_w, col_w])
    t.setStyle(TableStyle(cmds))
    return [t]


# ── Disease detail page header ────────────────────────────────────
def disease_header_block(num: int, total: int, title: str,
                         s: dict, content_width: float):
    inner = Table(
        [
            [Paragraph(f"CONDITION {num} OF {total}", s["disease_num"])],
            [Paragraph(_esc(title.upper()), s["disease_title"])],
        ],
        colWidths=[content_width - 28],
    )
    inner.setStyle(TableStyle([
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
        ("TOPPADDING",    (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))
    wrapper = Table([[inner]], colWidths=[content_width])
    wrapper.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), OBSIDIAN),
        ("LEFTPADDING",   (0, 0), (-1, -1), 14),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 14),
        ("TOPPADDING",    (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
    ]))
    return wrapper


# ── Digital stamp section (bottom of each condition page) ─────────
def build_stamp_section(patient_info: dict, s: dict,
                        content_width: float) -> list:
    """
    Renders the digital verification stamp + signature block side by side.
    Placed at the bottom of every condition page.
    """
    facility  = patient_info.get("facility", "Nairobi General Hospital")
    generated = patient_info.get("date", datetime.now().strftime("%d %b %Y  %H:%M"))
    clinician = patient_info.get("clinician", "AI System")
    dept      = patient_info.get("department", "Clinical AI")

    stamp = DigitalStampFlowable(
        facility=facility, generated=generated, diameter=36 * mm)

    # Signature block
    sig_lines = [
        [Paragraph("VERIFIED & GENERATED BY", ParagraphStyle(
            "sigl", fontName="Helvetica-Bold", fontSize=6.5,
            textColor=AMBER, leading=9, letterSpacing=0.4))],
        [Paragraph("AI Clinical Decision Support System", ParagraphStyle(
            "sigv", fontName="Helvetica-Bold", fontSize=9,
            textColor=OBSIDIAN, leading=12))],
        [Spacer(1, 3)],
        [HRFlowable(width=50 * mm, thickness=0.8,
                    color=STONE_400, spaceAfter=2, spaceBefore=2)],
        [Paragraph(clinician, ParagraphStyle(
            "sigc", fontName="Helvetica", fontSize=8.5,
            textColor=OBSIDIAN, leading=12))],
        [Paragraph(dept, ParagraphStyle(
            "sigd", fontName="Helvetica", fontSize=7.5,
            textColor=STONE_600, leading=10))],
        [Paragraph(facility, ParagraphStyle(
            "sigf", fontName="Helvetica", fontSize=7.5,
            textColor=STONE_600, leading=10))],
        [Spacer(1, 2)],
        [Paragraph(f"Generated: {generated}", ParagraphStyle(
            "sigg", fontName="Helvetica", fontSize=7,
            textColor=STONE_400, leading=9))],
    ]
    sig_tbl = Table(sig_lines, colWidths=[80 * mm])
    sig_tbl.setStyle(TableStyle([
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
        ("TOPPADDING",    (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))

    stamp_cell = Table([[stamp]], colWidths=[38 * mm])
    stamp_cell.setStyle(TableStyle([
        ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
    ]))

    filler = content_width - 38 * mm - 80 * mm
    outer = Table(
        [[stamp_cell, Spacer(filler, 1), sig_tbl]],
        colWidths=[38 * mm, filler, 80 * mm],
    )
    outer.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
        ("TOPPADDING",    (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("BACKGROUND",    (0, 0), (-1, -1), STONE_50),
        ("BOX",           (0, 0), (-1, -1), 0.5, STONE_200),
    ]))

    return [
        HRFlowable(width=content_width, thickness=0.5,
                   color=STONE_200, spaceBefore=8 * mm, spaceAfter=4 * mm),
        outer,
        Spacer(1, 3 * mm),
    ]


# ── Full condition detail page ────────────────────────────────────
def build_disease_page(num: int, total: int, disease_name: str,
                       raw: str, s: dict, content_width: float,
                       patient_info: dict = None) -> list:
    data          = parse_rag_output(raw)
    display_title = disease_name if not data["title"] else data["title"]

    story = []
    story.append(disease_header_block(num, total, display_title, s, content_width))
    story.append(HRFlowable(
        width=content_width, thickness=3, color=AMBER,
        spaceAfter=5 * mm, spaceBefore=0))

    sections = [
        ("Introduction & Pathophysiology", "introduction"),
        ("Epidemiology",                   "epidemiology"),
        ("Etiology & Causes",              "etiology"),
        ("Clinical Presentation",          "clinical_presentation"),
        ("Clinical Diagnosis",             "diagnosis"),
        ("Treatment Strategy",             "treatment"),
        ("Complications",                  "complications"),
        ("Prognosis",                      "prognosis"),
        ("Differential Consideration",     "differential"),
    ]

    for label, key in sections:
        content = data.get(key, "")
        if content:
            story.extend(
                section_block(
                    label, body_paragraphs(content, s), s, content_width))

    story.extend(
        section_block(
            "Pharmacotherapy & Drugs",
            drug_table_items(data["drugs"], s, content_width),
            s, content_width))

    # Digital stamp at bottom of each condition page
    if patient_info:
        story.extend(build_stamp_section(patient_info, s, content_width))

    story.append(PageBreak())
    return story


# ── Main entry point (signature unchanged) ───────────────────────
def generate_report(
    disease_outputs: list,
    output_path: str = "cdss_report.pdf",
    patient_info: dict = None,
    disease_names: list = None,
) -> str:
    """
    Generate a professional clinical PDF report.

    Parameters match the original exactly so generate_pdf_subprocess.py
    and rag_integration.py require no changes.

    disease_outputs : list[str]  — raw RAG text per disease
    output_path     : str        — file path for the PDF
    patient_info    : dict       — patient / facility metadata
    disease_names   : list[str]  — display names matching disease_outputs
    """
    if patient_info  is None: patient_info  = {}
    if disease_names is None:
        disease_names = [f"Condition {i + 1}"
                         for i in range(len(disease_outputs))]

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=MARGIN,  rightMargin=MARGIN,
        topMargin=MARGIN,   bottomMargin=14 * mm,
        title="AI CDSS Differential Diagnosis Report",
        author="AI Clinical Decision Support System",
    )

    content_width = PAGE_W - 2 * MARGIN
    s     = make_styles()
    story = []

    # Cover / patient header page
    story.extend(patient_header(patient_info, s, content_width, disease_names))

    # One page per disease condition
    for i, (name, raw) in enumerate(
            zip(disease_names, disease_outputs), start=1):
        story.extend(
            build_disease_page(
                i, len(disease_names), name, raw, s,
                content_width, patient_info))

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return output_path


# ── Quick local test ──────────────────────────────────────────────
if __name__ == "__main__":
    generate_report(
        ["Test disease output"], "test_output.pdf",
        {"first_name": "Test", "last_name": "Patient",
         "facility": "Nairobi General Hospital",
         "clinician": "Dr. A. Ochieng",
         "patient_ref": "PT0000001"},
        ["Test Disease"]
    )
    print("test_output.pdf written")