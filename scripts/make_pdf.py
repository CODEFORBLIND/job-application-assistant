#!/usr/bin/env python3
"""Standalone ResumeRadar document exporter.

Export priority:
1. xhtml2pdf (if installed, or installed after explicit user consent)
2. reportlab (if already installed, matching the single-column A4 layout)
3. Self-contained HTML with A4 print CSS (Python standard library only)

Usage:
    python scripts/make_pdf.py path/to/resume.json path/to/tailored_resume.pdf
    python scripts/make_pdf.py path/to/cover_letter.html path/to/cover_letter.pdf
"""

from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


A4_PRINT_CSS = """
@page {
  size: A4 portrait;
  margin: 15mm;
}

* { box-sizing: border-box; }

body {
  font-family: Helvetica, Arial, sans-serif;
  font-size: 10pt;
  line-height: 1.4;
  color: #111111;
  margin: 0;
  padding: 0;
}

h1 {
  font-size: 17pt;
  font-weight: bold;
  margin: 0 0 3pt 0;
  color: #111111;
}

.contact {
  font-size: 9pt;
  color: #444444;
  margin: 0 0 8pt 0;
}

.header-rule {
  border: 0;
  border-top: 1.2pt solid #333333;
  margin: 0 0 10pt 0;
}

h2 {
  font-size: 11pt;
  font-weight: bold;
  color: #111111;
  margin: 11pt 0 5pt 0;
  padding-bottom: 2pt;
  border-bottom: 0.6pt solid #999999;
  page-break-after: avoid;
  break-after: avoid;
}

p { margin: 0 0 6pt 0; }

.item {
  margin-bottom: 7pt;
  page-break-inside: avoid;
  break-inside: avoid;
}

.item-header {
  font-size: 9.8pt;
  margin: 0 0 2.5pt 0;
}

.skill-line {
  font-size: 9.5pt;
  margin: 0 0 3pt 0;
}

ul {
  margin: 2pt 0 5pt 0;
  padding-left: 15pt;
}

li {
  margin: 0 0 2.5pt 0;
  font-size: 9.5pt;
}

hr {
  border: 0;
  border-top: 0.6pt solid #999999;
  margin: 6pt 0;
}

@media screen {
  html { background: #f3f4f6; }
  body {
    max-width: 210mm;
    min-height: 297mm;
    margin: 12mm auto;
    padding: 15mm;
    background: #ffffff;
    box-shadow: 0 1px 6px rgba(0, 0, 0, 0.12);
  }
}

@media print {
  html { background: #ffffff; }
  body {
    max-width: none;
    min-height: auto;
    margin: 0;
    padding: 0;
    box-shadow: none;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }
}
""".strip()


