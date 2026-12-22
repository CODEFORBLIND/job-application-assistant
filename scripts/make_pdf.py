"""Render a resume JSON or standalone HTML file into an ATS-friendly PDF."""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any

try:
    from xhtml2pdf import pisa
except ImportError as exc:
    sys.stderr.write(
        f"Missing dependency: {exc.name}. Install with: pip install xhtml2pdf\n"
    )
    sys.exit(1)

EMBEDDED_CSS = """
    @page {
      size: a4 portrait;
      margin: 15mm;
    }

    body {
      font-family: Helvetica, Arial, sans-serif;
      font-size: 10.5pt;
      line-height: 1.38;
      color: #111111;
      margin: 0;
      padding: 0;
    }

    .header {
      margin: 0;
      padding: 0;
    }

    h1 {
      font-size: 19pt;
      font-weight: bold;
      line-height: 1.2;
      margin: 0 0 3pt 0;
      padding: 0;
      color: #111111;
    }

    .contact {
      font-size: 10.5pt;
      margin: 0;
      padding: 0;
      color: #333333;
    }

    .header-divider {
      border-bottom: 1pt solid #222222;
      padding-bottom: 6pt;
      margin-bottom: 0;
    }

    h2 {
      font-size: 12pt;
      font-weight: bold;
      text-transform: uppercase;
      letter-spacing: 0.4pt;
      color: #111111;
      border-bottom: 0.75pt solid #888888;
      margin: 12pt 0 5pt 0;
      padding: 0 0 2pt 0;
      page-break-after: avoid;
      -pdf-keep-with-next: true;
    }

    p {
      margin: 0 0 5pt 0;
      padding: 0;
    }

    .summary-text {
      margin: 0;
      padding: 0;
    }

    .entry {
      margin: 0 0 8pt 0;
      padding: 0;
      page-break-inside: avoid;
    }

    .entry-header {
      margin: 0 0 2.5pt 0;
      padding: 0;
      page-break-after: avoid;
      -pdf-keep-with-next: true;
    }

    .entry-title {
      font-weight: bold;
      color: #111111;
    }

    .entry-details {
      margin: 0;
      padding: 0;
      color: #222222;
    }

    .skills-line {
      margin: 0 0 3pt 0;
      padding: 0;
    }

    .skills-label {
      font-weight: bold;
      color: #111111;
    }

    ul {
      margin: 2pt 0 0 0;
      padding-left: 14pt;
    }

    li {
      margin: 0 0 2.5pt 0;
      padding: 0;
    }

    .last-item {
      margin-bottom: 0;
    }
"""


def _clean_text(value: Any) -> str:
    if not value:
        return ""
    return str(value).strip()


def _clean_list(values: Any) -> list[str]:
    if not values:
        return []
    result: list[str] = []
    for item in values:
        text = _clean_text(item)
        if text:
            result.append(text)
    return result


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


def _format_header(parts: list[str], extra_class: str = "") -> str:
    class_attr = f"entry-header{extra_class}"
    title = _esc(parts[0])
    rest = ""
    if len(parts) > 1:
        rest = " | " + " | ".join(_esc(part) for part in parts[1:])
    return f'<p class="{class_attr}"><span class="entry-title">{title}</span>{rest}</p>'


def _format_bullets(bullets: list[str]) -> str:
    items: list[str] = []
    last_idx = len(bullets) - 1
    for idx, bullet in enumerate(bullets):
        cls = ' class="last-item"' if idx == last_idx else ""
        items.append(f"      <li{cls}>{_esc(bullet)}</li>")
    return "    <ul>\n" + "\n".join(items) + "\n    </ul>"


