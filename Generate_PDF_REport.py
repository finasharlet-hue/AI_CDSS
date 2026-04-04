import os
import io
import math
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import Flowable
from reportlab.graphics.barcode import code128

PAGE_W, PAGE_H = A4
MARGIN = 15 * mm

# Sea blue hospital palette
BLACK      = colors.HexColor("#000000")
DARK_NAVY  = colors.HexColor("#006994")
WHITE      = colors.white
RULE_GREY  = colors.HexColor("#CCCCCC")
LABEL_GREY = colors.HexColor("#555555")
BG_LIGHT   = colors.HexColor("#EEF6FA")
HEADER_BG  = colors.HexColor("#006994")
BODY_BLACK = colors.HexColor("#1A1A1A")
WARN_RED   = colors.HexColor("#CC0000")
GOLD_RULE  = colors.HexColor("#00BFFF")


def make_styles():
    return {
        "report_title": ParagraphStyle(
            "report_title", fontName="Helvetica-Bold",
            fontSize=13, textColor=WHITE, leading=17, alignment=TA_LEFT,
        ),
        "report_sub": ParagraphStyle(
            "report_sub", fontName="Helvetica",
            fontSize=8.5, textColor=colors.HexColor("#AABBD0"),
            leading=12, alignment=TA_LEFT,
        ),
        "field_label": ParagraphStyle(
            "field_label", fontName="Helvetica-Bold",
            fontSize=7, textColor=LABEL_GREY, leading=10, spaceAfter=1,
        ),
        "field_value": ParagraphStyle(
            "field_value", fontName="Helvetica",
            fontSize=9, textColor=BLACK, leading=13,
        ),
        "section_label": ParagraphStyle(
            "section_label", fontName="Helvetica-Bold",
            fontSize=7.5, textColor=DARK_NAVY, leading=10,
            spaceBefore=8, spaceAfter=2,
        ),
        "body": ParagraphStyle(
            "body", fontName="Helvetica",
            fontSize=9, textColor=BODY_BLACK, leading=14,
            alignment=TA_JUSTIFY,
        ),
        "bullet": ParagraphStyle(
            "bullet", fontName="Helvetica",
            fontSize=9, textColor=BODY_BLACK, leading=13,
            leftIndent=10,
        ),
        "drug_name": ParagraphStyle(
            "drug_name", fontName="Helvetica",
            fontSize=8.5, textColor=BODY_BLACK, leading=12,
        ),
        "disease_num": ParagraphStyle(
            "disease_num", fontName="Helvetica-Bold",
            fontSize=7.5, textColor=colors.HexColor("#AABBD0"), leading=10,
        ),
        "disease_title": ParagraphStyle(
            "disease_title", fontName="Helvetica-Bold",
            fontSize=14, textColor=WHITE, leading=18,
        ),
        "footer": ParagraphStyle(
            "footer", fontName="Helvetica",
            fontSize=7, textColor=LABEL_GREY, leading=10, alignment=TA_CENTER,
        ),
        "disclaimer": ParagraphStyle(
            "disclaimer", fontName="Helvetica-Bold",
            fontSize=7.5, textColor=WARN_RED, leading=11, alignment=TA_CENTER,
        ),
        "toc_item": ParagraphStyle(
            "toc_item", fontName="Helvetica",
            fontSize=9, textColor=BODY_BLACK, leading=14,
        ),
        "toc_num": ParagraphStyle(
            "toc_num", fontName="Helvetica-Bold",
            fontSize=9, textColor=DARK_NAVY, leading=14,
        ),
    }


class MedicalLogoFlowable(Flowable):
    """Draws a medical cross logo that can sit inline in a table cell."""
    def __init__(self, size=18*mm):
        Flowable.__init__(self)
        self.size = size
        self.width  = size
        self.height = size

    def draw(self):
        c = self.canv
        s = self.size
        r = s / 2
        cx, cy = r, r
        # Circle bg
        c.setFillColor(WHITE)
        c.setStrokeColor(colors.HexColor("#00BFFF"))
        c.setLineWidth(1.5)
        c.circle(cx, cy, r - 1, fill=1, stroke=1)
        # Red cross
        arm_w = s * 0.22
        arm_l = s * 0.55
        c.setFillColor(colors.HexColor("#CC0000"))
        c.rect(cx - arm_w/2, cy - arm_l/2, arm_w, arm_l, fill=1, stroke=0)
        c.rect(cx - arm_l/2, cy - arm_w/2, arm_l, arm_w, fill=1, stroke=0)


