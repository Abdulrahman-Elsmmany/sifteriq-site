"""Tests for scripts/docs_check.py (docs:check), run on small fixture sites.

Run: uv run --offline --no-project --no-python-downloads --python 3.13 python -B -m unittest discover -s tests

Each test builds a tiny valid site in a temp folder (a git repo), breaks one
thing, runs the check command and reads its exit code and output. Problem
lines name their job and check id, for example "job4 csp-denies-scripts".
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "docs_check.py"

GIT = ["git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid",
       "-c", "init.defaultBranch=main", "-c", "commit.gpgsign=false"]

BADGE = "https://developers.google.com/static/youtube/images/developed-with-youtube-sentence-case-light.png"

INDEX = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; img-src 'self' data: https://developers.google.com; base-uri 'none'; form-action 'none'">
<link rel="canonical" href="https://abdulrahman-elsmmany.github.io/sifteriq-site/">
<link rel="icon" href="data:image/svg+xml,%3Csvg%3E%3C/svg%3E">
<link rel="stylesheet" href="styles.css">
<title>Home</title>
</head>
<body>
<a class="skip-link" href="#main">Skip to content</a>
<main id="main">
<span class="status-pill"><span class="dot" aria-hidden="true"></span>In private development</span>
<div class="callout" role="note"><p><strong>Sifteriq is in private development and is not yet available to the public.</strong></p></div>
<img src="{BADGE}" alt="Developed with YouTube">
<a href="privacy.html#who">Privacy Policy</a> <a href="terms.html">Terms</a> <a href="./">Home</a>
<a href="https://www.youtube.com/t/terms">YouTube Terms of Service</a>
<a href="mailto:owner@example.invalid">Contact</a>
</main>
</body>
</html>
"""

PRIVACY = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'">
<link rel="canonical" href="https://abdulrahman-elsmmany.github.io/sifteriq-site/privacy.html">
<link rel="stylesheet" href="styles.css">
<title>Privacy</title>
</head>
<body>
<a class="skip-link" href="#main">Skip to content</a>
<main id="main">
<p class="doc-meta">
<span>Effective date: <strong><time datetime="2026-11-02">2 November 2026</time></strong></span>
<span>Last updated: <strong><time datetime="2026-10-19">19 October 2026</time></strong></span>
</p>
<div class="callout" role="note"><p>Commitments marked "At launch" describe practices that are not yet in place.</p>
<p>This version takes effect on <time datetime="2026-11-02">2 November 2026</time>.</p></div>
<section><h2 id="who">Who we are</h2><p>We are a small project. <a href="#delete">Delete</a></p></section>
<section><h2 id="youtube">YouTube</h2><p>Text.</p></section>
<section><h2 id="delete">Deleting data</h2><p><span class="launch">At launch</span> Exports are deleted within 24 hours.</p></section>
<section><h2 id="changes">Changes to this policy</h2><p><strong>This version</strong>, effective <time datetime="2026-11-02">2 November 2026</time>.</p></section>
<section><h2 id="contact">Contact</h2><p><span class="launch">At launch</span> A form. <a href="mailto:owner@example.invalid">Mail</a> <a href="terms.html#youtube-terms">Terms</a></p></section>
</main>
</body>
</html>
"""

TERMS = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'">
<link rel="stylesheet" href="styles.css">
<title>Terms</title>
</head>
<body>
<a class="skip-link" href="#main">Skip to content</a>
<main id="main">
<p class="doc-meta">
<span>Effective date: <strong><time datetime="2026-11-02">2 November 2026</time></strong></span>
<span>Last updated: <strong><time datetime="2026-10-19">19 October 2026</time></strong></span>
</p>
<div class="callout" role="note"><p>This version takes effect on <time datetime="2026-11-02">2 November 2026</time>.</p></div>
<section><h2 id="youtube-terms">YouTube terms</h2><p>See the <a href="privacy.html#delete">Privacy Policy</a>. <a href="mailto:owner@example.invalid">Mail</a></p></section>
</main>
</body>
</html>
"""

STYLES = """.skip-link { position: absolute; }
.skip-link:focus-visible { outline: 2px solid; }
:focus-visible { outline: 2px solid; }
@media (prefers-reduced-motion: reduce) { * { animation: none; } }
@media (forced-colors: active) { .launch { border: 1px solid; } }
@media print { body { color: black; } }
"""

CHANGES = """# Changes to the Privacy Policy and Terms

## 19 October 2026: rewrite (material change)

Effective 2 November 2026. Until then the earlier versions apply.
"""

README = """# fixture-site

Status: [STATUS.md](STATUS.md)

| Field | URL |
|---|---|
| Homepage | `https://abdulrahman-elsmmany.github.io/sifteriq-site/` |
| Privacy policy | `https://abdulrahman-elsmmany.github.io/sifteriq-site/privacy.html` |

Screenshot anchors in the privacy policy: `#youtube` (the YouTube section), `#delete`. In the terms: `#youtube-terms`.
"""

STATUS = """# Status

| Feature | Mark | Proof | Test |
|---|---|---|---|
| [homepage](docs/features/homepage.md) | Built | [index.html](index.html) | `private-status-notice`, [test](docs/features/homepage.md#test) |
| [privacy-policy](docs/features/privacy-policy.md) | Built | [privacy.html](privacy.html#delete) | `launch-labels`, `launch-label-list`, [test](docs/features/privacy-policy.md#test) |
| [terms-of-service](docs/features/terms-of-service.md) | Built | [terms.html](terms.html) | `anchors-resolve`, [test](docs/features/terms-of-service.md#test) |
| [pages-publishing](docs/features/pages-publishing.md) | Built | [.nojekyll](.nojekyll) | `route-table`, [test](docs/features/pages-publishing.md#test) |
"""


def page(name, covers, extra=""):
    cover_lines = "\n".join(f"- `{c}`" for c in covers)
    return f"""# {name}

## What it does

Fixture feature {name}.

## What it does NOT do

Nothing else.

## Where it starts

[index.html](../../index.html)

## Test

`anchors-resolve`, run by [the site tests](../../tests/test_site.py)

## Owner

Abdulrahman

## Covers

{cover_lines}
{extra}"""


