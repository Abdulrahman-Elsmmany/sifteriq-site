#!/usr/bin/env python3
# /// script
# requires-python = ">=3.13"
# dependencies = []
# ///
"""docs:check for sifteriq-site: compare the living docs with the code.

Run from anywhere (the repo root is the folder above scripts/):

    uv run --offline --no-project --no-python-downloads --python 3.13 python -B scripts/docs_check.py

Jobs (see docs/features/living-docs.md):
  1. Paths and links in STATUS.md and docs/features/ exist.
  2. STATUS rows and feature pages match; Built rows link code and a test.
  3. Generated blocks in feature pages match a fresh rebuild (--write rebuilds).
  4. Chosen claims about the site hold (CSP, assets, links, dates, labels).
  5. Change check (with --base, or in --warn mode): changed code maps to the
     features that cover it, and each one has a docs update or a PR reason.

Modes: default prints problems and exits 1 if any. --warn always exits 0, is
quiet when clean, and prints hook JSON with "systemMessage" when not.
Standard library only.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import date
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath

FEATURES_DIR = "docs/features"
STATUS_FILE = "STATUS.md"
MARKS = ("Built", "Partly built", "In progress", "Not built", "Dropped", "Unknown")
PAGE_SECTIONS = ("What it does", "What it does NOT do", "Where it starts", "Test", "Owner", "Covers")

# Check ids a STATUS Test cell may name: job 3 blocks and job 4 claims.
CHECK_IDS = {
    "launch-label-list": "job 3: the At launch label list in privacy-policy.md matches privacy.html",
    "route-table": "job 3: the route and asset table in pages-publishing.md matches the pages",
    "csp-denies-scripts": "job 4: each CSP denies scripts with no script override and disables forms",
    "no-active-markup": "job 4: no script, inline event handler, javascript: URL, form, iframe, object or embed",
    "remote-origins": "job 4: the only remote origin in any CSP is developers.google.com, in index.html img-src",
    "automatic-assets": "job 4: automatic assets are local or data:, except the homepage badge",
    "relative-links": "job 4: links between pages are relative (canonical links excepted)",
    "anchors-resolve": "job 4: every local link and #anchor in the pages resolves",
    "audit-anchors": "job 4: every README audit URL and screenshot anchor exists",
    "skip-link": "job 4: one skip link to a unique #main per page, and no duplicate ids",
    "contact-link": "job 4: each page has a contact (mailto) link",
    "legal-dates": "job 4: legal pages share their dates, match the newest CHANGES.md entry, repeat the "
                   "Effective date in callouts and privacy #changes, and show each as D Month YYYY text",
    "launch-labels": "job 4: At launch labels only in privacy.html, with its explaining callout",
    "styles-rules": "job 4: styles.css keeps its focus, skip-link, reduced-motion, forced-colors and print rules",
    "private-status-notice": "job 4: the homepage says Sifteriq is in private development and not public",
}

# ---------------------------------------------------------------- problems


class Problem:
    def __init__(self, job, check, message):
        self.job, self.check, self.message = job, check, message

    def __str__(self):
        return f"job{self.job} {self.check}: {self.message}"


# ---------------------------------------------------------------- html model

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "param", "source", "track", "wbr"}


class Node:
    def __init__(self, tag, attrs, parent=None):
        self.tag = tag
        self.attrs = {k: (v if v is not None else "") for k, v in attrs}
        self.attr_names = [k for k, _ in attrs]
        self.parent = parent
        self.children = []

    def classes(self):
        return self.attrs.get("class", "").split()

    def walk(self):
        """Elements in document order, this one first."""
        yield self
        for child in self.children:
            if isinstance(child, Node):
                yield from child.walk()

    def text(self, skip=None):
        parts = []
        for child in self.children:
            if isinstance(child, Node):
                if skip is None or not skip(child):
                    parts.append(child.text(skip))
            else:
                parts.append(child)
        return " ".join(" ".join(parts).split())


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#document", [])
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        node = Node(tag, attrs, self.stack[-1])
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].children.append(data)


_html_cache = {}


def parse_html(path):
    key = (str(path), path.stat().st_mtime_ns)
    if key not in _html_cache:
        builder = _Builder()
        builder.feed(path.read_text(encoding="utf-8"))
        builder.close()
        _html_cache[key] = builder.root
    return _html_cache[key]


def page_ids(path):
    return [n.attrs["id"] for n in parse_html(path).walk() if "id" in n.attrs]


# ---------------------------------------------------------------- markdown helpers

MD_LINK = re.compile(r"\[([^\]]*)\]\(([^)\s]+)\)")
REF_DEF = re.compile(r"^\s{0,3}\[([^\]]+)\]:\s*<?([^\s>]+)>?")
BACKTICK = re.compile(r"`([^`]+)`")
CODE_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1")


# Block structure as GitHub Flavored Markdown reads it (https://github.github.com/gfm/).
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")
QUOTE = re.compile(r" {0,3}> ?")
ITEM = re.compile(r" {0,3}([-*+]|(\d{1,9})[.)])(?= |$)")
THEMATIC = re.compile(r" {0,3}([-*_])(?: *\1){2,} *$")
HEADING = re.compile(r" {0,3}#{1,6}(?: |$)")
LEAF_START = re.compile(r" {0,3}(?:#{1,6}(?: |$)|`{3,}|~{3,}|<!--)")


def strip_code(line):
    """The line without inline code spans: links and ids inside them are examples."""
    return CODE_SPAN.sub("", line)


def _drop_comments(line, state, block_start, closes_ahead):
    """(line without HTML comments, state), state being None, "inline" or "block".
    A comment that starts a line is an HTML block: it runs to the line holding -->,
    and the rest of that line is raw HTML too. Elsewhere <!-- opens a comment only
    when --> follows before the paragraph ends (closes_ahead: on a later line);
    otherwise it is text. Inline code is kept, and a marker inside it is text."""
    out, i = [], 0
    if state is None and block_start:
        state, i = "block", line.index("<!--") + 4
    while i < len(line):
        if state:
            end = line.find("-->", i)
            if end < 0:
                break
            if state == "block":
                return "".join(out), None
            i, state = end + 3, None
        elif line.startswith("<!--", i) and ("-->" in line[i + 4:] or closes_ahead):
            i, state = i + 4, "inline"
        elif line[i] == "`":
            run = re.match(r"`+", line[i:]).group()
            close = re.compile(rf"(?<!`){run}(?!`)").search(line, i + len(run))
            j = close.end() if close else i + len(run)
            out.append(line[i:j])
            i = j
        else:
            out.append(line[i])
            i += 1
    return "".join(out), state


def _blank(line):
    """True for a blank line, also one that is blank inside block quotes."""
    return not re.sub(r"^(?: {0,3}> ?)+", "", line.expandtabs(4)).strip()


def md_lines(text):
    """The lines as rendered prose: fenced and indented code blocks and HTML comments
    become blank, so what they hold is only an example. Inline code stays; callers
    that read links or ids drop it with strip_code.

    Block quotes and list items are containers, as in GitHub Flavored Markdown: a
    fence or comment that opens inside one ends with it, and a line continues a list
    item only when it is indented to the item's content column."""
    lines = text.splitlines()
    ahead = [False] * (len(lines) + 1)  # ahead[k]: a --> on line k or later, before a blank line
    for k in range(len(lines) - 1, -1, -1):
        ahead[k] = not _blank(lines[k]) and ("-->" in lines[k] or ahead[k + 1])
    out, stack = [], []  # stack: open containers, outermost first: ">" or a list item's content width
    fence = None  # (character, length, depth in stack)
    comment, comment_depth, in_para = None, 0, False
    for number, line in enumerate(lines):
        if comment == "inline":  # an inline comment runs to its --> inside the paragraph
            visible, comment = _drop_comments(line, comment, False, ahead[number + 1])
            out.append(visible)
            continue
        flat = line.expandtabs(4)
        pos, matched = 0, 0
        for container in stack:
            rest = flat[pos:]
            if container == ">":
                quote = QUOTE.match(rest)
                if not quote:
                    break
                pos += quote.end()
            elif not rest.strip():
                pos = len(flat)
            elif len(rest) - len(rest.lstrip(" ")) >= container:
                pos += container
            else:
                break
            matched += 1
        rest = flat[pos:]
        if fence and matched >= fence[2]:
            close = re.match(r" {0,3}(`{3,}|~{3,}) *$", rest)
            if close and close.group(1)[0] == fence[0] and len(close.group(1)) >= fence[1]:
                fence = None
            out.append("")
            continue
        if comment == "block" and matched >= comment_depth:
            visible, comment = _drop_comments(line, comment, False, False)
            out.append(visible)
            continue
        fence = comment = None  # a fence or comment block ends with its container
        if matched < len(stack):
            lazy = in_para and rest.strip() and not (
                QUOTE.match(rest) or ITEM.match(rest) or LEAF_START.match(rest) or THEMATIC.match(rest))
            if lazy:  # paragraph continuation text keeps every container open
                visible, comment = _drop_comments(line, None, False, ahead[number + 1])
                out.append(visible)
                continue
            del stack[matched:]
            in_para = False
        while True:  # new containers
            rest = flat[pos:]
            if len(rest) - len(rest.lstrip(" ")) >= 4:
                break
            quote = QUOTE.match(rest)
            if quote:
                stack.append(">")
                pos, in_para = pos + quote.end(), False
                continue
            item = ITEM.match(rest)
            if not item or THEMATIC.match(rest):
                break
            after = rest[item.end():]
            empty = not after.strip()
            if in_para and (empty or (item.group(2) and int(item.group(2)) != 1)):
                break  # this item cannot interrupt a paragraph
            gap = len(after) - len(after.lstrip(" "))
            width = item.end() + (gap if 1 <= gap <= 4 and not empty else 1)
            stack.append(width)
            pos, in_para = min(pos + width, len(flat)), False
        rest = flat[pos:]
        if not rest.strip():
            in_para = False
            out.append("")
            continue
        if len(rest) - len(rest.lstrip(" ")) >= 4 and not in_para:
            out.append("")  # indented code block
            continue
        opened = FENCE.match(rest)
        if opened and not (opened.group(1)[0] == "`" and "`" in rest[opened.end():]):
            fence, in_para = (opened.group(1)[0], len(opened.group(1)), len(stack)), False
            out.append("")
            continue
        block_start = rest.lstrip(" ").startswith("<!--")
        if block_start:
            comment_depth = len(stack)
        in_para = not (block_start or HEADING.match(rest) or THEMATIC.match(rest))
        visible, comment = _drop_comments(line, None, block_start, ahead[number + 1])
        out.append(visible)
    return out


