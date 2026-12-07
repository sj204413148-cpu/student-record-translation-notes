"""Translate configured study-record fields into an unofficial English PDF."""

import argparse
from datetime import datetime
from html import unescape
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen
from xml.sax.saxutils import escape

import reportlab
import yaml
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, TableStyle

from format_date import format_date
from translation_notes import VALUE_LABELS

FIELDS = {
    "name": "Name",
    "sex": "Sex",
    "date_of_birth": "Date of birth",
    "ethnic_background": "Ethnic background",
    "higher_education_institution": "Higher education institution",
    "education_level": "Education level",
    "major": "Major",
    "length_of_program": "Length of program",
    "type_of_education": "Type of education",
    "form_of_learning": "Form of learning",
    "start_date": "Enrollment date",
    "status_of_student_record": "Student record status",
    "anticipated_graduation_date": "Anticipated graduation date",
    "date_of_renewal": "Source report renewal date",
    "date_of_expiry": "Source report expiry date",
}
DATE_FIELDS = {
    "date_of_birth", "start_date", "anticipated_graduation_date",
    "date_of_renewal", "date_of_expiry",
}
LOCAL_VALUES = {
    **VALUE_LABELS,
    "男": "Male",
    "女": "Female",
    "汉族": "Han",
    "在读": "Currently enrolled",
    "计算机科学与技术": "Computer Science and Technology",
}
NAVY = colors.HexColor("#19314B")
MUTED = colors.HexColor("#40546A")
LINE = colors.HexColor("#DCE4ED")
PAPER_BLUE = colors.HexColor("#F0F5FA")
OFFICIAL_GUIDE = "https://kl.chsi.com.cn/wap/help/ckjjfa.action?id=rjkdsp06qhu6q6wo"


def get_text(mapping, field):
    value = mapping.get(field, "")
    if not isinstance(value, str):
        raise ValueError(f"{field}: expected a text value.")
    return value.strip()


def contains_chinese(value):
    return any("\u3400" <= character <= "\u9fff" for character in value)


def translate_online(value):
    if len(value.encode("utf-8")) > 500:
        raise ValueError("MyMemory accepts up to 500 UTF-8 bytes per field.")
    query = urlencode({"q": value, "langpair": "zh-CN|en"})
    try:
        with urlopen(f"https://api.mymemory.translated.net/get?{query}", timeout=10) as response:
            payload = json.load(response)
        translated = payload["responseData"]["translatedText"]
        if str(payload["responseStatus"]) != "200" or not isinstance(translated, str):
            raise ValueError("Unexpected translation response.")
    except (URLError, OSError, ValueError, KeyError, TypeError):
        raise ValueError("MyMemory could not translate this value. Supply a confirmed translation.") from None
    return unescape(translated).strip()


def english_rows(config, online_translation):
    translations = config.get("translations", {})
    if not isinstance(translations, dict):
        raise ValueError("translations: expected a mapping of field names to English values.")
    for field, label in FIELDS.items():
        source = get_text(config, field)
        confirmed = get_text(translations, field)
        if field in DATE_FIELDS:
            if not source:
                continue
            try:
                canonical = datetime.strptime(source.replace("-", "/"), "%Y/%m/%d")
            except ValueError:
                raise ValueError(f"{field}: expected a valid YYYY/MM/DD or YYYY-MM-DD date.") from None
            yield label, format_date(canonical.strftime("%Y/%m/%d"))
            continue
        if not source and not confirmed:
            continue
        translated = confirmed or LOCAL_VALUES.get(source, source)
        if not confirmed and contains_chinese(translated) and online_translation:
            try:
                translated = translate_online(translated)
            except ValueError as exc:
                raise ValueError(f"{field}: {exc}") from None
        if not translated or contains_chinese(translated):
            raise ValueError(f"{field}: provide an English value under translations.{field}.")
        yield label, translated.upper() if field == "name" else translated