FEATURES = {
    "homepage": page("homepage", ["index.html", "styles.css"]),
    "privacy-policy": page(
        "privacy-policy", ["privacy.html", "styles.css"],
        "\n## Labels\n\n<!-- generated:launch-label-list start -->\n<!-- generated:launch-label-list end -->\n"),
    "terms-of-service": page("terms-of-service", ["terms.html", "styles.css"]),
    "pages-publishing": page(
        "pages-publishing", ["index.html", "privacy.html", "terms.html", "styles.css", ".nojekyll"],
        "\n## Routes\n\n<!-- generated:route-table start -->\n<!-- generated:route-table end -->\n"),
}


def run_check(root, *args):
    proc = subprocess.run([sys.executable, "-B", str(SCRIPT), "--root", str(root), *args],
                          capture_output=True, text=True, timeout=60)
    return proc.returncode, proc.stdout + proc.stderr


def git(root, *args):
    return subprocess.run(GIT + list(args), cwd=root, capture_output=True, text=True, check=True).stdout


class Site:
    """A valid fixture site in a temp git repo, committed on main."""

    def __init__(self, testcase):
        self._tmp = tempfile.TemporaryDirectory()
        testcase.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        files = {
            "index.html": INDEX, "privacy.html": PRIVACY, "terms.html": TERMS,
            "styles.css": STYLES, "CHANGES.md": CHANGES, "README.md": README,
            "STATUS.md": STATUS, ".nojekyll": "", "tests/test_site.py": "# fixture test source\n",
        }
        for name, text in FEATURES.items():
            files[f"docs/features/{name}.md"] = text
        for rel, text in files.items():
            self.write(rel, text)
        code, out = run_check(self.root, "--write")
        if code != 0:
            raise AssertionError(f"fixture site does not pass:\n{out}")
        git(self.root, "init", "-q")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "fixture")

    def path(self, rel):
        return self.root / rel

    def read(self, rel):
        return self.path(rel).read_text()

    def write(self, rel, text):
        p = self.path(rel)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def replace(self, rel, old, new):
        text = self.read(rel)
        if old not in text:
            raise AssertionError(f"{old!r} not in {rel}")
        self.write(rel, text.replace(old, new, 1))

    def check(self, *args):
        return run_check(self.root, *args)


class GoodSite(unittest.TestCase):
    def test_valid_site_passes(self):
        site = Site(self)
        code, out = site.check()
        self.assertEqual(code, 0, out)
        self.assertIn("docs:check passed", out)


class Job1PathsAndLinks(unittest.TestCase):
    def test_missing_linked_file_fails(self):
        site = Site(self)
        site.replace("STATUS.md", "[index.html](index.html)", "[index.html](home.html)")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("job1 paths-and-links", out)
        self.assertIn("home.html", out)

    def test_missing_anchor_in_linked_page_fails(self):
        site = Site(self)
        site.replace("STATUS.md", "privacy.html#delete", "privacy.html#erase")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("job1 paths-and-links", out)
        self.assertIn("#erase", out)

    def test_page_links_resolve_from_the_page_folder(self):
        site = Site(self)
        site.replace("docs/features/homepage.md", "[index.html](../../index.html)", "[index.html](index.html)")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("docs/features/index.html", out)

    def test_missing_covers_path_fails(self):
        site = Site(self)
        site.replace("docs/features/homepage.md", "- `index.html`", "- `home.html`")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("job1 paths-and-links", out)
        self.assertIn("home.html", out)

    def test_untracked_proof_path_fails(self):
        site = Site(self)
        site.write("notes.txt", "local only\n")
        site.replace("STATUS.md", "[index.html](index.html)", "[notes.txt](notes.txt)")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("job1 paths-and-links", out)
        self.assertIn("not tracked", out)

    def test_broken_markdown_fragment_fails(self):
        site = Site(self)
        site.replace("STATUS.md", "docs/features/homepage.md#test", "docs/features/homepage.md#tests")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("#tests", out)

    def test_markdown_fragment_to_a_heading_passes(self):
        site = Site(self)
        site.replace("docs/features/terms-of-service.md", "Nothing else.",
                     "Nothing else; see [homepage limits](homepage.md#what-it-does-not-do).")
        code, out = site.check()
        self.assertEqual(code, 0, out)

    def test_broken_same_page_fragment_fails(self):
        site = Site(self)
        site.replace("docs/features/homepage.md", "Nothing else.", "Nothing else, see [owner](#owners).")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("#owners", out)

    def test_covers_path_outside_the_repo_fails(self):
        site = Site(self)
        site.replace("docs/features/homepage.md", "- `index.html`", "- `../index.html`")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("outside the repo", out)

    def test_untracked_symlink_to_a_tracked_file_fails(self):
        site = Site(self)
        os.symlink("index.html", site.path("local-alias.txt"))
        site.replace("STATUS.md", "[index.html](index.html)", "[alias](local-alias.txt)")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("not tracked", out)

    def test_tracked_covers_symlink_to_outside_the_repo_fails(self):
        site = Site(self)
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        target = Path(outside.name) / "elsewhere.txt"
        target.write_text("x")
        os.symlink(target, site.path("outside-link.txt"))
        git(site.root, "add", "outside-link.txt")
        git(site.root, "commit", "-q", "-m", "link")
        site.replace("docs/features/homepage.md", "- `index.html`", "- `outside-link.txt`")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("outside the repo", out)

    def test_anchor_named_only_inside_inline_code_fails(self):
        site = Site(self)
        site.replace("docs/features/homepage.md", "Nothing else.",
                     'Nothing else. Example: `<a id="ghost">`, see [ghost](#ghost).')
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("#ghost", out)

    def test_reference_style_link_to_a_missing_file_fails(self):
        site = Site(self)
        site.replace("docs/features/homepage.md", "Nothing else.", "Nothing else, see [the guide][g].\n\n[g]: missing.md")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("missing.md", out)

    def test_link_inside_inline_code_is_only_an_example(self):
        site = Site(self)
        site.replace("docs/features/homepage.md", "Nothing else.", "Nothing else. Write links like `[x](missing.md)`.")
        code, out = site.check()
        self.assertEqual(code, 0, out)

    def test_anchor_named_only_inside_an_html_comment_fails(self):
        site = Site(self)
        site.replace("docs/features/homepage.md", "Nothing else.",
                     'Nothing else. <!-- <a id="ghost"></a> --> See [ghost](#ghost).')
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("#ghost", out)

    def test_anchor_inside_a_multiline_html_comment_fails(self):
        site = Site(self)
        site.replace("docs/features/homepage.md", "Nothing else.",
                     'Nothing else.\n\n<!--\n<a id="ghost"></a>\n-->\n\nSee [ghost](#ghost).')
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("#ghost", out)

    def test_comment_marker_inside_inline_code_hides_nothing(self):
        site = Site(self)
        site.replace("docs/features/homepage.md", "Nothing else.",
                     "Nothing else. Comments start with `<!--`. See [ghost](#ghost).")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("#ghost", out)

    def test_unclosed_comment_marker_in_a_paragraph_is_text(self):
        site = Site(self)
        site.replace("docs/features/homepage.md", "Nothing else.",
                     "Nothing else, a stray <!-- marker. See [ghost](#ghost).")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("#ghost", out)

    def test_outside_links_are_not_fetched(self):
        site = Site(self)
        site.replace("docs/features/homepage.md", "Fixture feature homepage.",
                     "Fixture feature homepage, live at [the site](https://example.invalid/x).")
        code, out = site.check()
        self.assertEqual(code, 0, out)


