# youtube-attribution

## What it does

- The homepage's YouTube attribution band ([#attribution-title](../../index.html#attribution-title)) shows Google's official "developed with YouTube" badge, loaded from `developers.google.com` (the `-light.png` variant). The homepage CSP allows that one image origin in `img-src`.
- The privacy policy discloses the badge request in "This website" ([privacy.html#website](../../privacy.html#website)). The badge styles live in `styles.css`.
- README's table of URLs and screenshot anchors for the YouTube API Services audit form point at these pages.

## What it does NOT do

- It does not host the badge locally. README ("Before you publish", last item) describes how to switch to a local copy, which also changes the CSP and the privacy policy.
- Nobody has recorded checking that the badge text is readable on the dark tile; that is a manual check in README.
- No other page loads anything from Google or YouTube automatically; links people choose to follow are fine.

## Where it starts

[index.html#attribution-title](../../index.html#attribution-title), [privacy.html#website](../../privacy.html#website).

## Test

`automatic-assets` (the badge is the only automatic remote asset, on the homepage only), `remote-origins` (the only remote CSP origin is `developers.google.com` in the homepage's `img-src`), `audit-anchors` (every README audit URL and screenshot anchor exists). The live badge URL is in the Pages smoke test in [pages-publishing](pages-publishing.md).

The checks run in [scripts/docs_check.py](../../scripts/docs_check.py) on every pull request; [tests/test_docs_check.py](../../tests/test_docs_check.py) proves each one catches a failure.

## Owner

Abdulrahman

## Covers

- `index.html`
- `privacy.html`
- `styles.css`
