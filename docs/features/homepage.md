# homepage

## What it does

`index.html` tells visitors what Sifteriq is and that it is in private development: the "In private development" pill and a callout saying it is not yet available to the public. Then "How it works" (`#how`), what Sifteriq asks of Google and why (`#google`), "Your data, briefly" (`#data`), and who builds it (`#about`), with links to the privacy policy, the terms and a contact address.

## What it does NOT do

- No sign-up, form, script or embedded player: it is a static page.
- It does not describe the app's live state; the app is a separate private repo.
- The YouTube attribution band and badge are their own feature: [youtube-attribution](youtube-attribution.md).

## Where it starts

[index.html](../../index.html), status pill and callout in the hero ([#main](../../index.html#main)).

## Test

`private-status-notice` (pill and "not yet available to the public" callout), `no-active-markup`.

The checks run in [scripts/docs_check.py](../../scripts/docs_check.py) on every pull request; [tests/test_docs_check.py](../../tests/test_docs_check.py) proves each one catches a failure.

## Owner

Abdulrahman

## Covers

- `index.html`
- `styles.css`
