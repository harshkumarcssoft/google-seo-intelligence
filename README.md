# Google SEO Intelligence v2.1

A free, independent Google updates monitoring workspace: Astro, HTML/CSS/JS, Python, JSON, optional GitHub Actions and static GitHub Pages. It deliberately does not perform website auditing, keyword tracking or backlink analysis.

**Start with START-HERE.txt.** No code editing is required for local use. The original v2.0 package remains intact. This ZIP contains the complete replacement project plus its actual collected Google data.

## Install and upgrade on Windows

1. Stop v2.0 (close its command window and stop any old scheduled collector).
2. Rename the existing `D:\google-seo-intelligence` to `D:\google-seo-intelligence-v2-backup`. Keep both backups if you already have a v1 backup.
3. Extract all files to a new `D:\google-seo-intelligence`. START.bat must be directly in this folder.
4. Double-click **START.bat**. First use installs the locked npm dependencies and isolated Python requirements, then builds the local static frontend and runs the local Python HTTP server and scheduler at `http://localhost:4321/`.
5. Keep the command window open. Close it or press Ctrl+C to stop. Use the same localhost hostname/port as before to retain browser-local settings and read markers.

Free prerequisites: Node.js 20.19 or newer (Node 24 tested), Python 3.10 or newer with **Add Python to PATH**, and internet access for dependency installation and Google source collection. The app can view the packaged snapshot while offline after dependencies are installed. SMTP and current updates need connectivity.

If an old app still owns port 4321, stop it and reopen START.bat. Do not launch the older Astro server and the new runtime at the same time. The local server binds only to the loopback address, not your LAN.

Optional: if you collected extra data in v2.0, stop the app and double-click **MIGRATE-V2.bat**. It reads your sibling v2 backup, imports distinct additional official records and retains more complete prior article verification where appropriate. It backs up your v2.1 snapshot first, does not overwrite corrected records, and does not modify your older folder. Your v1 migration launcher is still included.

## The workspace

Retains all requested modules: Overview; Algorithm updates; Search updates; AI Search; Technical SEO; Content & policy; Local SEO; Documentation; Tools directory; Knowledge hub; Update history; Notifications. Sources & monitoring and Settings support them. Marketing brief separates paid media, measurement and digital marketing from organic SEO. AI Search additionally includes **only explicitly AI-tagged Measurement records**, clearly labeled.

The update-detail format shows What happened, Why it matters (source-stated context where captured), What to do (editorial recommendation separated from source-stated action), date evidence, status, first collected/last checked, canonical audit, official links, relevant related updates, and link/content revisions. Unavailable facts are labeled instead of fabricated. Official documentation What/Why fields are captured separately, including the supplementary documentation cross-check.

Search and filters persist in the URL and session history, including result page when returning from a detail. The full history spans channels; scoped zero results are not global absences. Exports carry source dates, precision, evidence and official links. Article URLs are independently verified against the original canonical and public publication marker. Historic guidance can be outdated: check current official documentation before applying it.

## Monitoring and schedule

When START.bat opens the local runtime, its scheduler runs automatically. The default interval is **six hours**. If the latest saved check is recent, the first automatic run waits until due. Click **Sources & monitoring > Run check now** to start an immediate check. The app shows whether collection is running, schedule heartbeat, last successful execution, next due date, actual execution count, source age, errors, consecutive failures and retry details. No instant delivery is promised.

- Source requests respect robots rules, bounded response sizes and spacing; transient errors have bounded retries. HTTP 429 Retry-After is respected. A failed source preserves previously retained records and its previous successful timestamp.
- On a failed or partial run, local monitoring schedules another check after 15 minutes, at most three short retries before the normal six-hour interval; a provider-specified longer delay takes priority.
- The cross-process OS lock prevents multiple collectors writing simultaneously and is released by the OS on abrupt process termination. A marker file itself is **not** evidence of a running job.
- Data is saved atomically. Exact status dates come from the notice meaning, not incident timestamps. Status and publication dates remain distinct.
- Local source status is true as of the actual attempt. A healthy source is not proof of full historical coverage.
- The runtime serves compressed JSON with ETag validation. The application polls at approximately one-minute intervals while a tab is open. A changed snapshot can be refreshed without losing the filter URL.

### Optional persistent Windows task

Double-click **ENABLE-SCHEDULE.bat** after first setup and approve its prompt. The script registers one Windows Task Scheduler task under your current user, with no standing admin requirement. It wakes every 15 minutes, checks if collection or delivery is due, and avoids unnecessary requests. It is useful for email delivery while the app window is closed, when Windows is awake and the user logged in. The requested first wake does not necessarily mean collection was due. Check Sources & monitoring after the actual execution; Windows Task Scheduler is not tested on this user's PC.

Double-click **DISABLE-SCHEDULE.bat** to remove only that task. Keep data and email preferences. Do not simultaneously run a v2 task against the new folder. If you launch the local runtime and enable the Windows task, both use shared state/locks, so only one collector can write at a time. A missed check can be delayed by sleep, shutdown, absence of network or provider throttling.

### Manual utilities

