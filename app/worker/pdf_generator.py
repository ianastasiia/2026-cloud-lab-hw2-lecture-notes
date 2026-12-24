import os
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
)

FONT_DIR = Path(
    os.getenv(
        "FONT_DIR",
        "/usr/share/fonts/truetype/dejavu",
    )
)


def register_fonts():
    pdfmetrics.registerFont(
        TTFont("DejaVu", str(FONT_DIR / "DejaVuSans.ttf"))
    )

    pdfmetrics.registerFont(
        TTFont("DejaVuBold", str(FONT_DIR / "DejaVuSans-Bold.ttf"))
    )


def get_styles():
    return {
        "title": ParagraphStyle(
            "LectureTitle",
            fontName="DejaVuBold",
            fontSize=20,
            leading=26,
            textColor=colors.HexColor("#17243b"),
            spaceAfter=18,
        ),
        "heading": ParagraphStyle(
            "LectureHeading",
            fontName="DejaVuBold",
            fontSize=13,
            leading=19,
            spaceBefore=12,
            spaceAfter=7,
            textColor=colors.HexColor("#17243b"),
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "LectureBody",
            fontName="DejaVu",
            fontSize=10.5,
            leading=16,
            alignment=TA_LEFT,
            spaceAfter=8,
        ),
        "label": ParagraphStyle(
            "LectureLabel",
            fontName="DejaVu",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#667085"),
            spaceAfter=10,
        ),
    }


def draw_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DejaVu", 9)
    canvas.setFillColor(colors.HexColor("#667085"))

    width, height = A4

    canvas.drawString(
        20 * mm,
        12 * mm,
        "Генератор конспектов лекций",
    )

    canvas.drawRightString(
        width - 20 * mm,
        12 * mm,
        str(doc.page),
    )

    canvas.restoreState()


def generate_pdf(title, summary, destination):
    register_fonts()
    styles = get_styles()

    doc = SimpleDocTemplate(
        str(destination),
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=22 * mm,
        bottomMargin=22 * mm,
        title=title,
        author="Генератор конспектов лекций",
    )

    story = [
        Paragraph("КОНСПЕКТ ЛЕКЦИИ", styles["label"]),
        Paragraph(escape(title), styles["title"]),
        Spacer(1, 4 * mm),
    ]

    for raw_line in summary.splitlines():
        line = raw_line.strip()

        if not line:
            continue

        is_heading = (
            line.startswith("#")
            or (
                line.startswith("")
                and line.endswith("")
            )
        )

        line = re.sub(r"^#+\s*", "", line)
        line = line.replace("**", "")
        line = line.replace("`", "")

        if is_heading:
            style = styles["heading"]
        else:
            style = styles["body"]

        story.append(
            Paragraph(escape(line), style)
        )

    doc.build(
        story,
        onFirstPage=draw_footer,
        onLaterPages=draw_footer,
    )
