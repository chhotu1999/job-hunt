"""Send one job application email over SMTP.

Usage:
    py send_application.py <application-folder>/email.txt [--attach extra.pdf] [--dry-run]

The CV (cv_pdf in profile/config.json) and <folder>/cover-letter.pdf are attached automatically.

email.txt format:
    To: hr@company.com
    Cc: optional@company.com        (optional)
    Subject: Application for <Role> — <Your Name>

    Body starts after the first blank line. Don't sign off in the body:
    the signature from profile/config.json is appended automatically.

The SMTP password comes from an environment variable (default JOB_HUNT_SMTP_PASSWORD),
never from a file or the command line.
"""
import argparse
import mimetypes
import os
import smtplib
import ssl
import sys
from email.message import EmailMessage
from email.utils import formataddr
from pathlib import Path

from common import load_config, resolve


def build_signature(cfg: dict) -> str:
    lines = cfg.get("signature")
    if not lines:
        title = cfg.get("signature_title") or cfg["default_headline"].split("·")[0].strip()
        lines = ["Kind regards,", f"{cfg['name']} | {title}"]
        for label, key in (("T", "phone"), ("E", "email"), ("IN", "linkedin"), ("W", "website")):
            if cfg.get(key):
                lines.append(f"{label}: {cfg[key]}")
    return "--\n" + "\n".join(lines) + "\n"


def parse_email_file(path: Path):
    text = path.read_text(encoding="utf-8-sig")  # -sig strips a BOM (PowerShell adds one)
    header_part, sep, body = text.replace("\r\n", "\n").partition("\n\n")
    if not sep:
        sys.exit(f"{path}: needs header lines, a blank line, then the body.")
    headers = {}
    for line in header_part.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            headers[key.strip().lower()] = value.strip()
    if not headers.get("to") or not headers.get("subject"):
        sys.exit(f"{path}: 'To:' and 'Subject:' lines are required.")
    return headers, body.strip() + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("email_file", type=Path, nargs="?")
    ap.add_argument("--attach", action="append", default=[], type=Path, help="extra attachment")
    ap.add_argument("--dry-run", action="store_true", help="build and show the email, don't send")
    ap.add_argument("--test", action="store_true",
                    help="send a test to yourself without CV/cover letter (setup check)")
    args = ap.parse_args()

    cfg = load_config()
    smtp = cfg.get("smtp", {})
    sender = smtp.get("from_address") or cfg["email"]

    if args.test:
        headers = {"to": sender, "subject": "job-hunt test email"}
        body = "If you can read this, sending works.\n"
        attachments = list(args.attach)
    else:
        if not args.email_file:
            ap.error("email_file is required (unless --test)")
        headers, body = parse_email_file(args.email_file)
        cv = resolve(cfg["cv_pdf"])
        letter = args.email_file.parent / "cover-letter.pdf"
        for required, what in ((cv, "CV (cv_pdf in profile/config.json)"), (letter, "cover-letter.pdf")):
            if not required.is_file():
                sys.exit(f"Missing {what}: {required}. Not sent.")
        attachments = [cv, letter] + list(args.attach)

    body = body + "\n" + build_signature(cfg)

    msg = EmailMessage()
    msg["From"] = formataddr((cfg["name"], sender))
    msg["To"] = headers["to"]
    if headers.get("cc"):
        msg["Cc"] = headers["cc"]
    if cfg.get("bcc_self"):
        msg["Bcc"] = sender
    msg["Subject"] = headers["subject"]
    msg.set_content(body)

    for f in attachments:
        if not f.is_file():
            sys.exit(f"Attachment not found: {f}")
        ctype, _ = mimetypes.guess_type(f.name)
        maintype, subtype = (ctype or "application/octet-stream").split("/", 1)
        msg.add_attachment(f.read_bytes(), maintype=maintype, subtype=subtype, filename=f.name)

    print(f"From:    {msg['From']}")
    print(f"To:      {msg['To']}")
    if msg["Cc"]:
        print(f"Cc:      {msg['Cc']}")
    print(f"Subject: {msg['Subject']}")
    print(f"Attach:  {', '.join(f.name for f in attachments) or '(none)'}")
    print("-" * 60)
    print(body)

    if args.dry_run:
        print("[dry run] not sent.")
        return

    env_name = smtp.get("password_env", "JOB_HUNT_SMTP_PASSWORD")
    password = os.environ.get(env_name)
    if not password and os.name == "nt":  # VS Code started before the variable was set
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                password = winreg.QueryValueEx(k, env_name)[0]
        except OSError:
            password = None
    if not password:
        sys.exit(f"{env_name} is not set. See README.md, step 5 (email sending).")

    host = smtp.get("host", "smtp.gmail.com")
    port = int(smtp.get("port", 465))
    user = smtp.get("username") or sender
    if "gmail" in host:  # Google shows App Passwords with spaces; SMTP wants them without
        password = password.replace(" ", "")
    ctx = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=ctx, timeout=60) as s:
            s.login(user, password)
            s.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=60) as s:
            s.starttls(context=ctx)
            s.login(user, password)
            s.send_message(msg)
    print("SENT.")


if __name__ == "__main__":
    main()
