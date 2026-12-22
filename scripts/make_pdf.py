"""Render a resume JSON (via Jinja2) or an HTML file into an ATS-friendly PDF."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    from xhtml2pdf import pisa
except ImportError as exc:
    sys.stderr.write(
        f"Missing dependency: {exc.name}. Install with: pip install jinja2 xhtml2pdf\n"
    )
    sys.exit(1)

DEFAULT_TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "resume_template.html"


def render_html_from_json(json_path: Path, template_path: Path) -> str:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    env = Environment(
        loader=FileSystemLoader(str(template_path.parent)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template(template_path.name)
    return template.render(**data)


def html_to_pdf(html_content: str, output_pdf: Path) -> None:
    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    with output_pdf.open("wb") as pdf_file:
        result = pisa.CreatePDF(src=html_content, dest=pdf_file, encoding="utf-8")
    if result.err:
        raise RuntimeError(f"PDF generation failed with {result.err} error(s).")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert a resume JSON or HTML file into a PDF."
    )
    parser.add_argument("input_path", type=Path, help="Path to input .json or .html file")
    parser.add_argument("output_pdf", type=Path, help="Path to output .pdf file")
    parser.add_argument(
        "--template",
        type=Path,
        default=DEFAULT_TEMPLATE,
        help="Path to Jinja2 HTML template (used when input is .json)",
    )
    args = parser.parse_args()

    if not args.input_path.exists():
        sys.stderr.write(f"Input file not found: {args.input_path}\n")
        sys.exit(1)

    suffix = args.input_path.suffix.lower()
    if suffix == ".json":
        if not args.template.exists():
            sys.stderr.write(f"Template not found: {args.template}\n")
            sys.exit(1)
        html_content = render_html_from_json(args.input_path, args.template)
    elif suffix in {".html", ".htm"}:
        html_content = args.input_path.read_text(encoding="utf-8")
    else:
        sys.stderr.write("Unsupported input format. Provide a .json or .html file.\n")
        sys.exit(1)

    html_to_pdf(html_content, args.output_pdf)
    print(f"PDF created: {args.output_pdf}")


if __name__ == "__main__":
    main()