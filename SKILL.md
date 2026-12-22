---
name: job-application-assistant
description: Searches for live job postings, estimates ATS resume fit with a structured gap analysis, builds a targeted study plan, and drafts tailored resumes and cover letters exported as PDFs. Use when a user wants help finding jobs, evaluating their resume against a role, preparing for skill gaps, or generating tailored job application documents.
---

# Job Application Assistant

End-to-end job search and application workflow: find live openings, estimate ATS fit, plan study priorities, and produce user-approved tailored resume and cover letter PDFs.

## Inputs

Before running the workflow, collect the following from the user:

### Required
1. **Resume**: Pasted resume text or a local file path (such as `.pdf`, `.docx`, `.txt`, or `.md`) that you can read.
2. **Target role**: Desired job title or function, plus experience level if relevant.
3. **Location preference**: Target city, region, country, or remote/hybrid preference.

### Optional
- **Specific job posting**: A job description or live URL if the user already has a role in mind and wants to skip job search.
- **Study timeline**: How many days or weeks the user has to prepare (used in the study plan step).
- **Output folder**: Where to save approved PDFs (defaults to the current working directory).

### Missing-Input Rule
- Check what the user has already shared before asking.
- If any **Required** input is missing, ask for all missing items in one concise message and wait for the user's response before proceeding.
- Never assume or fill in default personal details, locations, roles, or resume content.

## Workflow

### Step 1: Job Search

1. **Skip if a posting is already provided:** If the user supplied a specific job description or job URL, skip searching. If they gave a URL, fetch it to verify it is live and extract the full job description, then proceed to Step 2.
2. **Search for openings:** Use your available job-listing tools or web search tools to find current postings matching the user's target role, experience level, and location preference. Follow this **source priority (not a hard allowlist):**
  - Search direct ATS/company career pages first (`job-boards.greenhouse.io`, `jobs.lever.co`, `jobs.ashbyhq.com`, `jobs.smartrecruiters.com`, `apply.workable.com`, and official employer career pages).
  - Use general web search for broader coverage (regional employers, non-tech roles, or other hiring systems).
  - Do not depend on scraping blocked portals (such as Indeed, LinkedIn, Glassdoor, or Naukri). Instead, optionally provide 2-3 pre-filled search links so the user can open them directly and paste a live job description back for Step 2.
3. **Verify every link before sharing:**
  - Include only direct URLs to individual job postings (not generic search results pages or company homepages), printed as **full direct URLs** inline (not just site names).
  - Fetch or open each candidate link to confirm it loads (no 404/error) and that the posting is still open (not expired or closed).
  - Never fabricate, guess, or piece together a URL.
  - **Dead links & caching:** If fetching the official company/ATS posting URL fails, drop the role as likely closed—do not replace it with an older third-party job board copy. If your tool only returns a stored/cached page (or lacks a recent date), label it `Unverified (cached copy)` instead of presenting it as confirmed live.
  - **Freshness:** Prefer postings dated within the last 14 days and drop stale ones.
  - If you cannot verify a link, drop it. If fewer than 3 live postings can be verified, return only the verified ones and tell the user clearly.
4. **Present options and pause for selection:** Show 3–5 verified live postings with:
  - Job title and company
  - Location / work mode (remote, hybrid, or on-site)
  - Direct verified link (written as the full URL inline; label stored copies as `Unverified (cached copy)`)
  - 1–2 lines summarizing core requirements

   Note that web agents may read cached pages so the user can paste a live JD directly if a link is closed. Ask the user which posting they want to target before moving to Step 2.

### Step 2: ATS Scoring and Gap Analysis

1. **Parse both sources:** Extract required skills, preferred skills, experience expectations, and key terminology from the selected job description. Compare them strictly against what is explicitly written in the user's resume. Never assume or invent unlisted skills, experience, or metrics.
2. **Calculate the estimated ATS fit score (0–100):** Use this fixed rubric:
  - **Skills Match (0–50 points):** Coverage of required and preferred technical, functional, and domain skills from the job description.
  - **Experience Relevance (0–30 points):** Alignment of past roles, responsibilities, project scope, and seniority with what the posting asks for.
  - **Keyword Alignment (0–20 points):** Presence of exact tools, methodologies, and role terminology used in the job description.
3. **Label clearly as an estimate:** Always present the score as an **estimated ATS fit score** (real ATS platforms vary in how they parse and rank resumes).
4. **Output the breakdown and gap analysis:**
  - **Score Breakdown:** Show Skills (`X/50`), Experience (`Y/30`), Keywords (`Z/20`), and Total (`N/100`), with 1–2 lines explaining each sub-score.
  - **Matched Strengths:** Key requirements clearly supported by the resume.
  - **Critical Gaps (Must-Haves):** Required skills or qualifications from the posting that do not appear in the resume.
  - **Keyword & Nice-to-Have Gaps:** Preferred skills or phrasing mismatches between the resume and the posting.
