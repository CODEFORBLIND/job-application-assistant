#!/usr/bin/env python3
"""Simulation tests for scripts/make_pdf.py fallback tiers (standard library only).

Run from repo root:
    python -m unittest test_make_pdf.py -v
"""

from __future__ import annotations

import builtins
import io
import json
import subprocess
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR if SCRIPTS_DIR.exists() else REPO_ROOT))
import make_pdf  # noqa: E402


SAMPLE_RESUME = {
    "name": "Morgan Lee",
    "location": "Toronto, ON",
    "email": "morgan.lee@example.com",
    "summary": "Operations supervisor focused on inventory accuracy & QA (<2% variance).",
    "skills": {
        "Operations": ["Scheduling", "Vendor Coordination", "Inventory Tracking"],
        "Tools": ["Excel", "Google Sheets", "Asana", "Zendesk"],
    },
    "experience": [
        {
            "title": "Store Operations Supervisor",
            "company": "Harborview Home Goods",
            "dates": "Mar 2023 - Present",
            "bullets": [
                "Coordinated weekly shifts for 18 associates & reduced stockout discrepancies.",
                "Trained new hires on POS workflows, returns handling, and escalation policies.",
            ],
        }
    ],
    "education": [
        {
            "degree": "Diploma in Business Administration",
            "institution": "Central Community College",
            "dates": "2020",
        }
    ],
    "certifications": [],
}

SAMPLE_COVER_LETTER_HTML = """<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>Cover Letter</title></head>
<body>
  <h1>Morgan Lee</h1>
  <p class="contact">Toronto, ON | morgan.lee@example.com</p>
  <hr />
  <p>Dear Hiring Team,</p>
  <p>I am applying for the Operations Coordinator role at Harbor Logistics &amp; Supply.</p>
  <p>Sincerely,<br/>Morgan Lee</p>
</body>
</html>
"""


def _block_imports(*blocked_prefixes: str):
    """Context manager simulating missing third-party libraries."""
    real_import = builtins.__import__

    def guarded_import(name, globals=None, locals=None, fromlist=(), level=0):
        for prefix in blocked_prefixes:
            if name == prefix or name.startswith(prefix + "."):
                raise ModuleNotFoundError(f"Simulated missing module: {name}", name=name)
        return real_import(name, globals, locals, fromlist, level)

    to_remove = [
        mod
        for mod in list(sys.modules)
        if any(mod == p or mod.startswith(p + ".") for p in blocked_prefixes)
    ]

    class _Blocker:
        def __enter__(self):
            self._saved = {m: sys.modules.pop(m) for m in to_remove if m in sys.modules}
            self._patch = mock.patch("builtins.__import__", side_effect=guarded_import)
            self._patch.start()
            return self

        def __exit__(self, exc_type, exc, tb):
            self._patch.stop()
            sys.modules.update(self._saved)

    return _Blocker()


def _make_fake_xhtml2pdf(err: int = 0):
    """Fake xhtml2pdf.pisa module to test Tier 1 without requiring xhtml2pdf installed."""
    pkg = types.ModuleType("xhtml2pdf")
    pisa = types.ModuleType("xhtml2pdf.pisa")

    class _Status:
        pass

    def create_pdf(src, dest=None, encoding="utf-8"):
        st = _Status()
        st.err = err
        if err == 0 and dest is not None:
            dest.write(b"%PDF-1.4\n% Fake xhtml2pdf output\n%%EOF\n")
        return st

    pisa.CreatePDF = create_pdf
    pkg.pisa = pisa
    return {"xhtml2pdf": pkg, "xhtml2pdf.pisa": pisa}


