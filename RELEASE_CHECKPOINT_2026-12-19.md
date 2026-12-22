# Dec. 19 Lottery rehearsal (not a release)

Base: `72406b4a96dc7bacb959f76cc5cf8541f49e188c` (tree
`e50ce66d1549d60830e7e52a8830d692a39d1f99`). The standalone drafts at
`907fbd34`, `849a15e4`, `84259b1c`, `c896561a`, and `e793736f` were
overlaid into an isolated checkout along with the classroom and refresh
check changes. Batch 7's school-year explanation and Batch 9's new
classroom link share `docs/index.html` but are in separate hunks; the
rehearsal retained both. The tested application tree before adding this
evidence note was `e1ec684388c73efbccf96098d6527ff6d50397ab`. It is not
a GitHub commit or the approved release candidate.

- **Combined local:** 222 passed, one skipped; Python lint (including new
  scripts), major JS syntax checks and patch whitespace all passed.
- **Combined local browser:** Headless Chromium at 320, 390 and 1280 CSS px
  verified keyboard skip link/focus, opening exercise answers, no horizontal
  overflow on the worksheet, and hiding the answer key in print mode. The
  same unpublished rehearsal verified the real homepage route, disclosure of
  the unmatched school year, selecting Queens tract 34, an exact 2012
  Powerball archive result and the sales validation limit.
- **Existing production:** Read-only diagnostic matched HTTP draw index and
  the NY Lotto December 12 archive chunk to base commit's exact bytes. One
  row exists for that date. This was not the upcoming scheduled ingest, a
  new Pages deployment, a secure access check, or a test of the live checker.
- **Still open:** Authenticated Pages domain/certificate evidence, secure
  custom domain and both portfolio paths, physical Safari/Android checks,
  independent exact-release review and approval, current-base combined CI
  after any later ingest, full external-source link verification, and
  post-deploy/rollback verification. No publishing, DNS, hosting, workflow
  trigger or main branch change was made.
