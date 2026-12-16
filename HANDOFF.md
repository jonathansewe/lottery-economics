# Lottery Economics handoff

## Batch 1 — Editorial homepage (2026-12-16)

The homepage now leads with the statewide allocation of one ticket dollar. Existing modeled player returns, calculators, maps, history, checker and wallet are still accessible. The national map and long assumptions open on demand; the New York games panel has a direct entry point. Layout uses readable static controls with no new dependency, tracker, account or money flow. Income and aid explanations distinguish where tickets sell from where people live, and evidence from causal claims.

Evidence: local Chromium preview rendered all five dollar categories; opening the national map rendered an SVG and opening New York displayed the existing game tabs. Mobile Safari and custom-domain HTTPS remain unverified. The Pages origin redirected to the custom HTTP URL which served the site; the custom HTTPS URL returned HTTP 503 in this environment. No DNS, Pages settings, secrets, production deployments or main-branch changes.

Next: reconcile primary-source rule/era evidence and EV display; then archive, checker, generator, sales validation, wallet, winnings, schools, and NYC map/release checks per the ten-batch roadmap. Do not infer missing prize tables, draws or inputs. Keep production changes separate; a main merge triggers Pages.

Automated check: 181 passed, 2 skipped; git diff whitespace check passed.
