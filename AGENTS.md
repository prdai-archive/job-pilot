# job-pilot — T3 Code Agent Instructions

`job-pilot` is a pure skill-driven, privacy-locked, **multi-agent swarm** workspace for autonomous job discovery and computer-use applications — fine-tuned for the **T3 Code** harness. No Python scripts, no scrapers, no external runtimes: everything runs natively through T3 Code's parallel agents (`delegate_task` / native subagents), live shared browser (`preview_*`), and Markdown state inside `private/`.

## 1. Non-Negotiable Privacy Rules
1. **Everything personal lives inside `private/`** (`private/cv/CV.pdf`, `private/profile.md`, `private/answers.md`, `private/preferences.md`, `private/applications.md`, `private/artifacts/`). `private/` is strictly `.gitignore`d and blocked by `.githooks/pre-commit`.
2. **NEVER write personal data into tracked files**, commit messages, PR descriptions, or public `templates/`.
3. Verify `git status --short` shows zero `private/` files before committing anything.

## 2. Thread Routing
- **User attaches or updates a CV** → Follow `.agents/skills/cv-ingest/SKILL.md`.
- **"Find jobs in `<area>` for `<roles>` and keep applying"** → Follow `.agents/skills/job-hunt/SKILL.md` (launches parallel discovery + application swarm).
- **"Apply to `<URL>`"** → Follow `.agents/skills/tailor-materials/SKILL.md` + `.agents/skills/job-apply/SKILL.md`.
- **"Show my application pipeline / status"** → Read `private/applications.md` and render a live visual HTML dashboard using T3 Code's `html_preview` → `html_render`.
- **"Check for new jobs every day / week"** → Use T3 Code's `schedule_task` to trigger `job-hunt` on a recurring schedule.

## 3. Swarm Architecture (Parallel Speed Without Collisions)
Always use a **Coordinator + Parallel Worker Swarm** for multi-job runs:
- **Coordinator (main thread)** is the **single writer** to `private/applications.md` and `private/answers.md` (prevents concurrent write races).
- **Wave 1 — Parallel Discovery Scouts (3–5 concurrent workers)**: Fan out across distinct boards/sources (Ashby+Greenhouse, Lever+YC, LinkedIn, Wellfound/company pages) to find and pre-score roles in parallel.
- **Wave 2 — Parallel Application Workers (3–6 concurrent workers)**: Assign each worker one shortlisted job URL and its own isolated artifact folder `private/artifacts/<company-slug>-<role-slug>/`.
- **Tab isolation rule (CRITICAL)**: Every parallel worker opening a browser MUST call:
  `preview_open(url="<job_url>", reuseExistingTab=false, open=true)`
  and pass ONLY its own returned `tabId` to every subsequent `preview_snapshot`, `preview_act`, `preview_wait_for`, `preview_navigate`, and `t3_preview_close` call.
- **Batched human-in-the-loop**: Collect all `ready_to_submit`, `needs_user_input`, and `needs_captcha_or_login` results from a wave and present **one concise grouped summary** to the user (instead of interrupting one job at a time). Save new answers once to `private/answers.md`, then unblock waiting workers in parallel.
- **Delegation tool selection**: Follow T3 Code orchestration rules — use native subagents when workers use your own provider/model with no custom settings, or `delegate_task` (after calling `orchestrator_capabilities` once per thread) for cross-provider models, user-asked settings, or background fan-out past native slots. Never poll delegates; let completions wake you.

## 4. T3 Code Computer-Use & Safety Rules
- **Browser automation**: Always use `preview_*` (`preview_status` → `preview_open` → `preview_snapshot` → `preview_act` → `preview_wait_for`). Prefer `locator="aria-ref=<ref>"`. Upload files via `preview_act(action="upload", paths=["/abs/path/to/private/cv/CV.pdf"])`.
- **CAPTCHA, 2FA, and logins**: NEVER bypass CAPTCHAs, Cloudflare Turnstile, hCaptcha, reCAPTCHA, or anti-bot checks. Leave that worker's tab open (`needs_captcha_or_login`), ask the user to complete it in the Preview pane, and resume once confirmed.
- **Secrets / passwords**: NEVER ask for passwords, PINs, or tokens in plain chat. Let the user sign in directly inside the visible Preview tab or call `request_secret`.
- **Missing facts — ask once, remember forever**: Never fabricate experience, metrics, dates, visa status, or salary numbers. Ask the user concisely, append to `private/answers.md`, and reuse across all workers.
- **Deduplication**: Always check `private/applications.md` before dispatching an application worker so no swarm ever applies twice to the same normalized URL or `Company + Role`.
- **Submission safety**: Respect `Submission Mode` in `private/preferences.md`:
  - `confirm_before_submit` (default): workers fill every field, attach documents, save a snapshot, leave their tab ready (`ready_to_submit`), and wait for batch user confirmation before clicking final Submit.
  - `auto_submit`: only when explicitly enabled by the user; workers submit automatically once every required field is verified and grounded, then report confirmation proof back to the coordinator.
