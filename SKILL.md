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
2. **Search for openings:** Use your available job-listing tools or web search tools to find current postings matching the user's target role, experience level, and location preference.
3. **Verify every link before sharing:**
   - Include only direct URLs to individual job postings (not generic search results pages or company homepages).
   - Fetch or open each candidate link to confirm it loads (no 404/error) and that the posting is still open (not expired or closed).
   - Never fabricate, guess, or piece together a URL.
   - If you cannot verify a link, drop it. If fewer than 3 live postings can be verified, return only the verified ones and tell the user clearly.
4. **Present options and pause for selection:** Show 3–5 verified live postings with:
   - Job title and company
   - Location / work mode (remote, hybrid, or on-site)
   - Direct verified link
   - 1–2 lines summarizing core requirements

   Ask the user which posting they want to target before moving to Step 2.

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
   - **Strict truthfulness:** Never invent skills, tools, job titles, dates, projects, or metrics. If a bullet could be stronger with a number, leave it factual or add a bracketed note like `[add metric if available]` for the user to fill in.
2. **Draft a tailored cover letter:**
   - Write a concise, role-specific cover letter (3–4 short paragraphs, roughly 250–350 words) linking 2–3 real achievements from the user's resume directly to the posting's top requirements.
   - Use only facts from the user's resume, the verified job posting, or user input. If the hiring manager's name is unknown, use a clean greeting such as `Dear Hiring Team,`.
3. **Show full drafts and wait for approval:**
   - Present the complete tailored resume draft, the complete cover letter draft, and a short summary of what changed from the original resume.
   - Ask the user to review, request edits, or approve before creating any PDF files.
   - **Do not generate PDFs until the user explicitly approves the drafts.**

### Step 5: PDF Export (After User Approval)

1. Apply any edits the user requests until both drafts are approved.
2. Fill `assets/resume_template.html` with the approved tailored resume content (saving a working HTML copy) and prepare a matching clean HTML file for the approved cover letter.
3. Run `scripts/make_pdf.py` to export each HTML file to PDF in the user's chosen output folder (defaulting to the current working directory):
   - `python scripts/make_pdf.py <resume_html_path> <output_dir>/tailored_resume.pdf`
   - `python scripts/make_pdf.py <cover_letter_html_path> <output_dir>/cover_letter.pdf`
4. Share the generated file paths and remind the user to visually check both PDFs before submitting their application.
