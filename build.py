"""Business Picks site builder: turns weekly picks-YYYY-MM-DD.md files into a static site."""
# Note: modern web guidance was not consulted (not available to this role).
import argparse
import datetime
import html
import re
import sys
import urllib.parse
from pathlib import Path

PICK_NAME_RE = re.compile(r"picks-([0-9]{4}-[0-9]{2}-[0-9]{2})\.md")
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
BTN_RE = re.compile(r"\[([^\]\n]+)\]\(([^)\s]+)\)")
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
CSP = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"
NOTICE = ("Some links on this site are affiliate links. I may earn a referral fee "
          "if you buy through them, at no extra cost to you.")
FOOTER = ("Not financial, legal or tax advice. Listing numbers come from TrustMRR "
          "and are as of the week shown. Check everything yourself before you buy.")

STYLE = """
body { margin: 0; font-family: system-ui, -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; font-size: 17px; line-height: 1.55; background: #ffffff; color: #1a1a1a; overflow-wrap: anywhere; }
.wrap { max-width: 40rem; margin: 0 auto; padding: 1rem; }
h1 { font-size: 1.6rem; line-height: 1.25; }
h2 { font-size: 1.25rem; line-height: 1.3; }
nav { margin-bottom: 0.5rem; }
nav a, a.btn { display: inline-flex; align-items: center; justify-content: center; min-height: 44px; min-width: 44px; padding: 0.5rem 0.9rem; box-sizing: border-box; color: #0b4f9c; }
a.btn { display: flex; width: 100%; margin: 0.75rem 0; border: 2px solid #0b4f9c; border-radius: 6px; font-weight: bold; text-align: center; }
a { color: #0b4f9c; }
a:focus-visible { outline: 3px solid #0b4f9c; outline-offset: 2px; }
a[aria-current="page"] { font-weight: bold; text-decoration: underline; }
.watch { border-left: 4px solid #b45309; padding-left: 0.75rem; }
.notice, .disclosure { font-size: 15px; color: #444444; }
footer { font-size: 15px; color: #444444; margin-top: 2rem; }
@media (prefers-color-scheme: dark) {
  body { background: #121212; color: #eeeeee; }
  a, nav a, a.btn { color: #9ec5ff; }
  a.btn { border-color: #9ec5ff; }
  a:focus-visible { outline-color: #9ec5ff; }
  .watch { border-left-color: #e0a040; }
  .notice, .disclosure, footer { color: #c8c8c8; }
}
"""


def _inline(text, cls=None):
    esc = html.escape(text, quote=True)
    pieces = []
    pos = 0
    for m in LINK_RE.finditer(esc):
        pieces.append(esc[pos:m.start()])
        label = m.group(1)
        url_e = m.group(2)
        url = html.unescape(url_e)
        if url.startswith("https://"):
            host = urllib.parse.urlsplit(url).hostname or ""
            if host == "trustmrr.com" or host.endswith(".trustmrr.com"):
                rel = "sponsored noopener noreferrer"
            else:
                rel = "noopener noreferrer"
            cls_attr = ' class="' + cls + '"' if cls else ""
            pieces.append('<a href="' + url_e + '"' + cls_attr + ' rel="' + rel + '">' + label + "</a>")
        else:
            pieces.append(label)
        pos = m.end()
    pieces.append(esc[pos:])
    return "".join(pieces)


def inline(text):
    return _inline(text)


def _para_html(lines):
    if len(lines) == 1 and BTN_RE.fullmatch(lines[0]):
        return "<p>" + _inline(lines[0], "btn") + "</p>"
    joined = " ".join(lines)
    cls = ""
    if joined.startswith("Disclosure:"):
        cls = ' class="disclosure"'
    elif joined.startswith("Watch out:"):
        cls = ' class="watch"'
    body = " ".join(inline(line) for line in lines)
    return "<p" + cls + ">" + body + "</p>"