def patient_header(patient_info: dict, s: dict, content_width: float) -> list:
    story = []

    # Banner: institution left, barcode right
    ref = patient_info.get("patient_ref", "PT0000000")
    bc = code128.Code128(
        ref.replace("-", ""), barWidth=0.85, barHeight=9*mm, humanReadable=False
    )
    ref_label = Paragraph(ref, ParagraphStyle(
        "ref_bc", fontName="Helvetica", fontSize=7,
        textColor=colors.HexColor("#AABBD0"), alignment=TA_RIGHT, leading=10,
    ))

    logo = MedicalLogoFlowable(size=14*mm)
    title_block = Table(
        [
            [Paragraph("CLINICAL DECISION SUPPORT SYSTEM", s["report_title"])],
            [Paragraph("AI-Assisted Differential Diagnosis Report", s["report_sub"])],
        ],
        colWidths=[content_width * 0.62 - 18*mm],
    )
    title_block.setStyle(TableStyle([
        ("LEFTPADDING",   (0,0),(-1,-1), 0),
        ("RIGHTPADDING",  (0,0),(-1,-1), 0),
        ("TOPPADDING",    (0,0),(-1,-1), 1),
        ("BOTTOMPADDING", (0,0),(-1,-1), 1),
    ]))
    left_cell = Table(
        [[logo, title_block]],
        colWidths=[16*mm, content_width * 0.62 - 16*mm],
    )
    left_cell.setStyle(TableStyle([
        ("LEFTPADDING",   (0,0),(-1,-1), 0),
        ("RIGHTPADDING",  (0,0),(-1,-1), 4),
        ("TOPPADDING",    (0,0),(-1,-1), 0),
        ("BOTTOMPADDING", (0,0),(-1,-1), 0),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
    ]))

    right_cell = Table(
        [[bc], [ref_label]],
        colWidths=[content_width * 0.33],
    )
    right_cell.setStyle(TableStyle([
        ("ALIGN",         (0,0),(-1,-1), "RIGHT"),
        ("LEFTPADDING",   (0,0),(-1,-1), 0),
        ("RIGHTPADDING",  (0,0),(-1,-1), 0),
        ("TOPPADDING",    (0,0),(-1,-1), 0),
        ("BOTTOMPADDING", (0,0),(-1,-1), 2),
    ]))

    banner = Table(
        [[left_cell, right_cell]],
        colWidths=[content_width * 0.62 + 5*mm, content_width * 0.33],
    )
    banner.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,-1), HEADER_BG),
        ("TOPPADDING",    (0,0),(-1,-1), 12),
        ("BOTTOMPADDING", (0,0),(-1,-1), 12),
        ("LEFTPADDING",   (0,0),(-1,-1), 14),
        ("RIGHTPADDING",  (0,0),(-1,-1), 14),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
    ]))
    story.append(banner)
    story.append(HRFlowable(
        width=content_width, thickness=2.5, color=GOLD_RULE,
        spaceAfter=0, spaceBefore=0,
    ))

    # Visit info strip
    visit_date  = patient_info.get("visit_date", datetime.now().strftime("%d %b %Y"))
    gen_date    = patient_info.get("date", datetime.now().strftime("%d %b %Y, %H:%M"))
    lbl_style   = ParagraphStyle("vl", fontName="Helvetica",      fontSize=8, textColor=LABEL_GREY, leading=11)
    val_style   = ParagraphStyle("vv", fontName="Helvetica-Bold", fontSize=8, textColor=BLACK,      leading=11)

    visit_strip = Table(
        [[
            Paragraph("Visit date:", lbl_style),
            Paragraph(visit_date, val_style),
            Paragraph("", s["body"]),
            Paragraph("Generated:", lbl_style),
            Paragraph(gen_date, val_style),
        ]],
        colWidths=[18*mm, 32*mm, content_width - 18*mm - 32*mm - 20*mm - 52*mm, 20*mm, 52*mm],
    )
    visit_strip.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,-1), BG_LIGHT),
        ("TOPPADDING",    (0,0),(-1,-1), 5),
        ("BOTTOMPADDING", (0,0),(-1,-1), 5),
        ("LEFTPADDING",   (0,0),(-1,-1), 14),
        ("RIGHTPADDING",  (0,0),(-1,-1), 8),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
        ("LINEBELOW",     (0,0),(-1,-1), 0.5, RULE_GREY),
    ]))
    story.append(visit_strip)
    story.append(Spacer(1, 5*mm))

    # Two-column patient + clinician details
    def field_pair(label, value):
        return [
            Paragraph(label.upper(), s["field_label"]),
            Paragraph(value or "\u2014", s["field_value"]),
        ]

    half = (content_width - 8*mm) / 2

    left_fields = [
        field_pair("Family name",   patient_info.get("family_name", "")),
        field_pair("Given names",   patient_info.get("given_names", "")),
        field_pair("Gender",        patient_info.get("gender", "")),
        field_pair("Date of birth", patient_info.get("dob", "")),
        field_pair("Country",       patient_info.get("country", "")),
    ]
    right_fields = [
        field_pair("Patient reference", patient_info.get("patient_ref", "")),
        field_pair("Clinician",         patient_info.get("clinician", "")),
        field_pair("Department",        patient_info.get("department", "")),
        field_pair("Facility",          patient_info.get("facility", "")),
        field_pair("Report type",       "AI Differential Diagnosis"),
    ]

    def detail_col(fields, col_width):
        rows = []
        for lp, vp in fields:
            rows.append([lp])
            rows.append([vp])
        t = Table(rows, colWidths=[col_width])
        t.setStyle(TableStyle([
            ("LEFTPADDING",   (0,0),(-1,-1), 0),
            ("RIGHTPADDING",  (0,0),(-1,-1), 0),
            ("TOPPADDING",    (0,0),(-1,-1), 1),
            ("BOTTOMPADDING", (0,0),(-1,-1), 1),
        ]))
        return t

    details = Table(
        [[detail_col(left_fields, half), detail_col(right_fields, half)]],
        colWidths=[half + 4*mm, half + 4*mm],
    )
    details.setStyle(TableStyle([
        ("LEFTPADDING",   (0,0),(-1,-1), 0),
        ("RIGHTPADDING",  (0,0),(-1,-1), 0),
        ("TOPPADDING",    (0,0),(-1,-1), 0),
        ("BOTTOMPADDING", (0,0),(-1,-1), 0),
        ("VALIGN",        (0,0),(-1,-1), "TOP"),
        ("LINEAFTER",     (0,0),(0,-1), 0.5, RULE_GREY),
        ("LEFTPADDING",   (1,0),(1,-1), 10),
    ]))
    story.append(details)
    story.append(Spacer(1, 5*mm))
    story.append(HRFlowable(width=content_width, thickness=0.5, color=RULE_GREY, spaceAfter=4*mm))

    # Conditions index
    story.append(Paragraph("PREDICTED DIFFERENTIAL CONDITIONS", ParagraphStyle(
        "idx_head", fontName="Helvetica-Bold", fontSize=7.5,
        textColor=DARK_NAVY, leading=11, spaceAfter=4,
    )))
    toc_rows = [
        [Paragraph("01", s["toc_num"]), Paragraph("Condition 1  \u2014  see page 2", s["toc_item"])],
        [Paragraph("02", s["toc_num"]), Paragraph("Condition 2  \u2014  see page 3", s["toc_item"])],
        [Paragraph("03", s["toc_num"]), Paragraph("Condition 3  \u2014  see page 4", s["toc_item"])],
    ]
    toc = Table(toc_rows, colWidths=[10*mm, content_width - 10*mm])
    toc.setStyle(TableStyle([
        ("LEFTPADDING",   (0,0),(-1,-1), 0),
        ("RIGHTPADDING",  (0,0),(-1,-1), 0),
        ("TOPPADDING",    (0,0),(-1,-1), 3),
        ("BOTTOMPADDING", (0,0),(-1,-1), 3),
        ("LINEBELOW",     (0,0),(-1,-2), 0.3, RULE_GREY),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
    ]))
    story.append(toc)
    story.append(Spacer(1, 5*mm))
    story.append(Paragraph(
        "DISCLAIMER: This report is generated by an AI system and is intended to support clinical "
        "decision-making only. It does not constitute a diagnosis. Always verify with current clinical "
        "guidelines and professional judgement.",
        s["disclaimer"],
    ))
    story.append(PageBreak())
    return story


