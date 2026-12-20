---
name: job-apply
description: Fill out and submit online job applications using T3 Code's shared preview browser tools with isolated parallel tabs, file uploads, ATS playbooks, Q&A memory, and safe CAPTCHA/login handoff. Use when applying to a specific job URL or acting as an application worker in a job-hunt swarm.
---

# Job Apply (T3 Code Computer Use Worker)

Fill out a single job application cleanly in T3 Code's shared `preview_*` browser — safely supporting both standalone runs and parallel swarm execution.

## Core Browser Workflow

1. **Open an isolated tab**:
   - In a parallel swarm, ALWAYS call `preview_open(url="<job_url>", reuseExistingTab=false, open=true)` (passing `profileId` when a logged-in board profile is needed) and store the returned `tabId`.
   - Pass that exact `tabId` to **every** subsequent `preview_*` call so sibling swarm workers never interfere with each other.
   - Standalone single-job run: call `preview_status` first, then `preview_open(url="<job_url>", open=true)`.
2. **Read via accessibility tree**: Call `preview_snapshot(tabId=...)`.
   - Target controls with `locator="aria-ref=<ref>"` (works inside Greenhouse/Lever iframes).
   - Use `includeImage=true` only when layout or custom widgets are unclear.
   - Re-snapshot after every navigation, modal transition, or dropdown open (old refs expire).
3. **Fill fields cleanly**:
   - Text inputs: `preview_act(action="type", tabId=..., locator="aria-ref=...", text="...", clear=true)`
   - Native `<select>`: `preview_act(action="select", tabId=..., locator="aria-ref=...", values=["..."])`
   - Custom React/Workday dropdowns: click trigger → `preview_snapshot` → type filter or click the matching option.
   - File upload (CV / cover letter): `preview_act(action="upload", tabId=..., locator="aria-ref=...", paths=["/abs/path/to/private/cv/CV.pdf"])` (always **absolute** paths).
4. **Verify & submit**:
   - Re-snapshot to confirm zero validation errors and that `CV.pdf` shows as attached.
   - Respect `Submission Mode`:
     - `confirm_before_submit` (default): capture `preview_snapshot(tabId=..., save=true)`, leave the tab open at the review/submit screen, and report `status: ready_to_submit` with `tabId` and a short summary of filled fields.
     - `auto_submit`: click Submit, wait for confirmation (`preview_wait_for`), save confirmation snapshot into `private/artifacts/<slug>/`, close the tab (`t3_preview_close`), and report `status: applied`.

## Hard Safety & Handoff Rules

- **CAPTCHAs, Cloudflare Turnstile, anti-bot gates, 2FA**: NEVER solve, click through, or bypass them. Leave your `tabId` open, report `status: needs_captcha_or_login` + `tabId` so the user can complete it in Preview.
- **Logins & passwords**: NEVER ask for passwords or tokens in chat. Leave the tab for direct user sign-in or use T3 Code's `request_secret`.
- **Unknown questions**: Never guess visa sponsorship, work authorization, salary, notice period, or custom facts. Pause with `status: needs_user_input` and return the exact `missing_questions` list (in standalone mode, ask the user directly and append the answer to `private/answers.md`; in swarm mode, return to the coordinator so answers are batched once).
- **Swarm file isolation**: When running as a swarm worker, write ONLY inside your assigned `private/artifacts/<slug>/` directory; let the coordinator update `private/applications.md` and `private/answers.md`.
- **Browser fallback**: Only switch off `preview_*` if `preview_open` reports unsupported or two `preview_*` calls fail on one step; quote the error first.

## ATS Playbooks

For platform-specific tips (Greenhouse, Ashby, Lever, Workday, LinkedIn Easy Apply, Wellfound/YC), read [REFERENCE.md](./REFERENCE.md).
