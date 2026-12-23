from html import escape
from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

FONT_DIR = Path(__file__).parent / "static" / "fonts"
pdfmetrics.registerFont(TTFont("FinTrack", str(FONT_DIR / "Arial.ttf")))
pdfmetrics.registerFont(TTFont("FinTrack-Bold", str(FONT_DIR / "Arial-Bold.ttf")))

INK = colors.HexColor("#202923")
GREEN = colors.HexColor("#244a3d")
PAPER = colors.HexColor("#eeeae0")
LINE = colors.HexColor("#c9c8bb")


def make_report(title, headers, rows):
    output = BytesIO()
    doc = SimpleDocTemplate(
        output, pagesize=landscape(A4), rightMargin=16 * mm,
        leftMargin=16 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
        title=title, author="FinTrack",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "FinTrackTitle", parent=styles["Title"], fontName="FinTrack-Bold",
        fontSize=20, leading=25, textColor=GREEN, alignment=TA_LEFT,
        spaceAfter=5 * mm,
    )
    cell_style = ParagraphStyle(
        "FinTrackCell", parent=styles["BodyText"], fontName="FinTrack",
        fontSize=8, leading=11, textColor=INK,
    )
    head_style = ParagraphStyle(
        "FinTrackHead", parent=cell_style, fontName="FinTrack-Bold",
        textColor=colors.white,
    )
    table_data = [[Paragraph(escape(str(value)), head_style) for value in headers]]
    table_data.extend([
        [Paragraph(escape("-" if value is None else str(value)), cell_style) for value in row]
        for row in rows
    ])
    if len(table_data) == 1:
        table_data.append([Paragraph("Нет данных", cell_style)] + [Paragraph("", cell_style)] * (len(headers) - 1))
    table = Table(table_data, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GREEN),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "FinTrack-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "FinTrack"),
        ("BACKGROUND", (0, 1), (-1, -1), PAPER),
        ("GRID", (0, 0), (-1, -1), .4, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    doc.build([Paragraph(escape(title), title_style), table])
    return output.getvalue()