def parse_rag_output(raw: str) -> dict:
    result = {"title": "", "introduction": "", "diagnosis": "", "treatment": "", "drugs": []}
    lines = raw.strip().splitlines()
    current_key = None
    buffer = []

    prefixes = {
        "title":        ["Disease:","Disease 1:","Disease 2:","Disease 3:","- Disease:"],
        "introduction": ["Introduction:","- Introduction:"],
        "diagnosis":    ["Diagnosis:","- Diagnosis:"],
        "treatment":    ["Treatment:","- Treatment:"],
        "drugs":        ["Drugs:","- Drugs:"],
    }

    def flush(key, buf):
        if key == "drugs":
            result["drugs"] = [l.strip().lstrip("-").strip() for l in buf if l.strip().lstrip("-").strip()]
        elif key and key in result:
            result[key] = "\n".join(buf).strip()

    for line in lines:
        stripped = line.strip()
        matched = False
        for key, plist in prefixes.items():
            for p in plist:
                if stripped.lower().startswith(p.lower()):
                    flush(current_key, buffer)
                    current_key = key
                    remainder = stripped[len(p):].strip().lstrip(":").strip()
                    buffer = [remainder] if remainder else []
                    matched = True
                    break
            if matched:
                break
        if not matched and current_key:
            buffer.append(line)

    flush(current_key, buffer)
    return result