def _clean(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _join(parts: list[Any], sep: str = " | ") -> str:
    return sep.join(_clean(p) for p in parts if _clean(p))


def _format_dates(entry: dict[str, Any]) -> str:
    direct = _clean(entry.get("dates") or entry.get("date") or entry.get("year") or entry.get("graduation_date"))
    if direct:
        return direct
    start = _clean(entry.get("start_date") or entry.get("start"))
    end = _clean(entry.get("end_date") or entry.get("end"))
    if start and end:
        return f"{start} - {end}"
    return start or end


def _get_bullets(entry: dict[str, Any]) -> list[str]:
    raw = entry.get("bullets") or entry.get("highlights") or entry.get("responsibilities") or []
    if isinstance(raw, str):
        return [raw.strip()] if raw.strip() else []
    if isinstance(raw, list):
        return [_clean(b) for b in raw if _clean(b)]
    return []


def _extract_contact(data: dict[str, Any]) -> str:
    parts: list[str] = []
    contact = data.get("contact")
    keys = ("location", "email", "phone", "linkedin", "github", "website", "portfolio")
    if isinstance(contact, str) and contact.strip():
        parts.append(contact.strip())
    elif isinstance(contact, list):
        parts.extend(_clean(x) for x in contact if _clean(x))
    elif isinstance(contact, dict):
        for k in keys:
            v = _clean(contact.get(k))
            if v:
                parts.append(v)
    for k in keys:
        v = _clean(data.get(k))
        if v and v not in parts:
            parts.append(v)
    return _join(parts)


def _normalize_skills(skills: Any) -> list[tuple[str, list[str]]]:
    rows: list[tuple[str, list[str]]] = []
    if isinstance(skills, dict):
        for cat, vals in skills.items():
            items = [_clean(v) for v in vals if _clean(v)] if isinstance(vals, list) else ([_clean(vals)] if _clean(vals) else [])
            if items:
                rows.append((_clean(cat), items))
    elif isinstance(skills, list):
        flat: list[str] = []
        for entry in skills:
            if isinstance(entry, dict):
                cat = _clean(entry.get("category") or entry.get("name"))
                vals = entry.get("items") or entry.get("skills") or []
                items = [_clean(v) for v in vals if _clean(v)] if isinstance(vals, list) else ([_clean(vals)] if _clean(vals) else [])
                if items:
                    rows.append((cat, items))
            elif _clean(entry):
                flat.append(_clean(entry))
        if flat:
            rows.append(("", flat))
    elif isinstance(skills, str) and skills.strip():
        rows.append(("", [skills.strip()]))
    return rows


def _parse_resume(data: dict[str, Any]) -> dict[str, Any]:
    """Normalize resume JSON into a shared single-column structure for HTML and ReportLab."""
    name = _clean(data.get("name") or data.get("full_name")) or "Resume"
    contact = _extract_contact(data)
    sections: list[tuple[str, str, Any]] = []

    summary = _clean(data.get("summary") or data.get("profile"))
    if summary:
        sections.append(("Summary", "text", summary))

    skill_rows = _normalize_skills(data.get("skills"))
    if skill_rows:
        sections.append(("Skills", "skills", skill_rows))

    # Experience
    exp_items = []
    for entry in data.get("experience") or []:
        if not isinstance(entry, dict):
            continue
        lead = _clean(entry.get("title") or entry.get("role"))
        rest = _join([entry.get("company") or entry.get("organization"), entry.get("location"), _format_dates(entry)])
        desc = _clean(entry.get("description") or entry.get("summary"))
        bullets = _get_bullets(entry)
        if lead or rest or desc or bullets:
            exp_items.append((lead, rest, desc, bullets))
    if exp_items:
        sections.append(("Experience", "entries", exp_items))

    # Projects
    proj_items = []
    for entry in data.get("projects") or []:
        if not isinstance(entry, dict):
            continue
        lead = _clean(entry.get("name") or entry.get("title"))
        tech = entry.get("tech") or entry.get("technologies") or entry.get("stack")
        if isinstance(tech, list):
            tech = ", ".join(_clean(t) for t in tech if _clean(t))
        rest = _join([tech, entry.get("link") or entry.get("url"), _format_dates(entry)])
        desc = _clean(entry.get("description"))
        bullets = _get_bullets(entry)
        if lead or rest or desc or bullets:
            proj_items.append((lead, rest, desc, bullets))
    if proj_items:
        sections.append(("Projects", "entries", proj_items))

    # Education
    edu_items = []
    for entry in data.get("education") or []:
        if not isinstance(entry, dict):
            continue
        lead = _clean(entry.get("degree") or entry.get("program"))
        rest = _join([entry.get("institution") or entry.get("school"), entry.get("location"), _format_dates(entry)])
        desc = _clean(entry.get("details") or entry.get("gpa"))
        bullets = _get_bullets(entry)
        if lead or rest or desc or bullets:
            edu_items.append((lead, rest, desc, bullets))
    if edu_items:
        sections.append(("Education", "entries", edu_items))

    # Certifications
    cert_items: list[tuple[str, str]] = []
    for entry in data.get("certifications") or []:
        if isinstance(entry, str) and entry.strip():
            cert_items.append(("", entry.strip()))
        elif isinstance(entry, dict):
            lead = _clean(entry.get("name") or entry.get("title"))
            rest = _join([entry.get("issuer"), _format_dates(entry)])
            if lead or rest:
                cert_items.append((lead, rest))
    if cert_items:
        sections.append(("Certifications", "bullets_labeled", cert_items))

    # Optional text list sections
    for field, heading in (("languages", "Languages"), ("awards", "Awards")):
        raw = data.get(field)
        if isinstance(raw, list):
            joined = ", ".join(_clean(x) for x in raw if _clean(x))
            if joined:
                sections.append((heading, "text", joined))
        elif isinstance(raw, str) and raw.strip():
            sections.append((heading, "text", raw.strip()))

    return {"name": name, "contact": contact, "sections": sections}


def render_resume_html(data: dict[str, Any]) -> str:
    """Render resume JSON into a self-contained A4 HTML document."""
    esc = html.escape
    parsed = _parse_resume(data)
    parts: list[str] = [f"<h1>{esc(parsed['name'])}</h1>"]
    if parsed["contact"]:
        parts.append(f'<p class="contact">{esc(parsed["contact"])}</p>')
    parts.append('<hr class="header-rule" />')

    for heading, kind, payload in parsed["sections"]:
        parts.append(f"<h2>{esc(heading)}</h2>")
        if kind == "text":
            parts.append(f"<p>{esc(payload)}</p>")
        elif kind == "skills":
            for cat, items in payload:
                joined = esc(", ".join(items))
                if cat:
                    parts.append(f'<p class="skill-line"><strong>{esc(cat)}:</strong> {joined}</p>')
                else:
                    parts.append(f'<p class="skill-line">{joined}</p>')
        elif kind == "entries":
            for lead, rest, desc, bullets in payload:
                hdr = f"<strong>{esc(lead)}</strong>" if lead else ""
                if rest:
                    hdr = f"{hdr} | {esc(rest)}" if hdr else esc(rest)
                block = ['<div class="item">']
                if hdr:
                    block.append(f'<p class="item-header">{hdr}</p>')
                if desc:
                    block.append(f"<p>{esc(desc)}</p>")
                if bullets:
                    block.append("<ul>")
                    block.extend(f"<li>{esc(b)}</li>" for b in bullets)
                    block.append("</ul>")
                block.append("</div>")
                parts.append("\n".join(block))
        elif kind == "bullets_labeled":
            parts.append("<ul>")
            for lead, rest in payload:
                line = f"<strong>{esc(lead)}</strong>" if lead else ""
                if rest:
                    line = f"{line} | {esc(rest)}" if line else esc(rest)
                parts.append(f"<li>{line}</li>")
            parts.append("</ul>")

    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '  <meta charset="utf-8" />\n'
        f"  <title>{esc(parsed['name'])}</title>\n"
        f"  <style>\n{A4_PRINT_CSS}\n  </style>\n"
        "</head>\n"
        "<body>\n"
        + "\n".join(parts)
        + "\n</body>\n</html>\n"
    )


