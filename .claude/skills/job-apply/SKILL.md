---
name: job-apply
description: Finds jobs that match the user's own profile from a company name, careers page, job board URL, single job posting, or screenshots/images listing one or many jobs or companies; filters them by the user's role, seniority and location rules; scores the match; digs up the HR/company email; writes a tailored, nicely formatted cover letter; and emails the application (CV + cover letter) directly to the company instead of going through paid portals, then logs it. Use this whenever the user shares a job link, careers page, job board, hiring post or screenshot of a vacancy, or says things like "apply for this", "check this company for openings", "apply to <company name>", "search LinkedIn for jobs", "find remote jobs", "find the HR email", "write a cover letter for this job" or just names one or more companies, even if they don't say "apply".
---

# Job Apply

Turn a link, post or company name into sent applications for the user, but only for roles that fit
their own tracks, seniority and location rules. The preferred channel is a direct email to the
company's HR with the CV and a tailored cover letter attached. It reaches a person, costs nothing,
and gets around portals that charge applicants.

## 0. Load the user's setup (every run)

All personal details live in `profile/` at the project root. Nothing about the user is hard-coded
in this skill. Read these before doing anything else:

| File | What it holds |
|---|---|
| `profile/config.json` | Name, contact details, time zone, default headline, CV path, auto-send thresholds, SMTP settings |
| `profile/profile.md` | **The only source of facts about the user**: experience, skills, roles, salary/notice answers, pitch angles per track |
| `profile/job-preferences.md` | Tracks (which roles), seniority rules, location rules, where to search, scoring hints, things to avoid |
| `profile/watchlist.md` | Boards and companies to recheck (optional) |
| `applications/tracker.csv` | Everything already applied to. Check it before any new application |

If `profile/config.json`, `profile/profile.md` or `profile/job-preferences.md` is missing, or still
holds the example person "Sam Taylor", stop and tell the user to run the **job-setup** skill (or
follow README.md). Don't guess their details.

In the rest of this file, "the user" means the person described in `profile/`. A cover letter that
overstates experience gets caught in the interview and costs the offer, so **never invent skills,
numbers, employers or years**. If a posting asks for something not in `profile.md`, leave it out or
frame adjacent experience honestly.

Commands below use `py` (the Windows Python launcher). On macOS/Linux use `python3`.
Run them from the project root.

## 1. Get the posting(s)

- **Just a company name** (or a list of names): find the company's official website first.
  - Search with WebSearch (e.g. `<company> official website`, `<company> careers`, plus the
    user's country or city if that helps tell companies apart).
  - Make sure it's the right company: the domain matches the name, and the site's About or
    Contact page agrees with any hints the user gave (city, country, industry). Ignore
    directories, look-alike domains and job-board copies.
  - If several companies share the name, pick the one whose industry and location fit
    `job-preferences.md`. If it's still unclear, show the top 2–3 candidates with URLs and ask.
  - Then look for open roles in three places: the site's Careers/Jobs page (try `/careers`,
    `/jobs`, `/join-us`, and the footer links), its ATS page (Greenhouse, Lever, Workable, Ashby…),
    and job boards (LinkedIn plus the **local job boards** listed in `job-preferences.md`) searched
    by company name. Treat everything found as if the user had given that URL, and continue below.
  - If the company has **no open role that matches** any track, don't send anything. Say so in the
    report, with the website and careers URL checked, and offer a general application to its HR
    email. Send that only if the user says yes, since without a posting there's nothing to score.
- **Job posting, job board or careers page URL**: fetch it (WebFetch, or the `web-fetch` agent if
  there is no direct fetch tool). For a careers page or board, list every open role, then open the
  ones whose titles could match (step 2) to read their full details. If the page loads jobs with
  JavaScript and comes back empty, try the site's ATS links or ask the user to paste the posting.
