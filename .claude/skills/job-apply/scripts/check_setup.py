"""Check that job-hunt is set up. Run from the project root:

    py .claude/skills/job-apply/scripts/check_setup.py        (Windows)
    python3 .claude/skills/job-apply/scripts/check_setup.py   (macOS / Linux)
"""
import json
import os
import re
import sys

from common import CONFIG_PATH, PROFILE_DIR, find_browser, resolve

ok_count = problems = 0


def report(ok: bool, msg: str, fix: str = ""):
    global ok_count, problems
    if ok:
        ok_count += 1
        print(f"  [ok] {msg}")
    else:
        problems += 1
        print(f"  [!!] {msg}" + (f"\n       -> {fix}" if fix else ""))


def still_example(path) -> bool:
    text = path.read_text(encoding="utf-8-sig")
    return bool(re.search(r"Sam Taylor|sam\.taylor@example\.com", text))


print("\njob-hunt setup check\n")

# 1. config.json
cfg = None
if not CONFIG_PATH.is_file():
    report(False, "profile/config.json not found",
           "copy examples/config.example.json to profile/config.json (README step 3)")
else:
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8-sig"))
        report(True, "profile/config.json is valid JSON")
    except json.JSONDecodeError as e:
        report(False, f"profile/config.json is not valid JSON: {e}")

if cfg:
    for key in ("name", "email", "default_headline", "cv_pdf"):
        report(bool(str(cfg.get(key, "")).strip()), f"config: '{key}' is set", f"fill in '{key}'")
    report(not still_example(CONFIG_PATH), "config: example values replaced",
           "config.json still has the example person (Sam Taylor) in it")
    cv = resolve(cfg.get("cv_pdf", ""))
    report(cv.is_file(), f"CV found: {cv}", "put your CV PDF there or fix 'cv_pdf'")

# 2. Markdown profile files
for name, step in (("profile.md", 3), ("job-preferences.md", 4)):
    p = PROFILE_DIR / name
    if not p.is_file():
        report(False, f"profile/{name} not found", f"copy examples/{name.replace('.md', '.example.md')} (README step {step})")
    else:
        report(not still_example(p), f"profile/{name} filled in",
               f"profile/{name} still contains the example person; replace it with your own details")
wl = PROFILE_DIR / "watchlist.md"
report(wl.is_file(), "profile/watchlist.md exists (optional, can start empty)",
       "copy examples/watchlist.example.md to profile/watchlist.md")

# 3. Browser for PDF rendering
b = find_browser(cfg)
report(bool(b), f"browser for PDFs: {b}" if b else "browser for PDFs",
       "install Chrome/Edge/Chromium, or set 'browser_path' in config.json")

# 4. SMTP password
env_name = (cfg or {}).get("smtp", {}).get("password_env", "JOB_HUNT_SMTP_PASSWORD")
have_pw = bool(os.environ.get(env_name))
if not have_pw and os.name == "nt":
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            have_pw = bool(winreg.QueryValueEx(k, env_name)[0])
    except OSError:
        pass
report(have_pw, f"email password variable {env_name} is set",
       "README step 5. Without it, letters are still written but emails can't be sent")

print(f"\n{ok_count} ok, {problems} to fix.")
if not problems:
    print("Ready. Next: send yourself a test email:\n"
          "  py .claude/skills/job-apply/scripts/send_application.py --test")
sys.exit(1 if problems else 0)
