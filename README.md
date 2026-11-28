# Product-marketing measurement for IVD

**When we promote a product, what do we get back?**

This repository is a framework and a live dashboard that answer that question for a company whose marketing is about its product catalog and portfolio, not about campaigns.

> **All data in this repository is synthetic or anonymized.** Company names, domains, catalog numbers and figures are fictional. The method reflects real in-house work at an in-vitro diagnostics (IVD) company; the numbers do not.

**[Open the live demo dashboard →](https://kushchuk.github.io/ivd-product-marketing-framework/dashboard/)**

![When we promote a product, what do we get back?](assets/question.svg)

---

## Context

- **A small marketing team with a limited budget.** The headquarters marketing team is small, and so is the tool budget. Everything here runs on free tools and subscriptions the company already had. No new tool was bought for this work.
- **A slow, loyal market.** In-vitro diagnostics raw materials doesn't change fast. A customer won is usually kept for years and places many orders over that time, so one new customer is worth far more than one order.
- **Trust decides.** The buyers are scientists in R&D teams at diagnostic manufacturers. They choose suppliers on evidence: datasheets, application notes, performance data, people they know. Marketing earns that trust product by product.
- **So marketing is product-centric.** Promotions are launches, product posts, application notes and brochures. The useful measure is what each one does for its product, not campaign clicks.

## The question, and why it's hard

A head of marketing at an IVD raw-materials supplier asks one thing of every launch, post and brochure: **what did it produce?** Two kinds of output count:

- **Engagement:** did companies start studying the product, by browsing its product pages and downloading its datasheets and application notes?
- **Product awareness:** did the product become more visible? Was it **seen** in Google (impressions), **chosen** in Google (clicks) and viewed on the website?

Answering that is harder than it sounds:

- **Buyers rarely fill in forms.** They read datasheets, download application notes and compare products for months before anyone asks for a quote, so "leads" don't show the effect. Some do fill in a form when they are ready, but many prefer to email sales directly, and those emails are not tracked in the CRM yet.
- **The catalog is the content.** Hundreds of antibodies and antigens, grouped by analyte (the biomarker an assay measures). The effect has to be measured per product area, not for the site as a whole.
- **The data sits in five tools with different scopes:**
  - web analytics (GA4);
  - Google Search Console, which shows how pages perform in Google search;
  - Leadfeeder, which names the companies behind website visits;
  - LinkedIn;
  - the CRM, which sends the newsletter.

  Added together naively, they produce plausible numbers that are wrong.
- **Seasonality fakes impact.** A post published before a busy month always looks like it worked. Every output is therefore compared with the **site-wide trend** over the same months.

## Reading a promotion: the Promotion impact scorecard

The real dashboard is an evergreen set of views: an Overall tab and one tab per measurement layer (see [the framework underneath](#the-framework-underneath)). A launch or a product post is one of the things you can read from it, not its only subject. The scorecard below is the method I designed for reading promotions against those numbers. Here it is built and demonstrated on sample data, as a **Promotion impact** tab of the demo dashboard. It has not been run on the real data yet.

![Promotion scorecard, sample data](assets/promotion-impact.png)

Each row is one promotion: a product launch, a brochure, an application note (a how-to document for using a product). Each column is one thing it could change for that product's group of related products, shown as its change **above the trend of the whole site**, so a busy season doesn't pass as impact. In the sample data, three patterns show:

- **A new or small product line responds strongly.** After a launch, browsing, downloads, Google visibility and page views rise together, by hundreds of percentage points.
- **An established product line barely moves.** Buyers already find it, so publishing about it stays within about 20 points of the site trend.
- **Timing is loose.** Interest in one application note peaked a month after it was published, so the method looks at the month of publication and the month after.

This is evidence, not proof: correlation over a handful of months. The method and its limits are in [docs/09-promotion-impact.md](docs/09-promotion-impact.md).

## Impact

- **A monthly report with a story.** The company already had a monthly report, but it was compiled by hand the same way every month and showed plain counts, such as LinkedIn impressions and website visitors, with little on how a launch or promotion had gone. There were no dashboards and no AI in it. Now the data is fetched automatically, the report takes under an hour a month, and it is read by the head of marketing and shown at the quarterly all-hands meeting.
- **One place to see how products are doing.** For each product area (influenza, troponin and so on): which pages companies browse and download from, how the area shows up in Google, how the website and LinkedIn perform, month by month, with switches to quarterly and yearly views. The product area is found automatically from the page URLs and the content of the LinkedIn posts. It does not split a product area into sub-products, and does not roll areas up into disease groups. Before, answering that meant combining exports from several tools by hand.
- **Next step, drafted and not built: read next to the pipeline.** Matching the companies that engaged after a promotion to CRM accounts and open opportunities: [docs/11-pipeline-connection.md](docs/11-pipeline-connection.md).
- **Built lean.** Free tools, existing subscriptions and AI instead of a BI team or an agency. Claude, with MCP connectors to the data sources, does the data work, and Lovable's app builder makes the dashboards behind the quarterly marketing performance reports. A few hundred hours of external developer and analyst work were done in-house this way (a rough estimate, broken down in the AI workflow doc). The stack and what each tool costs (by tier) are in [docs/08-ai-workflow.md](docs/08-ai-workflow.md#a-lean-stack).

## The framework underneath

![Four measurement layers](assets/framework.svg)

The promotion question draws on four measurement layers, each with its own dashboard tab: product visibility, product awareness, brand awareness and demand. See [docs/01-framework.md](docs/01-framework.md). A daily-synced search database feeds the visibility and awareness layers; [docs/10-search-data-platform.md](docs/10-search-data-platform.md) describes it.

## What's inside

| | |
|---|---|
| [Framework](docs/01-framework.md) | The question, the two outputs and the four layers |
| [Metric catalog](docs/02-metric-catalogue.md) | Every metric: definition, source and how it may be aggregated |
| [Counting rules](docs/03-counting-rules.md) | Sum vs re-derive vs never-sum, email resends, partial periods |
| [Product matching](docs/04-product-matching.md) | How content is linked to product pages automatically |
| [Decision log](docs/05-decision-log.md) | What is deliberately *not* measured, and why |
| [Data-quality pitfalls](docs/06-data-quality-pitfalls.md) | A checklist for any B2B setup |
| [AI workflow](docs/08-ai-workflow.md) | How the monthly run works with an AI agent, and where a human stays in the loop |
| [Promotion impact](docs/09-promotion-impact.md) | The scorecard method: windows, the site-trend control, and its limits |
| [Search data platform](docs/10-search-data-platform.md) | The daily-synced database behind the search and awareness layers |
| [Pipeline connection](docs/11-pipeline-connection.md) | Draft: how promotion impact is read against the sales pipeline today, and the planned CRM match |
| [`dashboard/`](dashboard/) | Source of the demo dashboard: one self-contained HTML file, no dependencies (view it via the live demo link above) |
| [`scripts/`](scripts/) | Sample-data generator, aggregation, product matching, resend detection, dashboard builder |
| [`ai-workflow/`](ai-workflow/) | The agent skill and the monthly runbook, generalized |
| [`ga4-export/`](ga4-export/) | A scheduled monthly GA4 export for non-developers: one Python script, setup guides for someone who has never used the command line, and an IT-request template. It was the first data route and is now the backup to the daily sync |

## How it was built

**Roles.** I designed the question's framing, the framework, the metric definitions, the counting rules and every decision about what to measure and what to leave out. Claude (Anthropic) implemented the scripts and the dashboard under my direction. The search data platform was built in Lovable by its AI builder, following plans I approved. Claude also runs the monthly data checks, which I review before anything is reported.

**Architecture.** A database (built with Lovable on Supabase) syncs Search Console, GA4, LinkedIn posts and identified visits every day. Each month is captured once into a snapshot file. The dashboard, quarterly views and year-on-year comparisons are all rebuilt from those files, so nothing has to be fetched again to add a chart or compare periods.

**In use.** The real version produces the monthly marketing update and the quarterly marketing performance report for the head of marketing, and is shown at the quarterly all-hands meeting.

## Run it yourself

Requires Python 3.9+, with no packages to install. On Mac or Linux type `python3`; on Windows, `python`.

```bash
python3 scripts/generate_sample_data.py              # writes data/sample/*.json
python3 scripts/build_dashboard.py data/sample dashboard/index.html
```

Then open `dashboard/index.html` in a browser.

The GA4 export in [`ga4-export/`](ga4-export/) needs your own GA4 property and a read-only service-account key; its guides walk through the setup.

## Tools modelled

`Google Analytics 4` · `Google Search Console` · `Leadfeeder` · `Buffer` · `LinkedIn` · `CRM email marketing` · `Lovable + Supabase` (daily search and analytics sync) · `Claude` (skills, MCP connectors)

---

*Synthetic sample data throughout. Code is MIT-licensed; see [LICENSE](LICENSE).*