def line_links(line):
    """(label, target) for each link on a rendered line: inline links and reference definitions."""
    line = strip_code(line)
    ref = REF_DEF.match(line)
    return MD_LINK.findall(line) + ([ref.groups()] if ref else [])


def md_links(text):
    """(label, target) for each markdown link outside code and comments."""
    return [link for line in md_lines(text) for link in line_links(line)]


def md_section(text, heading):
    """Rendered lines under '## heading' up to the next '## ' heading."""
    lines, inside = [], False
    for line in md_lines(text):
        if line.startswith("## "):
            inside = line[3:].strip() == heading
            continue
        if inside:
            lines.append(line)
    return lines


def github_slug(heading):
    """The anchor GitHub gives a Markdown heading."""
    text = heading.replace("`", "").strip().lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def md_anchors(text):
    """Heading anchors (with GitHub's -1, -2 suffixes) and explicit id/name anchors."""
    anchors, counts = set(), {}
    for line in md_lines(text):
        heading = re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", line)
        if heading:
            slug = github_slug(heading.group(1))
            n = counts.get(slug, 0)
            counts[slug] = n + 1
            anchors.add(slug if n == 0 else f"{slug}-{n}")
        anchors.update(re.findall(r'<[a-zA-Z][^>]*\s(?:id|name)="([^"]+)"', strip_code(line)))
    return anchors


