# job-hunt

Claude Code skills for finding jobs and applying by direct email.

- `.claude/skills/job-apply/`: the main workflow. Use it for any job link, careers page, company
  name, screenshot of a vacancy, or "find jobs" request.
- `.claude/skills/job-setup/`: first-time setup and preference updates.
- All personal data lives in `profile/` (git-ignored). Never hard-code a user's details into the
  skills, scripts or examples. Read them from `profile/` at run time.
- `examples/` uses the fictional person "Sam Taylor". If `profile/` still contains that name, the
  user hasn't finished setup: run `job-setup`.
- Never ask for or store email passwords. They come from an environment variable (README step 5).
