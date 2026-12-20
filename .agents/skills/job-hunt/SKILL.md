---
name: job-hunt
description: Discover, deduplicate, score, tailor, and continuously apply to matching jobs inside a T3 Code thread. Use when the user asks to find jobs in a region or role, start an application run, keep applying, or schedule recurring job scouting.
---

# Job Hunt Orchestrator

Run an end-to-end job search and application pipeline inside a single T3 Code thread, persisting state in `private/tracker.sqlite` so nothing is ever duplicated or lost.

## Preflight

1. Read `private/profile.json`, `private/answers.json`, and `private/preferences.json`.
   - If missing, instruct the user or run `cv-ingest` first.
2. Check missing profile/answer fields:
   ```bash
   python3 scripts/apply.py answers missing
   ```
   Do not block discovery for minor missing fields; note them and only prompt the user when a form actually requires them (or ask upfront if the user wants an unattended run).
3. Respect user-specified overrides for this thread (target roles, locations, seniority, remote/hybrid, board preference, batch cap).

## Loop: Discover -> Dedupe -> Score -> Tailor -> Apply

1. **Discover open roles**:
   - Use web search (`site:boards.greenhouse.io`, `site:jobs.lever.co`, `site:jobs.ashbyhq.com`, `site:workatastartup.com`, company career pages) and/or T3 Code's `preview_*` browser on logged-in boards (LinkedIn, Wellfound, YC).
   - Prefer direct ATS URLs (Greenhouse, Lever, Ashby) for fastest, highest-reliability form filling.
2. **Deduplicate before opening**:
   ```bash
   python3 scripts/apply.py jobs add \
     --company "<Company>" --role "<Role>" --url "<Direct URL>" \
     --location "<Location>" --board "<Board>" --fit-score <0-100> --status queued
   ```
   - If `"duplicate": true`, skip immediately.
   - Skip excluded companies/keywords and roles below `min_fit_score` (mark `skipped` with reason).
3. **Tailor materials** (use `tailor-materials` skill):
   - Scrape/read the JD, save to `private/artifacts/<slug>/jd.md`.
   - Draft grounded cover letter (if requested/optional) and screening answers; render PDF if the form expects an upload.
4. **Apply via computer use** (use `job-apply` skill):
   - Open the job URL in T3 Code's `preview_*` browser, fill all fields, upload `private/cv/CV.pdf` and tailored PDFs.
   - If an unknown question appears, ask the user concisely, persist the answer via `scripts/apply.py answers set|add-qa`, and resume.
   - If CAPTCHA/login appears, mark `needs_captcha_or_login`, leave the tab open for the user, and move on or wait per user preference.
   - Respect `submission_mode` (`confirm_before_submit` vs `auto_submit`).
5. **Continue until batch limit**:
   - Update each job via `python3 scripts/apply.py jobs update --id <id> --status <status> --notes "..."`.
   - Continue through queued roles up to `max_applications_per_run` (or user's requested count).

## Reporting & Scheduling

- After each batch, generate and display the live pipeline dashboard in T3 Code:
  ```bash
  python3 scripts/apply.py report --output private/dashboard.html
  ```
  Then call `html_preview` followed by `html_render` on `private/dashboard.html`.
- If the user asks to scout daily/weekly, use T3 Code's `schedule_task` to re-run this skill on a recurring schedule.
