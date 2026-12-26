<p align="center">
  <img src="assets/banner.png" alt="ResumeRadar: Spot Gaps Before Recruiters Do" width="100%" />
</p>

<h1 align="center">ResumeRadar: Spot Gaps Before Recruiters Do</h1>

<p align="center">
  An agent skill (<code>SKILL.md</code>) that finds live openings, estimates ATS resume fit, builds a targeted study plan, and exports tailored PDFs—without inventing skills or metrics.
</p>

<p align="center">
  <a href="https://www.agensi.io/skills/resumeradar-spot-gaps-before-recruiters-do"><img src="https://img.shields.io/badge/Agensi-Get_Skill-22C55E" alt="Get ResumeRadar on Agensi" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT" /></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/PDF_Export-xhtml2pdf-64748B" alt="PDF Export: xhtml2pdf" />
  <img src="https://img.shields.io/badge/API_Keys-None_Required-0EA5E9" alt="No API Keys Required" />
</p>

<p align="center">
  <strong>Works with:</strong> Claude (tested) · Any agent supporting <code>SKILL.md</code>
</p>

---

## Installation

### Option 1: Agensi (via MCP)

Get it from the [ResumeRadar listing on Agensi](https://www.agensi.io/skills/resumeradar-spot-gaps-before-recruiters-do).

Connect your agent to Agensi's MCP server (`https://mcp.agensi.io/mcp/auth`):

- **Claude (web, desktop, mobile):** Open `https://agensi.io/mcp`, click **Add to Claude → Continue → Connect**, sign in to Agensi, and click **Allow** (or in Claude: **Settings → Connectors → Add custom connector** and paste the URL above).
- **Claude Code:**
  ```bash
  claude mcp add --transport http agensi https://mcp.agensi.io/mcp/auth
  ```
  Then run `/mcp` and select **Authenticate**.

Once connected, ask your agent:

```text
Use my Agensi skill "ResumeRadar: Spot Gaps Before Recruiters Do"
```

*Agensi serves the latest live version on demand via MCP and allows one connected agent app per account at a time.*

### Option 2: Claude.ai (ZIP Upload)

1. Download the clean skill package **`job-application-assistant.zip`** from the [https://github.com/CODEFORBLIND/resume-radar/releases](https://github.com/CODEFORBLIND/resume-radar/releases) page *(avoid GitHub's **Code → Download ZIP** button—it renames the root folder to `job-application-assistant-main/`, which breaks folder-name matching)*.
2. Make sure code execution is enabled: **Settings → Capabilities** → toggle on **Code execution and file creation** (labeled **Create and edit files** in the updated Settings layout).
3. Upload the ZIP:
   - Click **Plugins** in the sidebar (or visit `https://claude.ai/plugins`) → **Add → Upload plugin**, and select `job-application-assistant.zip`. It will appear under **Your plugins**.
   - *(If your sidebar still shows **Customize**, go to **Customize → Skills → + → + Create skill → Upload a skill**.)*

*Tip: Skills enabled on Claude.ai also sync one-way into **Claude Code v2.1.273+** when signed in with the same Claude account (check with `/skills`).*

### Option 3: Claude Code (Local Install)

Install for **all projects** (personal skill directory):

- **macOS / Linux / Git Bash:**
  ```bash
  mkdir -p ~/.claude/skills
  git clone https://github.com/CODEFORBLIND/resume-radar.git ~/.claude/skills/job-application-assistant
  ```

- **Windows (PowerShell):**
  ```powershell
  New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.claude\skills" | Out-Null
  git clone https://github.com/CODEFORBLIND/resume-radar.git "$env:USERPROFILE\.claude\skills\job-application-assistant"
  ```

*(For a single project instead, clone into `.claude/skills/job-application-assistant` inside that repository. Run `/skills` in Claude Code to confirm it loaded. If you prefer only the 3-file skill package without `assets/`, unzip the Release ZIP into that folder instead.)*

## The Problem This Solves

Asking a general-purpose chat prompt to tailor your resume usually breaks in predictable ways:

- **Fabricated claims:** adds skills, tools, or metrics you never actually had
- **Unfinished drafts:** leaves bracketed placeholders like `[add metric]` inside resume bullets
- **Stale job links:** surfaces closed postings or unverified aggregator pages
- **No review gate:** writes files before you approve the wording or cover letter

> Every claim maps to your real resume, every gap gets a concrete prep plan, and no PDF is exported until you approve the full draft.

## How It Works

```mermaid
flowchart TD
    A["1. Collect inputs:<br/>Resume + role/location or JD"] --> B{"Need to find<br/>openings?"}
    B -- "Yes" --> C["Search direct ATS & career pages,<br/>drop dead links & pick a role"]
    C --> D["2. Estimate ATS fit (50/30/20)<br/>& flag real gaps"]
    B -- "No (JD pasted)" --> D
    D --> E["3. Build targeted<br/>time-boxed study plan"]
    E --> F["4. Draft truthful resume<br/>& cover letter"]
    F --> G{"Explicit user<br/>approval?"}
    G -- "Changes requested" --> F
    G -- "Approved" --> H["5. Export A4 PDFs via<br/>scripts/make_pdf.py"]
```

1. **Collect inputs & find live openings:** Share your resume, target role, and location—or paste a job description to skip search. When searching, ResumeRadar prioritizes direct employer career pages and ATS boards, drops dead links, and labels cached pages honestly.
2. **Estimate ATS fit & gaps:** Scores alignment out of 100 (**Skills 50 / Experience 30 / Keywords 20**), separates critical and nice-to-have gaps, and checks whether missing terms are phrasing differences before counting them against you.
3. **Build a study plan:** Turns real skill gaps into a focused, time-boxed preparation plan with practical tasks and readiness checks.
4. **Draft truthful documents:** Produces a tailored resume and cover letter with no invented experience, metrics, or inline placeholders.
5. **Approve & export PDFs:** Pauses for your explicit approval before running standalone `scripts/make_pdf.py` using a 3-tier fallback: `xhtml2pdf` (installed only with your consent) → already-installed `reportlab` → self-contained A4 HTML using the Python standard library (ready for **Print > Save as PDF**).

## Usage

### Chat Prompts

Invoke the skill naturally inside your agent:

```text
Find open junior backend roles in Bengaluru and match them against my resume.
```

```text
Score my resume against this job description and build a 5-day study plan for the real gaps.
```

```text
Tailor my resume and cover letter for this role using only my real experience, and let me review before exporting PDFs.
```

### Direct PDF Export (CLI)

`scripts/make_pdf.py` is standalone—it embeds the single-column A4 resume template and reads no other files:

```bash
# From resume JSON
python scripts/make_pdf.py path/to/resume.json path/to/tailored_resume.pdf

# From standalone HTML (e.g., cover letter)
python scripts/make_pdf.py path/to/cover_letter.html path/to/cover_letter.pdf
```

## Full Example (Synthetic Data)

*Sample run using fictional candidate data (`Samir Patel`, `samir.patel@example.com `).*

<p align="center">
  <img src="assets/sample-resume.png" alt="Sample tailored A4 resume PDF generated by ResumeRadar for fictional candidate Morgan Lee" width="48%" />
  &nbsp;
  <img src="assets/sample-cover-letter.png" alt="Sample matching A4 cover letter PDF generated by ResumeRadar for fictional candidate Morgan Lee" width="48%" />
</p>

## Details & Reference

<details>
<summary><strong>ATS Scoring Rubric (50 / 30 / 20)</strong></summary>

ResumeRadar scores resume-to-JD alignment out of **100** using a fixed, transparent rubric. It is an **estimate**, not the output of any employer's proprietary tracking system.

| Category | Weight | What It Evaluates |
| --- | :---: | --- |
| **Skills Match** | 50 | Overlap with required and preferred skills stated in the job description |
| **Experience Relevance** | 30 | Alignment of past roles, projects, and responsibilities with target duties |
| **Keyword Alignment** | 20 | Presence of role-relevant terms and phrasing from the posting |

- Missing requirements are split into **critical (must-have)** and **nice-to-have** gaps.
- When something looks like a phrasing difference rather than a true gap, ResumeRadar asks before counting it against you.
- Actual ATS platforms parse and rank resumes differently, so treat the number as a directional check rather than a pass/fail prediction.

</details>

<details>
<summary><strong>Privacy Notes</strong></summary>

- **No API keys or `.env` files:** Search and reasoning run inside your own AI agent; ResumeRadar never asks for credentials or third-party tokens.
- **Local, offline PDF generation:** `scripts/make_pdf.py` uses only Python's standard library plus `xhtml2pdf`—it reads your input JSON/HTML and writes the PDF locally without making network calls.
- **Git safety:** `.gitignore` blocks personal resumes, `test_resumes/`, generated PDFs, ZIP files, `*resume*.json`, `*cover_letter*.html`, `.env` files, and private keys.
- **Public forks:** If you fork this repo or publish examples, use synthetic data only—never commit real resumes, phone numbers, personal emails, or generated application PDFs.
- **Agent data handling:** Your resume text and job descriptions are still processed by whichever AI agent platform you run this skill on, under that platform's privacy policy.

</details>

<details>
<summary><strong>Requirements &amp; Export Fallbacks</strong></summary>

- **Python 3.10+** (standard library only required for the HTML fallback)
- **3-tier export order** (all optional libraries are imported inside `try` blocks so `scripts/make_pdf.py` never crashes at startup):
  1. **`xhtml2pdf` (preferred):** Used if installed. Your agent asks for explicit permission before running `pip install xhtml2pdf`:
     ```bash
     pip install xhtml2pdf
     ```
  2. **`reportlab` (automatic fallback):** Used automatically if already installed in Python, matching the same single-column **A4 portrait** layout (`15mm` margins, Helvetica). Never installed automatically.
  3. **Self-contained A4 HTML (zero-dependency fallback):** If neither PDF library is available, `scripts/make_pdf.py` uses only the Python standard library to save self-contained `.html` files with A4 print CSS—open in any browser and use **Print > Save as PDF** (Paper size: A4, Margins: Default/None).
- **Transparent output:** `scripts/make_pdf.py` always prints which method was used (`xhtml2pdf`, `reportlab`, or `html-fallback`).

</details>

<details>
<summary><strong>Honest Limitations</strong></summary>

- **Estimated score only:** The 50/30/20 score is a rubric-based estimate, not an employer's real ATS score, and ResumeRadar makes no interview or hiring guarantees.
- **Cached job pages:** Web-chat agents occasionally read stored/cached copies of job postings. If a posting turns out to be closed, paste a current job description directly to skip search.
- **No scraping of restricted portals:** Job boards such as Indeed, LinkedIn, Glassdoor, and Naukri are not scraped directly—paste postings from them into Step 2 instead.
- **PDF environment limits:** Direct PDF export requires `xhtml2pdf` or an already-installed `reportlab`. In restricted environments where neither is available, `scripts/make_pdf.py` saves self-contained A4 HTML files for local **Print > Save as PDF**.
- **Strict no-fabrication rule:** If your resume is missing a core qualification, ResumeRadar flags it and builds a study plan rather than inventing experience, titles, dates, or metrics.
- **Always review outputs:** Visually inspect exported PDFs and test text copy-paste before submitting any application.

</details>

## Package Structure

```text
job-application-assistant/
├── SKILL.md                    # Agent workflow instructions, requirements, and guardrails
├── scripts/
│   └── make_pdf.py             # Standalone A4 PDF / HTML exporter (3-tier fallback)
├── test_make_pdf.py            # Stdlib fallback simulation tests (excluded from release ZIP)
├── assets/
│   ├── banner.png              # README hero banner (excluded from release ZIP)
│   ├── sample-resume.png       # Synthetic sample preview (excluded from release ZIP)
│   └── sample-cover-letter.png # Synthetic sample preview (excluded from release ZIP)
├── LICENSE                     # MIT License
└── README.md
```

| Version | Date | Summary |
| --- | --- | --- |
| **v1.1.0** | 2026-12-24 | Added 3-tier export fallback (`xhtml2pdf` → `reportlab` → stdlib A4 HTML for Print > Save as PDF), lazy optional imports, and stdlib simulation tests |
| **v1.0.0** | 2026-12-22 | Initial release: 5-step `SKILL.md` workflow, transparent 50/30/20 estimated ATS rubric, strict no-fabrication & approval gates, standalone `scripts/make_pdf.py` (embedded A4 template, `xhtml2pdf` only), Agensi metadata, and MIT License |

## Contributing

Bug reports, edge cases, and documentation improvements are welcome:

1. **Open an issue first** for anything larger than a typo fix—include the agent you used and a small **synthetic** example if reproducing a bug.
2. **Fork and create a branch** (for example, `fix/empty-certifications-header`).
3. **Keep the guardrails intact:**
   - No invented metrics, placeholders, or "guaranteed job" claims
   - No API keys or `.env` dependencies
   - Keep `scripts/make_pdf.py` standalone with `xhtml2pdf` as its only external package
   - Use fake/synthetic data only—never commit personal resumes, emails, phone numbers, or generated PDFs
4. **Test PDF export locally** with synthetic JSON/HTML inputs before opening a pull request.
5. **Keep the skill package lean:** Any release ZIP should contain only `SKILL.md` and `scripts/make_pdf.py` (leave showcase assets like `assets/` out of the skill ZIP).

## License

Released under the [MIT License](LICENSE).



https://github.com/user-attachments/assets/9d1a707b-0f22-4afb-b270-bc9187053ddd
