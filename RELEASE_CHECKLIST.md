# Lottery Economics release checklist

## What is ready for review

Ten stacked drafts (#3 onward) cover the editorial homepage, source and tax disclosures, dated draw archive/checker, generator, reported vs modeled sales, bounded virtual replay, winnings scenarios, school funding, and the NYC map. They have not changed main or the live site.

## Verification before any publish

- Reconcile the draft stack with current main and preserve any newer official draw or sales snapshots. Run `python -m pytest -q`, CI lint, and JavaScript syntax checks on the exact release commit. Verify the generated data and file-size limits without overwriting newer records.
- In the candidate build, check navigation and the NY direct link, the history/checker with a historical draw date, no-result handling, numeric suggestions and virtual wallet budget, the price and withholding disclosures, and school/NYC layers. Use a narrow viewport and a real phone; only browser emulation has been verified here.
- Resolve and verify the custom-domain HTTPS failure before advertising a release. On Dec. 16, the custom HTTPS URL returned 503 from the testing environment, HTTP returned 200, and the GitHub Pages URL redirected to HTTP. This is not a diagnosed cause. Verify the certificate, redirect and public pages without sending any account information.
- Home-state taxes and prior rules not confirmed in official records must remain labeled; reported NY volumes cannot validate the national model. The map cannot identify buyers, determine school assignments, or assign state aid to community school districts. No purchasing or real-money play.
- Get explicit Lottery Economics release approval before merging into main. GitHub Pages deploys from main; publishing, DNS changes and settings changes were not done as part of these drafts. After approval and a green exact-commit check, verify the deployment artifact and the actual HTTPS site separately.
