# no-scripts-csp

## What it does

Each page sets a Content Security Policy in a `<meta http-equiv>` tag: `default-src 'none'`, no script source, `form-action 'none'`, `base-uri 'none'`, and only the image and style sources the page needs. The markup has no script, inline event handler, `javascript:` URL, form, iframe, object or embed. So the site runs no code in the visitor's browser and sets no cookies.

## What it does NOT do

- A meta CSP cannot set `frame-ancestors` or reporting; GitHub Pages does not let this repo set HTTP headers.
- It does not stop people following outbound links to YouTube, Google or GitHub.

## Where it starts

The CSP meta in the head of [index.html](../../index.html), [privacy.html](../../privacy.html) and [terms.html](../../terms.html).

## Test

`csp-denies-scripts` (a script allowance fails even with no script tag), `no-active-markup`, `remote-origins`. A directive written twice is read by its first value, as browsers read it.

The checks run in [scripts/docs_check.py](../../scripts/docs_check.py) on every pull request; [tests/test_docs_check.py](../../tests/test_docs_check.py) proves each one catches a failure.

## Owner

Abdulrahman

## Covers

- `index.html`
- `privacy.html`
- `terms.html`
- `styles.css`
