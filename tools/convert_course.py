#!/usr/bin/env python3
"""
Course conversion helper — used internally by the /convert command.

Subcommands
-----------
list-pending
    Print JSON array of lessons not yet present in knowledge/.
    Each entry: {"week": "week01", "lesson": "1-3", "pdf": "<abs-path>", "code_dir": "<abs-path>|null"}

lesson-info <week> <lesson>
    Print JSON with pdf_path, code_files (list of abs paths), knowledge_path.

Example
-------
  python tools/convert_course.py list-pending
  python tools/convert_course.py lesson-info week01 1-3
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).parent.parent
MATERIALS = REPO / "course_materials"
CODE = REPO / "course_code"
KNOWLEDGE = REPO / "knowledge"

SKIP_EXTENSIONS = {".pptx", ".ppt", ".docx", ".xlsx"}


def iter_pdfs():
    """Yield (week, lesson_id, pdf_path) for every PDF in course_materials."""
    for week_dir in sorted(MATERIALS.iterdir()):
        if not week_dir.is_dir():
            continue
        week = week_dir.name
        for pdf in sorted(week_dir.iterdir()):
            if pdf.suffix.lower() in SKIP_EXTENSIONS:
                continue
            if pdf.suffix.lower() != ".pdf":
                continue
            # Derive a clean lesson id from the filename (e.g. "1-3.pdf" → "1-3")
            lesson_id = pdf.stem.split()[0]  # take first token (handles "1-1 开营直播")
            yield week, lesson_id, pdf


def knowledge_path(week: str, lesson_id: str) -> Path:
    return KNOWLEDGE / week / f"{lesson_id}.md"


def code_dir(week: str, lesson_id: str) -> Path | None:
    d = CODE / week / lesson_id
    return d if d.is_dir() else None


def list_code_files(week: str, lesson_id: str) -> list[str]:
    d = code_dir(week, lesson_id)
    if d is None:
        return []
    results = []
    for f in sorted(d.rglob("*")):
        if f.is_file() and f.suffix in {
            ".py", ".ts", ".js", ".md", ".yaml", ".yml",
            ".toml", ".json", ".jinja2", ".mmd", ".txt",
        }:
            results.append(str(f))
    return results


def cmd_list_pending():
    pending = []
    for week, lesson_id, pdf in iter_pdfs():
        kp = knowledge_path(week, lesson_id)
        if not kp.exists():
            cd = code_dir(week, lesson_id)
            pending.append({
                "week": week,
                "lesson": lesson_id,
                "pdf": str(pdf),
                "code_dir": str(cd) if cd else None,
            })
    print(json.dumps(pending, ensure_ascii=False, indent=2))


def cmd_lesson_info(week: str, lesson_id: str):
    pdf = None
    for w, lid, p in iter_pdfs():
        if w == week and lid == lesson_id:
            pdf = str(p)
            break

    info = {
        "week": week,
        "lesson": lesson_id,
        "pdf_path": pdf,
        "code_files": list_code_files(week, lesson_id),
        "knowledge_path": str(knowledge_path(week, lesson_id)),
    }
    print(json.dumps(info, ensure_ascii=False, indent=2))


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)

    cmd = args[0]
    if cmd == "list-pending":
        cmd_list_pending()
    elif cmd == "lesson-info" and len(args) == 3:
        cmd_lesson_info(args[1], args[2])
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