class Job2RowsAndPages(unittest.TestCase):
    def test_page_without_row_fails(self):
        site = Site(self)
        site.write("docs/features/extra.md", page("extra", ["index.html"]))
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("job2 rows-and-pages", out)
        self.assertIn("extra", out)

    def test_row_without_page_fails(self):
        site = Site(self)
        site.path("docs/features/terms-of-service.md").unlink()
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("job2 rows-and-pages", out)
        self.assertIn("terms-of-service", out)

    def test_duplicate_row_fails(self):
        site = Site(self)
        row = "| [homepage](docs/features/homepage.md) | Built | [index.html](index.html) | `private-status-notice`, [test](docs/features/homepage.md#test) |\n"
        site.replace("STATUS.md", row, row + row)
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("job2 rows-and-pages", out)

    def test_unknown_mark_fails(self):
        site = Site(self)
        site.replace("STATUS.md", "| Built | [terms.html]", "| Done | [terms.html]")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("Done", out)

    def test_built_row_without_code_link_fails(self):
        site = Site(self)
        site.replace("STATUS.md", "[terms.html](terms.html)", "terms page")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("job2 rows-and-pages", out)
        self.assertIn("terms-of-service", out)

    def test_built_row_without_test_fails(self):
        site = Site(self)
        site.replace("STATUS.md", "| `anchors-resolve`, [test](docs/features/terms-of-service.md#test) |", "| none yet |")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("terms-of-service", out)

    def test_unknown_check_id_fails(self):
        site = Site(self)
        site.replace("STATUS.md", "| `anchors-resolve`, [test]", "| `made-up-check`, [test]")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("made-up-check", out)

    def test_not_built_row_needs_no_test(self):
        site = Site(self)
        site.replace("STATUS.md", "| Built | [terms.html](terms.html) | `anchors-resolve`, [test](docs/features/terms-of-service.md#test) |",
                     "| Not built | planned | none |")
        code, out = site.check()
        self.assertEqual(code, 0, out)

    def test_built_row_with_ids_but_no_test_link_fails(self):
        site = Site(self)
        site.replace("STATUS.md", "`anchors-resolve`, [test](docs/features/terms-of-service.md#test)", "`anchors-resolve`")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("job2 rows-and-pages", out)
        self.assertIn("terms-of-service", out)

    def test_test_section_without_a_test_source_link_fails(self):
        site = Site(self)
        site.replace("docs/features/terms-of-service.md", ", run by [the site tests](../../tests/test_site.py)", "")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("job2 rows-and-pages", out)
        self.assertIn("terms-of-service.md", out)

    def test_test_link_to_a_folder_fails(self):
        site = Site(self)
        site.replace("STATUS.md", "[test](docs/features/terms-of-service.md#test)", "[test](tests/)")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("job2 rows-and-pages", out)
        self.assertIn("terms-of-service", out)

    def assertTestSourceIsNotFound(self, replacement):
        site = Site(self)
        site.replace("docs/features/terms-of-service.md", ", run by [the site tests](../../tests/test_site.py)",
                     replacement)
        code, out = site.check()
        self.assertEqual(code, 1, out)
        self.assertIn("terms-of-service.md: its Test section must link the test source", out)

    def test_test_source_link_only_in_a_fenced_example_fails(self):
        self.assertTestSourceIsNotFound(".\n\n```md\n[the site tests](../../tests/test_site.py)\n```")

    def test_test_source_link_only_in_a_tilde_fenced_example_fails(self):
        self.assertTestSourceIsNotFound(".\n\n~~~\n[the site tests](../../tests/test_site.py)\n~~~")

    def test_test_source_link_only_in_an_indented_code_block_fails(self):
        self.assertTestSourceIsNotFound(".\n\n    [the site tests](../../tests/test_site.py)")

    def test_test_source_link_only_in_an_html_comment_fails(self):
        self.assertTestSourceIsNotFound(". <!-- [the site tests](../../tests/test_site.py) -->")

    def test_test_source_link_after_a_line_opening_comment_is_raw_html(self):
        self.assertTestSourceIsNotFound(".\n\n<!-- note --> [the site tests](../../tests/test_site.py)")

    def test_test_source_link_in_code_after_a_list_and_heading_fails(self):
        site = Site(self)
        site.replace("docs/features/terms-of-service.md", ", run by [the site tests](../../tests/test_site.py)",
                     ":\n\n- the site tests\n### Example\n    [the site tests](../../tests/test_site.py)")
        code, out = site.check()
        self.assertEqual(code, 1, out)
        self.assertIn("terms-of-service.md: its Test section must link the test source", out)

    def test_test_source_link_in_a_fence_right_after_a_list_fails(self):
        self.assertTestSourceIsNotFound(":\n\n- the site tests\n```\n[the site tests](../../tests/test_site.py)\n```")

    def test_test_source_link_only_in_a_fence_opening_on_a_list_item_fails(self):
        self.assertTestSourceIsNotFound(".\n\n- ```md\n  [the site tests](../../tests/test_site.py)\n  ```")

    def test_test_source_link_only_in_a_fence_inside_a_block_quote_fails(self):
        self.assertTestSourceIsNotFound(".\n\n> ```md\n> [the site tests](../../tests/test_site.py)\n> ```")

    def test_test_source_link_only_in_a_fence_in_a_quoted_list_fails(self):
        self.assertTestSourceIsNotFound(".\n\n> - ```md\n>   [the site tests](../../tests/test_site.py)\n>   ```")

    def test_test_source_link_in_a_block_quote_paragraph_passes(self):
        site = Site(self)
        site.replace("docs/features/terms-of-service.md", ", run by [the site tests](../../tests/test_site.py)",
                     ".\n\n> Run by [the site tests](../../tests/test_site.py).")
        code, out = site.check()
        self.assertEqual(code, 0, out)

    def test_a_fence_in_a_list_item_hides_no_later_section(self):
        site = Site(self)
        site.replace("docs/features/terms-of-service.md", "run by [the site tests](../../tests/test_site.py)",
                     "run by [the site tests](../../tests/test_site.py).\n\n- ```bash\n  python -m unittest\n  ```")
        code, out = site.check()
        self.assertEqual(code, 0, out)

    def test_a_fence_in_a_block_quote_hides_no_later_section(self):
        site = Site(self)
        site.replace("docs/features/terms-of-service.md", "run by [the site tests](../../tests/test_site.py)",
                     "run by [the site tests](../../tests/test_site.py).\n\n> ```bash\n> python -m unittest\n> ```")
        code, out = site.check()
        self.assertEqual(code, 0, out)

    def test_an_unquoted_line_closes_a_quoted_fence(self):
        site = Site(self)
        site.replace("docs/features/terms-of-service.md", ", run by [the site tests](../../tests/test_site.py)",
                     ".\n\n> ```md\n> example\n\nRun by [the site tests](../../tests/test_site.py).")
        code, out = site.check()
        self.assertEqual(code, 0, out)

    def test_test_source_link_in_a_list_item_paragraph_passes(self):
        site = Site(self)
        site.replace("docs/features/terms-of-service.md", ", run by [the site tests](../../tests/test_site.py)",
                     ":\n\n- the site tests\n\n    run by [the site tests](../../tests/test_site.py)")
        code, out = site.check()
        self.assertEqual(code, 0, out)

    def test_row_test_link_inside_inline_code_does_not_count(self):
        site = Site(self)
        site.replace("STATUS.md", "[test](docs/features/terms-of-service.md#test)",
                     "`[test](docs/features/terms-of-service.md#test)`")
        code, out = site.check()
        self.assertEqual(code, 1, out)
        self.assertIn("Built row terms-of-service needs a test link", out)

    def test_row_proof_link_inside_an_html_comment_does_not_count(self):
        site = Site(self)
        site.replace("STATUS.md", "| [terms.html](terms.html) |", "| <!-- [terms.html](terms.html) --> |")
        code, out = site.check()
        self.assertEqual(code, 1, out)
        self.assertIn("Built row terms-of-service needs a link to code", out)

    def test_page_missing_a_section_fails(self):
        site = Site(self)
        site.replace("docs/features/homepage.md", "## What it does NOT do", "## Limits")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("What it does NOT do", out)


