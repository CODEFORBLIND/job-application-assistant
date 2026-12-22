# Job Application Assistant

An agent skill (`SKILL.md`) that helps job seekers search for live openings, estimate ATS resume fit, build a targeted study plan, and generate tailored, ATS-friendly resume and cover letter PDFs.

All reasoning and web/job search are handled by the user's AI agent (such as Claude Code, Cursor, or Codex)-no external LLM or search API keys are required.

## What It Does

1. **Collects inputs:** Asks for your resume, target role, and location preference (or a specific job posting URL/description).
2. **Finds live jobs:** Prioritizes direct ATS and employer career pages, drops dead links instead of substituting stale copies, and labels cached pages honestly.
3. **Estimates ATS fit & gaps:** Scores resume alignment out of 100 using a transparent estimate rubric (**Skills 50 / Experience 30 / Keywords 20**) and lists critical and nice-to-have gaps.
4. **Builds a study plan:** Turns real skill gaps into a practical, time-boxed preparation plan.
5. **Tailors documents & exports PDFs:** Drafts a submission-ready resume and cover letter without inventing skills or metrics, waits for your explicit approval, and renders clean A4 PDFs.

## Package Structure

```text
job-application-assistant/
├── SKILL.md            # Agent workflow instructions, requirements, and guardrails
├── scripts/
│   └── make_pdf.py     # Standalone PDF renderer (HTML resume template embedded)
└── README.md
```

## Requirements (for PDF Export)

- Python 3.10+
- `xhtml2pdf` (your agent will ask before installing it if missing):

```bash
pip install xhtml2pdf
```

No `.env` file or third-party API keys are needed.

## Usage

### As an Agent Skill

Load this folder as a skill in any agent that supports `SKILL.md`, then prompt it with your resume, target role, and location preference (or paste a job posting you already have).

### Running the PDF Generator Directly

`scripts/make_pdf.py` is standalone-it embeds the single-column A4 resume HTML template and reads no other files from the package.

- **From resume JSON:**

```bash
python scripts/make_pdf.py path/to/resume.json path/to/tailored_resume.pdf
```

- **From standalone HTML** (e.g., cover letter):

```bash
python scripts/make_pdf.py path/to/cover_letter.html path/to/cover_letter.pdf
```

## Guardrails

- **Live links only:** Never fabricates job URLs; verifies direct links before sharing and labels stored/cached copies honestly.
- **Estimated ATS score:** Clearly labeled as an estimate rather than a guaranteed ATS output.
- **Strict truthfulness:** Never invents skills, experience, job titles, dates, or metrics, and keeps drafts free of bracketed placeholders.
- **Approval before export:** Always displays full resume and cover letter drafts for user review before creating PDFs.
- **Consent before installs:** Asks the user before installing `xhtml2pdf`.
- **Privacy:** Keeps personal resumes, `.env` files, and generated PDFs out of version control via `.gitignore`.