def ensure_self_contained_a4_html(raw_html: str, title: str = "Document") -> str:
    """Ensure an HTML input has UTF-8 charset and A4 @page print CSS."""
    if not re.search(r"<html\b", raw_html, re.IGNORECASE):
        return (
            "<!DOCTYPE html>\n"
            '<html lang="en">\n'
            "<head>\n"
            '  <meta charset="utf-8" />\n'
            f"  <title>{html.escape(title)}</title>\n"
            f"  <style>\n{A4_PRINT_CSS}\n  </style>\n"
            "</head>\n"
            "<body>\n"
            f"{raw_html}\n"
            "</body>\n"
            "</html>\n"
        )

    if "@page" in raw_html:
        return raw_html

    inject = (
        "\n<style>\n"
        "@page { size: A4 portrait; margin: 15mm; }\n"
        "@media print { body { margin: 0; -webkit-print-color-adjust: exact; print-color-adjust: exact; } }\n"
        "</style>\n"
    )
    if re.search(r"</head>", raw_html, re.IGNORECASE):
        return re.sub(r"</head>", inject + "</head>", raw_html, count=1, flags=re.IGNORECASE)
    return inject + raw_html


def _try_import_xhtml2pdf() -> Any | None:
    try:
        from xhtml2pdf import pisa  # type: ignore
        return pisa
    except Exception:
        return None


