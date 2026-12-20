---
name: job-hunt
description: Orchestrate a parallel multi-agent swarm inside a T3 Code thread to discover, deduplicate, tailor, and continuously apply to matching jobs via computer use. Use when the user asks to find jobs in a region or role, start an application run, keep applying, or schedule recurring job scouting.
---

# Job Hunt Swarm Orchestrator

Run a fast, parallel **Coordinator + Worker Swarm** inside a T3 Code thread using native `preview_*` computer use and Markdown state in `private/`.

## Preflight (Coordinator)

1. Read `private/profile.md`, `private/answers.md`, `private/preferences.md`, and `private/applications.md`.
   - If missing, run `cv-ingest` first.
2. Honor thread overrides (target roles, locations, remote/hybrid, seniority, boards, concurrency, batch cap, or `auto_submit` vs `confirm_before_submit`).
3. Call `preview_status` once to discover available logged-in `profiles` (LinkedIn, Wellfound, YC) to pass to workers.
4. If using `delegate_task` for cross-provider or high-concurrency workers, call `orchestrator_capabilities` once before the first `delegate_task`.

## Wave 1: Parallel Discovery Scouts (3–5 Workers)

Spawn parallel read-only scouts simultaneously — one per channel slice — so discovery completes in seconds:
- **Scout A**: Direct ATS boards — Ashby (`jobs.ashbyhq.com`) & Greenhouse (`boards.greenhouse.io`, `job-boards.greenhouse.io`)
- **Scout B**: Direct ATS boards — Lever (`jobs.lever.co`) & Y Combinator Work at a Startup
- **Scout C**: LinkedIn Jobs (using user's logged-in `profileId` with `reuseExistingTab=false`)
- **Scout D**: Wellfound & direct career pages of target companies in the requested area

Each scout returns a structured list: `Company | Role | Location | Board | Direct URL | Fit (0–100) | 1-line match reason`.

**Coordinator Dedupe & Triage (single writer)**:
1. Deduplicate all scout findings against `private/applications.md` (ignore `utm_*`/`ref` query params; check both URL and `Company + Role`).
2. Drop excluded companies/keywords and roles below `Minimum Fit Score` (log skipped items so future waves ignore them).
3. Append shortlisted roles to `private/applications.md` as `queued`.

## Wave 2: Parallel Application Workers (3–6 Concurrent Workers)

Fan out one worker per shortlisted job (up to `Swarm Concurrency` in `private/preferences.md`, default `4`) simultaneously!

Give every worker a self-contained brief containing:
- Target job `(Company, Role, URL, Location, Board)` and its dedicated artifact dir `private/artifacts/<company-slug>-<role-slug>/`.
- Relevant facts from `private/profile.md`, `private/answers.md`, `private/cover-letter-style.md`, absolute path to `private/cv/CV.pdf`, `Submission Mode`, and logged-in `profileId` (if applicable).
- Strict instructions to follow `tailor-materials` + `job-apply`, **never write to `private/applications.md` or `private/answers.md` directly**, and **always open its own tab** via `preview_open(url=..., reuseExistingTab=false, open=true)` using ONLY its returned `tabId`.
- Required structured return: `status` (`applied` | `ready_to_submit` | `needs_user_input` | `needs_captcha_or_login` | `failed`), `tabId`, `artifact_dir`, `missing_questions`, `notes`.

## Batched Human-in-the-Loop & Next Wave

1. Wait for wave completions reactively (never poll).
2. Coordinator updates `private/applications.md` with every worker's outcome.
3. If multiple workers are `ready_to_submit`, `needs_user_input`, or `needs_captcha_or_login`, present **one consolidated batch summary** to the user listing:
   - Missing questions (ask once → save to `private/answers.md` → resume all blocked workers in parallel).
   - Tabs needing CAPTCHA/login (with exact tab info so the user clicks through in Preview).
   - Filled forms awaiting final Submit approval (when in `confirm_before_submit` mode).
4. Close finished `applied` tabs (`t3_preview_close`), launch the next wave from remaining queued jobs until reaching `Batch Size Per Run`, and render a live HTML pipeline dashboard via `html_preview` → `html_render`.
5. For recurring daily/weekly scouting, configure T3 Code's `schedule_task`.
