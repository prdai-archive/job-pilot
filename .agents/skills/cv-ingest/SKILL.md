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
   - Ensure git hook is active: `git config core.hooksPath .githooks`.
2. **Copy the CV locally**:
   - Copy the attached CV PDF into `private/cv/CV.pdf`.
   - If the user has role-specific CV variants, store them under `private/cv/` and list them in `private/profile.md`.
3. **Write `private/profile.md`**:
   - Read every page of the CV carefully (text + visual layout).
   - Follow `templates/profile.example.md`: Personal, Summary, Experience, Education, Projects, Publications, Awards, Certifications, Volunteer, Skills, Referees.
   - Preserve exact dates, titles, links, and metrics verbatim. Never invent or embellish.
4. **Initialize supporting private files** (from `templates/` if not yet present):
   - `private/answers.md` — keep non-CV fields (visa sponsorship, relocation, salary, earliest start date, notice period) marked `NEED_USER_INPUT`.
   - `private/preferences.md` — default `Submission Mode` to `confirm_before_submit`.
   - `private/applications.md` — empty Markdown tracker table.
   - `private/cover-letter-style.md` — copied from `templates/cover-letter-style.example.md`.
5. **Verify privacy lock**:
   - Run `git status --short` and confirm zero files inside `private/` appear as tracked or untracked-visible.
6. **Summarize to the user**:
   - Confirm what was captured and list the `NEED_USER_INPUT` items in `private/answers.md` they can answer now or on-demand when an ATS asks.
