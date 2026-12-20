# job-pilot — T3 Code Agent Instructions

`job-pilot` is a local-first, privacy-locked autonomous job discovery and computer-use application workspace fine-tuned for the **T3 Code** harness.

## 1. Non-Negotiable Privacy Rules
1. **Everything personal lives inside `private/`** (CV PDFs, `profile.json`, `answers.json`, `preferences.json`, `tracker.sqlite`, tailored cover letters, screenshots). `private/` is strictly `.gitignore`d and blocked by `.githooks/pre-commit`.
2. **NEVER copy personal data into tracked files**, commit messages, PR descriptions, or public templates.
3. Before any `git commit` or `git push`, run:
   ```bash
   python3 scripts/apply.py check-privacy --staged
   ```

## 2. How to Handle User Threads
- **"Onboard my CV" / user attaches a CV** -> Follow `.agents/skills/cv-ingest/SKILL.md`.
- **"Find jobs in `<area>` for `<role>` and keep applying"** -> Follow `.agents/skills/job-hunt/SKILL.md`.
- **"Apply to `<URL>`"** -> Follow `.agents/skills/tailor-materials/SKILL.md` + `.agents/skills/job-apply/SKILL.md`.
- **"Show my application pipeline / status"** -> Run `python3 scripts/apply.py report` and render `private/dashboard.html` via T3 Code's `html_preview` -> `html_render`.
- **"Check for new jobs every day at 9am"** -> Use T3 Code's `schedule_task` to trigger the `job-hunt` skill on a schedule.

## 3. T3 Code Harness Conventions
- **Computer use / browser automation**: Always use T3 Code's shared `preview_*` browser tools (`preview_status` -> `preview_open` -> `preview_snapshot` -> `preview_act` -> `preview_wait_for`). Prefer `locator="aria-ref=<ref>"` from `preview_snapshot`. Use `preview_act(action="upload", paths=[...])` with **absolute paths** to attach `private/cv/CV.pdf` or generated cover-letter PDFs.
- **Human-in-the-loop for logins & CAPTCHAs**: Never bypass CAPTCHAs, Cloudflare Turnstile, anti-bot gates, or 2FA. Leave the `preview_*` tab visible to the user, mark the job `needs_captcha_or_login`, ask the user to complete it in the Preview panel, and resume once they confirm.
- **Secrets & credentials**: Never ask for passwords, PINs, or API tokens in plain chat. Either let the user sign in directly in the shared T3 Preview tab or call `request_secret`.
- **Missing candidate facts**: Never fabricate experience, dates, visa status, or compensation answers. When a form asks something not in `private/profile.json` or `private/answers.json`, ask the user concisely, then immediately persist it with:
  ```bash
  python3 scripts/apply.py answers set --path <dotted.key> --value "<answer>"
  # or for freeform questions:
  python3 scripts/apply.py answers add-qa --question "<question>" --answer "<answer>" --tags "<tags>"
  ```
- **Deduplication**: Always check or register every job via `python3 scripts/apply.py jobs add ...` before tailoring or applying so no thread applies twice to the same role.
- **Submission safety**: Respect `submission_mode` in `private/preferences.json`:
  - `confirm_before_submit` (default): fill every field, upload documents, save a snapshot, mark `ready_to_submit`, and ask for a quick go-ahead before clicking the final Submit button.
  - `auto_submit`: only when explicitly enabled by the user; submit automatically once all required fields are verified and grounded, then log confirmation proof.

## 4. Local CLI Quick Reference
```bash
python3 scripts/apply.py init
python3 scripts/apply.py check-privacy --repo
python3 scripts/apply.py answers missing
python3 scripts/apply.py answers search --query "sponsorship"
python3 scripts/apply.py jobs add --company "Acme" --role "SWE" --url "https://..." --location "Remote" --board "Ashby" --fit-score 85
python3 scripts/apply.py jobs update --id 1 --status applied --notes "Submitted"
python3 scripts/apply.py jobs stats
python3 scripts/apply.py render-pdf --input private/artifacts/acme-swe/cover-letter.md --output private/artifacts/acme-swe/cover-letter.pdf
python3 scripts/apply.py report --output private/dashboard.html
```
