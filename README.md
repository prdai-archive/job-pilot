# job-pilot

An open-source, privacy-first autonomous job discovery and computer-use application workspace fine-tuned for the **T3 Code** harness.

Drop your CV into a gitignored `private/` folder, open a thread in T3 Code, tell the agent what roles and regions you want, and let it discover roles, deduplicate applications, generate grounded non-slop cover letters & screening answers, and fill out ATS forms using T3 Code's shared browser (`preview_*`) — pausing cleanly whenever it needs a new fact from you, a login, or a CAPTCHA.

## Why T3 Code–Native?

- **Shared live browser (`preview_*`)**: Watch the agent fill Greenhouse, Lever, Ashby, Workday, LinkedIn, and Wellfound forms in real time inside T3 Code's Preview pane — and take over effortlessly for OAuth logins or CAPTCHAs.
- **Ask once, remember forever**: Whenever an application asks something not on your CV (visa sponsorship, earliest start date, salary range, notice period), the agent asks you once and stores the answer locally in `private/answers.json` for every future application.
- **Automates "the bullshit" without fabricating**: Generates concise, human-sounding cover letters, "Why this company?" blurbs, and screening answers strictly grounded in your real CV (`private/profile.json`), plus zero-dependency ATS-clean PDFs.
- **Strict local privacy**: Every personal file lives inside `private/` (`.gitignore`d, enforced by `.githooks/pre-commit` and CI privacy checks). Fork or contribute freely without risking PII leaks.
- **Pipeline dashboards & scheduling**: Renders live HTML pipeline reports via T3 Code's `html_preview` / `html_render` and supports recurring job scouting via `schedule_task`.

## Quick Start

```bash
git clone https://github.com/prdai-archive/job-pilot.git
cd job-pilot
./scripts/setup.sh
```

1. **Add your CV locally** (never committed):
   ```bash
   cp /path/to/your-cv.pdf private/cv/CV.pdf
   ```
2. **Open `job-pilot` in T3 Code** and start a thread:
   > "Ingest `private/cv/CV.pdf` into my private profile."
3. **Start applying**:
   > "Find AI/ML and Software Engineering roles in London or Remote (intern/new-grad), tailor answers, and start applying."

## Repository Layout

```text
job-pilot/
├── AGENTS.md                        # Master harness instructions for T3 Code
├── CLAUDE.md                        # Companion pointer for Claude-based runs
├── .agents/skills/                  # Agent skills (symlinked in .claude/skills/)
│   ├── cv-ingest/                   # Parse user CV PDF into private/profile.json
│   ├── job-hunt/                    # End-to-end discovery -> score -> tailor -> apply loop
│   ├── job-apply/                   # T3 Code preview_* computer-use ATS playbooks
│   └── tailor-materials/            # Anti-slop cover letters, screening answers & PDFs
├── scripts/
│   ├── apply.py                     # Zero-dependency Python CLI (tracker, Q&A, PDF, dashboard, privacy)
│   └── setup.sh                     # Local workspace bootstrap + git hook install
├── templates/                       # Fictional example schemas committed to OSS
├── tests/                           # Unit tests for CLI, dedupe, privacy guard, PDF writer
├── .githooks/pre-commit             # Blocks committing private/, PDFs, SQLite, or real PII
└── private/                         # GITIGNORED — your CV, profile, answers, tracker DB, artifacts
```

## Privacy & Safety Guarantees

- **`private/` is gitignored** and blocked by `.githooks/pre-commit`.
- **`python3 scripts/apply.py check-privacy --repo`** runs in CI to catch accidentally staged PDFs, SQLite DBs, real emails, or phone numbers.
- **Safe submission default**: `private/preferences.json` defaults to `"submission_mode": "confirm_before_submit"` so you review filled forms before clicking Submit. Switch to `"auto_submit"` only if you explicitly want hands-free submission.
- **No CAPTCHA bypass & no chat passwords**: CAPTCHAs/2FA pause for you in the live T3 Preview pane; credentials use T3 Code's `request_secret` card or direct browser sign-in.

## CLI Reference

Requires only Python 3.9+ (zero third-party dependencies).

```bash
python3 scripts/apply.py init                     # Create private/ workspace & install pre-commit hook
python3 scripts/apply.py check-privacy --repo     # Verify zero private data is tracked
python3 scripts/apply.py answers missing          # List NEED_USER_INPUT fields
python3 scripts/apply.py answers set --path work_authorization.requires_visa_sponsorship --value "Yes"
python3 scripts/apply.py answers add-qa --question "..." --answer "..." --tags "workday"
python3 scripts/apply.py jobs add --company "..." --role "..." --url "..." --board "Ashby" --fit-score 88
python3 scripts/apply.py jobs list
python3 scripts/apply.py jobs stats
python3 scripts/apply.py render-pdf --input private/artifacts/slug/cover-letter.md --output private/artifacts/slug/cover-letter.pdf
python3 scripts/apply.py report --output private/dashboard.html
```

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](./LICENSE).
