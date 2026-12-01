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

Run with Bash from the repo root after a merge, once the Pages build has finished. It exits 0 only when the latest Pages build reports `built` at the commit of `origin/main`, each route answers exactly HTTP 200 (no redirect) with the same bytes as that commit, and the badge answers exactly HTTP 200 as `image/png`. Every transfer must also finish (curl exits 0), so a cut-off download fails. Each failure prints a `FAIL` line.

```bash
git fetch -q origin && (
  fail=0
  site=https://abdulrahman-elsmmany.github.io/sifteriq-site
  body=$(mktemp) && trap 'rm -f "$body"' EXIT
  want="built $(git rev-parse origin/main)"
  got=$(gh api repos/Abdulrahman-Elsmmany/sifteriq-site/pages/builds/latest --jq '.status + " " + .commit') || got="no answer"
  if [ "$got" = "$want" ]; then echo "ok build: $got"; else echo "FAIL build: $got (want $want)"; fail=1; fi
  for f in index.html privacy.html terms.html styles.css; do
    url="$site/$f"; [ "$f" = index.html ] && url="$site/"
    code=$(curl -sS -o "$body" -w '%{http_code}' "$url") || code="error"
    if [ "$code" = 200 ] && cmp -s "$body" <(git show "origin/main:$f"); then echo "ok $f"; else echo "FAIL $f (HTTP $code)"; fail=1; fi
  done
  badge=https://developers.google.com/static/youtube/images/developed-with-youtube-sentence-case-light.png
  out=$(curl -sS -o /dev/null -w '%{http_code} %{content_type}' "$badge") || out="error curl-exit-$?"
  read -r code type <<<"$out"
  if [ "$code" = 200 ] && [ "${type%%;*}" = image/png ]; then echo "ok badge"; else echo "FAIL badge (HTTP $code, $type)"; fail=1; fi
  exit "$fail"
)
```

It does not say which other files Pages serves. To see that, list each tracked path's HTTP status (report only):

```bash
git ls-files | while read -r f; do echo "$(curl -s -o /dev/null -w '%{http_code}' "https://abdulrahman-elsmmany.github.io/sifteriq-site/$f") $f"; done
```
