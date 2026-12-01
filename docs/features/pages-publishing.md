# pages-publishing

## What it does

GitHub Pages publishes the site from the root of `main` with its own "pages build and deployment" workflow, at `https://abdulrahman-elsmmany.github.io/sifteriq-site/`. `.nojekyll` tells Pages to serve the files as they are. The GitHub repository is public, and Pages may serve any committed file, docs and config too, so the repo holds only public-safe material. `.gitignore` keeps local-only files out.

## What it does NOT do

- No build step, custom domain or HTTP headers.
- docs:check does not deploy anything and does not prove what Pages serves; the smoke test below does.

## Where it starts

[.nojekyll](../../.nojekyll), [.gitignore](../../.gitignore), README "Publishing on GitHub Pages".

## Test

`route-table` (the table below matches the pages), plus the Pages smoke test below after each merge.

The checks run in [scripts/docs_check.py](../../scripts/docs_check.py) on every pull request; [tests/test_docs_check.py](../../tests/test_docs_check.py) proves each one catches a failure.

## Owner

Abdulrahman

## Covers

- `index.html`
- `privacy.html`
- `terms.html`
- `styles.css`
- `.nojekyll`
- `.gitignore`

## Routes and automatic assets

Generated from the pages and stylesheet by `docs_check.py --write`.

<!-- generated:route-table start -->

| Route | Automatic assets |
|---|---|
| `index.html` | `data:image/svg+xml`, `styles.css`, `https://developers.google.com/static/youtube/images/developed-with-youtube-sentence-case-light.png` |
| `privacy.html` | `data:image/svg+xml`, `styles.css` |
| `terms.html` | `data:image/svg+xml`, `styles.css` |
| `styles.css` | none |

<!-- generated:route-table end -->

## Pages smoke test

Run with Bash from the repo root after a merge, once the Pages build has finished. It exits 0 only when the latest Pages build reports `built` at the commit of `origin/main`, each route returns HTTP 200 with the same bytes as that commit, and the badge returns HTTP 200 as a PNG. Each failure prints a `FAIL` line.

```bash
git fetch -q origin && (
  set -o pipefail
  fail=0
  site=https://abdulrahman-elsmmany.github.io/sifteriq-site
  want="built $(git rev-parse origin/main)"
  got=$(gh api repos/Abdulrahman-Elsmmany/sifteriq-site/pages/builds/latest --jq '.status + " " + .commit') || got="no answer"
  if [ "$got" = "$want" ]; then echo "ok build: $got"; else echo "FAIL build: $got (want $want)"; fail=1; fi
  for f in index.html privacy.html terms.html styles.css; do
    url="$site/$f"; [ "$f" = index.html ] && url="$site/"
    if curl -fsS "$url" | cmp -s - <(git show "origin/main:$f"); then echo "ok $f"; else echo "FAIL $f"; fail=1; fi
  done
  badge=https://developers.google.com/static/youtube/images/developed-with-youtube-sentence-case-light.png
  if curl -fsSI "$badge" | grep -qi '^content-type: image/png'; then echo "ok badge"; else echo "FAIL badge"; fail=1; fi
  exit "$fail"
)
```

It does not say which other files Pages serves. To see that, list each tracked path's HTTP status (report only):

```bash
git ls-files | while read -r f; do echo "$(curl -s -o /dev/null -w '%{http_code}' "https://abdulrahman-elsmmany.github.io/sifteriq-site/$f") $f"; done
```