def block(text, name):
    start = f"<!-- generated:{name} start -->"
    end = f"<!-- generated:{name} end -->"
    return text.split(start, 1)[1].split(end, 1)[0].strip()


class Job3GeneratedBlocks(unittest.TestCase):
    def test_write_builds_the_label_list_in_page_order(self):
        site = Site(self)
        self.assertEqual(block(site.read("docs/features/privacy-policy.md"), "launch-label-list"),
                         "2 labels:\n\n- `privacy.html#delete`\n- `privacy.html#contact`")

    def test_write_builds_the_route_table(self):
        site = Site(self)
        self.assertEqual(
            block(site.read("docs/features/pages-publishing.md"), "route-table"),
            "| Route | Automatic assets |\n|---|---|\n"
            f"| `index.html` | `data:image/svg+xml`, `styles.css`, `{BADGE}` |\n"
            "| `privacy.html` | `styles.css` |\n"
            "| `terms.html` | `styles.css` |\n"
            "| `styles.css` | none |")

    def test_new_label_without_rebuild_fails(self):
        site = Site(self)
        site.replace("privacy.html", "<p>Text.</p>", '<p><span class="launch">At launch</span> Text.</p>')
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("job3 launch-label-list", out)
        code, out = site.check("--write")
        self.assertEqual(code, 0, out)
        self.assertIn("`privacy.html#youtube`", site.read("docs/features/privacy-policy.md"))

    def test_hand_edited_block_fails(self):
        site = Site(self)
        site.replace("docs/features/pages-publishing.md", "| `terms.html` | `styles.css` |", "| `terms.html` | none |")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("job3 route-table", out)

    def test_missing_block_fails(self):
        site = Site(self)
        site.replace("docs/features/privacy-policy.md", "<!-- generated:launch-label-list start -->", "")
        code, out = site.check()
        self.assertEqual(code, 1)
        self.assertIn("job3 launch-label-list", out)


