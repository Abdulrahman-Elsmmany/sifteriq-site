# site-styles

## What it does

`styles.css` is the one shared stylesheet, linked from every page. Dark only, system fonts, no images or fonts loaded from it. It holds the layout, the status pill and callouts, the "At launch" label style, the legal page header and body, the badge tile, and the accessibility rules: visible focus, the skip link, reduced motion, forced colors and print.

## What it does NOT do

- No light theme, web fonts, images or `@import` from other sites.
- A style change can hide or restyle another feature's key item (the homepage notice, the labels, the legal dates), so every page that links the stylesheet is in this feature's Covers list.

## Where it starts

[styles.css](../../styles.css), linked on line 14 of each page.

## Test

`styles-rules` (focus, skip-link, reduced-motion, forced-colors and print rules are present), `automatic-assets` (no remote asset in the CSS).

The checks run in [scripts/docs_check.py](../../scripts/docs_check.py) on every pull request; [tests/test_docs_check.py](../../tests/test_docs_check.py) proves each one catches a failure.

## Owner

Abdulrahman

## Covers

- `styles.css`
- `index.html`
- `privacy.html`
- `terms.html`
