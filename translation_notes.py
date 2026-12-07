"""Write a plainly labeled, offline bilingual study-record reference."""
import argparse
from pathlib import Path

from format_date import format_date

FIELD_LABELS = {
    "学校名称": "Institution",
    "院校名称": "Institution",
    "专业": "Major",
    "学历层次": "Education level",
    "层次": "Education level",
    "教育类型": "Type of education",
    "学习形式": "Mode of study",
    "学制": "Program length",
    "入学日期": "Enrollment date",
    "学籍状态": "Student record status",
    "预计毕业日期": "Expected graduation date",
}
DATE_LABELS = {"入学日期", "预计毕业日期"}
VALUE_LABELS = {
    "本科": "Undergraduate",
    "硕士研究生": "Master’s student",
    "博士研究生": "Doctoral student",
    "普通高等教育": "Regular higher education",
    "全日制": "Full-time",
    "非全日制": "Part-time",
    "在籍": "Currently enrolled",
    "毕业": "Graduated",
}


def render(lines: str) -> str:
    rows = []
    for number, line in enumerate(lines.splitlines(), 1):
        if not line.strip():
            continue
        label, separator, value = line.partition("：")
        if not separator:
            label, separator, value = line.partition(":")
        label = label.strip()
        if not separator or label not in FIELD_LABELS or not value.strip():
            raise ValueError(f"Line {number}: expected a supported label and a nonempty value.")
        source, _, confirmed = value.partition("\t")
        source = source.strip()
        if not source:
            raise ValueError(f"Line {number}: enter the original value before the tab.")
        english = confirmed.strip() or VALUE_LABELS.get(source, "")
        if not english and label in DATE_LABELS:
            if len(source) == 10 and source[4] == "/" and source[7] == "/":
                try:
                    english = format_date(source)
                except ValueError:
                    raise ValueError(f"Line {number}: invalid date.") from None
        elif not english and source.isascii():
            english = source
        rows.append(
            f"{FIELD_LABELS[label]} / {label}\n"
            f"  Chinese source: {source}\n"
            f"  English reference: {english or '[Please verify the English translation]'}"
        )
    if not rows:
        raise ValueError("No supported fields were found.")
    return "\n\n".join([
        "UNOFFICIAL TRANSLATION NOTES / 非官方翻译参考",
        "Reference only. This is not a verified academic record.",
        *rows,
    ]) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="UTF-8 text, one supported label and value per line")
    parser.add_argument("output", type=Path, help="New UTF-8 reference text file ending in .txt")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".txt":
        parser.error("The output must be a plain .txt file.")
    try:
        note = render(args.input.read_text(encoding="utf-8-sig"))
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(note)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
