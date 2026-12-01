# privacy-policy

## What it does

`privacy.html` is Sifteriq's Privacy Policy: who runs it, the YouTube data it uses and how to revoke or delete it, the 30-day rule, AI processing and its recipients, sharing, cookies, retention, rights, transfers, security, children, this website and contact. Items marked with the "At launch" label (`span.launch`) describe practices that are not yet in place; the callout under the title explains the label in plain text.

## What it does NOT do

- It does not prove the app does what the policy says; the app is a separate private repo, and README "Before you publish" lists the owner checks.
- The practices behind the "At launch" labels are app work, not part of this site.
- Version dates and the change log are their own feature: [legal-versions](legal-versions.md).

## Where it starts

[privacy.html](../../privacy.html), summary and contents at the top, sections from [#who](../../privacy.html#who).

## Test

`anchors-resolve` (every local link and anchor resolves), `launch-labels` (labels only in this page, with the explaining callout), `launch-label-list` (the list below matches the page).

The checks run in [scripts/docs_check.py](../../scripts/docs_check.py) on every pull request; [tests/test_docs_check.py](../../tests/test_docs_check.py) proves each one catches a failure.

## Owner

Abdulrahman

## Covers

- `privacy.html`
- `styles.css`

## "At launch" labels

Generated from `privacy.html` by `docs_check.py --write`: the anchor just before each label, in page order.

<!-- generated:launch-label-list start -->

12 labels:

- `privacy.html#summary-title`
- `privacy.html#revoke`
- `privacy.html#thirty-days`
- `privacy.html#limited-use`
- `privacy.html#takeout`
- `privacy.html#sharing`
- `privacy.html#sharing`
- `privacy.html#retention`
- `privacy.html#retention`
- `privacy.html#retention`
- `privacy.html#transfers`
- `privacy.html#security`

<!-- generated:launch-label-list end -->
