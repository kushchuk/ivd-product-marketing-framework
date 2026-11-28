---
name: product-marketing-report
description: Build the monthly or quarterly product-marketing report (LinkedIn, website, search visibility, identified companies, newsletter) and refresh the trends dashboard. Use when asked for the monthly or quarterly marketing report, marketing metrics for the quarterly all-hands meeting, or to refresh the dashboard. Also use to capture a period's data without building a report ("snapshot last month").
---

<!-- Generalised version of a real working skill. Company names, paths, account and
     property IDs have been removed. All data in this repository is synthetic. -->

# Product-marketing report

Two phases. **Phase 1** captures a period's data into a permanent snapshot. **Phase 2** renders reports and the dashboard from one or more snapshots. Always capture before rendering a period for the first time: the snapshot is what makes quarterly and year-on-year reporting free later.

**Read `docs/03-counting-rules.md` before writing any number into a deliverable.** Those rules were agreed with the head of marketing. Breaking them produces figures that look plausible and are wrong.

## Default period

The previous full calendar month, unless the user says otherwise. Accept a month (`2026-07`, "July"), a quarter (`2026-Q2`, "last quarter") or an explicit range. Use the date helpers in `scripts/snapshot.py`; don't compute dates by hand.

---

## Phase 1: Capture the snapshot

Skip any source that is already captured unless asked to refresh it. Write the snapshot even if sources are missing, and record each missing source in `gaps`, so a later run can fill it and the report states the gap instead of implying a zero.

### 0. GA4 and Search Console: sync database (primary)

Run the extract query against the analytics sync database. **SELECT only. Never write to it.** Run the checks at the bottom of the extract SQL file (not included in this repository), then build the `search`, `website` and `awareness` blocks. Search Console has provider-side gaps: every search figure carries `days_covered`.

### 1. Website: scheduled GA4 export (backup)

If the sync database is unavailable, parse that month's archived export. If the archive doesn't exist, the scheduled export didn't run. **Say so and ask**; never silently omit the website section.

### 2. LinkedIn: Buffer

Aggregate endpoints are capped at 31 days on the free plan. Use the per-post listing with metrics, which works for any range. Buffer also sees natively published posts. Compute the engagement rate yourself as `(reactions + comments + shares) / impressions`. Classify each post into exactly one type: Team / people news, Culture / seasonal, Events / trade fairs, Product / science education, or Product launch. **Store the post text** (about 700 characters), because product matching needs it.

### 3. Followers: ask the user

No connector supplies follower history. Ask, specifically:

> LinkedIn page admin → Analytics → Followers, custom date range set to exactly <start> to <end>. I need the followers gained in that window, and the page total.

This is the only metric that can't be recovered later. If it's missing, say so prominently.

### 4. Identified companies: Leadfeeder

Page through the web visits for the period and save each page's JSON, then aggregate. Bucket by the account's **local time zone**, normalize URL parameters and keep the **top 150** product pages. Leadfeeder covers every company domain, so it never reconciles with GA4.

### 5. Newsletter: email-platform export

No connector exists, so ask for a fresh export, then run `scripts/detect_resends.py`. A period with no sends is a real finding. A period whose export hasn't arrived yet is `newsletters: null`.

### 6. Context: derive first, then ask

Draft the month's context from post text and newsletter subjects. Then ask, in one message, only for what is missing: launches, campaigns, trade fairs, anything unusual.

### 7. Write it

`snapshot.write(data_dir, period_id, payload)`. Keep key names stable, because the dashboard and the aggregator depend on them.

---

## Phase 2: Build the report

- `snapshot.load_period()` builds a quarter from its months when no direct quarterly snapshot exists. **Distinct counts come back `null` with `needs_repull`.** Re-pull Leadfeeder over the whole quarter, or report the months separately. Never add them.
- **Dashboard:** `python scripts/build_dashboard.py <data_dir> <out.html>`, then publish it.
- **Deck:** five slides, metrics only, no caveats slide. Put the detail in the speaker notes.
- **Written report:** keep every table and put the caveats in the final section.

### Verify before delivering

1. Recompute every ranked table from source data in code and compare it with the deliverable.
2. Render the dashboard and check the tiles against the snapshot, period by period.
3. Render the deck to images and look at every slide.

### Don't include unless asked

LinkedIn articles · country breakdown · unaudited conversion events · per-campaign newsletter tables. See `docs/05-decision-log.md`.
