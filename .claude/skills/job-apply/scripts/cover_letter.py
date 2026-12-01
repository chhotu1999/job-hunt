"""Build cover-letter.html, cover-letter.pdf and cover-letter.txt for one application.

Usage:
    py cover_letter.py <application-folder> --company "Acme" --role "Backend Developer"
        [--hiring-manager "Hiring Team at Acme"] [--company-location "Berlin, Germany"]
        [--headline "..."] [--date "1 December 2026"] [--body body.html]

The letter body is read from <folder>/body.html (only <p> and <ul>/<li> elements).
Your name, contact line, colours and closing come from profile/config.json.
"""
import argparse
import html
import re
import sys
from datetime import date
from pathlib import Path

from common import load_config, render_pdf

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "cover-letter-template.html"


def contact_spans(cfg: dict) -> str:
    keys = ["location", "phone", "email", "linkedin", "website"]
    return "".join(f"<span>{html.escape(str(cfg[k]))}</span>" for k in keys if cfg.get(k))


def body_to_text(body_html: str) -> str:
    t = re.sub(r"(?i)<li[^>]*>", "\n- ", body_html)
    t = re.sub(r"(?i)</p>|</ul>|</ol>", "\n\n", t)
    t = re.sub(r"(?i)<br\s*/?>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    t = re.sub(r"[ \t]+", " ", t)
    lines = [ln.strip() for ln in t.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--company", required=True)
    ap.add_argument("--role", required=True)
    ap.add_argument("--hiring-manager")
    ap.add_argument("--company-location", default="")
    ap.add_argument("--headline")
    ap.add_argument("--date")
    ap.add_argument("--body", type=Path)
    args = ap.parse_args()

    cfg = load_config()
    folder = args.folder
    body_file = args.body or folder / "body.html"
    if not body_file.is_file():
        sys.exit(f"Body not found: {body_file}")
    body_html = body_file.read_text(encoding="utf-8-sig").strip()

    style = cfg.get("cover_letter", {})
    headline = args.headline or cfg["default_headline"]
    today = date.today()
    values = {
        "NAME": html.escape(cfg["name"]),
        "HEADLINE": html.escape(headline),
        "CONTACT_SPANS": contact_spans(cfg),
        "HEADER_COLOR": style.get("header_color", "#2b3445"),
        "ACCENT_COLOR": style.get("accent_color", "#4a90d9"),
        "LETTER_CLOSING": html.escape(style.get("closing", "Sincerely,")),
        "HIRING_MANAGER": html.escape(args.hiring_manager or f"Hiring Team at {args.company}"),
        "COMPANY": html.escape(args.company),
        "COMPANY_LOCATION_LINE": f"<br>{html.escape(args.company_location)}" if args.company_location else "",
        "DATE": html.escape(args.date or f"{today.day} {today:%B %Y}"),
        "ROLE_TITLE": html.escape(args.role),
        "BODY_HTML": body_html,
    }
    out = TEMPLATE.read_text(encoding="utf-8")
    for key, val in values.items():
        out = out.replace("{{" + key + "}}", val)
    leftover = re.findall(r"\{\{[A-Z_]+\}\}", out)
    if leftover:
        sys.exit(f"Unfilled placeholders: {leftover}")

    folder.mkdir(parents=True, exist_ok=True)
    html_path = folder / "cover-letter.html"
    html_path.write_text(out, encoding="utf-8")

    greeting = args.hiring_manager or f"Hiring Team at {args.company}"
    txt = f"Dear {greeting},\n\n{body_to_text(body_html)}\n\n{style.get('closing', 'Sincerely,')}\n{cfg['name']}\n"
    (folder / "cover-letter.txt").write_text(txt, encoding="utf-8")

    pages = render_pdf(html_path, folder / "cover-letter.pdf", cfg)
    print(f"Wrote {html_path.name}, cover-letter.pdf ({pages} page{'s' if pages != 1 else ''}), cover-letter.txt")
    if pages > 1:
        print("WARNING: the letter spills onto a second page. Shorten body.html and run again.")
        sys.exit(2)


if __name__ == "__main__":
    main()