- COLLECT-DATA.bat: run a manual check now, update the snapshot and send eligible opted-in alerts.
- BACKFILL-MORE.bat: verify up to 100 pending archive article pages; saves checkpoints every 20 outcomes.
- BACKFILL-ALL.bat: verify all remaining candidates with a bounded worker pool. Can take a long time. On interruption the prior checkpoints remain safe.
- AUDIT-SITEMAP.bat: independently retrieve the official sitemap index and stream its child XML files within safety limits; checkpoint each child and reuse only successful children with the same advertised lastmod. Reconcile observed URLs, and directly check sitemap-only candidates before adding an additional record (up to 100 per audit).
- RUN-TESTS.bat: optional Python regression tests, JS tests and build. OpenSSL-dependent TLS integration test is skipped on systems without the OpenSSL utility. This is not a prerequisite to using the app.

## Opt-in alerts

### Email

Settings > Update alerts > Email alerts accepts up to 20 consenting addresses in this **private local workspace**. Users choose all/high importance and an optional channel. Subscribe/update, unsubscribe, and delivery history are built in. This is not a public mailing-list service or account-based login.

To actually send email, configure a provider-approved secure SMTP sender in Settings. Enter the hostname, port 465 (TLS) or 587 (STARTTLS), sender email, SMTP username and SMTP app credential. **Never share a normal account password or send credentials to ChatGPT.** Use a dedicated sender or approved organizational SMTP relay. For Google accounts, app passwords may be unavailable on some managed accounts and require 2-Step Verification; Google recommends more secure sign-in where available. [Official Google app password guidance](https://support.google.com/accounts/answer/185833). This local SMTP client does not implement OAuth.

Save the sender. Click **Test email** for a subscribed address. The delivery log distinguishes SMTP acceptance from errors and retries. Provider acceptance is not proof of inbox placement, so confirm in your inbox/spam. If the provider rejects credentials or blocks SMTP use, the user's provider must allow the connection; the app does not bypass policy or enable settings on your account.

Only events detected after the opt-in timestamp are eligible. Alerts cover new recent publications and changes to recent ranking or service statuses, not older archive enrichment. Per-recipient event deduplication, relevance preferences, retry backoff and a bounded retry limit are implemented. Retained event history is limited to 300 recent events, and up to 20 delivery attempts per dispatch cycle; prolonged downtime may miss historical events. Unsubscribe removes that address's subscription. **Remove stored sender** removes local credentials and pauses outbound delivery.

Credentials, addresses and delivery logs are stored only under the ignored `.gsi-private/` directory. They are not published, committed, or included in the project ZIP. SMTP credentials are locally stored in a private file (not encrypted at rest); protect that folder with your operating system's account permissions and do not share backups of it. The local API requires its own same origin for write actions and returns no SMTP password. It is intentionally a trusted single-workspace local service, not a multi-tenant or internet-facing SMTP relay.

### Browser notifications

Open Settings > Update alerts, check Enable browser alerts, choose your preferred category/importance and Save. Your browser will ask for notification permission; approve it if you wish. Click Send test pop-up and verify an actual notification or OS notification history. If blocked, use Chrome/Edge site settings and Windows notification preferences. If you decline, nothing is sent automatically.

While this app is opened (including a background tab), periodic polling checks new detected events; the notification links to the record. The app uses the browser Notification API, with a service worker when available and a desktop fallback. Duplicate event IDs are stored in browser preferences, with a cross-tab browser lock where supported. The timing depends on source checks, runtime, polling, browser/OS permissions, power-saving and background throttling.

**This is not closed-browser Web Push.** A static GitHub Pages site or a local open tab cannot guarantee notification delivery when the browser is completely closed; reliable background push needs a separately configured Web Push sender/service and browser vendor support. Email can be sent by the local scheduler while no tab is open.

## Optional GitHub Actions and GitHub Pages

The original static hosting architecture remains supported. No accounts/repositories have been created, activated or published on your behalf.

1. Create your own repository with the project files (do not upload `.gsi-private/`, `.venv/`, `node_modules/`, `dist/`, `_backups/` or logs).
2. In repository Settings > Secrets and variables > Actions > Variables, create `ENABLE_MONITORING` with value `true` to opt into the six-hour cron. For optional deployment, set `PUBLISH_PAGES` to `true`, select GitHub Actions under Settings > Pages, and ensure workflow write permissions are allowed to commit the refreshed public snapshot.
3. In Actions, select the included monitor workflow and manually dispatch a test. Confirm the collection step, source register, JSON commit, and optional Pages deployment. Check the actual timestamp rather than assuming a queued schedule is active.
4. Review failure logs. The workflow commits a retained error snapshot when collection is partial or fails, and marks the collector job failed instead of silently reporting success. If deployment is opted in, an error snapshot can still be published. Scheduled workflows may be delayed by the platform or provider. Internal request retries apply; the local short-retry scheduler is not running on GitHub Pages.

The workflow is provided but **no real user GitHub Actions schedule or Pages deployment was tested or activated**. Static Pages cannot store private email subscriptions or send SMTP. Local browser pop-up preferences work where supported on HTTPS. Public multi-user email signup requires an authenticated backend, consent verification and an approved delivery system, separate from the free static site.

## Evidence and limitations

See SOURCE-COVERAGE.md for exact current counts, annual archive and sitemap reconciliation, source scopes and remaining gaps; TEST-REPORT.md for the actual testing environment and outcomes. Product category sources return bounded recent lists, not every historic Google announcement. Topic classification, importance and practical guidance are heuristic. Sourced dates, official evidence, editorial guidance and collection times are clearly separated. No estimated website-specific ranking impact is presented.

The original v2.0 package is preserved. This v2.1 package does not include test fixture records, fake subscriptions, SMTP credentials, browser storage or private logs. User PC setup, real inbox delivery and actual operating-system pop-ups must be confirmed on the target device.
