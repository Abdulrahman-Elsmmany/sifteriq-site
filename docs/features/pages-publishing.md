# pages-publishing

## What it does

GitHub Pages publishes the site from the root of `main` with its own "pages build and deployment" workflow, at `https://abdulrahman-elsmmany.github.io/sifteriq-site/`. `.nojekyll` tells Pages to serve the files as they are. Every committed file can be served, docs and dotfiles included, so the repo holds only public-safe material. `.gitignore` keeps local-only files out.

## What it does NOT do

- No build step, custom domain or HTTP headers.
- docs:check does not deploy anything and does not prove what Pages serves; the smoke test below does.

## Where it starts

[.nojekyll](../../.nojekyll), [.gitignore](../../.gitignore), README "Publishing on GitHub Pages".

## Test

`route-table` (the table below matches the pages), plus the Pages smoke test below after each merge.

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

Run from the repo root after a merge, once the Pages build has finished. It checks that Pages built the current `main`, that each route returns HTTP 200 with the same bytes as the repo, and that the badge loads.

```sh
git fetch origin
test "$(gh api repos/Abdulrahman-Elsmmany/sifteriq-site/pages/builds/latest --jq .commit)" = "$(git rev-parse origin/main)" && echo "deployed: origin/main"
for f in index.html privacy.html terms.html styles.css; do
  url="https://abdulrahman-elsmmany.github.io/sifteriq-site/$f"; [ "$f" = index.html ] && url="https://abdulrahman-elsmmany.github.io/sifteriq-site/"
  curl -fsS "$url" | cmp -s - <(git show "origin/main:$f") && echo "ok $f" || echo "DIFFERENT $f"
done
curl -fsSI https://developers.google.com/static/youtube/images/developed-with-youtube-sentence-case-light.png | head -1
```
