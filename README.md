# job-hunt

A [Claude Code](https://claude.com/claude-code) skill that turns job links, careers pages,
screenshots or plain company names into **direct email applications**: it finds the role, checks
it fits *your* rules, scores the match, digs up the HR email, writes a tailored one-page cover
letter, and sends your CV and the letter straight to the company. Then it logs everything in a
tracker.

You stay in control. Nothing about you is hard-coded: your experience, target roles, seniority,
locations, salary answers and email account all live in a private `profile/` folder that never
gets committed.

```
You: apply to https://acme.com/careers/backend-developer
Claude: | # | Company | Role              | Match                          | Verdict |
        | 1 | Acme    | Backend Developer | 88%: Django + Postgres, 2–4 yrs | Apply   |
        HR email: careers@acme.com (Verified, from the posting)
        Cover letter written (1 page) → dry run → sent ✔ → logged in tracker.csv
```

## What it does

| | |
|---|---|
| **Inputs** | A job posting URL, a careers page or job board, a company name (or a list), a LinkedIn search, screenshots of vacancy posts |
| **Filters** | Your tracks (kinds of role), seniority (e.g. skip "Senior" if you're mid-level), location rules (e.g. local onsite OK, abroad remote-only) |
| **Scores** | 0–100 against your profile, with a fixed rubric. High scores proceed, middle scores ask you, low scores are skipped |
| **Finds the email** | Posting → other job boards → company site → web search, rated Verified / General / Guessed. Guessed addresses always need your OK |
| **Writes** | A one-page A4 cover letter (HTML + PDF + plain text) built only from facts in your profile |
| **Sends** | Through your own email account over SMTP, with CV + cover letter attached. Always dry-runs first |
| **Logs** | `applications/tracker.csv`, so the same role is never applied for twice |

**Safety rules built in:** never pays to apply (and flags employers who ask for fees as scams),
never logs into LinkedIn or uses Easy Apply, never invents experience, never sends to a guessed
address without asking, and never puts your password in a file or the chat.

## Requirements

- [Claude Code](https://docs.claude.com/en/docs/claude-code) (CLI, desktop app or VS Code / JetBrains extension)
- Python 3.8+ (no extra packages needed)
- A Chromium-based browser for PDF rendering: Microsoft Edge, Google Chrome, Chromium or Brave
- An email account that allows SMTP (Gmail recommended: it works with an App Password)
- Your CV as a PDF

Works on Windows, macOS and Linux. The commands below use `py` (Windows). On macOS or Linux, use
`python3` instead.

---

## Setup guide (step by step)

> **Shortcut:** after step 2, open the folder in Claude Code and say **"set up job hunt"**. The
> `job-setup` skill reads your CV, asks you a few questions, and writes steps 3–4 for you. You'll
> still do step 5 (the password) yourself. The manual steps are below if you prefer.

### Step 1. Get the project

```bash
git clone https://github.com/<your-username>/job-hunt.git
cd job-hunt
```
(Or download the ZIP and extract it.)

### Step 2. Add your CV

Put your CV PDF in `profile/cv/`, for example `profile/cv/CV.pdf`. The file name is what employers
see, so something like `Firstname Lastname CV.pdf` works well.

### Step 3. Create your profile

Copy the four templates from `examples/` into `profile/`:

| Copy | To | Then |
|---|---|---|
| `examples/config.example.json` | `profile/config.json` | Fill in the fields (table below) |
| `examples/profile.example.md` | `profile/profile.md` | Replace the example person with your real experience |
| `examples/job-preferences.example.md` | `profile/job-preferences.md` | Set your target roles and rules (step 4) |
| `examples/watchlist.example.md` | `profile/watchlist.md` | Delete the example rows (Claude adds companies here over time) |

```bash
# macOS / Linux
cp examples/config.example.json profile/config.json
cp examples/profile.example.md profile/profile.md
cp examples/job-preferences.example.md profile/job-preferences.md
cp examples/watchlist.example.md profile/watchlist.md
```
```powershell
# Windows PowerShell
Copy-Item examples\config.example.json profile\config.json
Copy-Item examples\profile.example.md profile\profile.md
Copy-Item examples\job-preferences.example.md profile\job-preferences.md
Copy-Item examples\watchlist.example.md profile\watchlist.md
```

**`profile/config.json` fields:**

| Field | What to put | Example |
|---|---|---|
| `name` | Your name as it should appear on letters and emails | `"Sam Taylor"` |
| `email` | The address applications are sent from (and replies come to) | `"sam@gmail.com"` |
| `phone`, `location`, `linkedin`, `website` | Shown in the cover-letter header and email signature. Leave `""` to hide one | `"Bengaluru, India"` |
| `timezone` | Your UTC offset. Used to check remote roles' hiring time zones | `"UTC+05:30"` |
| `default_headline` | One-line title under your name on the cover letter (each track can override it) | `"Backend Developer · Python & Django"` |
| `signature_title` | Title in the email signature | `"Backend Developer"` |
| `signature` | *(optional)* A list of lines that replaces the generated signature completely | `["Best,", "Sam Taylor", "+91 …"]` |
| `cv_pdf` | Path to your CV, relative to the project folder (or absolute) | `"profile/cv/Sam Taylor CV.pdf"` |
| `auto_send.enabled` | `true` = send top-scoring applications without asking. **Start with `false`** until you trust the letters | `false` |
| `auto_send.min_score` | Score at or above which a role counts as "Apply" | `85` |
| `auto_send.ask_min_score` | Score at or above which a role is "Ask"; below it is "Skip" | `70` |
| `smtp.host`, `smtp.port` | Your provider's SMTP server (see step 5) | `"smtp.gmail.com"`, `465` |
| `smtp.username` | Login name, if different from `email` | `""` |
| `smtp.from_address` | Send-from address, if different from `email` | `""` |
| `smtp.password_env` | Name of the environment variable that holds the password | `"JOB_HUNT_SMTP_PASSWORD"` |
| `bcc_self` | `true` = Bcc yourself on every application so you have a copy in your inbox | `true` |
| `cover_letter.header_color`, `accent_color` | Cover-letter colours (hex) | `"#2b3445"`, `"#4a90d9"` |
| `cover_letter.closing` | Closing line on the letter | `"Sincerely,"` |
| `browser_path` | Only if Edge/Chrome isn't found automatically: full path to the browser executable | `""` |

**`profile/profile.md`** is the most important file. It is the **only** source Claude uses for
facts about you, so:
- List every role with concrete achievements, real numbers where you have them, and the
  exact experience totals (Claude is told never to round up).
- Fill in **Application answers**: notice period, salary expectations per location type, hourly
  rate, work authorization. Salary is only mentioned when a posting explicitly asks.
- Write a **pitch angle** for each track: what to lead with, in what order.

### Step 4. Set your job preferences

Edit `profile/job-preferences.md` in plain English. It decides which jobs get through:

- **Tracks**: the kinds of role you want (1–3), with fitting titles, must-have skills, a cover-letter
  headline and search keywords for each.
- **Seniority**: your level, the accepted years range, title words to skip ("Senior", "Lead"…),
  and words never to use about you.
- **Location rules**: where you accept onsite/hybrid, and whether remote roles abroad are OK.
- **Where to look**: your country's job boards, remote boards, LinkedIn query patterns.
- **Scoring hints**: domains you've worked in, secondary skills, hard blockers.
- **Avoid**: industries or company types to skip.

### Step 5. Let it send email (one time)

The sender uses SMTP with a password stored in an **environment variable**, never in a file.

**Gmail (recommended)**
1. Google Account → Security → turn on **2-Step Verification**.
2. Open <https://myaccount.google.com/apppasswords>, create one named "job-hunt", and copy the
   16-character password.
3. Keep `smtp.host` = `smtp.gmail.com`, `smtp.port` = `465` in `config.json`.

**Outlook / Microsoft 365**: `smtp.host` = `smtp.office365.com`, `smtp.port` = `587`. Use an app
password if your account has 2FA. Some personal Outlook.com accounts block SMTP login; if so, use a
Gmail account for applications.

**Other providers**: look up "&lt;provider&gt; SMTP settings". Port 465 uses SSL; anything else uses
STARTTLS.

Then store the password:

```powershell
# Windows (PowerShell) — then restart VS Code / your terminal
[Environment]::SetEnvironmentVariable("JOB_HUNT_SMTP_PASSWORD", "xxxx xxxx xxxx xxxx", "User")
```
```bash
# macOS / Linux — add to ~/.zshrc or ~/.bashrc, then open a new terminal
export JOB_HUNT_SMTP_PASSWORD='xxxx xxxx xxxx xxxx'
```

To revoke access later, delete the App Password in your Google account.

### Step 6. Check everything

```bash
py .claude/skills/job-apply/scripts/check_setup.py
```

It checks your config, CV, profile files, browser and password variable, and tells you how to fix
anything missing. Then send yourself a test email:

```bash
py .claude/skills/job-apply/scripts/send_application.py --test
```

### Step 7. Start applying

Open the project folder in Claude Code and try:

- `apply to https://company.com/careers/some-role`
- `check Acme Corp and Globex for openings`
- `find remote backend jobs open to India`
- `search LinkedIn for Django developer jobs in Bengaluru`
- *(paste a screenshot of a hiring post)* `apply to these`
- `write a cover letter for this job: <link>` (letter only, no sending)

Each application gets its own folder in `applications/` (posting notes, cover letter in HTML, PDF
and text, and the email), and a row in `applications/tracker.csv`.

---

## Project layout

```
job-hunt/
├── .claude/skills/
│   ├── job-apply/              # the main skill
│   │   ├── SKILL.md            # the workflow Claude follows
│   │   ├── assets/cover-letter-template.html
│   │   └── scripts/
│   │       ├── common.py           # config loading, browser discovery, HTML→PDF
│   │       ├── cover_letter.py     # fills the template, renders PDF + text
│   │       ├── send_application.py # SMTP sender (dry-run, test mode)
│   │       └── check_setup.py      # setup checker
│   └── job-setup/SKILL.md      # guided setup interview
├── examples/                   # templates to copy into profile/
├── profile/                    # YOUR data (git-ignored): config, profile, preferences, CV
└── applications/               # generated letters + tracker.csv (git-ignored)
```

## Customising

- **Cover-letter look**: edit `.claude/skills/job-apply/assets/cover-letter-template.html`. Keep the
  `{{PLACEHOLDERS}}`; colours and closing line are in `config.json`.
- **Workflow rules** (scoring rubric, email search order, when to ask): edit
  `.claude/skills/job-apply/SKILL.md`. Your personal rules belong in `profile/job-preferences.md`.
- **Changing targets later**: say "update my job preferences" and the `job-setup` skill edits only
  what changed.

## Privacy

`profile/` and `applications/` are in `.gitignore`, so your CV, contact details, salary answers and
application history never get pushed if you fork this repo. Your email password exists only in an
environment variable on your machine. If you fork the project and want to back up your own data,
use a separate **private** repository.

## Disclaimer

You are responsible for every email sent from your account. Review the letters, keep
`auto_send.enabled` off until you're confident, respect each site's terms of use, and don't use this
for bulk or unsolicited mass mailing.
