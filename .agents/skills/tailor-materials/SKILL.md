---
name: tailor-materials
description: Generate grounded, anti-slop cover letters, screening question answers, and founder notes tailored to a specific job description using private/profile.md. Use when preparing written application materials or answering open-ended ATS form questions.
---

# Tailor Application Materials

Automate "the bullshit" — cover letters, "Why this company?" boxes, and technical screening prompts — while staying 100% factual and sounding like an actual engineer.

## Inputs

1. Read `private/profile.md` (source of truth for every role, date, metric, project, publication, and award).
2. Read `private/answers.md` (saved reusable answers).
3. Read `private/cover-letter-style.md` (or fall back to `templates/cover-letter-style.example.md`).
4. Save the target JD summary to `private/artifacts/<company-slug>-<role-slug>/jd.md`.

## Grounding & Anti-Slop Rules

- **Zero fabrication**: Every company, role, date, metric, tech stack, and publication MUST exist verbatim in `private/profile.md`. Never claim skills or experience not present on the CV.
- **No AI clichés**: Ban *"I am thrilled/excited to apply"*, *"passionate self-starter"*, *"fast-paced environment"*, *"proven track record"*, *"delve"*, *"leverage synergies"*, *"seamlessly"*, *"spearheaded"*.
- **Lead with signal**: Open with the strongest concrete overlap between the company's actual engineering problem and a system you shipped.
- **Tight length**:
  - **Cover letter**: 180–260 words, 3 tight paragraphs (Why this team/problem → 2 concrete shipped systems with real tech/results → direct close).
  - **"Why us?" / founder note**: 60–110 words (2–4 crisp sentences referencing something real from the JD/product).
  - **Technical / behavioral prompt**: 80–150 words — architecture, tradeoff, and concrete outcome.

## Outputs

Save under `private/artifacts/<company-slug>-<role-slug>/`:
- `jd.md` — key requirements extracted from the job page.
- `cover-letter.md` — tailored cover letter (paste directly into cover letter text boxes, or upload as `.txt`/`.md` when accepted; if an ATS strictly demands a PDF upload, print/save cleanly to `cover-letter.pdf` via browser print or macOS `cupsfilter`/`textutil` without committing anything outside `private/`).
- `answers.md` — drafted answers for all open-ended questions on the form.

Update the job row in `private/applications.md` to `drafted`.
