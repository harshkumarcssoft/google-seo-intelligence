# Google SEO Intelligence v2.1 — audit acceptance and verification

**Date:** 23 December 2026. Linux execution environment, Node 24, Python 3.12, headless Chromium. The previous v2.0 ZIP was unpacked into a new project directory; original files were not overwritten.

## Exact results

| Check | Result |
|---|---|
| Python regression/integration tests | 38 passed; no failures, including actual local TLS SMTP transport, scheduler failure/recovery, OS lock recovery, URL/date, canonical and sitemap integrity, supplementary deduplication and v2 migration |
| JavaScript model tests | 12 passed; no failures |
| Browser assertions | 52 passed; no page errors. Actual browser UI with isolated SMTP/browser notification endpoints for synthetic delivery events; no fake records delivered in snapshot |
| Production build | 16 route pages generated |
| Mobile layout | All 16 routes checked at 400px; no horizontal page overflow; keyboard menu open/escape passed |
| Axe WCAG 2 A/AA and 2.1 AA automated scan | 7 views; 0 detected rule violations; 0 incomplete checks |
| Archive navigation | 1,662/1,662 individually canonical verified; 0 pending; 1,662 exact publication days |
| Independent sitemap | 40/40 child XML files parsed, 1,663 distinct blog URLs; 1,662 archive overlap; 1 additional candidate(s) verified |
| Source inventory | 2,910 retained records; 14 official collectors/checks; 11 healthy on latest attempt |
| v2.0 migration dry run | 0 legacy-only records; 0 article upgrades; before-import backup created; original v2.0 untouched; navigation denominator preserved at 1,662 and records at 2,910 on the audit snapshot |
| SMTP end-to-end transport | Actual encrypted STARTTLS connection + AUTH + SMTP DATA accepted by an isolated local TLS sink. UI subscription/test/unsubscribe exercised with controlled delivery sink. No real provider or inbox receipt tested. |
| Browser notifications | Real headless browser denied native OS notification permission. Controlled browser delivery endpoint exercised enable, test, polling on a new synthetic event and deduplication. Target Windows OS pop-up still requires user permission and test. |
| Snapshot transport | Actual local runtime measured 6,189,637 raw bytes and 830,946 gzip transfer bytes (86.6% reduction); conditional ETag request returned HTTP 304. Payload reduction, not an end-user timing benchmark. |
| User account / Windows task | Not activated, deployed, or tested on user Windows or GitHub. No account credentials accessed. |

## Actual timer evidence (not simulation)

The first development timer was configured to become due and ran an actual official-source collection. It retained 2,909 records across 13 source collectors before the supplemental cross-check was added. The Google Analytics current release source returned HTTP 429 after two request retries: 12/13 source checks healthy, all 28 existing Analytics rows retained; last success stayed 06:20:23 UTC. The timer persisted a next-due retry 15 minutes after completion. The later retry process used that persisted due time rather than forcibly retrying immediately.

- 2026-12-23T06:25:50Z UTC: actual scheduled run; exit 2; 1 source issues; failed/partial.
- 2026-12-23T06:43:20Z UTC: actual scheduled run; exit 2; 3 source issues; failed/partial.

Deterministic unit tests separately simulate a failed collection and subsequent healthy timer recovery, stale source age and a process crash releasing its lock. A delayed Windows/GitHub schedule on the user machine is not proven by these development checks.

## Data integrity and reconciliation