class Job4Claims(unittest.TestCase):
    def assertFailsWith(self, site, check_id, *words):
        code, out = site.check()
        self.assertEqual(code, 1, out)
        self.assertIn(f"job4 {check_id}", out)
        for word in words:
            self.assertIn(word, out)

    def test_csp_script_allowance_fails_without_any_script_tag(self):
        site = Site(self)
        site.replace("terms.html", "default-src 'none';", "default-src 'none'; script-src 'self';")
        self.assertFailsWith(site, "csp-denies-scripts", "terms.html")

    def test_repeated_csp_directive_is_read_as_its_first_value(self):
        # Browsers obey the first copy of a directive and ignore the rest.
        site = Site(self)
        site.replace("terms.html", "default-src 'none';",
                     "default-src 'none'; script-src 'unsafe-inline'; script-src 'none';")
        self.assertFailsWith(site, "csp-denies-scripts", "terms.html", "'unsafe-inline'")

    def test_remote_origin_in_a_repeated_csp_directive_fails(self):
        site = Site(self)
        site.replace("privacy.html", "img-src 'self' data:;",
                     "img-src https://evil.example; img-src 'self' data:;")
        self.assertFailsWith(site, "remote-origins", "privacy.html", "https://evil.example")

    def test_missing_csp_fails(self):
        site = Site(self)
        site.replace("terms.html", 'http-equiv="Content-Security-Policy"', 'name="x"')
        self.assertFailsWith(site, "csp-denies-scripts", "terms.html")

    def test_csp_without_form_action_none_fails(self):
        site = Site(self)
        site.replace("privacy.html", "; form-action 'none'", "")
        self.assertFailsWith(site, "csp-denies-scripts", "form-action")

    def test_script_tag_fails(self):
        site = Site(self)
        site.replace("terms.html", "</main>", "<script>alert(1)</script></main>")
        self.assertFailsWith(site, "no-active-markup", "script")

    def test_inline_event_handler_fails(self):
        site = Site(self)
        site.replace("terms.html", '<a href="privacy.html#delete">', '<a href="privacy.html#delete" onclick="x()">')
        self.assertFailsWith(site, "no-active-markup", "onclick")

    def test_form_and_iframe_fail(self):
        site = Site(self)
        site.replace("terms.html", "</main>", '<form></form><iframe src="x.html"></iframe></main>')
        self.assertFailsWith(site, "no-active-markup", "form", "iframe")

    def test_javascript_url_fails(self):
        site = Site(self)
        site.replace("terms.html", 'href="privacy.html#delete"', 'href="javascript:void(0)"')
        self.assertFailsWith(site, "no-active-markup", "javascript:")

    def test_remote_origin_in_another_page_csp_fails(self):
        site = Site(self)
        site.replace("privacy.html", "img-src 'self' data:;", "img-src 'self' data: https://cdn.example.com;")
        self.assertFailsWith(site, "remote-origins", "cdn.example.com")

    def test_remote_asset_other_than_the_badge_fails(self):
        site = Site(self)
        site.replace("index.html", "</main>", '<img src="https://cdn.example.com/a.png" alt=""></main>')
        self.assertFailsWith(site, "automatic-assets", "cdn.example.com")

    def test_badge_on_another_page_fails(self):
        site = Site(self)
        site.replace("terms.html", "</main>", f'<img src="{BADGE}" alt=""></main>')
        self.assertFailsWith(site, "automatic-assets", "terms.html")

    def test_remote_css_asset_fails(self):
        site = Site(self)
        site.write("styles.css", STYLES + "@font-face { src: url(https://fonts.example.com/f.woff2); }\n")
        self.assertFailsWith(site, "automatic-assets", "fonts.example.com")

    def test_missing_local_asset_fails(self):
        site = Site(self)
        site.replace("terms.html", "</main>", '<img src="missing.png" alt=""></main>')
        self.assertFailsWith(site, "automatic-assets", "missing.png")

    def test_remote_asset_in_a_nested_stylesheet_fails(self):
        site = Site(self)
        site.write("assets/extra.css", ".x { background: url(https://cdn.example.com/x.png); }\n")
        site.replace("terms.html", '<link rel="stylesheet" href="styles.css">',
                     '<link rel="stylesheet" href="styles.css">\n<link rel="stylesheet" href="assets/extra.css">')
        self.assertFailsWith(site, "automatic-assets", "cdn.example.com", "assets/extra.css")

    def test_imported_stylesheet_assets_resolve_from_their_own_folder(self):
        site = Site(self)
        site.write("assets/extra.css", '@import "more.css";\n')
        site.write("assets/more.css", ".y { background: url(img/y.png); }\n.z { background: url(https://cdn.example.com/z.png); }\n")
        site.write("assets/img/y.png", "png")
        site.replace("terms.html", '<link rel="stylesheet" href="styles.css">',
                     '<link rel="stylesheet" href="styles.css">\n<link rel="stylesheet" href="assets/extra.css">')
        code, out = site.check("--write")
        self.assertEqual(code, 1, out)
        self.assertIn("job4 automatic-assets: assets/more.css: remote asset https://cdn.example.com/z.png", out)
        self.assertNotIn("img/y.png does not exist", out)
        table = block(site.read("docs/features/pages-publishing.md"), "route-table")
        self.assertIn("| `assets/more.css` | `img/y.png`, `https://cdn.example.com/z.png` |", table)
        self.assertIn("| `terms.html` | `styles.css`, `assets/extra.css` |", table)

    def test_uppercase_import_is_followed(self):
        site = Site(self)
        site.write("assets/extra.css", '@IMPORT "more.css";\n')
        site.write("assets/more.css", ".z { background: url(https://cdn.example.com/z.png); }\n")
        site.replace("terms.html", '<link rel="stylesheet" href="styles.css">',
                     '<link rel="stylesheet" href="styles.css">\n<link rel="stylesheet" href="assets/extra.css">')
        code, out = site.check("--write")
        self.assertIn("assets/more.css: remote asset https://cdn.example.com/z.png", out)

    def test_uppercase_url_is_checked(self):
        site = Site(self)
        site.write("styles.css", STYLES + ".q { background: URL(https://cdn.example.com/q.png); }\n")
        code, out = site.check("--write")
        self.assertIn("styles.css: remote asset https://cdn.example.com/q.png", out)

    def test_commented_out_url_is_ignored(self):
        site = Site(self)
        site.write("styles.css", STYLES + "/* .q { background: url(https://cdn.example.com/q.png); } */\n")
        code, out = site.check()
        self.assertEqual(code, 0, out)

    def test_comment_markers_inside_css_strings_hide_no_url(self):
        site = Site(self)
        site.write("styles.css", STYLES + '.a::before { content: "/*"; }\n'
                   '.b { background: url(https://cdn.example.com/b.png); }\n.c::after { content: "*/"; }\n')
        code, out = site.check("--write")
        self.assertEqual(code, 1, out)
        self.assertIn("job4 automatic-assets: styles.css: remote asset https://cdn.example.com/b.png", out)
        table = block(site.read("docs/features/pages-publishing.md"), "route-table")
        self.assertIn("| `styles.css` | `https://cdn.example.com/b.png` |", table)

    def test_url_text_inside_a_css_string_is_not_an_asset(self):
        site = Site(self)
        site.write("styles.css", STYLES + '.a::before { content: "url(https://cdn.example.com/n.png)"; }\n')
        code, out = site.check()
        self.assertEqual(code, 0, out)

    def test_image_set_string_is_an_asset(self):
        site = Site(self)
        site.write("styles.css", STYLES + '.s { background-image: image-set("https://cdn.example.com/s.png" 1x); }\n')
        code, out = site.check("--write")
        self.assertIn("styles.css: remote asset https://cdn.example.com/s.png", out)

    def test_absolute_link_to_own_site_fails(self):
        site = Site(self)
        site.replace("terms.html", 'href="privacy.html#delete"',
                     'href="https://abdulrahman-elsmmany.github.io/sifteriq-site/privacy.html#delete"')
        self.assertFailsWith(site, "relative-links", "terms.html")

    def test_broken_anchor_fails(self):
        site = Site(self)
        site.replace("terms.html", 'href="privacy.html#delete"', 'href="privacy.html#erase"')
        self.assertFailsWith(site, "anchors-resolve", "#erase")

    def test_link_to_missing_page_fails(self):
        site = Site(self)
        site.replace("index.html", 'href="terms.html"', 'href="cookies.html"')
        self.assertFailsWith(site, "anchors-resolve", "cookies.html")

    def test_missing_readme_screenshot_anchor_fails(self):
        site = Site(self)
        site.replace("privacy.html", 'id="youtube"', 'id="yt"')
        self.assertFailsWith(site, "audit-anchors", "#youtube")

    def test_readme_audit_url_to_missing_page_fails(self):
        site = Site(self)
        site.replace("README.md", "sifteriq-site/privacy.html", "sifteriq-site/policy.html")
        self.assertFailsWith(site, "audit-anchors", "policy.html")

    def test_second_skip_link_fails(self):
        site = Site(self)
        site.replace("terms.html", "<main id=\"main\">", '<a class="skip-link" href="#main">Skip</a><main id="main">')
        self.assertFailsWith(site, "skip-link", "terms.html")

    def test_duplicate_id_fails(self):
        site = Site(self)
        site.replace("privacy.html", 'id="youtube"', 'id="who"')
        self.assertFailsWith(site, "skip-link", "who")

    def test_page_without_contact_link_fails(self):
        site = Site(self)
        site.replace("terms.html", ' <a href="mailto:owner@example.invalid">Mail</a>', "")
        self.assertFailsWith(site, "contact-link", "terms.html")

    def test_legal_pages_with_different_dates_fail(self):
        site = Site(self)
        site.replace("terms.html", '<time datetime="2026-10-19">19 October 2026</time>',
                     '<time datetime="2026-10-20">20 October 2026</time>')
        self.assertFailsWith(site, "legal-dates", "terms.html")

    def test_changes_entry_that_does_not_match_fails(self):
        site = Site(self)
        site.replace("CHANGES.md", "Effective 2 November 2026.", "Effective 3 November 2026.")
        self.assertFailsWith(site, "legal-dates", "CHANGES.md")

    def test_effective_line_of_an_older_changes_entry_does_not_count(self):
        site = Site(self)
        site.replace("CHANGES.md", "Effective 2 November 2026. Until then the earlier versions apply.\n",
                     "No date here.\n\n## 1 October 2026: first version\n\nEffective 2 November 2026.\n")
        self.assertFailsWith(site, "legal-dates", "CHANGES.md", "effective None")

    def test_effective_line_only_in_a_fenced_example_does_not_count(self):
        site = Site(self)
        site.replace("CHANGES.md", "Effective 2 November 2026. Until then the earlier versions apply.\n",
                     "An entry looks like this:\n\n```text\nEffective 2 November 2026.\n```\n")
        self.assertFailsWith(site, "legal-dates", "CHANGES.md", "effective None")

    def test_missing_dates_in_both_headers_and_changes_do_not_match_each_other(self):
        site = Site(self)
        for name in ("privacy.html", "terms.html"):
            site.replace(name, '<time datetime="2026-11-02">2 November 2026</time>', "<time>TBD</time>")
        site.replace("CHANGES.md", "Effective 2 November 2026. Until then the earlier versions apply.\n",
                     "```text\nEffective 2 November 2026.\n```\n")
        self.assertFailsWith(site, "legal-dates", "privacy.html", "terms.html", "TBD", "CHANGES.md")

    def test_effective_year_with_an_extra_digit_fails(self):
        site = Site(self)
        site.replace("CHANGES.md", "Effective 2 November 2026.", "Effective 2 November 20260.")
        self.assertFailsWith(site, "legal-dates", "CHANGES.md")

    def test_a_date_that_is_not_on_the_calendar_fails(self):
        site = Site(self)
        for name in ("privacy.html", "terms.html"):
            site.write(name, site.read(name).replace('<time datetime="2026-11-02">2 November 2026</time>',
                                                     '<time datetime="2026-11-31">31 November 2026</time>'))
        site.replace("CHANGES.md", "Effective 2 November 2026.", "Effective 31 November 2026.")
        self.assertFailsWith(site, "legal-dates", "privacy.html", "terms.html", "31 November 2026")

    def test_stale_effective_date_in_a_callout_fails(self):
        site = Site(self)
        site.replace("terms.html", 'takes effect on <time datetime="2026-11-02">2 November 2026</time>',
                     'takes effect on <time datetime="2026-10-20">20 October 2026</time>')
        self.assertFailsWith(site, "legal-dates", "terms.html", "callout", "2026-10-20")

    def test_wrong_visible_date_in_a_callout_fails(self):
        site = Site(self)
        site.replace("terms.html", 'takes effect on <time datetime="2026-11-02">2 November 2026</time>',
                     'takes effect on <time datetime="2026-11-02">1 Nov 2026</time>')
        self.assertFailsWith(site, "legal-dates", "terms.html", "1 Nov 2026")

    def test_wrong_visible_date_in_the_header_fails(self):
        site = Site(self)
        site.replace("privacy.html", '<time datetime="2026-11-02">2 November 2026</time>',
                     '<time datetime="2026-11-02">Nov 2, 2026</time>')
        self.assertFailsWith(site, "legal-dates", "privacy.html", "Nov 2, 2026")

    def test_stale_effective_date_in_privacy_changes_fails(self):
        site = Site(self)
        site.replace("privacy.html", 'effective <time datetime="2026-11-02">2 November 2026</time>',
                     'effective <time datetime="2026-10-20">20 October 2026</time>')
        self.assertFailsWith(site, "legal-dates", "privacy.html", "#changes", "2026-10-20")

    def test_callout_without_the_effective_date_fails(self):
        site = Site(self)
        site.replace("privacy.html", '<p>This version takes effect on <time datetime="2026-11-02">'
                     '2 November 2026</time>.</p>', "")
        self.assertFailsWith(site, "legal-dates", "privacy.html", "callouts")

    def test_time_text_that_does_not_match_its_datetime_fails(self):
        site = Site(self)
        site.replace("privacy.html", '<time datetime="2026-11-02">2 November 2026</time>',
                     '<time datetime="2026-11-02">3 November 2026</time>')
        self.assertFailsWith(site, "legal-dates", "3 November 2026")

    def test_launch_label_outside_privacy_fails(self):
        site = Site(self)
        site.replace("terms.html", "<p>See the", '<p><span class="launch">At launch</span> See the')
        self.assertFailsWith(site, "launch-labels", "terms.html")

    def test_privacy_callout_must_explain_the_label(self):
        site = Site(self)
        site.replace("privacy.html", 'Commitments marked "At launch" describe', "Some commitments describe")
        self.assertFailsWith(site, "launch-labels", "callout")

    def test_styles_without_reduced_motion_fail(self):
        site = Site(self)
        site.replace("styles.css", "@media (prefers-reduced-motion: reduce) { * { animation: none; } }\n", "")
        self.assertFailsWith(site, "styles-rules", "prefers-reduced-motion")

    def test_homepage_without_private_notice_fails(self):
        site = Site(self)
        site.replace("index.html", "In private development</span>", "Coming soon</span>")
        self.assertFailsWith(site, "private-status-notice", "In private development")


