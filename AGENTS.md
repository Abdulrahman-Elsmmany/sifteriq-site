# AGENTS.md: sifteriq-site

The public site for Sifteriq: a homepage, a privacy policy and terms, in plain HTML and CSS. The GitHub repository is public. Pages serves the root of `main` and may serve docs and config too. Commit only public-safe material.

## Start here

1. Read [STATUS.md](STATUS.md), then the feature's page in [docs/features/](docs/features/).
2. Stop at the docs only when all four hold: you need a simple lookup (what exists, what it does or leaves out, where it is, who owns it); the page answers exactly that and nothing you saw conflicts with it; docs:check passed on this branch or commit; nothing will be built, promised or decided on the answer.
3. Otherwise read the code. Always read it for plans, code changes and reviews, before telling anyone outside the team whether a feature is built, for security, personal data or production questions, and when a row is Unknown or Partly built or a page or row is missing. A missing row never proves a feature is not built.

## The one check

```sh
uv run --offline --no-project --no-python-downloads --python 3.13 python -B scripts/docs_check.py
```

- Add `--write` after a page change to rebuild the generated blocks, then review the diff.
- Tests of the check: the same prefix with `python -B -m unittest discover -s tests`.
- What it checks, where it runs and its limits: [docs/features/living-docs.md](docs/features/living-docs.md).
- Claude Code runs it with `--warn` at the end of each turn. Codex and Gemini (agy) have no hook yet: before you end a turn, run the command with `--warn` added and read its warning. `--warn` also runs the change check against `origin/main`. It always exits 0: it prints nothing when all is well, and hook JSON (`{"systemMessage": ...}`) when it finds a problem, including when `origin/main` is missing and the change check could not run.

## Changing anything

- Every change to `main` goes through one pull request. `docs:check` must pass on a branch that is up to date with `main`.
- Only Abdulrahman merges, by squash merge, after `docs:check` passes and peer review is done. Agents never merge.
- Update the affected docs in the same pull request: the feature's page, its STATUS row, or a reason in the form's Docs section. The check names every feature each changed file reaches.
- Fix a stale doc you find inside your task; flag one outside it.
- When an agent repeats a mistake here, add the rule to this file.

## Project rules (detail in README.md)

- No scripts, forms, analytics, cookies or web fonts. Each page keeps its Content Security Policy. The YouTube badge on the homepage is the only automatic third-party request.
- Links between pages stay relative, because the site is served under `/sifteriq-site/`.
- Dates, launch labels and the checks before publishing a policy change: README sections "Before you publish" and "Keeping the pages accurate".
