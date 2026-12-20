---
name: job-apply
description: Fill out and submit online job applications using T3 Code's shared preview browser tools with file uploads, ATS playbooks, Q&A memory, and safe CAPTCHA/login handoff. Use when applying to a specific job URL or filling out an ATS form.
---

# Job Apply (T3 Code Computer Use)

Fill out job applications reliably in T3 Code's shared `preview_*` browser so the user can watch live and step in cleanly when needed.

## Core Browser Workflow

1. **Check browser state**: Call `preview_status` first. Check available `profiles` so logged-in user profiles (LinkedIn, Wellfound, Workday) are reused.
2. **Open application visibly**: Call `preview_open(url="<job_url>", open=true)`.
   - If parallel subagents run in one session, pass `reuseExistingTab=false` and track each returned `tabId`.
3. **Inspect with accessibility snapshots**: Call `preview_snapshot(tabId=...)`.
   - Always target controls via `locator="aria-ref=<ref>"` (works inside Greenhouse/Lever iframes).
   - Take `includeImage=true` only when layout/custom dropdowns are unclear.
   - Refresh `preview_snapshot` after navigation, modal opens, or dynamic multi-step changes (refs expire).
4. **Fill fields deterministically**:
   - Text inputs: `preview_act(action="type", locator="aria-ref=...", text="...", clear=true)`
   - Native `<select>`: `preview_act(action="select", locator="aria-ref=...", values=["..."])`
   - Custom dropdowns (Ashby/Greenhouse React-Select/Workday): click trigger -> `preview_snapshot` -> type filter or click matching option.
   - File upload (CV / cover letter): `preview_act(action="upload", locator="aria-ref=...", paths=["/abs/path/to/private/cv/CV.pdf"])` (always pass **absolute** paths).
5. **Verify before submit**:
   - Re-snapshot to verify every required field has no validation error and attachments show as uploaded.
   - Check `submission_mode` in `private/preferences.json`:
     - `confirm_before_submit` (default): capture `preview_snapshot(save=true)`, update tracker to `ready_to_submit`, summarize filled values, and ask the user to confirm before clicking Submit.
     - `auto_submit`: click Submit, wait for confirmation text (`preview_wait_for`), capture confirmation snapshot to `private/artifacts/<slug>/`, and mark job `applied`.

## Hard Safety & Handoff Rules

- **CAPTCHAs, anti-bot gates, 2FA**: NEVER attempt to solve, bypass, or wait out CAPTCHAs (reCAPTCHA, hCaptcha, Cloudflare Turnstile). Leave the tab visible, mark job `needs_captcha_or_login`, and ask the user to complete it in the Preview pane.
- **Logins & passwords**: NEVER ask for passwords in plain chat. Let the user sign in directly in the Preview pane or use T3 Code's `request_secret` tool.
- **Unknown questions**: Never guess legal/personal answers (visa sponsorship, desired salary, notice period, citizenship, relocation, custom essays without grounding). Ask the user concisely, then immediately save to `private/answers.json`:
  ```bash
  python3 scripts/apply.py answers add-qa --question "..." --answer "..." --tags "ats"
  ```
- **Fallback**: Only switch off `preview_*` if `preview_open` reports unsupported or two `preview_*` calls fail on the same step; quote the error first.

## ATS Playbooks

For platform-specific selectors, quirks, and iframe handling (Greenhouse, Lever, Ashby, Workday, LinkedIn Easy Apply, Wellfound, YC), read [REFERENCE.md](./REFERENCE.md).