TEMPLATE_LINE = "- <feature>: <docs path updated, or why no update is needed>"


class Job5ChangeCheck(unittest.TestCase):
    """A PR is a branch 'change' off main; the check compares main with HEAD."""

    def setUp(self):
        self.site = Site(self)
        git(self.site.root, "checkout", "-q", "-b", "change")
        events = tempfile.TemporaryDirectory()
        self.addCleanup(events.cleanup)
        self.event = Path(events.name) / "event.json"

    def commit(self):
        git(self.site.root, "add", "-A")
        git(self.site.root, "commit", "-q", "-m", "change")

    def check_pr(self, *answers, body=None):
        if body is None:
            body = "## Docs\n\n" + "\n".join(answers) + "\n"
        self.event.write_text(json.dumps({"pull_request": {"body": body}}))
        return self.site.check("--base", "main", "--head", "HEAD", "--event", str(self.event))

    def test_each_feature_a_file_touches_needs_an_answer(self):
        self.site.replace("index.html", "Terms</a>", "Terms of Service</a>")
        self.site.replace("docs/features/homepage.md", "Fixture feature homepage.", "Fixture homepage, longer link text.")
        self.commit()
        code, out = self.check_pr("- homepage: docs/features/homepage.md updated")
        self.assertEqual(code, 1)
        self.assertIn("job5 change-check", out)
        self.assertIn("pages-publishing", out)
        self.assertNotIn("homepage is affected", out)
        code, out = self.check_pr("- homepage: page updated", "- pages-publishing: not affected, link text only")
        self.assertEqual(code, 0, out)

    def test_an_unrelated_status_row_edit_does_not_count(self):
        self.site.replace("privacy.html", "<p>Text.</p>", "<p>More text.</p>")
        self.site.replace("STATUS.md", "`private-status-notice`,", "`private-status-notice`, `skip-link`,")
        self.commit()
        code, out = self.check_pr("- pages-publishing: not affected, text only")
        self.assertEqual(code, 1)
        self.assertIn("privacy-policy", out)

    def test_the_feature_own_status_row_counts(self):
        self.site.replace("privacy.html", "<p>Text.</p>", "<p>More text.</p>")
        self.site.replace("STATUS.md", "`launch-labels`, `launch-label-list`,",
                          "`launch-labels`, `launch-label-list`, `anchors-resolve`,")
        self.commit()
        code, out = self.check_pr("- pages-publishing: not affected, text only")
        self.assertEqual(code, 0, out)

    def test_a_stylesheet_only_change_reaches_every_row_that_covers_it(self):
        self.site.write("styles.css", STYLES + ".launch { color: red; }\n")
        self.commit()
        code, out = self.check_pr("- docs: none")
        self.assertEqual(code, 1)
        for feature in ("homepage", "privacy-policy", "terms-of-service", "pages-publishing"):
            self.assertIn(f"{feature} is affected", out)

    def test_one_line_may_answer_several_features(self):
        self.site.write("styles.css", STYLES + ".launch { color: red; }\n")
        self.commit()
        code, out = self.check_pr(
            "- homepage, privacy-policy, terms-of-service, pages-publishing: not affected, label color only")
        self.assertEqual(code, 0, out)

    def test_a_stylesheet_link_change_reaches_site_styles(self):
        git(self.site.root, "checkout", "-q", "main")
        self.site.write("docs/features/site-styles.md",
                        page("site-styles", ["styles.css", "index.html", "privacy.html", "terms.html"]))
        self.site.write("STATUS.md", STATUS + "| [site-styles](docs/features/site-styles.md) | Built | "
                        "[styles.css](styles.css) | `styles-rules`, [test](docs/features/site-styles.md#test) |\n")
        git(self.site.root, "add", "-A")
        git(self.site.root, "commit", "-q", "-m", "add site-styles")
        git(self.site.root, "checkout", "-q", "change")
        git(self.site.root, "merge", "-q", "--ff-only", "main")
        self.site.replace("terms.html", '<link rel="stylesheet" href="styles.css">',
                          '<link rel="stylesheet" href="styles.css?v=2">')
        self.commit()
        code, out = self.check_pr("- docs: none")
        self.assertIn("site-styles is affected", out)

    def test_new_uncovered_code_needs_a_page_or_a_reason(self):
        self.site.write("robots.txt", "User-agent: *\n")
        self.commit()
        code, out = self.check_pr("- docs: none")
        self.assertEqual(code, 1)
        self.assertIn("robots.txt", out)
        code, out = self.check_pr("- robots.txt: crawler rules, no feature needs it")
        self.assertEqual(code, 0, out)

    def test_a_new_page_can_cover_new_code(self):
        self.site.write("robots.txt", "User-agent: *\n")
        self.site.write("docs/features/crawlers.md", page("crawlers", ["robots.txt"]))
        self.site.write("STATUS.md", STATUS + "| [crawlers](docs/features/crawlers.md) | Built | "
                        "[robots.txt](robots.txt) | `route-table`, [test](docs/features/crawlers.md#test) |\n")
        self.commit()
        code, out = self.check_pr("- crawlers: new page docs/features/crawlers.md")
        self.assertEqual(code, 0, out)

    def test_a_rename_maps_both_paths(self):
        git(self.site.root, "mv", "terms.html", "legal.html")
        self.commit()
        code, out = self.check_pr("- docs: none")
        self.assertIn("terms-of-service is affected", out)
        self.assertIn("legal.html", out)

    def test_a_deleted_path_maps_its_old_features(self):
        git(self.site.root, "rm", "-q", ".nojekyll")
        self.commit()
        code, out = self.check_pr("- docs: none")
        self.assertIn("pages-publishing is affected", out)

    def test_a_docs_only_pr_must_answer_the_form(self):
        self.site.replace("README.md", "# fixture-site", "# fixture site")
        self.commit()
        code, out = self.check_pr(body="## Docs\n\n" + TEMPLATE_LINE + "\n")
        self.assertEqual(code, 1)
        self.assertIn("Docs section", out)
        code, out = self.check_pr("- docs only: README title fixed")
        self.assertEqual(code, 0, out)

    def test_answers_inside_a_fence_in_a_list_item_do_not_count(self):
        self.site.replace("index.html", "Terms</a>", "Terms of Service</a>")
        self.commit()
        answers = ["- homepage: not affected, link text only", "- pages-publishing: not affected, link text only"]
        fenced = "## Docs\n\nExample:\n\n- ```text\n" + "\n".join("  " + a for a in answers) + "\n  ```\n"
        code, out = self.check_pr(body=fenced)
        self.assertEqual(code, 1, out)
        self.assertIn("job5 change-check", out)
        quoted = "## Docs\n\n> ```text\n" + "\n".join("> " + a for a in answers) + "\n> ```\n"
        code, out = self.check_pr(body=quoted)
        self.assertEqual(code, 1, out)
        code, out = self.check_pr(*answers)
        self.assertEqual(code, 0, out)

    def test_an_empty_pr_body_fails(self):
        self.site.replace("README.md", "# fixture-site", "# fixture site")
        self.commit()
        self.event.write_text(json.dumps({"pull_request": {"body": None}}))
        code, out = self.site.check("--base", "main", "--head", "HEAD", "--event", str(self.event))
        self.assertEqual(code, 1)
        self.assertIn("Docs section", out)