def body_paragraphs(text: str, s: dict) -> list:
    elements = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("-"):
            elements.append(Paragraph(f"\u2022  {stripped.lstrip('-').strip()}", s["bullet"]))
        else:
            elements.append(Paragraph(stripped, s["body"]))
    return elements or [Paragraph("Not available.", s["body"])]


def section_block(label: str, items: list, s: dict, content_width: float) -> list:
    out = []
    lbl_row = Table(
        [[Paragraph(label.upper(), s["section_label"])]],
        colWidths=[content_width],
    )
    lbl_row.setStyle(TableStyle([
        ("LINEBELOW",     (0,0),(-1,-1), 1, DARK_NAVY),
        ("LEFTPADDING",   (0,0),(-1,-1), 0),
        ("RIGHTPADDING",  (0,0),(-1,-1), 0),
        ("TOPPADDING",    (0,0),(-1,-1), 0),
        ("BOTTOMPADDING", (0,0),(-1,-1), 3),
    ]))
    out.append(lbl_row)
    out.append(Spacer(1, 3))
    out.extend(items)
    out.append(Spacer(1, 6))
    return out


def drug_table_items(drugs: list, s: dict, content_width: float) -> list:
    if not drugs:
        return [Paragraph("No specific pharmacotherapy listed.", s["body"])]

    col_w = content_width / 2
    paired = []
    for i in range(0, len(drugs), 2):
        left  = drugs[i]
        right = drugs[i+1] if i+1 < len(drugs) else ""
        paired.append([
            Paragraph(f"\u2022  {left}", s["drug_name"]),
            Paragraph(f"\u2022  {right}" if right else "", s["drug_name"]),
        ])

    cmds = [
        ("LEFTPADDING",   (0,0),(-1,-1), 8),
        ("RIGHTPADDING",  (0,0),(-1,-1), 8),
        ("TOPPADDING",    (0,0),(-1,-1), 5),
        ("BOTTOMPADDING", (0,0),(-1,-1), 5),
        ("GRID",          (0,0),(-1,-1), 0.3, RULE_GREY),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
    ]
    for i in range(len(paired)):
        bg = BG_LIGHT if i % 2 == 0 else WHITE
        cmds.append(("BACKGROUND", (0,i),(1,i), bg))

    t = Table(paired, colWidths=[col_w, col_w])
    t.setStyle(TableStyle(cmds))
    return [t]


def disease_header_block(num: int, title: str, s: dict, content_width: float):
    inner = Table(
        [
            [Paragraph(f"CONDITION {num} OF 3", s["disease_num"])],
            [Paragraph(title.upper(), s["disease_title"])],
        ],
        colWidths=[content_width - 28],
    )
    inner.setStyle(TableStyle([
        ("LEFTPADDING",   (0,0),(-1,-1), 0),
        ("RIGHTPADDING",  (0,0),(-1,-1), 0),
        ("TOPPADDING",    (0,0),(-1,-1), 1),
        ("BOTTOMPADDING", (0,0),(-1,-1), 1),
    ]))
    wrapper = Table([[inner]], colWidths=[content_width])
    wrapper.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,-1), HEADER_BG),
        ("LEFTPADDING",   (0,0),(-1,-1), 14),
        ("RIGHTPADDING",  (0,0),(-1,-1), 14),
        ("TOPPADDING",    (0,0),(-1,-1), 12),
        ("BOTTOMPADDING", (0,0),(-1,-1), 12),
    ]))
    return wrapper


