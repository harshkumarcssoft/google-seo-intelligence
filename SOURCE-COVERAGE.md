# Google SEO Intelligence v2.1 — source coverage audit

**Collection snapshot:** 2026-12-23T06:43:19Z UTC. **2,910 distinct retained records** across 14 official collectors/supplementary checks. 11/14 healthy on their latest recorded attempt. Article audit checkpoint: 2026-12-23T06:39:34Z UTC; independent sitemap completed: 2026-12-23T06:38:57Z UTC. These are source-specific check dates, not publication timestamps.

## Source register

| Official source | Primary records | Seen | Excluded | Latest status | Last successful check UTC |
|---|---:|---:|---:|---|---|
| [Search Status Dashboard](https://status.search.google.com/) | 13 | 13 | 0 | Healthy | 2026-12-23T06:41:03Z |
| [Search Central Blog](https://developers.google.com/search/blog) | 1663 | 1662 | 0 | Healthy | 2026-12-23T06:41:12Z |
| [Search documentation changelog](https://developers.google.com/search/updates) | 451 | 451 | 0 | Healthy | 2026-12-23T06:41:15Z |
| [Search documentation supplementary cross-check](https://developers.google.com/search/updates) | 0 | 64 | 0 | Healthy | 2026-12-23T06:41:19Z |
| [Google Search product news](https://blog.google/products-and-platforms/products/search/) | 12 | 20 | 8 | Healthy | 2026-12-23T06:41:30Z |
| [Google Maps product news](https://blog.google/products-and-platforms/products/maps/) | 2 | 20 | 18 | Healthy | 2026-12-23T06:41:33Z |
| [Google small business news](https://blog.google/outreach-initiatives/small-business/) | 4 | 20 | 16 | Healthy | 2026-12-23T06:41:41Z |
| [Business Profile API updates](https://developers.google.com/my-business/content/latest-updates) | 12 | 12 | 0 | Healthy | 2026-12-23T06:41:46Z |
| [Google Analytics releases](https://support.google.com/analytics/answer/9164320?hl=en) | 28 | 0 | 0 | Error | 2026-12-23T06:20:23Z |
| [Google Analytics release archive](https://support.google.com/analytics/answer/13420269?hl=en) | 281 | 0 | 0 | Error | 2026-12-23T06:25:36Z |
| [Google Ads announcements](https://support.google.com/google-ads/announcements/9048695?hl=en) | 392 | 0 | 0 | Error | 2026-12-23T06:25:40Z |
| [Google Ads & commerce news](https://blog.google/products/ads-commerce/) | 16 | 20 | 4 | Healthy | 2026-12-23T06:43:10Z |
| [Tag Manager server-side releases](https://developers.google.com/tag-platform/tag-manager/server-side/release-notes) | 20 | 20 | 0 | Healthy | 2026-12-23T06:43:15Z |
| [Merchant Reports API releases](https://developers.google.com/merchant/api/release-notes/rest/reports) | 16 | 16 | 0 | Healthy | 2026-12-23T06:43:19Z |

“Primary records” counts unique primary source attribution; a supplementary cross-check can match records without adding duplicates. Seen is the official returned/parsed entry count; a rolling feed is not a historical archive. Source-specific relevance exclusions are not evidence of missing official updates.

### Search Status Dashboard
- Endpoint: [https://status.search.google.com/incidents.json](https://status.search.google.com/incidents.json)
- Coverage and scope: Ranking notices plus Search crawling/indexing/serving incidents returned by the public dashboard. Non-ranking incidents are not algorithm rollouts; older incidents outside returned data are not inferred.
- Date window: 2025-12-11T17:25:48Z to 2026-12-16T22:51:05Z (source-supplied precision).
- Last attempt: 2026-12-23T06:41:03Z; retry count: 0; consecutive failures: 0.

### Search Central Blog
- Endpoint: [https://developers.google.com/search/blog?hl=en](https://developers.google.com/search/blog?hl=en)
- Coverage and scope: All distinct dated article links in the English archive navigation (2005–present). Article-level canonicals, dates and excerpts are checked in bounded batches; index-only entries have month precision.
- Date window: 2005-08-08 to 2026-12-09 (source-supplied precision).
- Last attempt: 2026-12-23T06:41:12Z; retry count: 0; consecutive failures: 0.

### Search documentation changelog
- Endpoint: [https://developers.google.com/search/updates?hl=en](https://developers.google.com/search/updates?hl=en)
- Coverage and scope: All parseable dated entries on the published changelog (not every individual document change). Older bullet entries may share a month link.
- Date window: 2020-03-03 to 2026-12-11 (source-supplied precision).
- Last attempt: 2026-12-23T06:41:15Z; retry count: 0; consecutive failures: 0.

### Search documentation supplementary cross-check
- Endpoint: [https://developers.google.com/search/updates/search_docs_updates.rss](https://developers.google.com/search/updates/search_docs_updates.rss)
- Coverage and scope: Recent official documentation entries cross-checked by date and normalized title. Merges explicit What/Why and source links into the changelog identity; no duplicate records. The rolling feed is not the complete changelog.
- Date window: Supplementary only to Supplementary only (source-supplied precision).
- Last attempt: 2026-12-23T06:41:19Z; retry count: 0; consecutive failures: 0.
- Supplementary identity reconciliation: **64 matched existing entries**, 0 newly retained, 0 exclusions. Exact publisher What/Why fields enriched the existing documentation records.

### Google Search product news
- Endpoint: [https://blog.google/products-and-platforms/products/search/rss/](https://blog.google/products-and-platforms/products/search/rss/)
- Coverage and scope: Recent publisher/creator, AI Search and Search product developments from the official category; not the entire product news archive. Relevance rules may omit items.
- Date window: 2026-10-15T16:00:00Z to 2026-12-10T17:00:00Z (source-supplied precision).
- Last attempt: 2026-12-23T06:41:30Z; retry count: 0; consecutive failures: 0.

### Google Maps product news
- Endpoint: [https://blog.google/products-and-platforms/products/maps/rss/](https://blog.google/products-and-platforms/products/maps/rss/)
- Coverage and scope: Recent selected business discovery, local listings, reviews and Maps Search news. Consumer navigation/travel announcements may be excluded.
- Date window: 2026-04-16T13:00:00Z to 2026-10-08T12:00:00Z (source-supplied precision).
- Last attempt: 2026-12-23T06:41:33Z; retry count: 0; consecutive failures: 0.

### Google small business news
- Endpoint: [https://blog.google/outreach-initiatives/small-business/rss/](https://blog.google/outreach-initiatives/small-business/rss/)
- Coverage and scope: Recent selected business visibility and marketing developments. Not a historical or complete Business Profile announcement archive.
- Date window: 2023-11-20T14:00:00Z to 2026-12-07T18:00:00Z (source-supplied precision).
- Last attempt: 2026-12-23T06:41:41Z; retry count: 0; consecutive failures: 0.

### Business Profile API updates
- Endpoint: [https://developers.google.com/my-business/content/latest-updates](https://developers.google.com/my-business/content/latest-updates)
- Coverage and scope: Dated API releases, changes and notices on the public Latest updates page; excludes undocumented dashboard/interface changes and private account notices.
- Date window: 2026-04-01 to 2026-12-15 (source-supplied precision).
- Last attempt: 2026-12-23T06:41:46Z; retry count: 0; consecutive failures: 0.

### Google Analytics releases
- Endpoint: [https://support.google.com/analytics/answer/9164320?hl=en](https://support.google.com/analytics/answer/9164320?hl=en)
- Coverage and scope: Dated releases from the current-year official help article; measurement updates are not ranking changes.
- Date window: 2026-01-16 to 2026-12-11 (source-supplied precision).
- Last attempt: 2026-12-23T06:42:19Z; retry count: 2; consecutive failures: 2.
- Error: HTTPError: HTTP Error 429: Too Many Requests. Prior retained records and prior last successful timestamp preserved.

### Google Analytics release archive
- Endpoint: [https://support.google.com/analytics/answer/13420269?hl=en](https://support.google.com/analytics/answer/13420269?hl=en)
- Coverage and scope: Parseable dated release entries in the official 2019–2025 archive; not a complete history of every Analytics product.
- Date window: 2019-11-01 to 2025-12-12 (source-supplied precision).
- Last attempt: 2026-12-23T06:42:41Z; retry count: 2; consecutive failures: 1.
- Error: HTTPError: HTTP Error 429: Too Many Requests. Prior retained records and prior last successful timestamp preserved.

### Google Ads announcements
- Endpoint: [https://support.google.com/google-ads/announcements/9048695?hl=en](https://support.google.com/google-ads/announcements/9048695?hl=en)
- Coverage and scope: Dated items on the official announcement listing; the oldest/newest listed dates are shown, not every Google Ads release.
- Date window: 2018-05-17 to 2026-05-20 (source-supplied precision).
- Last attempt: 2026-12-23T06:43:06Z; retry count: 2; consecutive failures: 1.
- Error: HTTPError: HTTP Error 429: Too Many Requests. Prior retained records and prior last successful timestamp preserved.

### Google Ads & commerce news
- Endpoint: [https://blog.google/products/ads-commerce/rss/](https://blog.google/products/ads-commerce/rss/)
- Coverage and scope: Recent selected advertising and merchant marketing product news; advertising entries are classified as paid media, other commerce news as digital marketing. Not an organic ranking notice or a historical Ads archive.
- Date window: 2026-10-13T16:00:00Z to 2026-12-16T20:00:00Z (source-supplied precision).
- Last attempt: 2026-12-23T06:43:10Z; retry count: 0; consecutive failures: 0.

### Tag Manager server-side releases
- Endpoint: [https://developers.google.com/tag-platform/tag-manager/server-side/release-notes?hl=en](https://developers.google.com/tag-platform/tag-manager/server-side/release-notes?hl=en)
- Coverage and scope: Dated server-side tagging Docker image release notes. Measurement/infrastructure only; not Search ranking changes.
- Date window: 2022-06-13 to 2026-12-14 (source-supplied precision).
- Last attempt: 2026-12-23T06:43:15Z; retry count: 0; consecutive failures: 0.

### Merchant Reports API releases
- Endpoint: [https://developers.google.com/merchant/api/release-notes/rest/reports?hl=en](https://developers.google.com/merchant/api/release-notes/rest/reports?hl=en)
- Coverage and scope: Official week-of release headings for Merchant Reports API: shopping reporting and related measurement, not organic ranking. Week start is a source label, not an exact release day; undated items excluded.
- Date window: 2023-10-31 to 2026-12-21 (source-supplied precision).
- Last attempt: 2026-12-23T06:43:19Z; retry count: 0; consecutive failures: 0.

## Complete archive and independent sitemap audit

Official English archive navigation: [https://developers.google.com/search/blog](https://developers.google.com/search/blog). **1,662 listed, 1,662 retained, 1,662 directly matched article canonicals, 0 pending, 0 missing**. All 1,662 listed article publication days are known from source markers or explicit metadata.

Independent [Google sitemap index](https://developers.google.com/sitemap.xml): **40/40 child XML files parsed**, 1,663 distinct Search Central Blog URLs, 1,662 raw URL matches, 1 sitemap-only URL(s), 0 archive URLs not observed in the sitemap. Streamed 2,295,285,532 decoded XML bytes with bounded memory; this is decoded data volume, not network transfer size. The initial bounded reader could not handle unusually large files; the streaming audit resolved this.

- **Verified sitemap discovery:** [https://developers.google.com/search/blog/2024/06/mobile-indexing-vlast-final-final.doc](https://developers.google.com/search/blog/2024/06/mobile-indexing-vlast-final-final.doc), Distinct official canonical. Direct check 2026-12-23T06:37:32Z. It is included as an additional record but not added to the navigation denominator.

| Year | Navigation listed | Retained | Direct canonical verified | Exact dates | Pending | Sitemap observed | Raw overlap | Sitemap-only |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2005 | 32 | 32 | 32 | 32 | 0 | 32 | 32 | 0 |
| 2006 | 83 | 83 | 83 | 83 | 0 | 83 | 83 | 0 |
| 2007 | 94 | 94 | 94 | 94 | 0 | 94 | 94 | 0 |
| 2008 | 142 | 142 | 142 | 142 | 0 | 142 | 142 | 0 |
| 2009 | 211 | 211 | 211 | 211 | 0 | 211 | 211 | 0 |
| 2010 | 177 | 177 | 177 | 177 | 0 | 177 | 177 | 0 |
| 2011 | 166 | 166 | 166 | 166 | 0 | 166 | 166 | 0 |
| 2012 | 90 | 90 | 90 | 90 | 0 | 90 | 90 | 0 |
| 2013 | 67 | 67 | 67 | 67 | 0 | 67 | 67 | 0 |
| 2014 | 64 | 64 | 64 | 64 | 0 | 64 | 64 | 0 |
| 2015 | 55 | 55 | 55 | 55 | 0 | 55 | 55 | 0 |
| 2016 | 47 | 47 | 47 | 47 | 0 | 47 | 47 | 0 |
| 2017 | 42 | 42 | 42 | 42 | 0 | 42 | 42 | 0 |
| 2018 | 47 | 47 | 47 | 47 | 0 | 47 | 47 | 0 |
| 2019 | 63 | 63 | 63 | 63 | 0 | 63 | 63 | 0 |
| 2020 | 54 | 54 | 54 | 54 | 0 | 54 | 54 | 0 |
| 2021 | 50 | 50 | 50 | 50 | 0 | 50 | 50 | 0 |
| 2022 | 37 | 37 | 37 | 37 | 0 | 37 | 37 | 0 |
| 2023 | 48 | 48 | 48 | 48 | 0 | 48 | 48 | 0 |
| 2024 | 32 | 32 | 32 | 32 | 0 | 33 | 32 | 1 |
| 2025 | 34 | 34 | 34 | 34 | 0 | 34 | 34 | 0 |
| 2026 | 27 | 27 | 27 | 27 | 0 | 27 | 27 | 0 |

The entire official archive-navigation set and independent sitemap children were reconciled; this does **not** prove that no unpublished, unindexed, deleted or otherwise omitted Google posts exist. The exact December 9 2026 Search Console API article is retained and directly verified. Two unusual 2007 migrated HTML date markers were recovered by extracting the actual publication marker without interpreting the surrounding article as a date.

## Channel breakdown and explanation depth

- Measurement: 345
- Organic SEO: 2,153
- Paid media: 405
- Digital marketing: 7

Explicit publisher What fields: 188; explicit publisher Why fields: 188; source-stated reason/context evidence: 1173; source action/availability evidence: 1012. These are captured excerpts, not independent impact estimates. Where the source does not yield a reason or required action, the tool says it is not confirmed. Four heading-only entries remain clearly labeled if present.

Local SEO topic: 38 retained records (not complete GBP/local ranking history). AI Search additionally includes 3 AI-tagged Measurement entries, labeled separately from organic Search:
- [Merchant Reports API — Week of December 21, 2026](https://developers.google.com/merchant/api/release-notes/rest/reports#week_of_december_21_2026) — 2026-12-21 (week)
- [Google Search Generative AI metrics in Google Analytics](https://support.google.com/analytics/answer/9164320?hl=en#12102026) — 2026-12-10 (day)
- [New AI Assistant traffic measurement](https://support.google.com/analytics/answer/9164320?hl=en#05132026) — 2026-05-13 (day)

## Scheduler and event integrity

- Actual development timer execution 2026-12-23T06:25:50Z: failed/partial, exit 2, 1 source issues.
- Actual development timer execution 2026-12-23T06:43:20Z: failed/partial, exit 2, 3 source issues.

The first scheduled run experienced an Analytics HTTP 429 after two request retries. It preserved all 28 Analytics records and the previous success timestamp. An automatic short-retry due time was recorded. See TEST-REPORT.md for the latest actual retry outcome. No Windows or GitHub schedule has been activated on the user’s accounts.

## Remaining scope boundaries

- Search Status returns current published incidents/notices; the app does not infer undocumented releases or individual ranking effects. December 2026 start 2 Dec, release notice 16 Dec, completion 18 Dec; January 2027 remains pre-announced in the returned notice.
- Product news categories are rolling sources; the current historic Google Ads, Analytics, Maps, Business Profile and Tag Manager release pages have their own bounded scopes. Merchant Reports is week-of precision, not exact release day.
- Documentation supplementary entries are merged by date and normalized title; no separate duplicate publication is created. Linked resources are not all separate collected updates.
- Importance, topic relevance and next steps are editorial rules, not verified Google ranking measurements. No full private/account-only product change coverage is claimed.
- Browser alerts depend on permission/open tab; email requires an approved SMTP sender and actual inbox confirmation.
