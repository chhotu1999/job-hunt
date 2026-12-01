---
name: job-setup
description: Guided first-time setup for the job-hunt project. Reads the user's CV, interviews them about target roles, seniority, locations and salary, and writes profile/config.json, profile/profile.md, profile/job-preferences.md and profile/watchlist.md, then checks that PDF rendering and email sending work. Use when the user says "set up job hunt", "set me up", "configure my profile", "update my preferences", "change my target roles", or when the job-apply skill finds profile/ missing or still holding the example person.
---

# Job-hunt setup

Build the user's `profile/` folder from their CV and a short interview, so the **job-apply** skill
has everything it needs. Templates are in `examples/`; the finished files go in `profile/`.
Everything in `profile/` is personal and is excluded by `.gitignore`.

If `profile/` files already exist, this is an **update**: read them, ask what changed, and edit
only those parts. Don't start over.

## Step 1. The CV

Ask where the CV PDF is (or check `profile/cv/`). Copy it to `profile/cv/` if it's elsewhere, and
read it fully. If they only have a Word file, ask them to export a PDF (the PDF is what gets
attached to applications).

## Step 2. Draft profile.md from the CV

Following the structure of `examples/profile.example.md`, draft `profile/profile.md` from the CV:
contact, headline, experience totals, skills, every role with its achievements, education,
certifications. Copy facts exactly. Never add or inflate anything. Where the CV is vague
(e.g. no numbers), leave it as written and note it for step 3.

## Step 3. Interview

Use AskUserQuestion where the answer is a choice, plain questions otherwise. Ask in small groups
(not one long form), and offer sensible defaults drawn from the CV:

1. **Tracks**: which kinds of role to target (suggest 1–3 based on the CV). For each: titles that
   fit, skills that must be central, a one-line headline for cover letters.
2. **Seniority**: their level (junior / mid / senior …), the accepted years range, title words to
   skip, and words never to use about them.
3. **Location**: home city and country, time zone (UTC offset), whether they accept
   onsite/hybrid locally and in which cities, whether they want remote roles abroad, relocation.
4. **Money and availability**: expected salary per location type (local vs. remote abroad) and
   hourly rate if relevant; notice period; work authorization.
5. **Where to look**: local job boards in their country (suggest the well-known ones), remote
   boards, companies they already like.
6. **Avoid list**: industries or company types to skip.
7. **Sending**: their sending email address and provider (Gmail, Outlook, other). Whether to
   **auto-send** high-scoring applications or always ask first (recommend asking first until
   they've reviewed a few letters).
8. **Gaps from step 2**: ask for numbers or outcomes the CV left vague. Only add what they confirm.

## Step 4. Write the files

- `profile/profile.md`: the step 2 draft plus the answers (application answers, pitch angles per
  track: what to lead with, in what order).
- `profile/job-preferences.md`: follow `examples/job-preferences.example.md`.
- `profile/config.json`: copy `examples/config.example.json` and fill in name, email, phone,
  location, linkedin, website, timezone, default_headline, signature_title, `cv_pdf`
  (e.g. `profile/cv/<file>.pdf`), `auto_send`, and SMTP settings for their provider:
  - Gmail: host `smtp.gmail.com`, port 465 (App Password needed).
  - Outlook / Microsoft 365: host `smtp.office365.com`, port 587. Personal Outlook.com accounts may
    have SMTP basic auth disabled; if login fails, suggest a Gmail account for applications.
  - Other: ask for the provider's SMTP host/port.
- `profile/watchlist.md`: copy `examples/watchlist.example.md`, remove the example rows, and add any
  companies they named.

Show a short summary of each file and ask them to skim `profile.md` for accuracy, because every cover
letter is built from it.

## Step 5. Email password (the user does this, not you)

Explain README.md step 5 for their provider. **Never ask for the password in chat and never write it
to a file.** They set an environment variable (name in `smtp.password_env`, default
`JOB_HUNT_SMTP_PASSWORD`) themselves:

- Windows (PowerShell): `[Environment]::SetEnvironmentVariable("JOB_HUNT_SMTP_PASSWORD", "<app password>", "User")`
- macOS/Linux: add `export JOB_HUNT_SMTP_PASSWORD='<app password>'` to `~/.zshrc` or `~/.bashrc`

Then restart the editor or terminal.

## Step 6. Verify

Run from the project root (`python3` instead of `py` on macOS/Linux):
```
py .claude/skills/job-apply/scripts/check_setup.py
```
Fix whatever it flags. When the password is set, offer a test email to themselves:
```
py .claude/skills/job-apply/scripts/send_application.py --test
```
Finish by telling them how to start: paste a job link, a careers page, a screenshot, or say
"find remote <role> jobs".