def build_disease_page(num: int, raw: str, s: dict, content_width: float) -> list:
    data = parse_rag_output(raw)
    story = []

    story.append(disease_header_block(num, data["title"] or f"Disease {num}", s, content_width))
    story.append(HRFlowable(width=content_width, thickness=2.5, color=GOLD_RULE, spaceAfter=5*mm, spaceBefore=0))

    for label, key in [
        ("Introduction",    "introduction"),
        ("Diagnosis",       "diagnosis"),
        ("Treatment",       "treatment"),
    ]:
        story.extend(section_block(label, body_paragraphs(data[key], s), s, content_width))

    story.extend(section_block("Pharmacotherapy", drug_table_items(data["drugs"], s, content_width), s, content_width))
    story.append(PageBreak())
    return story


def draw_medical_cross(canvas, cx, cy, size):
    """Draw a clean medical cross (red cross on white circle)."""
    r = size / 2
    # White circle background
    canvas.setFillColor(WHITE)
    canvas.setStrokeColor(colors.HexColor("#00BFFF"))
    canvas.setLineWidth(1.2)
    canvas.circle(cx, cy, r, fill=1, stroke=1)
    # Red cross arms
    arm_w = size * 0.22
    arm_l = size * 0.55
    canvas.setFillColor(colors.HexColor("#CC0000"))
    canvas.setStrokeColor(colors.HexColor("#CC0000"))
    # Vertical arm
    canvas.rect(cx - arm_w/2, cy - arm_l/2, arm_w, arm_l, fill=1, stroke=0)
    # Horizontal arm
    canvas.rect(cx - arm_l/2, cy - arm_w/2, arm_l, arm_w, fill=1, stroke=0)


def draw_stamp_watermark(canvas, cx, cy, radius):
    """Draw a circular stamp watermark at bottom of page."""
    canvas.saveState()
    canvas.setFillColor(colors.HexColor("#006994"))
    canvas.setStrokeColor(colors.HexColor("#006994"))
    canvas.setFillAlpha(0.08)
    canvas.setStrokeAlpha(0.08)

    # Outer ring
    canvas.setLineWidth(2.5)
    canvas.circle(cx, cy, radius, fill=0, stroke=1)
    # Inner ring
    canvas.setLineWidth(1.2)
    canvas.circle(cx, cy, radius * 0.82, fill=0, stroke=1)

    # Curved top text: AI CLINICAL DECISION SUPPORT SYSTEM
    top_text = "AI CLINICAL DECISION SUPPORT SYSTEM"
    canvas.setFont("Helvetica-Bold", 6.5)
    canvas.setFillColor(colors.HexColor("#006994"))
    n = len(top_text)
    arc_r = radius * 0.91
    total_angle = math.radians(170)
    start_angle = math.pi / 2 + total_angle / 2
    step = total_angle / max(n - 1, 1)
    for i, ch in enumerate(top_text):
        angle = start_angle - i * step
        x = cx + arc_r * math.cos(angle)
        y = cy + arc_r * math.sin(angle)
        canvas.saveState()
        canvas.translate(x, y)
        canvas.rotate(math.degrees(angle) - 90)
        canvas.drawCentredString(0, 0, ch)
        canvas.restoreState()

    # Curved bottom text: NAIROBI GENERAL HOSPITAL
    bot_text = "NAIROBI  GENERAL  HOSPITAL"
    canvas.setFont("Helvetica-Bold", 6.5)
    n2 = len(bot_text)
    total_angle2 = math.radians(150)
    start_angle2 = -math.pi / 2 - total_angle2 / 2
    step2 = total_angle2 / max(n2 - 1, 1)
    for i, ch in enumerate(bot_text):
        angle = start_angle2 + i * step2
        x = cx + arc_r * math.cos(angle)
        y = cy + arc_r * math.sin(angle)
        canvas.saveState()
        canvas.translate(x, y)
        canvas.rotate(math.degrees(angle) + 90)
        canvas.drawCentredString(0, 0, ch)
        canvas.restoreState()

    # Centre: cross icon inside stamp
    canvas.setFillAlpha(0.12)
    canvas.setStrokeAlpha(0.12)
    cross_r = radius * 0.28
    arm_w = cross_r * 0.45
    arm_l = cross_r * 1.0
    canvas.setFillColor(colors.HexColor("#006994"))
    canvas.rect(cx - arm_w/2, cy - arm_l/2, arm_w, arm_l, fill=1, stroke=0)
    canvas.rect(cx - arm_l/2, cy - arm_w/2, arm_l, arm_w, fill=1, stroke=0)

    canvas.restoreState()