def covers_of(page_text):
    return [m for line in md_section(page_text, "Covers") for m in BACKTICK.findall(line)]


def is_remote(target):
    return bool(re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target)) or target.startswith("//")


# ---------------------------------------------------------------- repo

class Repo:
    def __init__(self, root):
        self.root = Path(root).resolve()

    def path(self, rel):
        return self.root / rel

    def exists(self, rel):
        return self.path(rel).exists()

    def read(self, rel):
        return self.path(rel).read_text(encoding="utf-8")

    def rel(self, path):
        return PurePosixPath(Path(path).resolve().relative_to(self.root)).as_posix()

    def tracked(self):
        """Paths in git's index, or None when the root is not the top of a git repo."""
        if not hasattr(self, "_tracked"):
            self._tracked = None
            top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=self.root,
                                 capture_output=True, text=True)
            if top.returncode == 0 and Path(top.stdout.strip()).resolve() == self.root:
                files = subprocess.run(["git", "ls-files", "-z"], cwd=self.root, capture_output=True, text=True)
                self._tracked = set(files.stdout.split("\0")) - {""}
        return self._tracked

    def is_tracked(self, rel):
        """A file or folder git tracks (and that exists). Outside git: it exists."""
        tracked = self.tracked()
        if not self.exists(rel):
            return False
        if tracked is None:
            return True
        rel = rel.rstrip("/")
        return rel in tracked or any(p.startswith(rel + "/") for p in tracked)

    def feature_pages(self):
        folder = self.path(FEATURES_DIR)
        if not folder.is_dir():
            return {}
        return {p.stem: p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.md"))}

    def doc_files(self):
        files = [STATUS_FILE] if self.exists(STATUS_FILE) else []
        return files + [f"{FEATURES_DIR}/{name}.md" for name in self.feature_pages()]


def resolve_local(repo, from_rel, target):
    """Resolve a relative link from a repo file. Returns (rel_path or None, fragment)."""
    path_part, _, fragment = target.partition("#")
    if not path_part:
        return from_rel, fragment
    # Lexical, without following symlinks: git is asked about the path as written.
    joined = os.path.normpath(os.path.join(os.path.dirname(from_rel), path_part))
    if os.path.isabs(joined) or joined == ".." or joined.startswith("../"):
        return None, fragment
    return PurePosixPath(joined).as_posix(), fragment


def inside_repo(repo, rel):
    """True when the path, with symlinks followed, stays inside the repo."""
    return repo.path(rel).resolve().is_relative_to(repo.root)


# ---------------------------------------------------------------- job 1


def job1(repo):
    problems = []

    def bad(message):
        problems.append(Problem(1, "paths-and-links", message))

    if not repo.exists(STATUS_FILE):
        bad(f"{STATUS_FILE} is missing")
    if not repo.path(FEATURES_DIR).is_dir():
        bad(f"{FEATURES_DIR}/ is missing")
    for doc in repo.doc_files():
        text = repo.read(doc)
        for _label, target in md_links(text):
            if is_remote(target):
                continue
            rel, fragment = resolve_local(repo, doc, target)
            if rel is None:
                bad(f"{doc}: link {target} points outside the repo")
                continue
            if not repo.exists(rel):
                bad(f"{doc}: link {target} -> {rel} does not exist")
                continue
            if not inside_repo(repo, rel):
                bad(f"{doc}: link {target} -> {rel} points outside the repo")
                continue
            if not repo.is_tracked(rel):
                bad(f"{doc}: link {target} -> {rel} is not tracked by git")
                continue
            if not fragment:
                continue
            if rel.endswith(".html") and fragment not in page_ids(repo.path(rel)):
                bad(f"{doc}: link {target}: {rel} has no #{fragment}")
            elif rel.endswith(".md") and fragment not in md_anchors(text if rel == doc else repo.read(rel)):
                bad(f"{doc}: link {target}: {rel} has no heading or anchor #{fragment}")
    for name, text in repo.feature_pages().items():
        for entry in covers_of(text):
            path = PurePosixPath(entry.rstrip("/"))
            if path.is_absolute() or ".." in path.parts:
                bad(f"{FEATURES_DIR}/{name}.md: Covers path {entry} is outside the repo")
                continue
            target = repo.path(path.as_posix())
            if target.exists() and not inside_repo(repo, path.as_posix()):
                bad(f"{FEATURES_DIR}/{name}.md: Covers path {entry} points outside the repo")
            elif entry.endswith("/") and not target.is_dir():
                bad(f"{FEATURES_DIR}/{name}.md: Covers folder {entry} does not exist")
            elif not entry.endswith("/") and not target.is_file():
                bad(f"{FEATURES_DIR}/{name}.md: Covers path {entry} does not exist")
            elif not repo.is_tracked(path.as_posix()):
                bad(f"{FEATURES_DIR}/{name}.md: Covers path {entry} is not tracked by git")
    return problems


# ---------------------------------------------------------------- job 2


def parse_status(text):
    """STATUS.md feature table rows as dicts: feature, target, mark, proof, test, raw."""
    rows, lines = [], md_lines(text)
    start = next((i for i, line in enumerate(lines) if line.startswith("| Feature |")), None)
    if start is None:
        return None
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        cells += [""] * (4 - len(cells))
        links = line_links(cells[0])
        name, target = (links[0] if links else (cells[0], ""))
        rows.append({"feature": name, "target": target, "mark": cells[1], "proof": cells[2],
                     "test": cells[3], "raw": line.strip()})
    return rows


def job2(repo):
    problems = []

    def bad(message):
        problems.append(Problem(2, "rows-and-pages", message))

    pages = repo.feature_pages()
    rows = parse_status(repo.read(STATUS_FILE)) if repo.exists(STATUS_FILE) else None
    if rows is None:
        bad(f"{STATUS_FILE} has no table starting with '| Feature |'")
        return problems
    seen = set()
    for row in rows:
        name = row["feature"]
        if name in seen:
            bad(f"{STATUS_FILE}: more than one row for {name}")
        seen.add(name)
        if row["target"] != f"{FEATURES_DIR}/{name}.md":
            bad(f"{STATUS_FILE}: row {name} must link {FEATURES_DIR}/{name}.md")
        if name not in pages:
            bad(f"{STATUS_FILE}: row {name} has no page {FEATURES_DIR}/{name}.md")
        if row["mark"] not in MARKS:
            bad(f"{STATUS_FILE}: row {name} has mark {row['mark']!r}; use one of {', '.join(MARKS)}")
        if row["mark"] == "Built":
            code_links = [t for _, t in line_links(row["proof"])
                          if not is_remote(t) and not t.split("#")[0].endswith(".md")]
            if not code_links:
                bad(f"{STATUS_FILE}: Built row {name} needs a link to code in its Proof cell")
            for check_id in BACKTICK.findall(row["test"]):
                if check_id not in CHECK_IDS:
                    bad(f"{STATUS_FILE}: row {name} names unknown check `{check_id}`")
            links = [t for _, t in line_links(row["test"])]
            own_test = f"{FEATURES_DIR}/{name}.md#test"

            def test_file(rel, prefixes):
                return bool(rel) and rel.startswith(prefixes) and repo.path(rel).is_file() and repo.is_tracked(rel)

            if not any(t == own_test or test_file(resolve_local(repo, STATUS_FILE, t)[0], ("tests/",))
                       for t in links):
                bad(f"{STATUS_FILE}: Built row {name} needs a test link: [test]({own_test}) or a link into tests/")
            if own_test in links and name in pages:
                sources = [resolve_local(repo, f"{FEATURES_DIR}/{name}.md", t)[0]
                           for line in md_section(pages[name], "Test") for _, t in line_links(line)
                           if not is_remote(t)]
                if not any(test_file(s, ("tests/", "scripts/")) for s in sources):
                    bad(f"{FEATURES_DIR}/{name}.md: its Test section must link the test source "
                        "(a file in tests/ or scripts/)")
    for name in pages:
        if name not in seen:
            bad(f"{FEATURES_DIR}/{name}.md has no row in {STATUS_FILE}")
    for name, text in pages.items():
        headings = {line[3:].strip() for line in md_lines(text) if line.startswith("## ")}
        for section in PAGE_SECTIONS:
            if section not in headings:
                bad(f"{FEATURES_DIR}/{name}.md is missing the section '## {section}'")
    return problems


# ---------------------------------------------------------------- assets (jobs 3 and 4)

ASSET_RELS = {"stylesheet", "icon", "shortcut", "apple-touch-icon", "preload", "modulepreload",
              "prefetch", "manifest", "mask-icon"}
CSS_NAME = re.compile(r"-?[A-Za-z_][\w-]*|\\.", re.ASCII)
IMAGE_SET = ("image-set", "-webkit-image-set")


def _srcset(value):
    return [part.strip().split()[0] for part in value.split(",") if part.strip()]


def _css_string(text, i):
    """(value, end) of the CSS string that starts at text[i]; it stops at an unescaped newline."""
    quote, j, value = text[i], i + 1, []
    while j < len(text) and text[j] not in (quote, "\n"):
        if text[j] == "\\" and j + 1 < len(text):
            j += 1
            if text[j] == "\n":
                j += 1
                continue
        value.append(text[j])
        j += 1
    return "".join(value), j + 1


def css_urls(text):
    """Targets the stylesheet loads: url(), @import and image-set() strings, any letter
    case. Comments are skipped and strings are read whole, so '/*' or 'url(' inside a
    string is text."""
    urls, calls, i, n = [], [], 0, len(text)
    import_next = False
    while i < n:
        c = text[i]
        if text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end < 0 else end + 2
        elif c in "\"'":
            value, i = _css_string(text, i)
            if value and (import_next or (calls and calls[-1] in IMAGE_SET)):
                urls.append(value)
            import_next = False
        elif c == "@" and text[i + 1:i + 7].lower() == "import" and not re.match(r"[\w-]", text[i + 7:i + 8]):
            import_next, i = True, i + 7
        elif (name := CSS_NAME.match(text, i)) and not re.match(r"[\w-]", text[i - 1:i] if i else ""):
            word, i = name.group().lower(), name.end()
            if i < n and text[i] == "(":
                i += 1
                if word == "url":
                    inner = re.match(r"\s*([\"']?)", text[i:])
                    if inner.group(1):
                        value, i = _css_string(text, i + inner.end() - 1)
                        close = text.find(")", i)
                        i = n if close < 0 else close + 1
                    else:
                        close = text.find(")", i)
                        close = n if close < 0 else close
                        value, i = text[i:close].strip(), close + 1
                    urls += [value] if value else []
                    import_next = False
                else:
                    calls.append(word)
        elif c == "(":
            calls.append("")
            i += 1
        elif c == ")":
            calls = calls[:-1]
            i += 1
        else:
            if c == ";" or c == "{":
                import_next = False
            i += 1
    return urls


def html_assets(path):
    """URLs the browser loads by itself for this page, in document order."""
    urls = []
    for node in parse_html(path).walk():
        a = node.attrs
        if node.tag in ("img", "source", "video", "audio", "track", "input"):
            if node.tag != "input" or a.get("type", "").lower() == "image":
                urls += [a["src"]] if a.get("src") else []
            urls += _srcset(a["srcset"]) if a.get("srcset") else []
            urls += [a["poster"]] if a.get("poster") else []
        elif node.tag == "link":
            rels = set(a.get("rel", "").lower().split())
            if rels & ASSET_RELS and a.get("href"):
                urls.append(a["href"])
        elif node.tag == "style":
            urls += css_urls(node.text())
        if a.get("style"):
            urls += css_urls(a["style"])
    return urls


def show_asset(url):
    if url.startswith("data:"):
        return "data:" + re.split(r"[;,]", url[5:], maxsplit=1)[0]
    return url


def site_pages(repo):
    return sorted(p.name for p in repo.root.glob("*.html"))


def site_styles(repo):
    """Every local stylesheet the site can load: root *.css plus those the pages link,
    and the local stylesheets those import, followed to any depth. Sorted."""
    todo = [p.name for p in repo.root.glob("*.css")]
    for page in site_pages(repo):
        for url in html_assets(repo.path(page)):
            if not is_remote(url) and not url.startswith("data:"):
                todo.append(local_target(page, url))
    seen = set()
    while todo:
        css = todo.pop()
        if css is None or css in seen or not css.split("?")[0].endswith(".css") or not repo.exists(css):
            continue
        seen.add(css)
        for url in css_urls(repo.read(css)):
            if not is_remote(url) and not url.startswith("data:"):
                todo.append(local_target(css, url))
    return sorted(seen)


# ---------------------------------------------------------------- job 3


def gen_launch_label_list(repo):
    if not repo.exists("privacy.html"):
        return "0 labels."
    labels, last_id = [], None
    for node in parse_html(repo.path("privacy.html")).walk():
        if node.tag == "span" and "launch" in node.classes():
            labels.append(f"- `privacy.html#{last_id}`" if last_id else "- `privacy.html` (before any id)")
        if "id" in node.attrs:
            last_id = node.attrs["id"]
    word = "label" if len(labels) == 1 else "labels"
    return f"{len(labels)} {word}:\n\n" + "\n".join(labels) if labels else "0 labels."


def gen_route_table(repo):
    lines = ["| Route | Automatic assets |", "|---|---|"]
    for name in site_pages(repo):
        assets = list(dict.fromkeys(show_asset(u) for u in html_assets(repo.path(name))))
        lines.append(f"| `{name}` | " + (", ".join(f"`{a}`" for a in assets) or "none") + " |")
    for name in site_styles(repo):
        assets = list(dict.fromkeys(show_asset(u) for u in css_urls(repo.read(name))))
        lines.append(f"| `{name}` | " + (", ".join(f"`{a}`" for a in assets) or "none") + " |")
    return "\n".join(lines)


BLOCKS = {
    "launch-label-list": (f"{FEATURES_DIR}/privacy-policy.md", gen_launch_label_list),
    "route-table": (f"{FEATURES_DIR}/pages-publishing.md", gen_route_table),
}


def _block_re(name):
    return re.compile(rf"(<!-- generated:{re.escape(name)} start -->\n)(.*?)(<!-- generated:{re.escape(name)} end -->)",
                      re.DOTALL)


def job3(repo, write=False):
    problems = []
    for name, (page, generate) in BLOCKS.items():
        if not repo.exists(page):
            problems.append(Problem(3, name, f"{page} is missing, so its generated block is missing"))
            continue
        text = repo.read(page)
        match = _block_re(name).search(text)
        if not match:
            problems.append(Problem(3, name, f"{page} has no '<!-- generated:{name} start/end -->' block"))
            continue
        fresh = generate(repo)
        if write:
            text = text[:match.start(2)] + "\n" + fresh + "\n\n" + text[match.end(2):]
            repo.path(page).write_text(text, encoding="utf-8")
        elif match.group(2).strip() != fresh:
            problems.append(Problem(3, name, f"{page}: block is stale; run docs_check.py --write and review the diff"))
    return problems


# ---------------------------------------------------------------- job 4

SITE_URL = "https://abdulrahman-elsmmany.github.io/sifteriq-site"
BADGE_PREFIX = "https://developers.google.com/static/youtube/images/developed-with-youtube"
ALLOWED_CSP_ORIGINS = {("index.html", "img-src", "https://developers.google.com")}
LEGAL_PAGES = ("privacy.html", "terms.html")
# Where each legal page repeats its Effective date: every <time> there must carry it.
EFFECTIVE_SPOTS = {"privacy.html": ("callout", "#changes"), "terms.html": ("callout",)}
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
STYLE_RULES = (":focus-visible", ".skip-link", "prefers-reduced-motion", "forced-colors", "@media print")
ACTIVE_TAGS = ("script", "form", "iframe", "frame", "frameset", "object", "embed", "applet")
URL_ATTRS = ("href", "src", "action", "formaction", "data", "xlink:href")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December")
DATE_TEXT = re.compile(r"^(\d{1,2}) (" + "|".join(MONTHS) + r") (\d{4})$")


def iso_date(text):
    """YYYY-MM-DD for a real calendar date written as D Month YYYY, else None."""
    match = DATE_TEXT.match(text.strip())
    if not match:
        return None
    day, month, year = match.groups()
    try:
        return date(int(year), MONTHS.index(month) + 1, int(day)).isoformat()
    except ValueError:  # not on the calendar, such as 31 November
        return None


def shows_date(time, iso):
    """True when a <time> carries iso in its datetime and shows it as D Month YYYY.
    A missing date is never shown: None does not match None."""
    return iso is not None and time.attrs.get("datetime") == iso and iso_date(time.text()) == iso


def show_time(time):
    attr = f" datetime=\"{time.attrs['datetime']}\"" if "datetime" in time.attrs else ""
    return f"<time{attr}>{time.text()}</time>"


def parse_csp(content):
    """Directive name -> sources. A repeated directive keeps its first value, as browsers do."""
    directives = {}
    for part in content.split(";"):
        words = part.split()
        if words:
            directives.setdefault(words[0].lower(), words[1:])
    return directives


def csp_metas(root):
    return [n for n in root.walk()
            if n.tag == "meta" and n.attrs.get("http-equiv", "").lower() == "content-security-policy"]


def local_target(base_rel, url):
    """Repo-relative path a local URL points to, from a file at base_rel; None if outside."""
    path = url.split("#", 1)[0].split("?", 1)[0]
    if path == "" or path.endswith("/"):
        path += "index.html"
    base = PurePosixPath(base_rel).parent
    parts = []
    for piece in (base / path).parts:
        if piece == "..":
            if not parts:
                return None
            parts.pop()
        elif piece != ".":
            parts.append(piece)
    return "/".join(parts)


def job4(repo):
    problems = []

    def bad(check, message):
        problems.append(Problem(4, check, message))

    pages = site_pages(repo)
    trees = {name: parse_html(repo.path(name)) for name in pages}

    for name, root in trees.items():
        # csp-denies-scripts and remote-origins
        metas = csp_metas(root)
        if not metas:
            bad("csp-denies-scripts", f"{name}: no Content-Security-Policy meta")
        for meta in metas:
            csp = parse_csp(meta.attrs.get("content", ""))
            if csp.get("default-src") != ["'none'"]:
                bad("csp-denies-scripts", f"{name}: CSP default-src must be 'none'")
            for directive in ("script-src", "script-src-elem", "script-src-attr"):
                if directive in csp and csp[directive] != ["'none'"]:
                    bad("csp-denies-scripts", f"{name}: CSP {directive} {' '.join(csp[directive])} allows scripts")
            if csp.get("form-action") != ["'none'"]:
                bad("csp-denies-scripts", f"{name}: CSP must set form-action 'none'")
            for directive, sources in csp.items():
                for source in sources:
                    if source.startswith("'") or source == "data:":
                        continue
                    if (name, directive, source) not in ALLOWED_CSP_ORIGINS:
                        bad("remote-origins", f"{name}: CSP {directive} allows {source}")

        ids, skip_links, mailto = [], [], False
        for node in root.walk():
            a = node.attrs
            # no-active-markup
            if node.tag in ACTIVE_TAGS:
                bad("no-active-markup", f"{name}: <{node.tag}> element")
            for attr in node.attr_names:
                if attr.lower().startswith("on"):
                    bad("no-active-markup", f"{name}: inline event handler {attr} on <{node.tag}>")
            for attr in URL_ATTRS:
                if a.get(attr, "").strip().lower().startswith("javascript:"):
                    bad("no-active-markup", f"{name}: javascript: URL in <{node.tag} {attr}>")
            if "id" in a:
                ids.append(a["id"])
            if node.tag == "a":
                href = a.get("href", "")
                if "skip-link" in node.classes():
                    skip_links.append(href)
                if href.startswith("mailto:"):
                    mailto = True
                # relative-links
                if href.startswith(SITE_URL) or href.startswith(SITE_URL.replace("https:", "http:")):
                    bad("relative-links", f"{name}: link {href} should be relative")
                # anchors-resolve
                elif href and not is_remote(href):
                    target = name if href.startswith("#") else local_target(name, href)
                    fragment = href.split("#", 1)[1] if "#" in href else ""
                    if target is None or not repo.exists(target):
                        bad("anchors-resolve", f"{name}: link {href} -> {target} does not exist")
                    elif fragment and target.endswith(".html") and fragment not in page_ids(repo.path(target)):
                        bad("anchors-resolve", f"{name}: link {href}: {target} has no #{fragment}")

        # skip-link and contact-link
        if skip_links != ["#main"] or ids.count("main") != 1:
            bad("skip-link", f"{name}: needs exactly one skip link to #main and one id=\"main\"")
        duplicates = sorted({i for i in ids if ids.count(i) > 1})
        if duplicates:
            bad("skip-link", f"{name}: duplicate ids {', '.join(duplicates)}")
        if not mailto:
            bad("contact-link", f"{name}: no mailto contact link")

        # automatic-assets (HTML)
        remote = 0
        for url in html_assets(repo.path(name)):
            if url.startswith("data:"):
                continue
            if is_remote(url):
                remote += 1
                if name != "index.html" or not url.startswith(BADGE_PREFIX) or remote > 1:
                    bad("automatic-assets", f"{name}: remote asset {url}; only the homepage badge may load remotely")
            else:
                target = local_target(name, url)
                if target is None or not repo.exists(target):
                    bad("automatic-assets", f"{name}: asset {url} does not exist")

        # launch-labels (outside privacy)
        if name != "privacy.html" and any(n.tag == "span" and "launch" in n.classes() for n in root.walk()):
            bad("launch-labels", f"{name}: At launch labels belong only in privacy.html")

    # automatic-assets (CSS)
    for name in site_styles(repo):
        for url in css_urls(repo.read(name)):
            if url.startswith("data:"):
                continue
            if is_remote(url):
                bad("automatic-assets", f"{name}: remote asset {url}")
            else:
                target = local_target(name, url)
                if target is None or not repo.exists(target):
                    bad("automatic-assets", f"{name}: asset {url} does not exist")

    # launch-labels (privacy callout)
    if "privacy.html" in trees:
        explained = any("callout" in n.classes()
                        and "At launch" in n.text(skip=lambda c: c.tag == "span" and "launch" in c.classes())
                        for n in trees["privacy.html"].walk())
        if not explained:
            bad("launch-labels", "privacy.html: no callout explains the \"At launch\" label in plain text")

    # audit-anchors
    if not repo.exists("README.md"):
        bad("audit-anchors", "README.md is missing")
    else:
        readme = repo.read("README.md")
        for page in sorted(set(re.findall(re.escape(SITE_URL) + r"/([\w.-]*)", readme))):
            if not repo.exists(page or "index.html"):
                bad("audit-anchors", f"README.md: audit URL page {page or 'index.html'} does not exist")
        line = next((l for l in readme.splitlines() if "Screenshot anchors in the privacy policy:" in l), None)
        if line is None:
            bad("audit-anchors", "README.md: no 'Screenshot anchors in the privacy policy:' line")
        else:
            privacy_part, _, terms_part = line.partition("In the terms:")
            for page, part in (("privacy.html", privacy_part), ("terms.html", terms_part)):
                for anchor in re.findall(r"`#([\w-]+)`", part):
                    if not repo.exists(page) or anchor not in page_ids(repo.path(page)):
                        bad("audit-anchors", f"README.md: screenshot anchor #{anchor} is missing from {page}")

    # legal-dates
    found = {}
    for name in LEGAL_PAGES:
        if name not in trees:
            bad("legal-dates", f"{name} is missing")
            continue
        dates = {}
        for meta in (n for n in trees[name].walk() if "doc-meta" in n.classes()):
            for span in (n for n in meta.walk() if n.tag == "span"):
                time = next((n for n in span.walk() if n.tag == "time"), None)
                label = span.text()
                for key, name_of in (("effective", "Effective date"), ("updated", "Last updated")):
                    if time is not None and label.startswith(name_of):
                        iso = time.attrs.get("datetime")
                        if shows_date(time, iso):
                            dates[key] = iso
                        else:
                            bad("legal-dates", f"{name}: doc-meta {name_of} {show_time(time)} needs a real "
                                "date: a YYYY-MM-DD datetime shown as D Month YYYY")
        if set(dates) != {"effective", "updated"}:
            bad("legal-dates", f"{name}: doc-meta needs a usable Effective date and Last updated <time>")
        found[name] = dates
    values = {tuple(sorted(d.items())) for d in found.values()}
    if len(values) > 1:
        bad("legal-dates", "privacy.html and terms.html carry different dates: "
            + "; ".join(f"{n} {d}" for n, d in found.items()))
    if found and repo.exists("CHANGES.md"):
        dates = next(iter(found.values()))
        lines = md_lines(repo.read("CHANGES.md"))  # code examples and comments read as blank
        start = next((i for i, l in enumerate(lines) if l.startswith("## ")), len(lines))
        end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        newest = lines[start:end]  # the newest entry: its heading up to the next one
        heading = newest[0] if newest else ""
        updated = iso_date(heading[3:].split(":", 1)[0])
        effective_line = next((l for l in newest if l.startswith("Effective ")), "")
        match = re.match(r"Effective (\d{1,2} \w+ \d{4})\b", effective_line)
        effective = iso_date(match.group(1)) if match else None
        if updated is None or effective is None:
            bad("legal-dates", f"CHANGES.md latest entry needs a 'D Month YYYY:' heading and an "
                f"'Effective D Month YYYY' line outside code, each a real date "
                f"(found {updated}, effective {effective})")
        elif updated != dates.get("updated") or effective != dates.get("effective"):
            bad("legal-dates", f"CHANGES.md latest entry ({updated}, effective {effective}) does not match "
                f"the pages ({dates.get('updated')}, effective {dates.get('effective')})")
    elif found:
        bad("legal-dates", "CHANGES.md is missing")
    for name, spots in EFFECTIVE_SPOTS.items():
        effective = found.get(name, {}).get("effective")
        if not effective:
            continue
        for spot in spots:
            if spot == "callout":
                where, scopes = "the callouts", [n for n in trees[name].walk() if "callout" in n.classes()]
            else:
                target = next((n for n in trees[name].walk() if n.attrs.get("id") == spot[1:]), None)
                if target is not None and target.tag in HEADINGS:
                    target = target.parent  # the section the heading names
                where, scopes = spot, [target] if target is not None else []
            times = [t for s in scopes for t in s.walk() if t.tag == "time"]
            if not times:
                bad("legal-dates", f"{name}: no <time> in {where} repeats the Effective date {effective}")
            for time in times:
                if not shows_date(time, effective):
                    bad("legal-dates", f"{name}: {show_time(time)} in {where} is not the Effective date "
                        f"{effective} (its datetime, and its text as D Month YYYY)")
    for name, root in trees.items():
        for time in (n for n in root.walk() if n.tag == "time"):
            iso = iso_date(time.text())
            if iso and time.attrs.get("datetime") != iso:
                bad("legal-dates", f"{name}: <time datetime=\"{time.attrs.get('datetime')}\"> says {time.text()}")

    # styles-rules
    if not repo.exists("styles.css"):
        bad("styles-rules", "styles.css is missing")
    else:
        css = repo.read("styles.css")
        for rule in STYLE_RULES:
            if rule not in css:
                bad("styles-rules", f"styles.css no longer has {rule}")

    # private-status-notice
    if "index.html" in trees:
        nodes = list(trees["index.html"].walk())
        pill = any("status-pill" in n.classes() and "In private development" in n.text() for n in nodes)
        callout = any("callout" in n.classes() and "not yet available to the public" in n.text() for n in nodes)
        if not (pill and callout):
            bad("private-status-notice", "index.html must show the 'In private development' pill and say "
                "it is not yet available to the public")
    else:
        bad("private-status-notice", "index.html is missing")
    return problems


# ---------------------------------------------------------------- job 5

DOC_FILES = {"README.md", "AGENTS.md", "CLAUDE.md", "STATUS.md"}
ANSWER_LINE = re.compile(r"^\s*[-*]\s+(.+?):\s+(.+?)\s*$")


def is_doc(path):
    return path in DOC_FILES or path.startswith("docs/")


def git(repo, *args, check=True):
    proc = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=repo.root,
                          capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout if proc.returncode == 0 else None


def changed_paths(repo, base, head):
    """(status, [paths]) per change; renames give both paths. head None = working tree."""
    out = git(repo, "diff", "--name-status", "-M", base, *([head] if head else []))
    changes = [(line.split("\t")[0], line.split("\t")[1:]) for line in out.splitlines() if line]
    if head is None:
        for path in git(repo, "ls-files", "--others", "--exclude-standard").splitlines():
            changes.append(("A", [path]))
    return changes


def read_at(repo, ref, rel):
    if ref is None:
        return repo.read(rel) if repo.exists(rel) else None
    return git(repo, "show", f"{ref}:{rel}", check=False)


def coverage_at(repo, ref):
    if ref is None:
        return {name: covers_of(text) for name, text in repo.feature_pages().items()}
    listing = git(repo, "ls-tree", "--name-only", ref, f"{FEATURES_DIR}/", check=False) or ""
    out = {}
    for rel in listing.splitlines():
        if rel.endswith(".md"):
            out[PurePosixPath(rel).stem] = covers_of(read_at(repo, ref, rel) or "")
    return out


def rows_at(repo, ref):
    text = read_at(repo, ref, STATUS_FILE)
    rows = parse_status(text) if text else None
    return {row["feature"]: row["raw"] for row in rows or []}


def is_covered(path, covers):
    return any(path == c or (c.endswith("/") and path.startswith(c)) for c in covers)


def pr_answers(body):
    """Names answered in the PR body's Docs section: {name: reason}. Placeholders do not count."""
    answers, inside = {}, False
    for line in md_lines(body or ""):
        heading = re.match(r"^#{1,6}\s+(.*)$", line)
        if heading:
            inside = heading.group(1).strip().lower().startswith("docs")
            continue
        match = ANSWER_LINE.match(line) if inside else None
        if not match:
            continue
        names, reason = match.groups()
        if "<" in names or re.fullmatch(r"<.*>", reason):
            continue
        for name in names.split(","):
            name = name.strip().strip("`").strip()
            if name:
                answers[name] = reason
    return answers


def job5(repo, base, head, body, in_pr):
    """in_pr: body comes from a PR (CI), so the form must be answered."""
    problems = []

    def bad(message):
        problems.append(Problem(5, "change-check", message))

    changes = changed_paths(repo, base, head)
    touched = {p for _, paths in changes for p in paths}
    code = sorted(p for p in touched if not is_doc(p))
    maps = [coverage_at(repo, base), coverage_at(repo, head)]
    affected, uncovered = {}, []
    for path in code:
        features = {name for m in maps for name, covers in m.items() if is_covered(path, covers)}
        for name in features:
            affected.setdefault(name, []).append(path)
        if not features:
            uncovered.append(path)
    base_rows, head_rows = rows_at(repo, base), rows_at(repo, head)
    answers = pr_answers(body) if in_pr else {}
    where = "the PR's Docs section" if in_pr else "the PR form's Docs section"
    for name in sorted(affected):
        page_changed = f"{FEATURES_DIR}/{name}.md" in touched
        row_changed = base_rows.get(name) != head_rows.get(name)
        if not (page_changed or row_changed or name in answers):
            bad(f"{name} is affected by {', '.join(affected[name])}: update {FEATURES_DIR}/{name}.md "
                f"or its {STATUS_FILE} row, or add '- {name}: <reason>' to {where}")
    for path in uncovered:
        if path not in answers:
            bad(f"{path} is covered by no feature page: add it to a page's Covers list, "
                f"or add '- {path}: <reason>' to {where}")
    if in_pr and not pr_answers(body):
        bad("the PR's Docs section has no answer; say which features changed and where their docs are, "
            "or why no update is needed")
    return problems


# ---------------------------------------------------------------- main


def warn_base(repo):
    """merge-base of HEAD and origin/main, or None when either is missing."""
    if git(repo, "rev-parse", "--verify", "--quiet", "origin/main", check=False) is None:
        return None
    out = git(repo, "merge-base", "HEAD", "origin/main", check=False)
    return out.strip() if out else None


def run(repo, args):
    problems = []
    problems += job3(repo, write=args.write and not args.warn)
    problems += job1(repo)
    problems += job2(repo)
    problems += job4(repo)
    if args.base:
        body = None
        if args.event:
            event = json.loads(Path(args.event).read_text(encoding="utf-8"))
            body = (event.get("pull_request") or {}).get("body") or ""
        problems += job5(repo, args.base, args.head, body, in_pr=args.event is not None)
    elif args.warn:
        base = warn_base(repo)
        if base:
            problems += job5(repo, base, None, None, in_pr=False)
        else:
            problems.append(Problem(5, "change-check", "origin/main is missing or shares no history with "
                                    "HEAD, so the change check was skipped; run git fetch origin"))
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description="docs:check for sifteriq-site")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent),
                        help="repo root (default: the folder above scripts/)")
    parser.add_argument("--warn", action="store_true",
                        help="hook mode: always exit 0; print hook JSON only when there are problems")
    parser.add_argument("--write", action="store_true", help="rebuild generated blocks, then check")
    parser.add_argument("--base", help="job 5: base commit of the change")
    parser.add_argument("--head", help="job 5: head commit (default: the working tree)")
    parser.add_argument("--event", help="job 5: GitHub event JSON file holding the PR body")
    args = parser.parse_args(argv)
    repo = Repo(args.root)
    if args.warn:
        try:
            problems = run(repo, args)
        except Exception as error:  # a hook must never break the turn
            problems = [Problem(0, "crash", f"docs_check.py could not finish: {error}")]
        if problems:
            lines = [f"docs:check found {len(problems)} problem(s) (warning only):"]
            lines += [f"- {p}" for p in problems[:20]]
            if len(problems) > 20:
                lines.append(f"- and {len(problems) - 20} more")
            lines.append("Fix them, or run: uv run --offline --no-project --no-python-downloads "
                         "--python 3.13 python -B scripts/docs_check.py")
            print(json.dumps({"systemMessage": "\n".join(lines)}))
        return 0
    problems = run(repo, args)
    if not problems:
        print("docs:check passed")
        return 0
    for problem in problems:
        print(problem)
    print(f"docs:check failed: {len(problems)} problem(s)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