def md_to_html(text):
    out = []
    para = []
    items = []

    def flush_para():
        if para:
            out.append(_para_html(para))
            para.clear()

    def flush_list():
        if items:
            out.append("<ul>\n" + "".join("<li>" + inline(i) + "</li>\n" for i in items) + "</ul>")
            items.clear()

    for raw in text.splitlines() + [""]:
        line = raw.strip()
        if not line:
            flush_para()
            flush_list()
        elif line.startswith("- "):
            flush_para()
            items.append(line[2:].strip())
        elif line.startswith("## "):
            flush_para()
            flush_list()
            out.append("<h2>" + inline(line[3:].strip()) + "</h2>")
        elif line.startswith("# "):
            flush_para()
            flush_list()
            out.append("<h1>" + inline(line[2:].strip()) + "</h1>")
        else:
            flush_list()
            para.append(line)
    return "\n".join(out)


def title_of(text):
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("# "):
            return line[2:].strip()
    return "Business Picks"


def page(title, body_html, current):
    aria_week = ' aria-current="page"' if current == "index" else ""
    aria_arch = ' aria-current="page"' if current == "archive" else ""
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta http-equiv="Content-Security-Policy" content="' + CSP + '">\n'
        '<meta name="referrer" content="strict-origin-when-cross-origin">\n'
        "<title>" + html.escape(title, quote=True) + " | Business Picks</title>\n"
        "<style>" + STYLE + "</style>\n"
        "</head>\n<body>\n<div class=\"wrap\">\n"
        '<nav><a href="index.html"' + aria_week + ">This week</a> "
        '<a href="archive.html"' + aria_arch + ">Past weeks</a></nav>\n"
        '<p class="notice">' + NOTICE + "</p>\n"
        "<main>\n" + body_html + "\n</main>\n"
        "<footer><p>" + FOOTER + "</p></footer>\n"
        "</div>\n</body>\n</html>\n"
    )


def build(src, out):
    folder = Path(src)
    target = Path(out)
    picks = []
    for p in folder.iterdir():
        m = PICK_NAME_RE.fullmatch(p.name)
        if not m or not p.is_file():
            continue
        try:
            datetime.date.fromisoformat(m.group(1))
        except ValueError:
            raise ValueError("not a real calendar date in file name: " + p.name) from None
        picks.append((m.group(1), p))
    if not picks:
        raise ValueError(f"no picks files in {src}")

    weeks = []
    for d, p in sorted(picks, key=lambda x: x[0]):
        text = p.read_text(encoding="utf-8")
        if "{REF}" in text:
            raise ValueError(f"unreplaced placeholder {{REF}} in {p.name}")
        weeks.append((d, text))

    target.mkdir(parents=True, exist_ok=True)
    written = []
    for d, text in weeks:
        name = d + ".html"
        (target / name).write_text(page(title_of(text), md_to_html(text), "week"), encoding="utf-8")
        written.append(name)

    newest_text = weeks[-1][1]
    (target / "index.html").write_text(
        page(title_of(newest_text), md_to_html(newest_text), "index"), encoding="utf-8")
    written.append("index.html")

    items = []
    for d, _ in reversed(weeks):
        dt = datetime.date.fromisoformat(d)
        label = MONTHS[dt.month - 1] + " " + str(dt.day) + ", " + str(dt.year)
        items.append('<li><a href="' + d + '.html">Week of ' + label + "</a></li>\n")
    arch_body = "<h1>Past weeks</h1>\n<ul>\n" + "".join(items) + "</ul>"
    (target / "archive.html").write_text(page("Past weeks", arch_body, "archive"), encoding="utf-8")
    written.append("archive.html")

    (target / ".nojekyll").write_text("", encoding="utf-8")
    written.append(".nojekyll")
    return sorted(written)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the Business Picks static site.")
    parser.add_argument("src", nargs="?", default="picks")
    parser.add_argument("out", nargs="?", default="docs")
    args = parser.parse_args(argv)
    try:
        names = build(args.src, args.out)
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    count = sum(1 for n in names if n.endswith(".html"))
    print(f"Built {count} pages into {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
