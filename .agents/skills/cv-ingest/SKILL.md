---
name: cv-ingest
description: Onboard a candidate's CV PDF, DOCX, or Markdown into the gitignored private/ workspace and build private/profile.json without leaking personal data to git. Use when a user provides a new or updated CV or sets up job-pilot for the first time.
---

# CV Ingest (Private Local Onboarding)

Convert a user's CV into structured, local-only JSON inside `private/` so all other skills can tailor applications accurately.

## Workflow

1. **Initialize private workspace & git hook**:
   ```bash
   python3 scripts/apply.py init
   ```
2. **Copy the CV locally**:
   - Save the source CV PDF to `private/cv/CV.pdf` (never outside `private/`).
   - If the user maintains multiple variants (e.g., AI/ML vs Backend), store them under `private/cv/` and list them under `cv_files` in `private/profile.json`.
3. **Extract structured facts into `private/profile.json`**:
   - Read every page of the CV carefully (text + visual layout if PDF).
   - Follow the exact schema in `templates/profile.example.json`: `personal`, `cv_files`, `summary`, `experience`, `education`, `projects`, `publications`, `awards`, `certifications`, `volunteer`, `skills`, `referees`.
   - Preserve exact dates, titles, links, and metrics verbatim. Never invent or embellish.
   - For any field not present on the CV (e.g., current city/country if omitted, portfolio URL), leave blank or set `"NEED_USER_INPUT"`.
4. **Seed `private/answers.json` & `private/preferences.json`**:
   - Keep `work_authorization`, `compensation_and_timing`, and other non-CV fields marked `"NEED_USER_INPUT"` until the user provides them.
5. **Verify privacy lock**:
   ```bash
   python3 scripts/apply.py check-privacy --repo
   git status --short
   ```
   Confirm zero files from `private/` appear as tracked or staged.
6. **Summarize to the user**:
   - Confirm what was extracted and run `python3 scripts/apply.py answers missing` to show the short list of missing application fields they can fill now or on-demand.
