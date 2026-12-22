# Job Application Assistant

An agent skill (`SKILL.md`) that helps job seekers search for live openings, estimate ATS resume fit, build a targeted study plan, and generate tailored, ATS-friendly resume and cover letter PDFs.

All reasoning and web/job search are handled by the user's AI agent (such as Claude Code, Cursor, or Codex)—no external LLM or search API keys are required.

## What It Does

1. **Collects inputs:** Asks for your resume, target role, and location preference (or a specific job posting URL/description).
2. **Finds live jobs:** Searches for matching roles and shares only direct links verified as live and open.
3. **Estimates ATS fit & gaps:** Scores resume alignment out of 100 using a transparent estimate rubric (**Skills 50 / Experience 30 / Keywords 20**) and lists critical and nice-to-have gaps.
4. **Builds a study plan:** Turns real skill gaps into a practical, time-boxed preparation plan.
5. **Tailors documents & exports PDFs:** Drafts an honest, tailored resume and cover letter without inventing skills or metrics, waits for your explicit approval, and renders clean A4 PDFs.

## Repository Structure

```text
job-application-assistant/
├── SKILL.md                    # Agent workflow instructions and guardrails
├── assets/
│   └── resume_template.html    # ATS-friendly single-column A4 Jinja2 template
├── scripts/
│   └── make_pdf.py             # Converts resume JSON or cover letter HTML to PDF
├── README.md
└── .gitignore
```

## Requirements (for PDF Export)

- Python 3.10+
- `jinja2` and `xhtml2pdf`:

```bash
pip install jinja2 xhtml2pdf
```

No `.env` file or third-party API keys are needed.

## Usage

### As an Agent Skill

Load this folder as a skill in any agent that supports `SKILL.md`, then prompt it with your resume, target role, and location preference (or paste a job posting you already have).

### Running the PDF Generator Directly

- **From resume JSON** (rendered with `assets/resume_template.html`):

```bash
python scripts/make_pdf.py path/to/resume.json path/to/tailored_resume.pdf
```

- **From standalone HTML** (e.g., cover letter):

```bash
python scripts/make_pdf.py path/to/cover_letter.html path/to/cover_letter.pdf
```

## Guardrails

- **Live links only:** Never fabricates job URLs; verifies links before sharing.
- **Estimated ATS score:** Clearly labeled as an estimate rather than a guaranteed ATS output.
- **Strict truthfulness:** Never invents skills, experience, job titles, dates, or metrics.
- **Approval before export:** Always displays full resume and cover letter drafts for user review before creating PDFs.
- **Privacy:** Keeps personal resumes, `.env` files, and generated PDFs out of version control via `.gitignore`.