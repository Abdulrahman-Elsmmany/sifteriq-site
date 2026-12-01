# navigation-and-contact

## What it does

Every page has a skip link to its `#main` content, a header with links between the pages, a footer, and a contact email link. The legal pages also have an in-page table of contents. Links between pages are relative, because Pages serves the site under `/sifteriq-site/`.

## What it does NOT do

- No contact form, script-driven menu or search.
- The canonical `<link>` in each page's head is absolute on purpose; only links people follow must be relative.

## Where it starts

The header and footer of [index.html](../../index.html#main), [privacy.html](../../privacy.html#contact) and [terms.html](../../terms.html#contact).

## Test

`skip-link` (one skip link to a unique `#main` per page, no duplicate ids), `contact-link` (a mailto link on every page), `anchors-resolve`, `relative-links`.

The checks run in [scripts/docs_check.py](../../scripts/docs_check.py) on every pull request; [tests/test_docs_check.py](../../tests/test_docs_check.py) proves each one catches a failure.

## Owner

Abdulrahman

## Covers

- `index.html`
- `privacy.html`
- `terms.html`
- `styles.css`
