# 10. The search data platform

> The architecture is real; no data from it is published here. The sample store in this repository is synthetic.

![Search data platform](../assets/search-platform.svg)

## Why it exists

Two of the promotion outputs, Google visibility (impressions, clicks, position) and product-page views, need **page-level daily data** going back further than the monthly report. Search Console's interface keeps 16 months and lists at most 1,000 rows per report. GA4's interface makes product-page analysis by product area slow. A small database that syncs both every day solves this. It feeds two things:

- **A search app:** pick any date range, compare it with the previous range of the same length, and drill from product area to page to the search queries behind that page.
- **The monthly report:** one read-only extract query turns the database into the month's snapshot (see [AI workflow](08-ai-workflow.md)).

It was built in **Lovable**, an AI app builder, on a managed **Supabase** Postgres. The builder worked from plans I reviewed and approved before any code was written.

## Sources and refresh

| Source | What is stored | Daily refresh window | Why that window |
|---|---|---|---|
| Search Console API | Site, page and query totals per day | Day −10 to day −2 | Search Console data arrives about two days late and is revised for several days after; re-pulling a window lets corrections overwrite cleanly |
| GA4 Data API | Site, channel, source/medium, page, landing page and event totals per day (**all** events, including `file_download`) | Last 10 days | GA4 also revises recent days |
| Buffer | LinkedIn posts with metrics | Last 120 days | Post impressions keep accruing for weeks |
| Leadfeeder | Identified visits | Last 4 days | Visits are final quickly |
| Semrush | Domain snapshot | Daily | A third-party estimate; kept for context, not reported (see the [decision log](05-decision-log.md)) |

The daily job is a secret-protected endpoint that a scheduler calls. History is loaded **month by month**, so no single request runs long. Every run, scheduled or backfill, writes a row to a run log with its status. A provider quota error becomes a logged error, not a silent gap.

## Design decisions

- **One row per key, unique keys.** Each table has a unique key (date + page, date + query and so on), so a re-sync replaces rows instead of duplicating them. That is what makes rolling windows safe.
- **A storage trade-off, decided up front.** A full 16-month query-level backfill was estimated before running it and would have exceeded the included database storage. The decision was to keep the full date range but store only query rows with **at least 1 click or 5 impressions**. That cut the row count sharply and dropped only long-tail noise. The same threshold is applied to every period that is compared.
- **Product areas as editable rules.** Pages are grouped into product areas by URL patterns stored in the database, not in code, so areas can be renamed or extended without a rebuild. Rules carry a priority, and within a priority the longest matching pattern wins, so a specific name such as "glial-fibrillary" beats a shorter, generic one. Single-word patterns must match a **whole URL segment**, which avoids the substring trap described in [product matching](04-product-matching.md).
- **No SDKs where they don't run.** GA4 access uses a service account. The server signs its own token request with the platform's built-in crypto, because the Google client library doesn't run on that server runtime.
- **Security by default.**
  - Row-level security: signed-in users can read, and only the server can write.
  - API keys live in the platform's secret store and never reach the browser.
  - The analyst agent (Claude) queries the database with **SELECT only**. Changes to the app go through the builder, planned first.
- **Verified before trusted.** After the GA4 backfill, a test month's sessions, page views and `file_download` were checked against the tool's own export and matched exactly before the database became the primary source. Quarterly sessions summed from daily rows run slightly below a quarter-level report (sessions that span midnight). One basis was chosen and kept.
- **Gaps confirmed at the source.** When Search Console showed missing weeks, the gap was confirmed by querying Google's API directly before anyone called it a sync bug. Every search figure now carries its `days_covered`.

## How it connects to the framework

| Database | Feeds |
|---|---|
| Search Console page rows, grouped by product area | Layer 1, product visibility; the awareness half of [promotion impact](09-promotion-impact.md) |
| Search Console query rows containing the brand name | Layer 3, brand awareness (branded search) |
| GA4 page rows under `/product/` | Product-page views by area |
| GA4 event rows | Document downloads (`file_download`) |
| GA4 source rows | Visits from AI assistants, classified by source |