def render_resume_html(data: dict[str, Any]) -> str:
    full_name = _clean_text(data.get("full_name"))
    page_title = full_name if full_name else "Resume"
    links = data.get("links") if isinstance(data.get("links"), list) else []
    contact_parts = _clean_list(
        [data.get("location"), data.get("email"), data.get("phone"), *links]
    )

    sections: list[str] = []

    if full_name or contact_parts:
        header_lines = ['  <div class="header">']
        if full_name:
            h1_cls = ' class="header-divider"' if not contact_parts else ""
            header_lines.append(f"    <h1{h1_cls}>{_esc(full_name)}</h1>")
        if contact_parts:
            joined = " | ".join(_esc(part) for part in contact_parts)
            header_lines.append(f'    <p class="contact header-divider">{joined}</p>')
        header_lines.append("  </div>")
        sections.append("\n".join(header_lines))

    summary = _clean_text(data.get("summary"))
    if summary:
        sections.append(
            f'  <h2>Summary</h2>\n  <p class="summary-text">{_esc(summary)}</p>'
        )

    skill_rows: list[tuple[str, list[str]]] = []
    for group in data.get("skills") or []:
        if not isinstance(group, dict):
            continue
        clean_items = _clean_list(group.get("items"))
        if clean_items:
            skill_rows.append((_clean_text(group.get("category")), clean_items))
    if skill_rows:
        skill_lines = ["  <h2>Skills</h2>"]
        last_idx = len(skill_rows) - 1
        for idx, (category, items) in enumerate(skill_rows):
            cls = " last-item" if idx == last_idx else ""
            label = f'<span class="skills-label">{_esc(category)}:</span> ' if category else ""
            joined_items = ", ".join(_esc(item) for item in items)
            skill_lines.append(f'  <p class="skills-line{cls}">{label}{joined_items}</p>')
        sections.append("\n".join(skill_lines))

    exp_entries: list[tuple[list[str], list[str]]] = []
    for exp in data.get("experience") or []:
        if not isinstance(exp, dict):
            continue
        date_range = " - ".join(_clean_list([exp.get("start_date"), exp.get("end_date")]))
        header_parts = _clean_list(
            [exp.get("title"), exp.get("company"), exp.get("location"), date_range]
        )
        clean_bullets = _clean_list(exp.get("bullets"))
        if header_parts or clean_bullets:
            exp_entries.append((header_parts, clean_bullets))
    if exp_entries:
        exp_lines = ["  <h2>Experience</h2>"]
        last_idx = len(exp_entries) - 1
        for idx, (header_parts, bullets) in enumerate(exp_entries):
            cls = " last-item" if idx == last_idx else ""
            exp_lines.append(f'  <div class="entry{cls}">')
            if header_parts:
                header_extra = " last-item" if not bullets else ""
                exp_lines.append("    " + _format_header(header_parts, header_extra))
            if bullets:
                exp_lines.append(_format_bullets(bullets))
            exp_lines.append("  </div>")
        sections.append("\n".join(exp_lines))

    proj_entries: list[tuple[list[str], list[str]]] = []
    for proj in data.get("projects") or []:
        if not isinstance(proj, dict):
            continue
        header_parts = _clean_list(
            [proj.get("name"), proj.get("stack"), proj.get("date"), proj.get("link")]
        )
        clean_bullets = _clean_list(proj.get("bullets"))
        if header_parts or clean_bullets:
            proj_entries.append((header_parts, clean_bullets))
    if proj_entries:
        proj_lines = ["  <h2>Projects</h2>"]
        last_idx = len(proj_entries) - 1
        for idx, (header_parts, bullets) in enumerate(proj_entries):
            cls = " last-item" if idx == last_idx else ""
            proj_lines.append(f'  <div class="entry{cls}">')
            if header_parts:
                header_extra = " last-item" if not bullets else ""
                proj_lines.append("    " + _format_header(header_parts, header_extra))
            if bullets:
                proj_lines.append(_format_bullets(bullets))
            proj_lines.append("  </div>")
        sections.append("\n".join(proj_lines))

    edu_entries: list[tuple[list[str], str]] = []
    for edu in data.get("education") or []:
        if not isinstance(edu, dict):
            continue
        header_parts = _clean_list(
            [edu.get("degree"), edu.get("institution"), edu.get("location"), edu.get("date")]
        )
        clean_details = _clean_text(edu.get("details"))
        if header_parts or clean_details:
            edu_entries.append((header_parts, clean_details))
    if edu_entries:
        edu_lines = ["  <h2>Education</h2>"]
        last_idx = len(edu_entries) - 1
        for idx, (header_parts, details) in enumerate(edu_entries):
            cls = " last-item" if idx == last_idx else ""
            edu_lines.append(f'  <div class="entry{cls}">')
            if header_parts:
                header_extra = " last-item" if not details else ""
                edu_lines.append("    " + _format_header(header_parts, header_extra))
            if details:
                edu_lines.append(f'    <p class="entry-details">{_esc(details)}</p>')
            edu_lines.append("  </div>")
        sections.append("\n".join(edu_lines))

    cert_entries: list[list[str]] = []
    for cert in data.get("certifications") or []:
        if not isinstance(cert, dict):
            continue
        header_parts = _clean_list([cert.get("name"), cert.get("issuer"), cert.get("date")])
        if header_parts:
            cert_entries.append(header_parts)
    if cert_entries:
        cert_lines = ["  <h2>Certifications</h2>"]
        last_idx = len(cert_entries) - 1
        for idx, header_parts in enumerate(cert_entries):
            extra = " last-item" if idx == last_idx else ""
            cert_lines.append("  " + _format_header(header_parts, extra))
        sections.append("\n".join(cert_lines))

    body_html = "\n\n".join(sections)
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '  <meta charset="UTF-8" />\n'
        f"  <title>{_esc(page_title)}</title>\n"
        f"  <style>{EMBEDDED_CSS}  </style>\n"
        "</head>\n"
        "<body>\n"
        f"{body_html}\n"
        "</body>\n"
        "</html>\n"
    )


def render_html_from_json(json_path: Path) -> str:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Resume JSON root must be an object.")
    return render_resume_html(data)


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
    args = parser.parse_args()

    if not args.input_path.exists():
        sys.stderr.write(f"Input file not found: {args.input_path}\n")
        sys.exit(1)

    suffix = args.input_path.suffix.lower()
    if suffix == ".json":
        html_content = render_html_from_json(args.input_path)
    elif suffix in {".html", ".htm"}:
        html_content = args.input_path.read_text(encoding="utf-8")
    else:
        sys.stderr.write("Unsupported input format. Provide a .json or .html file.\n")
        sys.exit(1)

    html_to_pdf(html_content, args.output_pdf)
    print(f"PDF created: {args.output_pdf}")


if __name__ == "__main__":
    main()