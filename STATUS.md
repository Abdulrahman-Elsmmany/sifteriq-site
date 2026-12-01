# Status

One row per feature, each with its page in [docs/features/](docs/features/). Marks: Built, Partly built, In progress, Not built, Dropped, Unknown. A Built row links the code and the check that tests it; the check ids are explained in [living-docs](docs/features/living-docs.md). Built here means built in this repo, not that anything else is switched on.

| Feature | Mark | Proof | Test |
|---|---|---|---|
| [homepage](docs/features/homepage.md) | Built | [index.html](index.html) hero and status pill, [#how](index.html#how), [#google](index.html#google), [#data](index.html#data), [#about](index.html#about) | `private-status-notice`, `no-active-markup` |
| [youtube-attribution](docs/features/youtube-attribution.md) | Built | [attribution band](index.html#attribution-title) and badge, [privacy.html#website](privacy.html#website), [styles.css](styles.css); badge readability on the dark tile is a manual check, not recorded | `automatic-assets`, `remote-origins`, `audit-anchors` |
| [privacy-policy](docs/features/privacy-policy.md) | Built | [privacy.html](privacy.html) (37 section ids, 12 "At launch" labels) | `anchors-resolve`, `launch-labels`, `launch-label-list` |
| [terms-of-service](docs/features/terms-of-service.md) | Built | [terms.html](terms.html) (20 section ids, no labels) | `anchors-resolve`, `launch-labels` |
| [legal-versions](docs/features/legal-versions.md) | Built | dates in [privacy.html](privacy.html#changes) and [terms.html](terms.html#changes), [CHANGES.md](CHANGES.md) | `legal-dates` |
| [navigation-and-contact](docs/features/navigation-and-contact.md) | Built | skip link and `#main` in [index.html](index.html#main), [privacy.html](privacy.html#main), [terms.html](terms.html#main); contact in [privacy.html](privacy.html#contact), [terms.html](terms.html#contact) | `skip-link`, `contact-link`, `anchors-resolve`, `relative-links` |
| [site-styles](docs/features/site-styles.md) | Built | [styles.css](styles.css) | `styles-rules`, `automatic-assets` |
| [no-scripts-csp](docs/features/no-scripts-csp.md) | Built | CSP meta in [index.html](index.html), [privacy.html](privacy.html), [terms.html](terms.html) | `csp-denies-scripts`, `no-active-markup`, `remote-origins` |
| [pages-publishing](docs/features/pages-publishing.md) | Built | [.nojekyll](.nojekyll); Pages builds from `main` `/` (latest build `53b2262`) | `route-table`, plus the Pages smoke test in [pages-publishing](docs/features/pages-publishing.md) |
| [living-docs](docs/features/living-docs.md) | Built | tooling: [scripts/docs_check.py](scripts/docs_check.py), [.github/workflows/docs-check.yml](.github/workflows/docs-check.yml), [.github/pull_request_template.md](.github/pull_request_template.md), [.claude/settings.json](.claude/settings.json) (Claude Code hook only). The live gate is checked separately: `gh api repos/Abdulrahman-Elsmmany/sifteriq-site/rules/branches/main` | [tests/test_docs_check.py](tests/test_docs_check.py) |
