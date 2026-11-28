# 9. Promotion impact: the scorecard method

> Sample data only: every number below comes from the synthetic sample store. The scorecard is a designed method, demonstrated here on sample data; it has not been run on the real data yet.

## The question

The head of marketing asks one thing of every launch, product post, application note and brochure: **when we promote a product, what do we get back?** The answer has two parts, measured for the promoted product area only:

| Output | Metric | What it tells you | Source |
|---|---|---|---|
| **Engagement** | Companies browsing the area's product pages | Target organizations started studying it | Leadfeeder |
| | Companies downloading the area's documents | They took documented action (datasheet, application note) | Leadfeeder |
| **Product awareness** | Google impressions per day | The product is **seen**: awareness reach | Search Console |
| | Google clicks per day | The product is **chosen**: seen and judged relevant | Search Console |
| | Product-page views | People are getting to know the product | GA4 |

Impressions and clicks are kept apart on purpose. Impressions measure reach, but they can rise on searches nobody in the market makes, such as patients searching a test name. Clicks show that the right people chose the result. Reading them together is what makes "awareness grew" a defensible claim.

## From promotion to product area

A promotion is linked to a product area automatically, by the same [product matching](04-product-matching.md) that powers the Product awareness tab: catalog codes, analyte names, and the slugs of the news items that announced it. A news item counts as a promotion only in the month it first appears, not in every month it is still being read.

## The scorecard

For each promotion in month *M*, and for each of the five outputs:

1. **Baseline** = the average of the three months before *M*.
2. **Response** = the higher of month *M* and month *M+1*. Interest often peaks a month after publishing (the HIV application note in the sample peaked in March after a February publication), so a one-month window would miss it.
3. **Own change** = response vs baseline, in %.
4. **Site trend** = the same calculation for **all product pages together** over the same months.
5. **Above trend** = own change minus site trend, in percentage points. This is the headline number.

Search figures are **per day**, because a month can be missing days on the provider's side (see [counting rules](03-counting-rules.md#3-partial-periods-compare-per-day)).

### Why subtract the site trend

Without the site trend, seasonality reads as impact. In the sample, a CRP webinar promoted in September 2025 shows +35% companies browsing CRP pages. But September–October is a busy season, and all product pages together rose +24% over the same window. The CRP-specific effect is **+11 points**: real, perhaps, but small. Compare the GFAP antigen launch in March 2026, with +988% own change against a +22% site trend, or **+966 points**.

### Reading the sample scorecard

| Promotion | Browsing | Downloading | Impressions | Clicks | Page views |
|---|---|---|---|---|---|
| GFAP antigen launch, Mar 2026 | +966 pp | +773 pp | +200 pp | +175 pp | +388 pp |
| Influenza brochure, Jan 2026 | +352 pp | +789 pp | +77 pp | +89 pp | +265 pp |
| HIV-1 p24 application note, Feb 2026 | +156 pp | +173 pp | +6 pp | +6 pp | +131 pp |
| HBsAg antigen launch, Nov 2025 | new | new | new | new | new |
| CRP webinar, Sep 2025 | +11 pp | +17 pp | +1 pp | −9 pp | +7 pp |
| CRP stability data, Apr 2026 | −6 pp | −4 pp | −55 pp | −7 pp | −2 pp |

What it says:

- **New or small product lines respond on every output at once.** Engagement and awareness move together, which makes the effect hard to explain away.
- **Established lines don't respond.** Buyers already find them, so publishing about them changes little. That is a steer on where content effort pays, not a verdict on the content.
- **Engagement can move without search.** The HIV application note moved browsing and downloads strongly, but Google visibility hardly at all. One plausible reading is that the interest arrived through channels other than Google search.
- **"New" means the pages didn't exist before.** There is no baseline to compare against. The dashboard's monthly charts show the level that followed.

## Limits, stated plainly

- **Correlation, not proof.** Trade fairs, the newsletter and sales activity happen in the same weeks. Subtracting the site trend removes what moved *everything*, not what moved one area for another reason.
- **Small bases make big percentages.** GFAP went from about 3 company visits a month to 29. +966 points is true, and so is "26 more companies". The dashboard shows the own counts in the monthly charts; read both.
- **Overlapping promotions blur each other.** Two promotions of the same area within three months share a baseline, so neither can be credited cleanly.
- **A distorted site trend distorts every row.** From May 2026, patient searches inflate site-wide impressions in the sample, which drags "above trend" for impressions down (CRP, April 2026: −55 points). The dashboard flags this.
- **Company-browsing counts add up page-level counts.** A company on two of an area's pages counts twice, so treat it as an index of interest, not a head count (see [product matching](04-product-matching.md)).

## In the dashboard

The **Promotion impact** tab of the demo dashboard shows the scorecard (sortable by any output), then a product-area picker with the five outputs as monthly charts, promotion months marked in orange. It is computed by `impact()` in [`scripts/build_dashboard.py`](../scripts/build_dashboard.py).
