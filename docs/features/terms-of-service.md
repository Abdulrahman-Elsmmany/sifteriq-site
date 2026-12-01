# terms-of-service

## What it does

`terms.html` is Sifteriq's Terms of Service: the agreement, YouTube's terms (`#youtube-terms`), the service and its AI features, accounts, acceptable use, content, fees and AI budgets, privacy, termination, disclaimers, liability, changes, governing law and contact.

## What it does NOT do

- It carries no "At launch" labels; it says in plain text that Sifteriq stays closed until the labelled privacy practices are in place.
- Version dates and the change log are their own feature: [legal-versions](legal-versions.md).

## Where it starts

[terms.html](../../terms.html), sections from [#agreement](../../terms.html#agreement).

## Test

`anchors-resolve` (every local link and anchor resolves, including links into the privacy policy), `launch-labels` (no label spans here).

The checks run in [scripts/docs_check.py](../../scripts/docs_check.py) on every pull request; [tests/test_docs_check.py](../../tests/test_docs_check.py) proves each one catches a failure.

## Owner

Abdulrahman

## Covers

- `terms.html`
- `styles.css`
