# 1. The framework

> Sample data only: every number in this repository is synthetic. The method is real.

## The question it answers

> **When we promote a product, what do we get back?**

This is the question the head of marketing asks of every launch, product post, application note and brochure. The answer has two parts, measured for the promoted product area:

- **Engagement:** companies browsing the product's pages, and companies downloading its documents.
- **Product awareness:** the product being **seen** in Google (impressions), **chosen** in Google (clicks), and viewed on the website (product-page views).

The [Promotion impact](09-promotion-impact.md) view answers it directly, as a scorecard of every promotion against the site-wide trend. The four layers below are the measurement system that makes that answer possible. Each one also stands on its own, for the monthly report.

## Context, and what it means for measurement

| What's true of this business | What it means for the framework |
|---|---|
| The market changes slowly, and customers stay for years, ordering many times | One new customer is worth many orders, so early signs of a new company's interest matter more than short-term volume |
| Buyers are scientists in R&D teams who choose suppliers on evidence and trust | Documented evaluation (datasheets and application notes downloaded) is the strongest signal before anyone talks to sales |
| Marketing is product-centric: launches, product posts, application notes | The unit of analysis is the product area, not the campaign |
| The headquarters marketing team is small, and so is the budget | Free and existing tools only, AI doing the heavy lifting, and a monthly routine short enough to keep up (see [a lean stack](08-ai-workflow.md#a-lean-stack)) |
| Sales cycles are long, and the commercial team owns the pipeline | Marketing reports interest, not revenue, and hands it to commercial in a form they can read next to their pipeline (see [pipeline connection](11-pipeline-connection.md)) |

## Why a product-heavy company needs a different model

Campaign dashboards answer "how did this campaign perform?". For a company selling a catalogue of hundreds of reagents to R&D teams, that is rarely the question management asks. The questions they do ask are:

- Which product lines are buyers looking at, and is that changing?
- Did announcing a product make any difference to interest in it?
- Do people know the company, or only find individual pages by accident?
- How many real inquiries does marketing generate?

The buyer journey is long and mostly silent. An assay developer may read a datasheet in March, download an application note in May and request a sample in September, without ever filling in a marketing form. So the framework measures **interest in products** at every stage it can be observed. It does not wait for a lead form that may never come.

## The four layers

| Layer | Question | Lead metrics | Sources |
|---|---|---|---|
| **1. Product visibility** | Can buyers find our product pages in search? | Product-page search clicks per day, average position, clicks by product area | Google Search Console |
| **2. Product awareness** | Are target companies studying our products? | Identified companies on product pages, companies downloading documents, interest per product area | Leadfeeder (reverse IP), GA4, Buffer |
| **3. Brand awareness** | Do people know us and look for us by name? | Branded search clicks, visits from AI assistants, LinkedIn reach and followers | Search Console, GA4, Buffer, LinkedIn (manual) |
| **4. Demand (MQL)** | Do they ask us about a specific product? | Product inquiries per company, one per product named | Form and inquiry inboxes (method in progress, not published here) |

An **Overall** tab sits on top for the monthly meeting. It covers LinkedIn, the website, the newsletter and identified companies, at the level a head of marketing presents.

### Why this order

The layers run from **least to most intent**. Visibility is the precondition: a page nobody can find cannot build interest. Product awareness is the most valuable signal this market gives off before a conversation starts. A company that downloads an application note is doing assay-development homework. Brand awareness comes after it, because in a catalogue business people often meet a product before they meet the company. Demand is the layer where marketing hands over to sales.

These layers are not a strict funnel. A company can appear in layer 4 without ever showing up in layers 1 to 3, for example a long-standing customer emailing directly. So the layers are never multiplied into conversion rates.

## Design principles

1. **Ask the catalogue, not the campaign.** Product areas (grouped by analyte, the biomarker an assay measures) are the main unit, and campaigns are context.
2. **Seen is not chosen.** Search impressions measure awareness reach; clicks measure that the right people chose the result. The two are always shown side by side, never one alone.
3. **Every metric declares how it aggregates:** sum, re-derive or never sum. See [counting rules](03-counting-rules.md). This one rule prevents most wrong numbers.
4. **Gaps are shown, never zero-filled.** "Not captured" and "none sent" are different results and look different.
5. **Scopes are stated, not reconciled.** Web analytics, Search Console and reverse-IP data cover different sites, so they are never shown as shares of one total.
6. **Fetching is separate from rendering.** Data is captured once per period into a snapshot, and everything else is rebuilt from the store.
7. **Correlation is called correlation.** The product-focus view shows that interest moved when we published. It does not claim that publishing caused it.

## What deliberately is not here

Some easy, large numbers are left out on purpose: the total of all form submissions, direct traffic, country splits and authority scores. The reasons are in the [decision log](05-decision-log.md).
