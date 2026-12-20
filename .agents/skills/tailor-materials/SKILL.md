---
name: tailor-materials
description: Generate grounded, anti-slop cover letters, screening question answers, founder notes, and ATS-clean PDFs tailored to a specific job description using private/profile.json. Use when preparing written application materials or answering open-ended ATS form questions.
---

# Tailor Application Materials

Automate "the bullshit" — cover letters, "Why this company?" boxes, and technical screening prompts — while staying 100% factual and sounding like an actual engineer.

## Inputs

1. Read `private/profile.json` (source of truth for all facts, dates, metrics, projects, publications, awards).
2. Read `private/answers.json` (saved reusable answers & preferences).
3. Read `private/cover-letter-style.md` (user's voice and style rules; fall back to `templates/cover-letter-style.example.md`).
4. Save the target job description to `private/artifacts/<company-slug>-<role-slug>/jd.md`.

## Grounding & Anti-Slop Rules

- **Zero fabrication**: Every company, role, date, metric, tech stack, and publication MUST exist verbatim in `private/profile.json`. If a JD asks for a skill not in the profile, never claim it — highlight closest transferable work or ask the user.
- **No AI clichés**: Ban phrases like *"I am excited/thrilled to apply"*, *"passionate self-starter"*, *"fast-paced environment"*, *"proven track record"*, *"delve"*, *"leverage synergies"*, *"seamlessly"*, *"spearheaded"*.
- **Lead with signal**: Open with the strongest concrete overlap between the company's engineering problem and a system the candidate actually shipped.
- **Tight length**:
  - **Cover letter**: 180–260 words, 3 short paragraphs (Why this team/problem -> 2 concrete shipped examples with real tech/results -> direct close).
  - **"Why us?" / founder note**: 60–110 words (2–4 crisp sentences referencing something real from the JD/product).
  - **Technical / behavioral prompt**: 80–150 words, concrete architecture + tradeoff + measurable outcome.

## Outputs & PDF Generation

Save all artifacts for the application under `private/artifacts/<company-slug>-<role-slug>/`:
- `jd.md` — scraped job description and key requirements.
- `cover-letter.md` — tailored cover letter text.
- `answers.md` — drafted answers to every open-ended form prompt.
- `cover-letter.pdf` — when the ATS accepts or requires a PDF upload, render cleanly with zero external dependencies:
  ```bash
  python3 scripts/apply.py render-pdf \
    --input private/artifacts/<slug>/cover-letter.md \
    --output private/artifacts/<slug>/cover-letter.pdf \
    --title "Cover Letter - <Company> (<Role>)" \
    --author "<Candidate Full Name>"
  ```

Update the tracker with the artifact path:
```bash
python3 scripts/apply.py jobs update --id <job_id> --status drafted --artifact-dir private/artifacts/<slug>
```
