# ATS Computer-Use Playbooks (`preview_*`)

## 1. Greenhouse (`boards.greenhouse.io` / `job-boards.greenhouse.io`)
- **Iframes**: Embedded Greenhouse forms on company sites often live inside an iframe. `preview_snapshot` includes iframe `aria-ref` nodes, or navigate directly to the underlying `job-boards.greenhouse.io` URL if cleaner.
- **Resume upload**: Look for the `<input type="file">` or "Attach" button. Use `preview_act(action="upload", locator="aria-ref=...", paths=["/abs/path/private/cv/CV.pdf"])`. Wait 2–3 seconds if Greenhouse auto-parses fields, then verify/overwrite any misparsed values.
- **React-Select dropdowns** (Location, Country, Sponsorship, EEO): Click the combobox, type the value, wait briefly, `preview_snapshot`, then click the option (or press `Enter`).
- **Verification code**: Some Greenhouse portals email a 6–8 character security code on submit. Pause and ask the user for the code (or check if email skill is configured by user) rather than guessing.

## 2. Ashby (`jobs.ashbyhq.com`)
- Clean single-page React forms; usually the fastest and highest-reliability ATS.
- Click the **Application** tab if the URL opens on **Overview**.
- Upload resume first (`action="upload"`) — Ashby autofills name/email/links; double-check every field after autofill completes.
- Custom radio/button groups (Yes/No): click the exact button ref and re-verify selected state via `preview_snapshot`.

## 3. Lever (`jobs.lever.co`)
- Append `/apply` to the job posting URL if it opens on the description page.
- Resume upload triggers autofill; wait for upload indicator to finish before filling remaining fields.
- Watch for hCaptcha at the bottom of the form: if triggered on submit, pause and hand off to the user in the Preview pane (`needs_captcha_or_login`).

## 4. Workday (`*.myworkdayjobs.com`)
- Requires account creation or sign-in per employer tenant.
- Check if the user is already signed in via `preview_status` profile. If sign-in/account creation is needed, pause and let the user sign in directly in the Preview pane (or use `request_secret` if they prefer).
- Prefer **"Autofill with Resume"** (`action="upload"`), then walk step-by-step: *My Information -> My Experience -> Application Questions -> Voluntary Disclosures -> Self Identify -> Review*.
- Workday date pickers & search-select widgets require typing + pressing `Enter` + clicking the checkbox/radio in the popover list.

## 5. LinkedIn Easy Apply
- Requires the user's logged-in LinkedIn browser profile (`preview_status` -> `profiles`).
- Never scrape aggressively or rapid-fire click. Open the job, click **Easy Apply**, step through modal pages using `preview_snapshot` after each **Next** click.
- Verify pre-selected resume is the latest `CV.pdf` (upload fresh if outdated).
- Always pause on unknown screening questions, save answers to `private/answers.json`, and respect `submission_mode`.

## 6. Wellfound / YC Work at a Startup
- Heavy emphasis on short, sharp founder notes ("Why do you want to work here?").
- Always invoke `tailor-materials` to draft a 3–4 sentence technical note tailored to the startup's product/stack before filling the box.

## 7. Generic / Email-to-Apply Career Pages
- If a company asks to email `jobs@example.com`, draft the email + tailored cover letter under `private/artifacts/<slug>/email-draft.md` and present it to the user (never send cold emails silently without confirmation).
