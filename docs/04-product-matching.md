# 4. Product matching: did publishing move interest?

> Sample data only: products, codes and numbers are fictional; analyte names are generic biomarker names.

> **Sample version and real version.** This page describes the rule-based matching used for the sample data (catalog codes, synonyms, news slugs). In the real dashboard, the product area is found by a semantic reading of the page URLs and the content of the LinkedIn posts. It stops at the product name (for example influenza, troponin, a type of antigen): no sub-products, and no roll-up into disease groups.

## The question

"Did talking about a product make any difference to interest in it?" A team should be able to answer that every month without maintaining a spreadsheet that maps posts to pages.

The difficulty is that a post says *"Introducing AG3307, a recombinant HBsAg antigen…"*, while the product page is `/product/recombinant-hbsag-antigen-ag3307`. Often the post and the page share no text at all.

## Three signals, strongest first

1. **Catalog code.** An exact code hit is unambiguous. Page URLs and titles often carry the code. The code pattern is set in [`config/analytes.json`](../config/analytes.json).
2. **Analyte synonyms.** A small table maps how an analyte is *written* (HBsAg, NfL, cTnI) to how it *appears in URLs* (`hbsag`, `neurofilament`, `troponin-i`). This is domain vocabulary, not monthly maintenance: it changes only when the company enters a new analyte area.
3. **The news-slug bridge.** News slugs are descriptive and usually carry both the code and the analyte. So a post naming only a code still reaches the product pages through the news item that announced it.

For each product area, **interest** adds up the identified companies on each of that area's product and category pages in a period. Reverse-IP tools report companies per page, so a company that opens two of the area's pages counts twice. Read it as an index of interest, not a head count. `scripts/product_match.py` builds this for every period in the store.

## Four rules learned the hard way

**Match whole words, never substrings.** "nfl" sits inside "i*nfl*uenza" and "i*nfl*ammation", and "fbp" sits inside "ig*fbp*". A substring matcher silently credits those pages to the wrong analyte. The inflated row still looks plausible, so nobody questions it. `has_term()` only accepts a term that isn't part of a longer word.

**"Published" is not the same as "still being read".** Reverse-IP data lists a news item for as long as anyone visits it, often for months. If every listed news item counts as "published this period", one announcement is smeared across a quarter, and the lag between publishing and interest disappears. A news item therefore counts as published only in the first period it appears.

**Report what didn't match.** Anything published that matched no page goes into `unmatched` instead of being dropped. That list is how the synonym table grows. Typical entries are a bare code with no analyte named, or a new analyte area.

**Keep enough pages to match against.** A newly launched product sits far down a "top pages" list. Truncating to the top 15 made the matcher miss every launch silently. Store the top 150.

## Reading the result

The sample data reproduces the pattern this analysis is built to surface:

| Product area | What happened | What interest did |
|---|---|---|
| CRP (established) | Three education posts and a webinar across 18 months | Moves with the season (roughly 110–180 a month), not with publishing; its peak month had no post |
| HBsAg (new antigen) | Launched November 2025 | 0 → 24 in the launch month, settling around 10 |
| GFAP (new antigen) | Launched March 2026 | About 3 → 29, settling around 15 |
| Influenza (brochure) | Published January 2026 | About 10 → 43, back to about 7 within two months |
| HIV (application note) | Published February 2026 | Peaked in **March**, a month later |

**The reading:** publishing moves interest sharply in new or small product lines and barely moves established ones, because established pages are found without help. That is evidence on how marketing supports sales, and a pointer to where content effort pays most.

**Three rules when reporting it:**

- **Rows can share pages,** because a page can belong to two analytes. Columns never sum, so never total them.
- **Find the peak within one granularity.** A month can never beat a quarter's total, so mixing the two makes every row peak at the quarter.
- **Call it correlation.** Trade fairs, the newsletter and seasonality happen in the same weeks. The HIV peak arriving a month after publication shows how loose the timing is. Present it as evidence, not proof.

## In the dashboard

The same matching feeds the [Promotion impact](09-promotion-impact.md) scorecard, which adds downloads, Google visibility and page views per product area and subtracts the site trend.


The Product awareness tab shows one small chart per product area, with orange dots marking the periods we published about it. Each chart has its own scale, because the point is the **shape** (flat or spike), not the height. A table of the six most recent periods sits underneath for the exact numbers.
