# 8. The AI workflow

> Sample data only.

The monthly report runs as a collaboration between a marketer and an AI agent: Claude (Anthropic), working in Cowork with connectors to the marketing tools. This page describes who does what, and the guardrails that make the output trustworthy.

## Division of roles

| | Marketer (me) | Claude |
|---|---|---|
| **Framework** | Defined the layers, the questions, the metrics and every counting rule | Proposed options and pointed out where a metric would mislead |
| **Decisions** | Decided what is and isn't reported (see the [decision log](05-decision-log.md)) | Records decisions in the skill so they aren't re-argued every month |
| **Build** | Reviewed every deliverable | Wrote the scripts, the dashboard and the report templates |
| **Monthly run** | Supplies what no tool can (follower counts, exports without a connector, the month's context) and signs off | Fetches through connectors, builds the snapshot, runs checks, rebuilds the dashboard, drafts the report |
| **Audit** | Spot-checks against the source tools | Recomputes every figure independently and compares it with the rendered page |

## The monthly loop

```
1. Capture        connectors + manual inputs  → one snapshot JSON for the month
2. Check          gaps recorded, scopes stated, sanity checks on each block
3. Aggregate      quarters built from months; distinct counts re-pulled, never summed
4. Render         dashboard rebuilt from the whole store; report and deck drafted
5. Audit          independent recompute vs rendered tiles; human sign-off
```

Fetching is separate from rendering. A month is captured once, and every later view (a quarter, year-on-year, a new chart) is rebuilt from the store without re-fetching.

### What comes from where

| Data | How it arrives |
|---|---|
| GA4 and Search Console | A small database (Lovable + Supabase) syncs both APIs daily; Claude reads it with SELECT-only queries. A scheduled GA4 export script is the backup. See [search data platform](10-search-data-platform.md). |
| LinkedIn posts and metrics | Buffer connector (per-post listing with metrics, since aggregate endpoints are capped on the free plan) |
| Identified companies | Leadfeeder connector; raw visit pages saved, then aggregated by script |
| Newsletter | Export from the email platform (no connector), parsed by `detect_resends.py` |
| LinkedIn followers | **Manual.** No connector exposes company-page followers |
| Context (launches, fairs, campaigns) | Drafted by Claude from post text and newsletter subjects; I add only what's missing |

## A lean stack

The headquarters marketing team is small and its tool budget is limited, so the system was built **only from free tools and subscriptions the company already had**. Nothing was bought for it.

| Tool | Used for | Cost tier |
|---|---|---|
| Google Analytics 4 | Website sessions, page views, downloads | Free |
| Google Search Console | Google impressions, clicks, position | Free |
| LinkedIn company page | Followers (captured by hand each month) | Free |
| Buffer | LinkedIn post metrics | Free plan (aggregate reports capped at 31 days; per-post data works for any range) |
| Semrush | One-off SEO snapshot for context | Free account (API quota runs out; not used for reporting) |
| Leadfeeder | Identifying the companies behind visits | Already in place |
| Odoo | Newsletter sends and exports | Already in place |
| Claude (Cowork) | Analysis, scripts, dashboard, monthly runs, audits | Already in place |
| Lovable (with its managed Postgres) | The daily-synced search database and app | Already in place; history fitted within the included storage |
| Python, HTML | Scripts and the dashboard | Free, no packages needed |

### How the AI tools were used

- **Claude as analyst and builder.** Claude works in Cowork with **connectors** (MCP) to Buffer, Leadfeeder and Lovable, and with read and write access to the marketing folder on my computer. It pulls data, writes and runs the scripts, builds the dashboard and audits the numbers. The agreed counting rules live in a **skill**, so every monthly run starts from the same rules.
- **Lovable as the app builder.** The search database and its app were built by Lovable's AI builder. Each change started as a written plan I reviewed and approved; some of those plans were drafted and checked with Claude through the Lovable connector. Claude reads the database with SELECT queries only.
- **The human part is deliberate.** Follower counts, the newsletter export, the month's context and the final sign-off stay with me (see [guardrails](#guardrails)).

What this replaced: no BI-tool licence, no agency and no separate data warehouse. The work runs on tools the team already pays for, at the scale a small team can maintain.

### Estimated external effort avoided

A rough estimate of what a freelance developer or analyst would need for the same scope, including requirements, build and testing. It excludes maintenance and the marketer's own time. **These are estimates, not quotes.**

| Component | Estimate (hours) |
|---|---|
| Search data platform: 5 API integrations, database with row-level security, daily sync and backfill, drill-down app | 110–210 |
| Reporting pipeline and dashboard: scripts, snapshot store, product matching, templates, two audits | 80–160 |
| GA4 export script with scheduling and guides | 12–24 |
| Reverse-IP tool audit and utilisation plan | 16–32 |
| **Total** | **≈220–420** (≈6–11 work-weeks) |

The monthly run itself now takes the marketer under an hour.

## Guardrails

These are the rules that turned "the AI made a dashboard" into "the numbers can be presented to management".

1. **Conventions live in the skill, not in the conversation.** Every counting rule and reporting decision is written into the skill's reference file. A new session starts from the agreed rules instead of re-deriving them, and the same mistake can't be made twice.
2. **Never hand-type a ranked table.** Computed figures are reliably right; hand-copied rankings are where errors creep in, and proofreading can't catch them. Every table is generated from data in code.
3. **Independent audit after every structural change.** The figures are recomputed from the source (for example, SQL against the sync database) and compared with what the rendered dashboard actually shows, tile by tile. Fixes are followed by a second full audit.
4. **No silent automation.** A fully scheduled fetch was tried once and produced nothing, with no error, and it was impossible to tell whether the connectors or the device had failed. A job that silently does nothing is worse than no job. Fetching stays human-triggered. A reminder fires monthly, and the human is needed anyway for followers and context.
5. **Read-only by default.** The agent queries the analytics database with SELECT only. Changes to the sync app go through its own builder, planned first.
6. **Gaps are recorded, not papered over.** Every snapshot has a `gaps` list, and the dashboard shows it. "Not captured" and "zero" never look the same.
7. **Verify connector limits once and write them down.** For example: LinkedIn connectors lack company-page scopes, and some analytics connectors are send-only. Once verified, these are recorded so nobody burns time re-testing them.

## Files

- [`ai-workflow/SKILL.md`](../ai-workflow/SKILL.md): the agent skill, generalised (company-specific paths and IDs removed)
- [`ai-workflow/monthly-runbook.md`](../ai-workflow/monthly-runbook.md): the human checklist for the monthly run