class TestMakePdfFallbacks(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.resume_json = self.tmp / "resume.json"
        self.resume_json.write_text(json.dumps(SAMPLE_RESUME), encoding="utf-8")
        self.cover_html = self.tmp / "cover_letter.html"
        self.cover_html.write_text(SAMPLE_COVER_LETTER_HTML, encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_1_xhtml2pdf_used_when_available(self) -> None:
        out_pdf = self.tmp / "out_xhtml.pdf"
        buf = io.StringIO()
        with mock.patch.dict(sys.modules, _make_fake_xhtml2pdf(err=0)):
            with redirect_stdout(buf):
                method, final_path = make_pdf.export_document(self.resume_json, out_pdf, no_prompt=True)
        self.assertEqual(method, "xhtml2pdf")
        self.assertEqual(final_path, out_pdf)
        self.assertTrue(out_pdf.read_bytes().startswith(b"%PDF-"))
        self.assertIn("Method used: xhtml2pdf", buf.getvalue())

    def test_2_missing_xhtml2pdf_prompts_and_respects_no(self) -> None:
        out_pdf = self.tmp / "out_declined.pdf"
        buf = io.StringIO()
        with _block_imports("xhtml2pdf", "reportlab"):
            with mock.patch.object(sys.stdin, "isatty", return_value=True), \
                 mock.patch("builtins.input", return_value="n") as mock_input, \
                 mock.patch("subprocess.run") as mock_run, \
                 redirect_stdout(buf):
                method, final_path = make_pdf.export_document(self.resume_json, out_pdf, no_prompt=False)
        mock_input.assert_called_once()
        mock_run.assert_not_called()
        self.assertEqual(method, "html-fallback")
        self.assertEqual(final_path, out_pdf.with_suffix(".html"))

    def test_3_missing_xhtml2pdf_failed_install_uses_reportlab(self) -> None:
        try:
            import reportlab  # noqa: F401
        except ImportError:
            self.skipTest("reportlab is not installed in this environment")

        out_resume = self.tmp / "out_rl_resume.pdf"
        out_cover = self.tmp / "out_rl_cover.pdf"
        buf = io.StringIO()
        failed_pip = types.SimpleNamespace(returncode=1)
        with _block_imports("xhtml2pdf"):
            with mock.patch.object(sys.stdin, "isatty", return_value=True), \
                 mock.patch("builtins.input", return_value="y"), \
                 mock.patch("subprocess.run", return_value=failed_pip) as mock_run, \
                 redirect_stdout(buf):
                m1, p1 = make_pdf.export_document(self.resume_json, out_resume, no_prompt=False)
                m2, p2 = make_pdf.export_document(self.cover_html, out_cover, no_prompt=True)

        mock_run.assert_called_once()
        self.assertEqual(m1, "reportlab")
        self.assertEqual(p1, out_resume)
        self.assertTrue(out_resume.read_bytes().startswith(b"%PDF-"))
        self.assertEqual(m2, "reportlab")
        self.assertEqual(p2, out_cover)
        self.assertTrue(out_cover.read_bytes().startswith(b"%PDF-"))
        self.assertIn("Method used: reportlab", buf.getvalue())

    def test_4_xhtml2pdf_runtime_error_falls_back_cleanly(self) -> None:
        out_pdf = self.tmp / "out_runtime_err.pdf"
        buf = io.StringIO()
        with _block_imports("reportlab"), mock.patch.dict(sys.modules, _make_fake_xhtml2pdf(err=1)):
            with redirect_stdout(buf):
                method, final_path = make_pdf.export_document(self.resume_json, out_pdf, no_prompt=True)
        self.assertEqual(method, "html-fallback")
        self.assertFalse(out_pdf.exists())
        self.assertTrue(final_path.exists())
        self.assertIn("Method used: html-fallback", buf.getvalue())

    def test_5_both_missing_saves_self_contained_a4_html(self) -> None:
        out_resume = self.tmp / "tailored_resume.pdf"
        out_cover = self.tmp / "cover_letter.pdf"
        buf = io.StringIO()
        with _block_imports("xhtml2pdf", "reportlab"):
            with redirect_stdout(buf):
                m1, p1 = make_pdf.export_document(self.resume_json, out_resume, no_prompt=True)
                m2, p2 = make_pdf.export_document(self.cover_html, out_cover, no_prompt=True)

        self.assertEqual(m1, "html-fallback")
        self.assertEqual(p1, out_resume.with_suffix(".html"))
        self.assertFalse(out_resume.exists())
        resume_html = p1.read_text(encoding="utf-8")
        self.assertIn("@page", resume_html)
        self.assertIn("size: A4 portrait", resume_html)
        self.assertIn("@media print", resume_html)
        self.assertIn("Morgan Lee", resume_html)
        self.assertNotIn("<h2>Certifications</h2>", resume_html)

        self.assertEqual(m2, "html-fallback")
        self.assertEqual(p2, out_cover.with_suffix(".html"))
        cover_out_html = p2.read_text(encoding="utf-8")
        self.assertIn("@page", cover_out_html)
        self.assertIn("Harbor Logistics", cover_out_html)

        out = buf.getvalue()
        self.assertIn("Method used: html-fallback", out)
        self.assertIn("Print > Save as PDF", out)

    def test_6_fresh_subprocess_never_crashes_at_startup(self) -> None:
        out_pdf = self.tmp / "subproc.pdf"
        runner = (
            "import builtins, sys, runpy\n"
            "real_import = builtins.__import__\n"
            "def block(name, *a, **kw):\n"
            "    if name.split('.')[0] in ('xhtml2pdf', 'reportlab'):\n"
            "        raise ModuleNotFoundError(name)\n"
            "    return real_import(name, *a, **kw)\n"
            "builtins.__import__ = block\n"
            f"sys.argv = [{str(Path(make_pdf.__file__))!r}, {str(self.resume_json)!r}, {str(out_pdf)!r}, '--no-prompt']\n"
            f"runpy.run_path({str(Path(make_pdf.__file__))!r}, run_name='__main__')\n"
        )
        proc = subprocess.run([sys.executable, "-c", runner], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, msg=f"stderr:\n{proc.stderr}")
        self.assertIn("Method used: html-fallback", proc.stdout)
        self.assertIn("Print > Save as PDF", proc.stdout)
        self.assertTrue(out_pdf.with_suffix(".html").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)