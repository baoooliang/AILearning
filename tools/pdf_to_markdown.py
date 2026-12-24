"""
Convert a PDF file to Markdown using pymupdf4llm.

Usage:
    python tools/pdf_to_markdown.py <input.pdf> [output.md]

If output path is omitted, prints Markdown to stdout.
"""
import sys
from pathlib import Path


def pdf_to_markdown(pdf_path: str) -> str:
    import pymupdf4llm
    return pymupdf4llm.to_markdown(pdf_path)


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    pdf_path = sys.argv[1]
    if not Path(pdf_path).exists():
        print(f"Error: file not found: {pdf_path}", file=sys.stderr)
        sys.exit(1)

    md = pdf_to_markdown(pdf_path)

    if len(sys.argv) >= 3:
        out_path = sys.argv[2]
        Path(out_path).write_text(md, encoding="utf-8")
        print(f"Written to {out_path}")
    else:
        print(md)


if __name__ == "__main__":
    main()
