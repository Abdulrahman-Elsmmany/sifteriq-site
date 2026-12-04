# living-docs

## What it does

Keeps the docs next to the code and checks them on every change.

- [AGENTS.md](../../AGENTS.md) is the short map for agents; [CLAUDE.md](../../CLAUDE.md) holds one line, `@AGENTS.md`.
- [STATUS.md](../../STATUS.md) has one row per feature, and each feature has a page here in `docs/features/`.
- The pull request form ([.github/pull_request_template.md](../../.github/pull_request_template.md)) asks which features a change touches, where their docs changed, or why no update is needed.
- [scripts/docs_check.py](../../scripts/docs_check.py) (Python 3.13 standard library, run with uv) does five jobs:
  1. Paths and links in `STATUS.md` and the feature pages exist and are tracked by git, with their `#anchors` (HTML ids, or Markdown headings as GitHub names them), and every `Covers` path is a tracked path inside the repo. Only rendered text counts, read as GitHub Flavored Markdown: a link, anchor or PR-form answer in a code block (also one inside a list or block quote), inline code or an HTML comment is an example, here and in jobs 2 and 5.
  2. Each STATUS row has a page and each page a row; every page has the six sections; every Built row links code and a test (its page's `#test` section, which must link the test source in `tests/` or `scripts/`, or a file in `tests/`), and names only known check ids.
  3. Generated blocks match a fresh rebuild: the "At launch" label list in [privacy-policy](privacy-policy.md) and the route table in [pages-publishing](pages-publishing.md), which lists every stylesheet the pages load (linked or imported, any folder) and what each loads (`url()`, `@import` and `image-set()`, outside comments and strings). `--write` rebuilds them.
  4. Chosen claims about the site hold. Check ids: `csp-denies-scripts`, `no-active-markup`, `remote-origins`, `automatic-assets`, `relative-links`, `anchors-resolve`, `audit-anchors`, `skip-link`, `contact-link`, `legal-dates`, `launch-labels`, `styles-rules`, `private-status-notice` (one line each in `CHECK_IDS` in the script).
  5. Change check: every changed file, both sides of a rename and deleted files included, maps to every feature whose `Covers` list names it, in the base or the new pages. Each of those features needs its own page or its own STATUS row changed, or a reason line in the PR form's Docs section. A changed file no page covers needs a page or a reason line naming its path. Every pull request answers the form, docs-only ones too.
- [.github/workflows/docs-check.yml](../../.github/workflows/docs-check.yml) runs the unit tests and the check as the `docs:check` job: on every pull request to `main` (on the merge result, all five jobs, again when the PR text is edited) and after every push to `main` (jobs 1 to 4, recorded on that commit). It has no path filter, so it always reports.
- The approved gate for `main` is a repo ruleset: pull request required, `docs:check` required from GitHub Actions on a branch that is up to date, no force pushes, no deletion, no bypass. Confirm whether it is active with `gh api repos/Abdulrahman-Elsmmany/sifteriq-site/rules/branches/main`. The ruleset needs no approving review and allows every merge method, so who merges is a team rule: only Abdulrahman merges, by squash merge, after `docs:check` passes and peer review is done.
- Claude Code runs `docs_check.py --warn` at the end of each turn ([.claude/settings.json](../../.claude/settings.json), a `Stop` hook). It never blocks a turn: it is quiet when the docs are fine and shows a warning when they are not. A missing `origin/main` is a warning too, because the change check cannot run without it. If `uv` or Python 3.13 is missing, the hook shows a warning that the check could not start; without that fallback `uv` exits 2, which tells Claude Code to block the turn. Tested on Claude Code 2.1.332; the fallback was tested by running the hook command in `sh` and `bash`.

## What it does NOT do

- It cannot judge whether a sentence is true, and touching a file proves nothing. The reviewer confirms the state and the limits, and accepts or rejects each reason.
- It fetches nothing from the network; the live site is checked by the Pages smoke test in [pages-publishing](pages-publishing.md).
- Codex and Gemini (agy) have no hook yet; before they end a turn they run the check by hand with `--warn`, which adds the same change check the hook runs (see AGENTS.md). On Codex 0.172.0 a `Stop` hook ran and let the turn end, but its warning was not shown in `codex exec` output, and loading a project `.codex/hooks.json` needs the project and the hook to be trusted first. agy's hook was not tested because agy was out of quota during setup.
- It does not check the private app repo.

## Where it starts

[scripts/docs_check.py](../../scripts/docs_check.py), `main()`.

## Test

[tests/test_docs_check.py](../../tests/test_docs_check.py): each job passing and failing on small fixture sites, including shared, new, renamed and deleted paths, a stylesheet-only change, an unrelated STATUS edit, a script allowance in a CSP, an extra remote asset, a docs-only PR without an answer, and the hook mode, including a missing `origin/main`.

To see the live gate: `gh api repos/Abdulrahman-Elsmmany/sifteriq-site/rules/branches/main`.

## Owner

Abdulrahman

## Covers

- `scripts/`
- `tests/`
- `.github/`
- `.claude/`
