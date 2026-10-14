# 3. Lessons: silent gaps an export can have

All of these happened in real use. None of them produced an error message.

## 1. A key-event filter dropped the most important event

The first version kept only events **starred as key events** in GA4. The headline lead signal of the monthly report, document downloads (`file_download`), wasn't starred, so it never appeared in the export. Neither did `form_submit` and `form_start`.

**Fix:** keep **every** event, with the key-event count as its own column. The report no longer depends on what someone happens to star in GA4.

## 2. Landing pages are not page views

"Landing pages" counts sessions that **started** on a page. To know how a news article performed, you need **total views** of the page, whatever page people arrived on. For news the gap is large: people reach articles from the news index.

**Fix:** a fifth report, **Pages and screens** (page path, views, users, engagement time).

## 3. GA4 renamed a metric

`conversions` became `keyEvents`. Depending on the property, one or the other works. The script tests both once and uses the one that works, so it survives the rename.

## 4. A moved folder skipped a month

The scheduled task pointed at the old folder, and one month's run failed without telling anyone. **Check after the 1st that the archive got its new file.** Better: have something downstream that notices a missing month.

## 5. A file named `ga4_export.py.py`

Windows hid the extension, and a saved copy got a double `.py`. The scheduled task looks for the exact name. **Turn on file name extensions** in File Explorer.

## 6. `(not set)` as the biggest landing page

A large share of one month's sessions had `(not set)` as the landing page, with very low engagement. That is almost certainly bot or spam traffic, and it inflates the session count. It's a GA4 filtering question, not a script problem. **Check it before quoting session totals.**

## 7. Validate once against the interface

"It ran without errors" is not the same as "the numbers are right". One manual spot-check against GA4 before scheduling is what earns trust in the export.