- All 1,549 previously pending archive articles were directly retrieved/verified. Two malformed legacy HTML date nodes originally failed the date check, were retrieved independently and re-parsed using their actual direct publication marker (17 December 2007 and 6 April 2007); no date invented. The initial failed attempts remain part of the audit methodology, not pending records.
- Independent sitemap attempt 1 hit the smaller response cap on 36/40 children and read timeouts on 4/40. A larger in-memory attempt still encountered oversized files; an independently streamed sample parsed 54,902,114 decoded bytes. Streaming bounded XML successfully parsed every advertised child, with zero archive URLs unobserved and one extra verified canonical.
- Extra canonical: [Mobile-indexing-vLast-final-final.doc](https://developers.google.com/search/blog/2024/06/mobile-indexing-vlast-final-final.doc), 3 June 2024, independently fetched and verified. The 1,662 navigation denominator remains separate.
- Official documentation supplementary source cross-checked 64 entries by exact day and normalized title: 64 matched and zero new/duplicates. Explicit What/Why fields and links are preserved.
- Tag Manager server-side release notes and Merchant Reports API release notes directly collected. Merchant Reports uses week-of precision (not a fabricated exact date).
- December 2026 core rollout starts 2 December, notice 16 December, completion 18 December. January 2027 pre-announcement remains distinct from active rollout. Exact source article from 9 December 2026 opens the official canonical.
- Distinct IDs and source identities, official HTTPS sources, date provenance, full archive year count arithmetic, sitemap child count arithmetic, extra canonical record presence and safe CSV formula protection tested.
- New update detection skips historical enrichment, alert suppression respects baseline/importance/channel and deduplicates per recipient/browser, with isolated simulated new release status change fixtures.

## Browser assertion list

- PASS: overview and live snapshot
- PASS: gzip snapshot transport and conditional ETag 304
- PASS: desktop algorithms
- PASS: desktop search
- PASS: desktop ai
- PASS: desktop technical
- PASS: desktop content
- PASS: desktop local
- PASS: desktop documentation
- PASS: desktop marketing
- PASS: desktop tools
- PASS: desktop knowledge
- PASS: desktop history
- PASS: desktop notifications
- PASS: desktop sources
- PASS: desktop settings
- PASS: live scheduler status and next due
- PASS: December date regression and What/Why/Actions
- PASS: January pre-announced status
- PASS: canonical official source
- PASS: AI Search measurement inclusion and channel labeling
- PASS: back to preserved filters, pagination and source
- PASS: scoped zero result
- PASS: filtered CSV export with provenance
- PASS: keyboard global search dialog
- PASS: email opt-in UI
- PASS: SMTP config is private and secret is not returned
- PASS: cross-origin mutation blocked and private config not served
- PASS: email test button reaches local fixture sink
- PASS: email unsubscribe
- PASS: browser notification test (controlled delivery endpoint)
- PASS: new event automatically requests browser notification and deduplicates (controlled endpoint)
- PASS: 400px overview
- PASS: 400px algorithms/
- PASS: 400px search/
- PASS: 400px ai/
- PASS: 400px technical/
- PASS: 400px content/
- PASS: 400px local/
- PASS: 400px documentation/
- PASS: 400px marketing/
- PASS: 400px tools/
- PASS: 400px knowledge/
- PASS: 400px history/
- PASS: 400px notifications/
- PASS: 400px sources/
- PASS: 400px settings/
- PASS: 400px details/?id=status-cc0ab196dbfd015bb2
- PASS: mobile keyboard menu open/escape
- PASS: snapshot HTTP failure and recovery
- PASS: loading state then successful render
- PASS: no page errors

## Accessibility automated results

| View | Passed rules | Violations | Incomplete |
|---|---:|---:|---:|
| Overview | 25 | 0 | 0 |
| history/ | 26 | 0 | 0 |
| ai/ | 26 | 0 | 0 |
| sources/ | 24 | 0 | 0 |
| settings/ | 26 | 0 | 0 |
| details/?id=status-cc0ab196dbfd015bb2 | 26 | 0 | 0 |
| mobile settings | 25 | 0 | 0 |

Automated scans are not a complete manual WCAG certification. Browser functional tests used desktop 1440×1000 and 400 px Chromium; no cross-browser, screen reader or real Windows-device certification.

## Remaining conditions and limitations

- Local runtime schedules automatically once launched. Actual Windows task registration, user PC operation, real GitHub Actions scheduling/deployment and provider inbox delivery have not been accomplished on the user’s account/device.
- Native OS browser notification could not be demonstrated in headless shell. The permission denial was observed and the UI refuses to claim enabled when the permission is denied. The isolated controlled delivery tests verify logic, not an OS-level popup. Browser must be open with site/OS permission; no closed-browser Web Push promised.
- SMTP credentials and subscriber addresses must be configured locally by the consenting recipient/operator; real inbox acceptance requires the user test. Only private local SMTP storage, not public multi-user email registration on GitHub Pages; credentials are not encrypted at rest.
- Official-source health, even full archive/sitemap reconciliation, is not proof of all Google changes across products. Rolling news feeds, private changes and older omitted entries are outside guaranteed coverage. Source-stated reason/action evidence is captured when available; remaining missing rationale is explicitly labeled.
- The static snapshot becomes stale until a real collection succeeds. Source posting delay, rate limits, browser background throttling, PC sleep and deployment delays affect alert latency. No instant delivery guarantee.

### Latest live retry observation

The second scheduled attempt completed at 06:43:20 UTC (12:13:20 IST), 23 December 2026. 11/14 checks were healthy; the current Analytics releases, Analytics release archive and Google Ads announcements endpoints each returned HTTP 429 (rate-limited). All 701 previously collected entries from these three primary collectors were preserved. The next retry was persisted at 06:58:20 UTC. Real official endpoint recovery is **not** verified; controlled failure/recovery tests passed. These actual failure states are included in the delivered snapshot.

### Clean ZIP extraction verification

A clean Node dependency installation with the bundled lockfile installed 279 packages, with no install failure. From the extracted ZIP, the production build generated 16 routes; all 12 JavaScript tests and all 38 Python tests passed again. A nonfatal npm install-script advisory was emitted by the local npm version. The final ZIP contains these same sources plus this verification note.