- **"Search LinkedIn" / "find jobs on LinkedIn"**: use LinkedIn's public job pages only. Never log
  in, never ask for the user's LinkedIn password, and never use Easy Apply. Automated activity on
  their account breaks LinkedIn's rules and can get it restricted.
  - **Find listings with WebSearch**, limited to `linkedin.com` (`allowed_domains`). Build one
    query per track from the search keywords and query patterns in `job-preferences.md` (a local
    version with the user's city/country, and a remote version), and send them in the same turn.
    Add the seniority exclusions from `job-preferences.md` (e.g. `-senior -lead -principal`).
    Many listings say "Senior" only in the title, so check every result against step 2 anyway.
    Individual jobs (`linkedin.com/jobs/view/...`) are the ones to use; category pages
    ("47 Python Developer jobs in X") can be fetched to collect more job links.
  - **Fetch gently.** LinkedIn rate-limits automated requests (HTTP 429). Fetch at most about
    10 LinkedIn pages per run. If one returns 429, stop fetching LinkedIn for this session and
    work from what search already returned. Don't retry or hammer variants of the URL.
  - **Check the job is still open.** A job counts as open if its page doesn't say "No longer
    accepting applications" and it was posted within about the last 30 days. If LinkedIn won't
    load the page, look for the same role on the company's careers page or another board. If you
    can't confirm it's open, mark it "possibly closed" and treat it as an "ask" case. As a rough
    clue, LinkedIn job IDs starting with 2 or 3 (e.g. `.../3110670984`) are years old, so skip them.
  - **Then apply by email as usual** (step 5 finds the address). When no email turns up, report it
    as "LinkedIn only: apply manually" with the link.
  - Log the LinkedIn job URL in `source_url` so a later run doesn't pick the same job up again.
- **"Remote jobs" / "worldwide" / general job search**: start with `profile/watchlist.md` (if it
  exists) and the remote boards in `job-preferences.md`. Fetch the boards and recheck each
  watchlisted company for new roles, then run fresh searches. Many remote roles are limited to
  certain countries, so look for "open to all countries", "worldwide", the user's country, or a
  hiring time-zone range that includes the user's `timezone` from config.json. When a run finds a
  new company that hires people where the user lives, add it to `profile/watchlist.md` (create the
  file from `examples/watchlist.example.md` if needed) and update the status of the ones there.
- **Screenshot, image or pasted text**: read it directly. One image can hold one job or many
  (a job board page, a "we're hiring" poster, a newspaper vacancy section, a list of companies).
  Several images can arrive at once.
  1. **Extract everything first.** Pull out each job as its own entry: company, role title, years,
     stack or duties, location, work mode, salary, deadline, and any email, phone or link shown.
     Read small print, logos and footers, since the apply email is often there. If an image only
     shows company names or logos, treat each one as a **company-name input** (above).
  2. **Show the list** as a numbered table (company, role, location/mode, apply contact). Mark
     anything unreadable as "unclear" instead of guessing. A misread email sends the application
     to a stranger, so ask the user to confirm any address that isn't sharp.
  3. **Then work through them one by one**, in order, taking each through steps 2–8 before
     starting the next. Post a one-line status after each
     (e.g. "3/7 Acme, Backend Developer: 91%, sent to careers@…").
  4. If the image shows only part of a job, find the full posting before scoring it. An email
     printed in the image counts as **Verified** if the image is clearly the employer's own post.

For each posting, extract: company, website/domain, role title, seniority/years required, stack or
duties, location, work mode (remote/hybrid/onsite), any remote restriction ("US only", "EU time
zones", "must be authorized to work in X"), salary if listed, deadline, **how to apply** (email,
form URL, ATS link), and anything the application must include (subject format, expected salary…).

Note whether the portal is **gated**: "premium", "upgrade to apply", "pay to apply", "buy credits",
a login wall, or anything else that puts a fee or account between the user and the employer.
Gated or not, try email first (step 5). On a gated portal, the portal is never the fallback.

**Never pay anything to apply.** If the *employer* asks candidates for a fee (registration,
training, "security deposit", visa processing), it's a classic job scam. Mark it Skip and say why.

## 2. Filter: role and seniority

Keep a posting only if it fits one of the **tracks** in `job-preferences.md`: the title is one of
the listed kinds, and the skills marked as must-be-central really are central to the role.

Then apply the **seniority** rules in `job-preferences.md`: skip titles with the excluded words,
postings outside the accepted years range, and anything the file says to avoid (industries,
company types). In letters and emails, never use the words the file says not to describe the user
with. Applying above or below the user's level wastes the application and can make the next one to
the same company look less credible.

## 3. Filter: location

Work out where the job itself is based (the company HQ alone isn't enough; check the role's own
location) and apply the **location rules** table in `job-preferences.md`.

Default rules if the file is silent: in the user's own country, accept onsite, hybrid or remote;
elsewhere, accept remote only, and only if open to someone in the user's country. Reject remote
roles restricted to regions that exclude the user ("US only", "must reside in EU", "must have US
work authorization"). Flag unclear cases ("remote" with no region, or a time-zone range that only
partly overlaps) as **location unclear** instead of dropping them.

## 4. Score the match

Score every posting that passes steps 2 and 3 out of 100, judged against `profile.md` and the
scoring hints in `job-preferences.md`. Use this rubric so scores stay consistent across sessions:

| Area | Points | Full marks when… |
|---|---|---|
| Core stack / duties | 40 | The must-have skills or duties are ones the user has done in production (per `profile.md`) |
| Experience level | 20 | The years/level asked for match the user's experience totals |
| Secondary skills | 15 | The nice-to-haves are on the profile |
| Domain | 15 | The product area is one of the domains listed in the scoring hints / roles |
| Practicalities | 10 | Deadline not passed, language OK, no hard blocker from `job-preferences.md` (missing degree, certification, clearance…) |

Thresholds come from `config.json` → `auto_send` (defaults: `min_score` 85, `ask_min_score` 70):

- **≥ `min_score`: Apply.** If `auto_send.enabled` is true, carry on without asking. If false,
  prepare everything and ask before sending (step 7).
- **≥ `ask_min_score` and below `min_score`: Ask.** Show the posting and score; apply only on a yes.
- **Below `ask_min_score`: Skip.** List it with a one-line reason.

Show a compact table before doing anything else:

| # | Company | Role | Track | Location / mode | Match | Apply via | Verdict |
|---|---|---|---|---|---|---|---|

In "Match", give the score with a short reason (e.g. "88%: Django + PostgreSQL + AWS, 2–4 yrs;
no Kubernetes"). Then carry on with the Apply rows straight away.

## 5. Find the HR email (deep search)

Do this for every posting being applied to, before writing the letter, so the letter and email can
be addressed to the right person. Go down this list until a recruitment address turns up:

1. **The posting itself**, including small print ("send your CV to…") and attached PDFs or images.
2. **The same job on other sites**: search company + role title on LinkedIn, the local job boards
   from `job-preferences.md`, the company's Facebook page and Google Jobs. Employers often list an
   email on one board and hide it on another.
3. **The company website**: Careers/Jobs, Contact, About, the footer, and the Privacy page.
4. **Web search** (WebSearch; use "extended" mode when standard finds nothing), e.g.
   `"<company>" careers email`, `"<company>" hr email`,
   `"careers@<domain>" OR "jobs@<domain>" OR "hr@<domain>"`, `"<company>" "send your CV"`,
   and LinkedIn posts by the company's recruiters.
5. **The company's LinkedIn or Facebook "About" section.**

Rate what you find, and write the address with its source URL into `posting.md`:

| Confidence | What it is | Use |
|---|---|---|
| **Verified** | A recruitment address (hr@, careers@, jobs@, recruitment@, a named recruiter) shown in the posting or on an official company or board page | Send |
| **General** | A general contact address (info@, contact@, hello@) on the official company site | Send, with one line asking them to forward it to the hiring team |
| **Guessed** | Built from a pattern, or found only on an unofficial scraper site | Never send automatically. Show the user and ask |

**When no email turns up**, prepare the portal route as a fallback: write `form-answers.md`
(answers drawn from `profile.md`) and give the user the link. On a gated portal, don't use the
portal at all: say no email could be found, list where you searched, and suggest messaging the
company's HR on LinkedIn.

## 6. Write the cover letter

One letter per role, 250–350 words, so it fits on one A4 page with the header. Write it for this
specific company and role: hiring managers spot a generic letter at once.

Structure:
1. **Opening (2–3 sentences)**: the exact role title, plus one concrete reason this company or
   product interests the user. Use something real from their site or post.
2. **Proof (3 bullets or a short paragraph)**: map the posting's top 3 requirements to specific
   achievements in `profile.md`, following the **pitch angle** for this track.
3. **Fit for the setup (1–2 sentences)**: use the remote / in-country lines from the location
   section of `job-preferences.md` (remote experience, relocation, willingness to work onsite…).
4. **Close (1–2 sentences)**: a confident call to action, with no begging or filler.

Tone: warm, direct, specific, plain English, no buzzword strings. Address the named recruiter or
hiring manager if step 5 found one, otherwise "Hiring Team at {Company}". Use the track's
**headline** from `job-preferences.md` (fall back to `default_headline` in config).

### Produce the files

Create `applications/<YYYY-MM-DD>_<company-slug>_<role-slug>/` in the project root, then:

1. Write `body.html` in that folder: just the letter's `<p>` and `<ul><li>` elements, with no greeting
   line (the template shows the recipient) and no sign-off (the template adds it).
2. Run the builder. It fills the template from `config.json` and writes `cover-letter.html`,
   `cover-letter.pdf` and `cover-letter.txt`:
   ```
   py .claude/skills/job-apply/scripts/cover_letter.py "<folder>" --company "<Company>" --role "<Role title>" --headline "<track headline>" [--hiring-manager "<Name>"] [--company-location "<City, Country>"]
   ```
   If it reports more than one page, shorten `body.html` and run it again. Open the PDF (Read) to
   check the layout once per session.
3. Write `posting.md`: the extracted posting details, source URL, the score breakdown, and the HR
   email with its confidence and source, so the user can prepare for the interview later.

## 7. Send the email

Write `email.txt` in the application folder:
```
To: hr@company.com
Subject: Application for <Role> — <Name from config>

<body>
```
Use the posting's subject format if it gives one, including any job code. Keep the body to 4–6
lines: greeting (named person if known), the role and where it was seen, one line with the
strongest hook for this role, and a note that the CV and cover letter are attached. Mention notice
period only if the posting asks. Mention salary **only** if the posting explicitly asks for an
expectation (figures in `profile.md`); otherwise say nothing about money. Don't paste the letter
into the email. For a **General** address, add a line asking them to forward it to the hiring team.
Leave the sign-off out of the body: the script appends the signature from `config.json`.

The script attaches the CV (`cv_pdf` in config) and the folder's `cover-letter.pdf` itself. Always
dry-run first; it checks both files exist and shows the exact email:
```
py .claude/skills/job-apply/scripts/send_application.py "<folder>/email.txt" --dry-run
```

Then decide:

- **Send without asking** only when **all** of these hold: `auto_send.enabled` is true, the match is
  ≥ `min_score`, the email is **Verified or General**, the location is clearly OK, the tracker shows
  no earlier application to this company for this role, and the posting asks for nothing missing
  from `profile.md`. If the posting's listed pay is clearly below the user's minimum in
  `profile.md`, treat it as an ask case. Run the same command without `--dry-run`.
- **Ask first** in every other case. Show the dry-run output and send only after a yes for that
  specific email.

Send one email per role. Never email the same company twice for the same role, and never send to
several guessed addresses hoping one works.

If the script says the password variable is not set, point the user to README.md step 5. Never ask
them to paste a password into the chat, and never write it into a file.

## 8. Log it

Add a row to `applications/tracker.csv`, creating it with this header if it doesn't exist:

```
date,company,role,track,location,mode,match_pct,source_url,hr_email,email_confidence,apply_via,status,folder,notes
```

`status` is one of `sent`, `awaiting-approval`, `portal-fallback` (no email found, form answers
prepared) or `skipped` (reason in notes). Check the tracker before working on any posting so the
same company and role is never applied for twice.

## 9. Report back

End with a short summary:
- **Sent**: company, role, match %, the address used and how it was found.
- **Waiting on you**: anything needing a yes, with the reason (guessed email, mid-band score,
  location unclear, auto-send off, missing info).
- **Portal only**: roles where no email was found, with links and form answers.
- **Skipped**: one line each with the reason.
- **No matching openings** (company-name inputs): company, website and careers page checked, and
  whether a general application is on offer.
