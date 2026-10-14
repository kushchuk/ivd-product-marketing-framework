# 5. Decision log: what is deliberately not measured

> Sample data only.

Leaving a metric out is a decision. Each row below was a conscious choice, usually made after the metric had been tried and had misled someone.

| Not reported | Why | Reported instead |
|---|---|---|
| **All form submissions as a lead KPI** | GA4's `form_submit` bundles newsletter sign-ups, site search, logins and registration with genuine inquiries. It is the biggest number available, which is exactly why it gets quoted, and it means nothing. | Document downloads (`file_download`) as the lead signal; real inquiries in the [MQL layer](07-mql-method.md) |
| **Unaudited low-volume conversion events** | A conversion event nobody has audited can undercount badly and quietly. Audit it before it becomes a management number. | Downloads, and inquiries counted from the inboxes |
| **Direct traffic as a brand metric** | Bots inflate it. In the sample, about 2,000 extra low-engagement sessions appear in Nov–Dec 2025. It cannot be read as people typing the address. | Branded search clicks, AI-assistant visits |
| **Third-party authority or visibility scores** | No consistent monthly series, a single-country database, and they measure links, not awareness. | Branded search, identified companies |
| **Country breakdown** | For a company selling globally to a few hundred specialist buyers, the split is not informative. | Identified companies (who, not where) |
| **Per-campaign newsletter league tables** | Management asked how the newsletter is performing, not which subject line won. A league table invites over-reading single sends. | Period rates (all sends and initial sends), plus the send list in the dashboard for whoever needs it |
| **Reactions as the LinkedIn headline** | Reactions favour easy-to-like posts (people news, seasonal greetings). A product launch speaks to the few hundred people who could specify it. | Impressions and engagement rate, per post type, in separate charts |
| **"People posts beat product posts" headlines** | True for reactions, irrelevant to commercial value, and it starts an argument the data cannot settle. | Report the post-type ranking neutrally, with context: announcements benefit from a human voice and a named expert |
| **LinkedIn articles judged on quarterly views** | Articles are written for the website first and reused on LinkedIn. Their payoff is long-term discoverability, so a quarter is too short to judge. | An intention of at least one a quarter, and no view target |
| **Search impressions on their own** | Product pages can start ranking for patient searches (for example, someone searching a test name) that never click. Impressions jump while nothing commercial changed. In the sample, TSH and D-dimer from May 2026. | Impressions (**seen**) and clicks (**chosen**) always side by side, with average position |
| **A promotion's raw before/after change** | Seasonality and trade-fair months make any post published before a busy month look effective. | Change **above the site trend** (see [promotion impact](09-promotion-impact.md)) |
| **"Pipeline" language** | Marketing can show that the right organisations are researching and taking documented action. With a sales cycle measured in quarters, it cannot show a closed order. | "Interest" and "evaluation signals" |
| **A caveats slide in the management deck** | Caveats belong where someone will read them carefully. | Metrics-only deck; caveats in the written report; rebuttals in the speaker notes |
