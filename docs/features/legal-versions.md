# legal-versions

## What it does

Both legal pages show the same "Effective date" and "Last updated" in their header (`p.doc-meta`), as `<time datetime="YYYY-MM-DD">D Month YYYY</time>`. Both pages repeat the Effective date in their callout, and the privacy policy repeats it again in "Changes to this policy" ([#changes](../../privacy.html#changes)). `CHANGES.md` records what changed in each material update and why; its newest entry carries the same two dates. Today: published 19 October 2026, effective 2 November 2026.

## What it does NOT do

- It does not check the app's matching `currentLegalVersions` value; the app repo is private, so that stays a manual check in README "Before you publish".
- It does not decide when a change is material or enforce the 14-day notice; README "Before you publish" describes both.

## Where it starts

[privacy.html#changes](../../privacy.html#changes), [terms.html#changes](../../terms.html#changes), [CHANGES.md](../../CHANGES.md).

## Test

`legal-dates`: both pages carry the same two dates, they match the newest `CHANGES.md` entry (its heading and the `Effective` line inside that entry; code examples and comments do not count), every `<time>` in the callouts and in `privacy.html#changes` carries the Effective date, the header dates and these repeats show their date as D Month YYYY in the text too, and every `<time>` text matches its `datetime`. Each header date and both `CHANGES.md` dates must be present, readable and real calendar dates; a missing date never matches another missing one.

The checks run in [scripts/docs_check.py](../../scripts/docs_check.py) on every pull request; [tests/test_docs_check.py](../../tests/test_docs_check.py) proves each one catches a failure.

## Owner

Abdulrahman

## Covers

- `privacy.html`
- `terms.html`
- `CHANGES.md`
- `styles.css`
