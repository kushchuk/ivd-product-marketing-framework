# 2. Metric catalogue

> Sample data only: every number in this repository is synthetic.

The **Aggregate** column says how a metric combines across months into a quarter:

- **Sum:** counts of things that happened. Three months add up.
- **Re-derive:** rates and averages. Rebuild them from the summed numerator and denominator; never average them.
- **Distinct:** counts of unique entities. These can never be summed; re-pull them over the whole period.
- **Level:** an end-of-period value, such as total followers. Take the last month's value.

## Layer 1: Product visibility

| Metric | Definition | Source | Aggregate | Watch out for |
|---|---|---|---|---|
| Product-page search clicks (**chosen**) | Clicks from Google to pages under `/product/` | Search Console, page rows | Sum (compare **per day** when a period is partial) | Provider-side data gaps |
| Product-page impressions (**seen**) | Times a product page appeared in results: awareness reach | Search Console | Sum (compare **per day** when a period is partial) | Inflated by off-target searches, e.g. patients searching a test name. Always shown next to clicks |
| Click-through rate | Clicks ÷ impressions | Search Console | Re-derive | Falls when off-target impressions rise, even if nothing got worse |
| Average position | Impression-weighted mean rank | Search Console | Re-derive (impression-weighted) | Lower is better; can improve while clicks fall |
| Clicks by product area | Product-page clicks grouped by analyte | Search Console + [analyte table](../config/analytes.json) | Sum | A page can belong to two areas, so rows don't sum |
| Product pages clicked | Distinct pages with ≥1 click | Search Console | Distinct | |

## Layer 2: Product awareness

| Metric | Definition | Source | Aggregate | Watch out for |
|---|---|---|---|---|
| Companies on product pages | Distinct identified companies viewing any product page | Leadfeeder | **Distinct** | Covers all company sites, a wider scope than GA4 |
| Companies downloading | Distinct companies with ≥1 file download | Leadfeeder | **Distinct** | |
| Document downloads | File-download events | Leadfeeder / GA4 `file_download` | Sum | The headline lead signal in this market |
| Companies downloading an area's documents | Distinct companies downloading a product area's datasheets and notes | Leadfeeder | **Distinct** | Feeds the [promotion scorecard](09-promotion-impact.md) |
| Product-page views | Views of `/product/` and product-information pages, excluding the listing page | GA4 | Sum | |
| Interest per product area | Identified companies on each of an area's pages, added across those pages | Leadfeeder + [product matching](04-product-matching.md) | Distinct per page, then added: an **index**, not a head count | A company on two of the area's pages counts twice; rows share pages; correlation only |
| Product posts published | LinkedIn posts typed "Product launch" or "Product / science education" | Buffer | Sum | Quarter files must hold every post, not a top 10 |

## Layer 3: Brand awareness

| Metric | Definition | Source | Aggregate | Watch out for |
|---|---|---|---|---|
| Branded search clicks | Clicks on queries containing the brand name | Search Console, query rows | Sum (per day when partial) | Apply the same row threshold every month |
| Branded share of search clicks | Branded clicks ÷ clicks on queries Google reports | Search Console | Re-derive | Google hides many queries; the denominator is reported queries only |
| Visits from AI assistants | Sessions whose source is a known AI assistant | GA4 | Sum | Count by **source**, because GA4's own AI channel is recent |
| LinkedIn followers gained | New followers in the period | LinkedIn, manual | Sum; Level for the total | Lost for good if not captured that month |
| LinkedIn impressions | Post impressions | Buffer | Sum | Keep accruing after capture; freeze at capture time |
| Identified companies | Distinct companies visiting any company site | Leadfeeder | **Distinct** | |

## Overall tab

| Metric | Definition | Source | Aggregate | Watch out for |
|---|---|---|---|---|
| LinkedIn engagement rate | (reactions + comments + shares) ÷ impressions | Buffer | Re-derive | Don't use the platform's own rate field without checking it |
| Impressions per post | Impressions ÷ posts | Buffer | Re-derive | |
| Sessions, page views | Standard | GA4 | Sum | Bot traffic inflates sessions |
| Website engagement rate | Engaged sessions ÷ sessions | GA4 | Re-derive | |
| Newsletter open / click rate, all sends | Volume-weighted across every send, resends included | Email platform | Re-derive | Show next to initial sends only |
| Newsletter open / click rate, initial sends | Same, excluding resends to non-openers | Email platform | Re-derive | The like-for-like comparison |
| Emails delivered | Delivered emails | Email platform | Sum | |

## Promotion impact (derived)

| Metric | Definition | Source | Aggregate | Watch out for |
|---|---|---|---|---|
| Change above site trend | A product area's change after a promotion (peak of the month and the next, vs the three months before) minus the same change for all product pages | Any of the five outputs | Monthly only | Small bases make big percentages; overlapping promotions share a baseline. See [promotion impact](09-promotion-impact.md) |

## Layer 4: Demand

See the [MQL method](07-mql-method.md). It is defined, but not yet populated with data.
