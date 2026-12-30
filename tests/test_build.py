import contextlib
import io
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import build  # noqa: E402


def make_src(root, files):
    src = pathlib.Path(root) / "picks"
    src.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (src / name).write_text(text, encoding="utf-8")
    return src


def pick(title):
    return f"# {title}\n\n## Item\n\nSome text here.\n"


def current_link(path):
    text = path.read_text(encoding="utf-8")
    nav_start = text.find("<nav")
    if nav_start == -1:
        return ""
    nav_end = text.find("</nav>", nav_start)
    if nav_end == -1:
        return ""
    nav = text[nav_start:nav_end]
    pos = nav.find('aria-current="page"')
    if pos == -1:
        return ""
    start = nav.rfind("<", 0, pos)
    end = nav.find("</a>", pos)
    if end == -1:
        return ""
    return nav[start:end]


class MdToHtmlTests(unittest.TestCase):
    def test_block_elements(self):
        html = build.md_to_html("# T\n\n## H\n\n- one\n- two\n\nParagraph text.")
        self.assertEqual(html.count("<h1"), 1)
        self.assertEqual(html.count("<h2"), 1)
        self.assertEqual(html.count("<ul"), 1)
        self.assertEqual(html.count("<li"), 2)
        self.assertEqual(html.count("<p"), 1)

    def test_raw_html_is_escaped(self):
        html = build.md_to_html("<script>alert(1)</script>")
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script", html)

    def test_classes(self):
        self.assertIn('class="btn"', build.md_to_html(
            "[See the listing](https://trustmrr.com/startup/a?ref=x)"))
        self.assertIn('class="watch"', build.md_to_html("Watch out: revenue fell."))
        self.assertIn('class="disclosure"', build.md_to_html("Disclosure: affiliate links."))


class InlineTests(unittest.TestCase):
    def test_trustmrr_link_is_sponsored(self):
        out = build.inline("[Look](https://trustmrr.com/startup/a)")
        self.assertIn('href="https://trustmrr.com/startup/a"', out)
        self.assertIn('rel="sponsored noopener noreferrer"', out)

    def test_other_https_link(self):
        out = build.inline("[Look](https://example.com/)")
        self.assertIn('rel="noopener noreferrer"', out)
        self.assertNotIn("sponsored", out)

    def test_unsafe_links_become_text(self):
        for address in ("http://example.com/", "javascript:alert(1)", "/relative/path"):
            with self.subTest(address=address):
                out = build.inline(f"[Look here]({address})")
                self.assertNotIn("<a", out)
                self.assertIn("Look here", out)

    def test_ampersand_stays_escaped_in_href(self):
        out = build.inline("[Go](https://example.com/p?a=1&b=2)")
        self.assertIn('href="https://example.com/p?a=1&amp;b=2"', out)


class BuildTests(unittest.TestCase):
    def test_writes_expected_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = make_src(tmp, {"picks-2026-12-29.md": pick("December Week"),
                                 "picks-2027-01-05.md": pick("January Week")})
            out = pathlib.Path(tmp) / "docs"
            names = build.build(src, out)
            self.assertEqual(names, [".nojekyll", "2026-12-29.html", "2027-01-05.html",
                                     "archive.html", "index.html"])
            index = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn("January Week", index)
            self.assertNotIn("December Week", index)
            archive = (out / "archive.html").read_text(encoding="utf-8")
            new = archive.find("Week of January 5, 2027")
            old = archive.find("Week of December 29, 2026")
            self.assertTrue(0 <= new < old)

    def test_ignores_other_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = make_src(tmp, {"picks-2026-12-29.md": pick("December Week"),
                                 "notes.md": "{REF}",
                                 "picks-latest.md": "{REF}"})
            names = build.build(src, pathlib.Path(tmp) / "docs")
            self.assertEqual(names, [".nojekyll", "2026-12-29.html", "archive.html", "index.html"])

    def test_placeholder_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = make_src(tmp, {"picks-2026-12-22.md": pick("Good"),
                                 "picks-2026-12-29.md": pick("Bad {REF}")})
            out = pathlib.Path(tmp) / "docs"
            with self.assertRaises(ValueError):
                build.build(src, out)
            self.assertTrue(not out.exists() or not any(out.iterdir()))

    def test_invalid_date_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = make_src(tmp, {"picks-2026-02-30.md": pick("Bad date")})
            with self.assertRaises(ValueError):
                build.build(src, pathlib.Path(tmp) / "docs")

    def test_empty_src_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = make_src(tmp, {})
            with self.assertRaises(ValueError):
                build.build(src, pathlib.Path(tmp) / "docs")

    def test_every_page_has_required_parts(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = make_src(tmp, {"picks-2026-12-22.md": pick("Old"),
                                 "picks-2026-12-29.md": pick("December Week")})
            out = pathlib.Path(tmp) / "docs"
            build.build(src, out)
            pages = sorted(out.glob("*.html"))
            self.assertEqual(len(pages), 4)
            for page_path in pages:
                text = page_path.read_text(encoding="utf-8")
                with self.subTest(page=page_path.name):
                    self.assertIn('content="width=device-width, initial-scale=1"', text)
                    self.assertIn('http-equiv="Content-Security-Policy"', text)
                    self.assertIn("Some links on this site are affiliate links.", text)
                    self.assertNotIn("<script", text)
                    self.assertNotIn("target=", text)

    def test_current_nav_marked(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = make_src(tmp, {"picks-2026-12-29.md": pick("December Week")})
            out = pathlib.Path(tmp) / "docs"
            build.build(src, out)
            self.assertIn("This week", current_link(out / "index.html"))
            self.assertIn("Past weeks", current_link(out / "archive.html"))


class MainTests(unittest.TestCase):
    def test_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = make_src(tmp, {"picks-2026-12-29.md": pick("December Week")})
            out = pathlib.Path(tmp) / "docs"
            out_buf = io.StringIO()
            err_buf = io.StringIO()
            with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                code = build.main([str(src), str(out)])
            self.assertEqual(code, 0)
            self.assertIn("Built 3 pages into", out_buf.getvalue())

    def test_empty_src_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = make_src(tmp, {})
            out_buf = io.StringIO()
            err_buf = io.StringIO()
            with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                code = build.main([str(src), str(pathlib.Path(tmp) / "docs")])
            self.assertEqual(code, 1)
            self.assertIn("Error:", err_buf.getvalue())


if __name__ == "__main__":
    unittest.main()