class WarnMode(unittest.TestCase):
    def setUp(self):
        self.site = Site(self)
        git(self.site.root, "update-ref", "refs/remotes/origin/main", "main")

    def test_clean_tree_is_quiet(self):
        code, out = self.site.check("--warn")
        self.assertEqual((code, out), (0, ""))

    def test_problems_print_hook_json_and_exit_zero(self):
        self.site.replace("STATUS.md", "[index.html](index.html)", "[index.html](home.html)")
        code, out = self.site.check("--warn")
        self.assertEqual(code, 0)
        message = json.loads(out)["systemMessage"]
        self.assertIn("job1 paths-and-links", message)

    def test_uncommitted_code_change_warns_about_its_features(self):
        self.site.replace("terms.html", "<p>See the", "<p>Please see the")
        code, out = self.site.check("--warn")
        self.assertEqual(code, 0)
        message = json.loads(out)["systemMessage"]
        self.assertIn("terms-of-service is affected", message)

    def test_untracked_code_file_warns(self):
        self.site.write("robots.txt", "User-agent: *\n")
        code, out = self.site.check("--warn")
        self.assertIn("robots.txt", json.loads(out)["systemMessage"])

    def test_missing_origin_main_warns_that_the_change_check_was_skipped(self):
        git(self.site.root, "update-ref", "-d", "refs/remotes/origin/main")
        code, out = self.site.check("--warn")
        self.assertEqual(code, 0)
        message = json.loads(out)["systemMessage"]
        self.assertIn("job5 change-check", message)
        self.assertIn("origin/main", message)


if __name__ == "__main__":
    unittest.main()