def on_page(canvas, doc):
    canvas.saveState()

    # Footer bar
    canvas.setFillColor(DARK_NAVY)
    canvas.rect(0, 0, PAGE_W, 8*mm, fill=1, stroke=0)
    canvas.setFont("Helvetica", 6.5)
    canvas.setFillColor(WHITE)
    canvas.drawString(MARGIN, 2.8*mm, "AI Clinical Decision Support System  |  CONFIDENTIAL")
    canvas.drawRightString(PAGE_W - MARGIN, 2.8*mm, f"Page {doc.page}")

    # Stamp watermark bottom-centre above footer
    stamp_cx = PAGE_W / 2
    stamp_cy = 28 * mm
    draw_stamp_watermark(canvas, stamp_cx, stamp_cy, 22 * mm)

    canvas.restoreState()


def generate_report(
    disease_outputs: list,
    output_path: str = "cdss_report.pdf",
    patient_info: dict = None,
) -> str:
    if patient_info is None:
        patient_info = {}

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=12*mm,
        title="AI CDSS Differential Diagnosis Report",
        author="AI Clinical Decision Support System",
    )

    content_width = PAGE_W - 2 * MARGIN
    s = make_styles()
    story = []

    story.extend(patient_header(patient_info, s, content_width))

    for i, raw in enumerate(disease_outputs, start=1):
        story.extend(build_disease_page(i, raw, s, content_width))

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return output_path


if __name__ == "__main__":
    sample_outputs = [
        """
Disease: Dry Eye Syndrome (DES)
Introduction: Treatment of DES is performed in a step-wise approach that may vary depending on the severity. Initial approaches include education about the condition, modification of the environment, and the use of topical ocular lubricants.
Diagnosis: A thorough eye exam including tests for tear film quality and quantity, a review of the ocular surface, and evaluation of the patient's stated symptoms is required for diagnosis.
Treatment: The treatment options for DES include:
- Education about the condition and modification of the environment.
- Preservative-free ocular lubricants, reversible punctal occlusion, night-time ointment.
- Topical anti-inflammatory medications, serum eye drops, therapeutic contact lenses.
Drugs:
- Preservative-free ocular lubricants
- Corticosteroids
- Cyclosporine
- Lifitegrast
- Macrolide
- Tetracycline
""",
        """
Disease: Eating Disorder
Introduction: Binge eating disorder is a psychological condition characterised by recurrent episodes of eating large quantities of food, often rapidly and to the point of discomfort.
Diagnosis: Psychiatric Screening using validated tools such as the BES and EDE-Q, combined with clinical interview, is the standard diagnostic approach.
Treatment: Most individuals benefit from a combination of psychotherapy, nutritional counselling, and pharmacotherapy.
- Cognitive Behavioural Therapy (CBT)
- Interpersonal Psychotherapy (IPT)
- Nutritional rehabilitation and pharmacological management where indicated
Drugs:
- Sertraline
- Fluoxetine
- Escitalopram
- Citalopram
- Topiramate
""",
        """
Disease: Type 2 Diabetes Mellitus
Introduction: Type 2 diabetes is a chronic metabolic disorder characterised by insulin resistance and relative insulin deficiency, leading to hyperglycaemia and long-term multi-organ complications.
Diagnosis: Confirmed by fasting plasma glucose >= 126 mg/dL, 2-hour plasma glucose >= 200 mg/dL during OGTT, HbA1c >= 6.5%, or random glucose >= 200 mg/dL with symptoms.
Treatment: Management involves lifestyle modification as the cornerstone with progressive pharmacological therapy.
- Lifestyle: diet, exercise, weight management
- First-line: Metformin unless contraindicated
- Second-line: GLP-1 agonists, SGLT2 inhibitors, DPP-4 inhibitors
- Insulin therapy for advanced disease
Drugs:
- Metformin
- Semaglutide
- Empagliflozin
- Sitagliptin
- Insulin Glargine
""",
    ]

    path = generate_report(
        sample_outputs,
        output_path="cdss_report.pdf",
        patient_info={
            "family_name":  "Mwangi",
            "given_names":  "Amara J.",
            "gender":       "Female",
            "dob":          "14 Mar 1985",
            "country":      "Kenya",
            "patient_ref":  "PT2026001420",
            "clinician":    "Dr. A. Ochieng",
            "department":   "Internal Medicine",
            "facility":     "Nairobi General Hospital",
            "visit_date":   "04 April 2026",
            "date":         datetime.now().strftime("%d %b %Y, %H:%M"),
        },
    )
    print(f"Report saved: {path}")