def draw_margins(canvas, document):
    width, height = A4
    canvas.setFillColor(NAVY)
    canvas.rect(0, height - 6, width, 6, fill=1, stroke=0)
    canvas.setFont("Helvetica-Bold", 9)
    canvas.drawString(42, height - 30, "UNOFFICIAL TRANSLATION")
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(width - 42, height - 30, "STUDENT RECORD")
    canvas.setStrokeColor(LINE)
    canvas.line(42, 44, width - 42, 44)
    canvas.drawString(42, 29, "Reference copy  |  Use the original record for verification")
    canvas.drawRightString(width - 42, 29, f"Page {document.page}")


def write_pdf(output_path, rows):
    font_dir = Path(reportlab.__file__).parent / "fonts"
    pdfmetrics.registerFont(TTFont("NotesText", str(font_dir / "Vera.ttf")))
    pdfmetrics.registerFont(TTFont("NotesBold", str(font_dir / "VeraBd.ttf")))
    cmap = pdfmetrics.getFont("NotesText").face.charToGlyph
    for label, value in rows:
        if any(ord(character) not in cmap for character in value):
            raise ValueError(f"{label}: use Latin-script English text supported by the PDF font.")

    title = ParagraphStyle("Title", fontName="NotesBold", fontSize=25, leading=31, textColor=NAVY, spaceAfter=10)
    intro = ParagraphStyle("Intro", fontName="NotesText", fontSize=10, leading=16, textColor=MUTED, spaceAfter=17)
    cell = ParagraphStyle("Cell", fontName="NotesText", fontSize=10, leading=14, textColor=NAVY)
    label_style = ParagraphStyle("Field", parent=cell, fontName="NotesBold", fontSize=9)
    table_rows = [[Paragraph("Record field", label_style), Paragraph("English translation", label_style)]]
    value_width = A4[0] - 256
    for label, value in rows:
        label_cell = Paragraph(escape(label), label_style)
        value_cell = Paragraph(escape(value), cell)
        # Break tall values into rows so each continuation gets one table header.
        while value_cell.wrap(value_width - 22, 280)[1] > 280:
            first, value_cell = value_cell.split(value_width - 22, 280)
            table_rows.append([label_cell, first])
            label_cell = Paragraph(f"{escape(label)} (continued)", label_style)
        table_rows.append([label_cell, value_cell])
    table = LongTable(table_rows, colWidths=(172, value_width), repeatRows=1)
    table.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 11),
        ("RIGHTPADDING", (0, 0), (-1, -1), 11),
        ("BACKGROUND", (0, 0), (-1, 0), PAPER_BLUE),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, LINE),
    ]))
    story = [
        Paragraph("Student record translation", title),
        Paragraph(f'English reference for the supplied fields. '
                  f'<link href="{OFFICIAL_GUIDE}"><u>Official translation application</u></link>.', intro),
        table,
    ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=output_path.parent, suffix=".pdf", delete=False) as temporary:
        temporary_path = Path(temporary.name)
    try:
        document = SimpleDocTemplate(
            str(temporary_path), pagesize=A4, leftMargin=36, rightMargin=36,
            topMargin=54, bottomMargin=56, title="Unofficial student record translation",
        )
        document.build(story, onFirstPage=draw_margins, onLaterPages=draw_margins)
        temporary_path.replace(output_path)
    finally:
        temporary_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configuration.yaml"))
    parser.add_argument("--online-translation", action="store_true",
                        help="Send otherwise untranslated Chinese field values to MyMemory.")
    args = parser.parse_args()
    try:
        if not args.config.is_file():
            raise ValueError("Copy configuration.example.yaml to configuration.yaml or pass --config.")
        config = yaml.load(args.config.read_text(encoding="utf-8-sig"), Loader=yaml.BaseLoader)
        if not isinstance(config, dict):
            raise ValueError("The YAML file must contain a mapping of report fields.")
        output = Path(get_text(config, "output_file_path") or "output/output.pdf")
        if output.suffix.lower() != ".pdf":
            raise ValueError("output_file_path must end in .pdf.")
        if not output.is_absolute():
            output = args.config.parent / output
        rows = list(english_rows(config, args.online_translation))
        if not rows:
            raise ValueError("Add at least one supported study-record field.")
        write_pdf(output, rows)
    except yaml.YAMLError:
        parser.error("Invalid YAML. Check the configuration syntax.")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Saved {output}")


if __name__ == "__main__":
    main()