5. **Verify before filling gaps:** If a gap looks like phrasing rather than a missing skill, ask the user whether they actually have that experience before using it later. Never add unconfirmed skills to the resume.

### Step 3: Study Plan

1. **Prioritize real gaps:** Build the plan directly from the **Critical Gaps** and high-impact **Nice-to-Have Gaps** identified in Step 2. If the user already meets all core requirements, shift the plan to role-specific interview preparation instead.
2. **Fit the timeline:** Use the user's stated study timeline. If none was provided, default to a focused **7-day plan** and note that you can expand or compress it on request.
3. **Structure each block:** Group the plan by day or week, ordered from highest-priority gap to lowest. For each block, include:
  - **Focus topic:** The specific skill, concept, or tool to cover.
  - **Actionable task:** Concrete hands-on practice, review exercise, or mock interview prompt (not vague advice like "study X").
  - **Readiness check:** What the user should be able to build, explain, or demonstrate when done.
4. **Handle resources safely:** Recommend general resource types (such as official documentation, targeted coding/case exercises, or system walkthroughs). If you include any URL, verify it is live first—never invent links.
5. **Keep it realistic:** Cap daily effort to manageable blocks so the plan is practical to follow alongside job applications.

### Step 4: Resume Tailoring and Cover Letter

1. **Tailor the resume honestly:**
  - Reorder sections, skills, and bullet points to emphasize the experience most relevant to the target job description.
  - Align phrasing with terminology from the posting only where it accurately reflects the user's existing resume or skills explicitly confirmed by the user in Step 2.
  - **Strict truthfulness:** Never invent skills, tools, job titles, dates, projects, or metrics. If a bullet could be stronger with a number, leave it factual.
  - Keep all drafts **submission-ready**: never insert bracketed placeholders or prompts (such as `[add metric if available]` or `[insert date]`) inside resume bullets or cover letter text. Put missing-metric suggestions and optional additions in the review notes / "What changed" section instead.
  - If the source resume has no Summary, you may add a concise factual Summary built strictly from resume facts only if you explicitly note it under "What changed" and give the user the choice to remove it.
2. **Draft a tailored cover letter:**
  - Write a concise, role-specific cover letter (3–4 short paragraphs, roughly 250–350 words) linking 2–3 real achievements from the user's resume directly to the posting's top requirements.
  - Use only facts from the user's resume, the verified job posting, or user input. If the hiring manager's name is unknown, use a clean greeting such as `Dear Hiring Team,`.
3. **Show full drafts and wait for approval:**
  - Present the complete tailored resume draft, the complete cover letter draft, and a short summary of what changed from the original resume.
  - Ask the user to review, request edits, or approve before creating any PDF files.
  - **Do not generate PDFs until the user explicitly approves the drafts.**

### Step 5: PDF Export (After User Approval)

1. Apply any edits the user requests until both drafts are approved.
2. Write the approved tailored resume to a temporary JSON file (use ASCII punctuation such as `-`, `'`, and `"` so default PDF fonts render cleanly) matching `assets/resume_template.html`:
  - Strings (optional, leave `""` if unknown): `full_name`, `location`, `email`, `phone`, `summary`
  - Arrays (always pass JSON arrays, never bare strings; omit or pass `[]` if unused):
    - `links`: `["github.com/...", ...]`
    - `skills`: `[{"category": "...", "items": ["...", ...]}]`
    - `experience`: `[{"title": "...", "company": "...", "location": "...", "start_date": "...", "end_date": "...", "bullets": ["...", ...]}]`
    - `projects`: `[{"name": "...", "stack": "...", "date": "...", "link": "...", "bullets": ["...", ...]}]`
    - `education`: `[{"degree": "...", "institution": "...", "location": "...", "date": "...", "details": "..."}]`
    - `certifications`: `[{"name": "...", "issuer": "...", "date": "..."}]`
  - Before writing the resume JSON, verify there are no bracketed placeholders (`[...]`) or Unicode dashes (`–`, `—`) left in the fields—convert ranges to ASCII hyphens (`-`).
3. Write the approved cover letter to a temporary standalone HTML file using single-column, `xhtml2pdf`-compatible styling matching the resume (`@page { size: a4 portrait; margin: 15mm; }`, `Helvetica, Arial, sans-serif`, `10.5pt` body, no tables/flexbox/grid). In the cover letter HTML, **always include the applicant header block** at the top before the greeting (matching the resume's contact info): `<h1>` full name and a `<p class="contact">` line separated by ` | ` with a subtle bottom border (`border-bottom: 1pt solid #222222`).
4. Run `scripts/make_pdf.py` to export both PDFs into the user's chosen output folder (defaulting to the current working directory):
  - `python scripts/make_pdf.py <resume_json_path> <output_dir>/tailored_resume.pdf`
  - `python scripts/make_pdf.py <cover_letter_html_path> <output_dir>/cover_letter.pdf`
5. Confirm both PDFs were created without errors, share their file paths, and remind the user to visually inspect formatting and test text copy/paste before submitting.