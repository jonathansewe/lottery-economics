# Lottery Economics release checkpoint

## Production baseline

The first ten design batches were released in commit
[`72406b4a96dc7bacb959f76cc5cf8541f49e188c`](https://github.com/jonathansewe/lottery-economics/commit/72406b4a96dc7bacb959f76cc5cf8541f49e188c).
[Production CI](https://github.com/jonathansewe/lottery-economics/actions/runs/49981465628)
and [GitHub Pages](https://github.com/jonathansewe/lottery-economics/actions/runs/49981463110)
both passed on that release. The custom HTTP site served the matching archive
index and the five published NYC map assets on Dec. 19. HTTPS was not verified;
the cloud-network test received an upstream connection failure. Do not diagnose
a certificate from that alone, or treat the default GitHub Pages URL's redirect
to HTTP as a secure workaround.

## Candidate checklist

- Integrate reviewed changes on current main. Preserve newer generated archive
  and sales snapshots; recompute only metadata affected by changes. Record the
  tested SHA, parent SHA and draft heads in the review.
- Exact candidate: run lint, full tests and JavaScript/link checks; validate
  generated file sizes, source dates and coverage. A green PR does not verify
  the combined candidate.
- Use desktop and physical iPhone Safari/Android Chrome. Check direct navigation,
  history and dated checker, no-result paths, educational budget and winnings
  views, keyboard focus and narrow layout, and NYC map/lookups with and without
  optional overlays. Browser emulation is not a physical-device substitute.
- Inspect authenticated GitHub Settings → Pages for domain and certificate
  status. Verify the custom site over HTTPS, the deployment assets, and both
  actual portfolio routes. Do not change DNS or settings without authorization.
- Secure access, physical-device evidence, current-base checks and independent
  review are required before release. Obtain approval for the pending release.
  After merging, verify the Pages deployment SHA, public assets and physical
  entry points; record a reviewed revert candidate, not force-push/reset.
  No accounts, real wagers, purchases or checkout.

## Recurring refresh smoke

1. Observe the [ingest workflow](https://github.com/jonathansewe/lottery-economics/actions/workflows/ingest.yml):
   weekly scheduled for Monday 09:17 UTC. A delayed start isn't a failure.
   Inspect the cohort covered, latest dates, exact generated commit, and any
   matching [Pages run](https://github.com/jonathansewe/lottery-economics/actions).
   Distinguish a successful no-change run from failed ingestion, stale source and
   a deployment or access issue. No manual run is required for this check.
2. Choose one independently official draw date expected in the new bundle.
   From the repo run `python scripts/verify_refresh.py FULL_SHA GAME YYYY-MM-DD`.
   The read-only smoke compares the visitor index and dated chunk byte-for-byte
   against the pinned SHA, validates file counts, and prints one matching row.
   HTTP diagnostic results expressly do not clear the HTTPS gate.
3. Compare the returned row to the official draw, then open the site's checker
   and confirm the published result for that date under the correct rule era.
   The script does not exercise the checker UI. Record ingest/deploy IDs,
   exact SHA, proof for each surface, and anything still inaccessible.
4. If the public files do not match the intended SHA, first compare the current
   deployment to the generated commit and check for a newer successful run.
   Do not trigger an ingest, modify DNS or assume permanent data loss based
   on one failed connection.
