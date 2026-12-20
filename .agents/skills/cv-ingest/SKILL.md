---
name: cv-ingest
description: Onboard a candidate's CV PDF, DOCX, or Markdown into the gitignored private/ workspace and create private/profile.md without leaking personal data to git. Use when a user attaches a new or updated CV or sets up job-pilot for the first time.
---

# CV Ingest (Private Local Onboarding)

Convert the user's CV into clean, local-only Markdown inside `private/` so every other skill has an accurate, gitignored source of truth.

## Workflow

1. **Create gitignored `private/` structure** (never overwrite existing files unless asked):
   - `private/cv/`
   - `private/artifacts/`
   - `private/screenshots/`
2. **Copy the CV locally**:
   - Copy the attached CV PDF into `private/cv/CV.pdf`.
   - If the user has role-specific CV variants, store them under `private/cv/` and list them in `private/profile.md`.
3. **Write `private/profile.md`**:
   - Read every page of the CV carefully (text + visual layout).
   - Sections: Personal (name, email, phone, location, LinkedIn, GitHub, portfolio, `Default CV File: private/cv/CV.pdf`), Summary, Experience, Education, Projects, Publications, Awards, Certifications, Volunteer, Skills, Referees.
   - Preserve exact dates, titles, links, and metrics verbatim. Never invent or embellish.
4. **Initialize supporting private files** (only if not yet present):
   - `private/answers.md` — sections: Work Authorization & Location (authorized countries, requires visa sponsorship, willing to relocate, remote/hybrid/onsite preference), Compensation & Timing (desired salary, earliest start date, notice period), Voluntary Self-ID (default: decline to self-identify), Standard Form Defaults, Saved Custom Q&A (`### <Question>` / `- **Answer**:` / `- **Tags**:`). Mark every value not on the CV as `NEED_USER_INPUT`.
   - `private/preferences.md` — fields: `Submission Mode` (`confirm_before_submit` default | `auto_submit`), `Swarm Concurrency` (default `4`, range 2–6), `Target Roles`, `Target Locations`, `Exclude Companies`, `Exclude Keywords`, `Minimum Fit Score` (default 65/100), `Batch Size Per Run` (default 10), `Cover Letter`, `Preferred Boards`. Ask the user for roles and locations.
   - `private/applications.md` — empty tracker table with columns: `| Date | Company | Role | Location | Board | Fit | Status | URL | Notes / Blocker |`.
   - `private/cover-letter-style.md` — grounded facts only, no clichés, direct and technical; cover letters 180–260 words, short text boxes 60–110 words, behavioral/technical prompts 80–150 words.
5. **Verify privacy lock**:
   - Run `git status --short` and confirm zero files inside `private/` appear as tracked or untracked-visible.
6. **Summarize to the user**:
   - Confirm what was captured and list the `NEED_USER_INPUT` items in `private/answers.md` they can answer now or on-demand when an ATS asks.
