# job-pilot

A zero-dependency, skill-driven, **multi-agent swarm** workspace for autonomous job discovery and computer-use applications — fine-tuned for the **T3 Code** harness.

No Python scripts, no scrapers, no bloated dependencies. Drop your CV into the gitignored `private/` folder, open a thread in T3 Code, tell the agent what roles and areas you want, and it fans out a **swarm of parallel agents** using T3 Code's live shared browser (`preview_*`) — discovering roles across boards simultaneously, tailoring non-slop cover letters & screening answers, and filling multiple ATS forms in parallel tabs while batching any questions, logins, or CAPTCHAs cleanly for you.

## Why T3 Code–Native?

- **Multi-agent swarm speed**:
  - **Wave 1 (Discovery Scouts)**: 3–5 parallel scouts sweep Ashby, Greenhouse, Lever, YC, LinkedIn, and Wellfound simultaneously.
  - **Wave 2 (Application Workers)**: 3–6 parallel computer-use workers each open an isolated tab (`preview_open(reuseExistingTab=false)` + dedicated `tabId`), tailor materials, attach your CV, and fill forms at the same time.
  - **Batched human-in-the-loop**: The coordinator collects missing questions, CAPTCHAs, or submit confirmations across the entire wave and asks you **once** instead of nagging job-by-job.
- **100% computer use via `preview_*`**: Watch every worker live inside T3 Code's Preview pane and reuse your logged-in browser profiles.
- **Ask once, remember forever**: New ATS questions (visa sponsorship, salary, start date, notice period) are saved straight into `private/answers.md` so every future worker reuses them.
- **Automates "the bullshit" without hallucinating**: Generates concise, engineering-grade cover letters, founder notes, and screening answers strictly grounded in `private/profile.md`.
- **Strict local privacy**: Everything personal lives in `private/` (`.gitignore`d + enforced by a pure-bash `.githooks/pre-commit` + GitHub Actions privacy check).
- **Visual pipeline & scheduling**: Renders live HTML dashboards from `private/applications.md` via `html_preview` / `html_render`, and supports recurring runs via `schedule_task`.

## Quick Start

```bash
git clone https://github.com/prdai-archive/job-pilot.git
cd job-pilot
git config core.hooksPath .githooks
```

1. **Open `job-pilot` in T3 Code** and attach your CV PDF in a thread:
   > "Set up my private profile from this CV."
2. **Kick off a swarm**:
   > "Find AI/ML and Software Engineering roles in London or Remote and keep applying."

## Repository Layout

```text
job-pilot/
├── AGENTS.md                        # Master T3 Code swarm & computer-use runbook
├── CLAUDE.md                        # Companion pointer for Claude-based runs
├── .agents/skills/                  # Agent skills (symlinked in .claude/skills/)
│   ├── cv-ingest/                   # Parse user CV into private/profile.md
│   ├── job-hunt/                    # Coordinator: parallel discovery + application swarm
│   ├── job-apply/                   # Worker: isolated-tab preview_* ATS playbooks
│   └── tailor-materials/            # Grounded, anti-slop cover letters & screening answers
├── templates/                       # Fictional example Markdown templates (public OSS)
├── .githooks/pre-commit             # Pure-bash privacy guard blocking private/, PDFs & real PII
├── .github/workflows/privacy.yml    # CI privacy verification
└── private/                         # GITIGNORED — your CV, profile, answers, tracker & drafts
```

## Privacy & Safety Guarantees

- **`private/` is gitignored** and blocked by `.githooks/pre-commit`.
- **Safe submission default**: `private/preferences.md` defaults to `confirm_before_submit` so workers fill forms in parallel and pause for a single batch OK before final Submit. Switch to `auto_submit` only when you want hands-free submission.
- **No CAPTCHA bypass & no chat passwords**: CAPTCHAs/2FA pause visibly in that worker's Preview tab; credentials use direct sign-in or T3 Code's `request_secret` card.

## License

MIT — see [LICENSE](./LICENSE).
