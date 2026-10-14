# 6. Data-quality pitfalls: a checklist for any B2B setup

> Sample data only. Several of these traps are built into the synthetic data on purpose, so the dashboard can show how each one is handled.

Each item is something that produced, or nearly produced, a wrong number in real reporting. Check them before trusting a new source.

## Web analytics (GA4)

- [ ] **Bot traffic in Direct.** Look for months where Direct sessions jump while engagement collapses (to about 5%). It inflates the session total.
- [ ] **`(not set)` as the biggest landing page,** with a very low engagement rate. It is almost always spam or bots.
- [ ] **Events that fire on every page load.** A custom event whose count matches page views measures nothing. Remove it from key events.
- [ ] **Exports that keep only "starred" key events.** An export filtered to key events silently drops `file_download` (often the most important signal) if it isn't starred. Export all events.
- [ ] **Landing pages are not page views.** "How did the news section perform?" needs a pages-and-screens report, not landing pages.
- [ ] **The AI-assistant channel is recent.** Earlier AI referrals sit in Referral. Classify by source (chatgpt.com, perplexity.ai…) for a consistent series.
- [ ] **Quarter sessions from summed days differ slightly from a quarter-level report** (sessions spanning midnight). Pick one basis and keep it.

## Search Console

- [ ] **Provider-side gaps.** Days can be missing on Google's side, not because of a sync bug. Confirm this against the API, record `days_covered`, and compare per day.
- [ ] **Several properties.** A domain property and an older URL-prefix property can hold different date ranges. Check which ones the connected account can see.
- [ ] **Page-level and site-level totals differ.** Use site totals for "all search" and page rows for product pages. Never mix them in one share.
- [ ] **Duplicate hosts.** The bare domain and `www.` indexed with overlapping pages split visibility. Raise it with whoever runs the site.
- [ ] **Off-target impressions.** Patient searches for test names inflate product-page impressions with almost no clicks. *In the sample: TSH and D-dimer, from May 2026.*
- [ ] **Storage thresholds.** If a sync stores only query rows with ≥1 click or ≥5 impressions, apply the same rule to every period you compare.

## Reverse-IP company identification (Leadfeeder)

- [ ] **UTC timestamps.** Bucket by the account's local time zone, or the months won't sum to the quarter.
- [ ] **URL parameters split pages.** Normalise paths before grouping, and union company sets when merging.
- [ ] **Page-depth mismatch between periods.** Same depth every month, or re-pull.
- [ ] **Scope.** It usually covers every company domain, so it never reconciles with a single-site GA4 property.
- [ ] **Generic page titles.** Some pages come back titled only with the site name. Fall back to the URL slug so the row is identifiable.

## Email platform

- [ ] **Resends and batch splits** inflate the send count. See [counting rules](03-counting-rules.md#2-newsletters-count-newsletters-not-sends).
- [ ] **A column labelled "clicks" may hold a percentage.** Check before summing it.
- [ ] **A bounce rate of 0.00% on every send** means bounces aren't tracked, not that none happened.
- [ ] **Column order changes between exports.** Map columns by header name.
- [ ] **Test sends:** exclude them by specific phrases, never by a bare word.

## LinkedIn and Buffer

- [ ] **Followers exist only as a rolling window.** Capture them every month with an exact custom date range, or they are gone for good. *In the sample: August 2025 was never captured.*
- [ ] **The platform's engagement-rate field may be implausible.** Compute it yourself.
- [ ] **Native posts:** check whether the scheduling tool also sees posts published directly on LinkedIn. Validate a couple of posts against LinkedIn itself.
- [ ] **Free-plan limits:** aggregate endpoints may cap at 31 days. Per-post listings with metrics often work for any range.

## Your own pipeline

- [ ] **Substring matching** in any lookup table ("nfl" inside "influenza"). Match whole words.
- [ ] **Hand-typed rankings.** Generate every top-N table from data.
- [ ] **Missing data shown as zero.** Use `null` and "not captured".
- [ ] **A scheduled job that silently produces nothing** is worse than no job. Every automated step should leave evidence that it ran.
- [ ] **Re-audit after every structural change.** Recompute the dashboard's figures independently from the source, then compare them with what the rendered page shows.