def _maybe_prompt_install_xhtml2pdf(no_prompt: bool) -> Any | None:
    """Ask the user before installing xhtml2pdf; never install silently."""
    if no_prompt or not sys.stdin.isatty():
        print(
            "[make_pdf] xhtml2pdf is not installed (skipping interactive install prompt; "
            "ask the user before running `pip install xhtml2pdf`)."
        )
        return None

    try:
        answer = input("xhtml2pdf is not installed. Install it now with pip? [y/N]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return None

    if answer not in ("y", "yes"):
        print("[make_pdf] xhtml2pdf install declined; trying fallback exporter.")
        return None

    print("[make_pdf] Installing xhtml2pdf...")
    try:
        proc = subprocess.run([sys.executable, "-m", "pip", "install", "xhtml2pdf"], check=False)
    except Exception as exc:
        print(f"[make_pdf] Could not run pip ({exc}); trying fallback exporter.")
        return None

    if proc.returncode != 0:
        print(f"[make_pdf] pip install xhtml2pdf failed (exit code {proc.returncode}); trying fallback exporter.")
        return None

    pisa = _try_import_xhtml2pdf()
    if pisa is None:
        print("[make_pdf] xhtml2pdf still unavailable after install; trying fallback exporter.")
    return pisa


def _export_with_xhtml2pdf(html_content: str, output_path: Path, no_prompt: bool) -> bool:
    pisa = _try_import_xhtml2pdf()
    if pisa is None:
        pisa = _maybe_prompt_install_xhtml2pdf(no_prompt=no_prompt)
    if pisa is None:
        return False

    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with output_path.open("wb") as pdf_file:
            status = pisa.CreatePDF(html_content, dest=pdf_file, encoding="utf-8")
        err_count = getattr(status, "err", 0)
        if err_count or not output_path.exists() or output_path.stat().st_size == 0:
            output_path.unlink(missing_ok=True)
            print(f"[make_pdf] xhtml2pdf returned {err_count} error(s); trying fallback exporter.")
            return False
        return True
    except Exception as exc:
        output_path.unlink(missing_ok=True)
        print(f"[make_pdf] xhtml2pdf failed ({exc}); trying fallback exporter.")
        return False


class _SimpleHTMLBlockExtractor(HTMLParser):
    """Stdlib HTML-to-block parser for ReportLab fallback on HTML inputs (e.g. cover letters)."""

    BLOCK_TAGS = {"h1", "h2", "h3", "p", "li", "div"}
    SKIP_TAGS = {"style", "script", "head", "title"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[tuple[str, str]] = []
        self._skip_depth = 0
        self._current_tag: str | None = None
        self._buf: list[str] = []

    def _flush(self) -> None:
        if self._current_tag is None:
            return
        content = re.sub(r"\s+", " ", "".join(self._buf)).strip()
        content = content.replace(" <br/> ", "<br/>").replace(" <br/>", "<br/>").replace("<br/> ", "<br/>")
        if content:
            self.blocks.append((self._current_tag, content))
        self._buf = []
        self._current_tag = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return
        if tag == "hr":
            self._flush()
            self.blocks.append(("hr", ""))
        elif tag == "br" and self._current_tag is not None:
            self._buf.append("<br/>")
        elif tag in self.BLOCK_TAGS:
            self._flush()
            cls = dict(attrs).get("class", "") or ""
            self._current_tag = "contact" if (tag == "p" and "contact" in cls) else ("p" if tag == "div" else tag)
        elif tag in ("b", "strong") and self._current_tag is not None:
            self._buf.append("<b>")
        elif tag in ("i", "em") and self._current_tag is not None:
            self._buf.append("<i>")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self.SKIP_TAGS:
            if self._skip_depth > 0:
                self._skip_depth -= 1
            return
        if self._skip_depth > 0:
            return
        if tag in self.BLOCK_TAGS:
            self._flush()
        elif tag in ("b", "strong") and self._current_tag is not None:
            self._buf.append("</b>")
        elif tag in ("i", "em") and self._current_tag is not None:
            self._buf.append("</i>")

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        if self._current_tag is None:
            if not data.strip():
                return
            self._current_tag = "p"
        self._buf.append(html.escape(data))


def _export_with_reportlab(
    output_path: Path,
    resume_data: dict[str, Any] | None = None,
    html_content: str | None = None,
) -> bool:
    """Export single-column A4 PDF using ReportLab if already installed."""
    try:
        from reportlab.lib import colors  # type: ignore
        from reportlab.lib.pagesizes import A4  # type: ignore
        from reportlab.lib.styles import ParagraphStyle  # type: ignore
        from reportlab.lib.units import mm  # type: ignore
        from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer  # type: ignore
    except Exception:
        return False

    esc = html.escape
    dark = colors.HexColor("#111111")
    muted = colors.HexColor("#444444")
    rule_dark = colors.HexColor("#333333")
    rule_light = colors.HexColor("#999999")

    styles = {
        "name": ParagraphStyle("RRName", fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=dark, spaceAfter=2),
        "contact": ParagraphStyle("RRContact", fontName="Helvetica", fontSize=9, leading=12, textColor=muted, spaceAfter=6),
        "section": ParagraphStyle("RRSection", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=dark, spaceBefore=10, spaceAfter=2, keepWithNext=True),
        "item_header": ParagraphStyle("RRItemHeader", fontName="Helvetica", fontSize=9.8, leading=13.5, textColor=dark, spaceBefore=4, spaceAfter=2, keepWithNext=True),
        "body": ParagraphStyle("RRBody", fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=dark, spaceAfter=4),
        "skill": ParagraphStyle("RRSkill", fontName="Helvetica", fontSize=9.5, leading=13.2, textColor=dark, spaceAfter=2.5),
        "bullet": ParagraphStyle("RRBullet", fontName="Helvetica", fontSize=9.5, leading=13.2, textColor=dark, leftIndent=12, bulletIndent=4, spaceAfter=2.2),
    }

    story: list[Any] = []

    if resume_data is not None:
        parsed = _parse_resume(resume_data)
        story.append(Paragraph(esc(parsed["name"]), styles["name"]))
        if parsed["contact"]:
            story.append(Paragraph(esc(parsed["contact"]), styles["contact"]))
        story.append(HRFlowable(width="100%", thickness=1.2, color=rule_dark, spaceBefore=0, spaceAfter=6))

        for heading, kind, payload in parsed["sections"]:
            story.append(Paragraph(esc(heading), styles["section"]))
            story.append(HRFlowable(width="100%", thickness=0.6, color=rule_light, spaceBefore=0, spaceAfter=5))
            if kind == "text":
                story.append(Paragraph(esc(payload), styles["body"]))
            elif kind == "skills":
                for cat, items in payload:
                    joined = esc(", ".join(items))
                    line = f"<b>{esc(cat)}:</b> {joined}" if cat else joined
                    story.append(Paragraph(line, styles["skill"]))
            elif kind == "entries":
                for lead, rest, desc, bullets in payload:
                    hdr = f"<b>{esc(lead)}</b>" if lead else ""
                    if rest:
                        hdr = f"{hdr} | {esc(rest)}" if hdr else esc(rest)
                    if hdr:
                        story.append(Paragraph(hdr, styles["item_header"]))
                    if desc:
                        story.append(Paragraph(esc(desc), styles["body"]))
                    for b in bullets:
                        story.append(Paragraph(esc(b), styles["bullet"], bulletText="\u2022"))
                    story.append(Spacer(1, 2))
            elif kind == "bullets_labeled":
                for lead, rest in payload:
                    line = f"<b>{esc(lead)}</b>" if lead else ""
                    if rest:
                        line = f"{line} | {esc(rest)}" if line else esc(rest)
                    story.append(Paragraph(line, styles["bullet"], bulletText="\u2022"))
    elif html_content is not None:
        parser = _SimpleHTMLBlockExtractor()
        parser.feed(html_content)
        parser._flush()
        for tag, text in parser.blocks:
            if tag == "hr":
                story.append(HRFlowable(width="100%", thickness=0.7, color=rule_light, spaceBefore=3, spaceAfter=6))
            elif tag == "h1":
                story.append(Paragraph(text, styles["name"]))
            elif tag in ("h2", "h3"):
                story.append(Paragraph(text, styles["section"]))
                story.append(HRFlowable(width="100%", thickness=0.6, color=rule_light, spaceBefore=0, spaceAfter=5))
            elif tag == "contact":
                story.append(Paragraph(text, styles["contact"]))
            elif tag == "li":
                story.append(Paragraph(text, styles["bullet"], bulletText="\u2022"))
            else:
                story.append(Paragraph(text, styles["body"]))
                story.append(Spacer(1, 2))
    else:
        return False

    if not story:
        return False

    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            leftMargin=15 * mm,
            rightMargin=15 * mm,
            topMargin=15 * mm,
            bottomMargin=15 * mm,
        )
        doc.build(story)
        return output_path.exists() and output_path.stat().st_size > 0
    except Exception as exc:
        output_path.unlink(missing_ok=True)
        print(f"[make_pdf] reportlab failed ({exc}); falling back to HTML.")
        return False


def _save_html_fallback(html_content: str, requested_output: Path) -> Path:
    """Save self-contained A4 HTML using Python standard library only."""
    html_path = (
        requested_output.with_suffix(".html")
        if requested_output.suffix.lower() == ".pdf"
        else requested_output
    )
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(html_content, encoding="utf-8")
    return html_path


def export_document(
    input_path: Path,
    output_path: Path,
    no_prompt: bool = False,
) -> tuple[str, Path]:
    """Export resume JSON or HTML to PDF, falling back to ReportLab or A4 HTML."""
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    suffix = input_path.suffix.lower()
    resume_data: dict[str, Any] | None = None

    if suffix == ".json":
        resume_data = json.loads(input_path.read_text(encoding="utf-8"))
        if not isinstance(resume_data, dict):
            raise ValueError("Resume JSON root must be an object.")
        html_content = render_resume_html(resume_data)
    elif suffix in (".html", ".htm"):
        raw_html = input_path.read_text(encoding="utf-8")
        html_content = ensure_self_contained_a4_html(raw_html, title=input_path.stem)
    else:
        raise ValueError(f"Unsupported input format '{suffix}'. Use .json or .html.")

    # 1. Try xhtml2pdf (asks user before installing in interactive runs)
    if _export_with_xhtml2pdf(html_content, output_path, no_prompt=no_prompt):
        print(f"[make_pdf] Method used: xhtml2pdf -> {output_path}")
        return "xhtml2pdf", output_path

    # 2. Fallback to reportlab if already installed
    if _export_with_reportlab(output_path, resume_data=resume_data, html_content=html_content):
        print(f"[make_pdf] Method used: reportlab -> {output_path}")
        return "reportlab", output_path

    # 3. Final fallback: self-contained A4 HTML (standard library only)
    html_path = _save_html_fallback(html_content, output_path)
    print(f"[make_pdf] Method used: html-fallback -> {html_path}")
    print(
        "Neither xhtml2pdf nor reportlab is available. Saved a self-contained A4 HTML file.\n"
        f"Open {html_path} in your browser and use Print > Save as PDF (Paper size: A4, Margins: Default/None)."
    )
    return "html-fallback", html_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export ResumeRadar JSON or HTML into an A4 PDF (with ReportLab and HTML fallbacks)."
    )
    parser.add_argument("input_path", type=Path, help="Path to resume .json or cover letter .html file")
    parser.add_argument("output_path", type=Path, help="Destination .pdf path (writes .html on fallback)")
    parser.add_argument(
        "--no-prompt",
        action="store_true",
        help="Do not prompt interactively to install xhtml2pdf (recommended for agent/script runs)",
    )
    args = parser.parse_args(argv)

    try:
        export_document(args.input_path, args.output_path, no_prompt=args.no_prompt)
        return 0
    except Exception as exc:
        print(f"[make_pdf] Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())