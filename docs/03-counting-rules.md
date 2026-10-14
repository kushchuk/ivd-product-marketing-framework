# 3. Counting rules

> Sample data only: the worked examples below use the synthetic sample store.

Each rule here exists because the obvious alternative produced a number that looked plausible and was wrong. Wrong numbers that look plausible are the expensive kind, because nobody questions them.

## 1. Three classes of metric (plus levels)

| Class | Examples | Across periods |
|---|---|---|
| **Sum** | posts, impressions, sessions, downloads, emails delivered, followers gained | Add them |
| **Re-derive** | engagement rate, open rate, click rate, per-post averages, average position | Rebuild from the summed numerator and denominator |
| **Distinct** | identified companies, companies downloading, companies per page | **Never add.** Re-pull over the whole period |
| *Level* | total followers at period end | Take the last month's value |

**Why averaging rates is wrong:** an average of three monthly open rates is correct only when the three months had equal volumes, which they never do. `snapshot.aggregate()` re-derives every rate from its parts.

**Why distinct counts can't be summed:** a company that visits in January and again in February is one company across the quarter. In the sample data, Q1 2026 has 461 + 503 + 535 = **1,499** "companies" if the months are added. The re-pulled quarter has **969**. Adding the months overstates it by more than half.

`snapshot.aggregate()` refuses to invent distinct counts. It returns them as `null` and lists them in `needs_repull`. A quarter file is written only after a fresh pull over the whole quarter. The quarter files in `data/sample/` carry both values (`companies` and `companies_sum_if_double_counted`), so the difference stays visible.

A softer case: when page tables from several months are merged, views are exact, but users double-count anyone who came back. Note it rather than hide it.

## 2. Newsletters: count newsletters, not sends

Many teams send a newsletter, then send it again a week later to everyone who didn't open it. The email platform exports each send as its own row.

- **Detect resends arithmetically, not from subject lines.** A resend's recipient count matches the previous send's non-openers. `scripts/detect_resends.py` flags a send as a resend when the two are within 10%. In the sample data, every true resend lands within 0.4–1.2%. The October 2025 "Reminder: webinar…" *looks* like a resend, but it went to the full list (54% away from the previous send's non-openers), so it is correctly treated as a new send.
- **Collapse same-day batch splits.** One newsletter sent in three batches of about 800 is one newsletter (March 2025 in the sample).
- **Exclude internal tests by specific phrases**, such as "internal test" or "template v2". Never match a bare word like "test", which also matches real subject lines (for example, "Testosterone assay update").
- **Report rates two ways.** *All sends* is the headline: it is what the whole effort achieved, and sending a follow-up is a choice, not an accident to adjust away. *Initial sends only* sits next to it as the like-for-like comparison, because a resend only ever goes to people who already ignored one email. In the sample, Q1 2026 had 30.3% open on all sends and 38.1% on initial sends. Either number alone misleads, each in a different direction.
- **A month with no send is a result, not missing data.** July 2025 in the sample sent nothing, and the dashboard says so. A month whose export hasn't arrived yet is stored as `newsletters: null` and shown as "not captured yet".
- **Assign sends to the period of their send date,** even when a newsletter and its resend straddle a month boundary.
- **Map export columns by header name, never by position.** Exports come in whatever column order the list view had.

## 3. Partial periods: compare per day

Search Console occasionally has days missing on the provider's side. A month with 19 of 30 days is not a 37% decline. Every search figure carries `days_covered` and `days_in_period`. When either period in a comparison is partial, changes are computed **per day**, and trends are always plotted per day (September 2025 in the sample).

## 4. LinkedIn

- **Engagement rate = (reactions + comments + shares) ÷ impressions,** computed yourself, everywhere: per post, per post type and per period. Platform-supplied rate fields can return implausible values.
- **Lead with impressions and engagement rate, not reactions.** Reactions favour posts that are easy to like. Show impressions and engagement rate per post type as **two separate charts**, because they cannot share an axis.
- **Followers must be captured every month or they are lost.** LinkedIn shows a rolling window, not calendar periods. Always set a custom date range that matches the period exactly. August 2025 in the sample was never captured, and the dashboard shows the gap instead of a zero.
- **Impressions keep accruing for weeks after capture.** Figures are frozen at capture time; don't refresh old months piecemeal.

## 5. Pages and tables

- **Strip URL parameters before grouping pages.** `?utm_source=newsletter` and `?ref=menu` are the same page. Grouping on the raw path splits a page's audience and undercounts it. When merging variants, **union** the company sets; never add them.
- **Bucket by the account's local time zone.** Reverse-IP tools report UTC. Bucketing by UTC moves visits across month boundaries, so the months stop summing to the quarter.
- **Keep the page depth the same across periods.** Storing the top 15 pages one month and the top 150 the next makes product-level comparisons wrong. A newly launched product sits far down the list.
- **Never type a ranked table by hand.** Generate every top-N table by sorting the source data in code. Computed totals are reliably right; hand-copied rankings are where errors creep in, and proofreading can't catch them, because every individual number looks plausible.
- **Order tables by the metric in their header,** and say which one. Ranking by views and ranking by identified companies give different leaders.

## 6. Scopes do not reconcile

Web analytics may cover only the main site, while reverse-IP identification covers every domain and subdomain. They answer different questions. State the scope of each wherever both appear, and never present them as shares of one total.
