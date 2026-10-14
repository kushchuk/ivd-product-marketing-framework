# 11. Connecting promotion impact to the pipeline

> **Status: draft.** The first part describes how the dashboard is used today. The second is a planned design that is **not built**. No pipeline or CRM data appears in this repository.

## Why it matters

In this market a customer, once won, typically stays for years and orders many times. That makes the commercial question behind every promotion "did it bring the right companies closer to us?", not "did it produce clicks?". Marketing can show interest; sales owns the pipeline. Connecting the two is where promotion impact becomes a commercial conversation.

## Today: read side by side

- The **head of marketing** uses the [Promotion impact](09-promotion-impact.md) view to see which product promotions moved engagement and awareness, and in which product areas.
- The dashboard is shown in the **monthly management meeting**, where commercial leaders see it next to their own view of the pipeline. For example: interest in a newly launched antigen rose sharply, so are there conversations about it?
- The link between the two is made by people, in the meeting. It is quick and needs no data integration, but it depends on someone noticing the connection.

## Planned: match engaged companies to the CRM

The idea is to take the companies that engaged with a promoted product area, and show which of them are already in the pipeline and which are new.

```
promotion (product area, month)
   → companies that browsed or downloaded in that area, in the promotion window   [reverse-IP data]
   → matched to CRM accounts by company domain                                      [CRM export]
   → for each company: existing customer · open opportunity · new product inquiry (MQL) · not in CRM
```

### What the view would show, per promotion

| Engaged companies | Of which existing customers | With an open opportunity | With a new product inquiry within 90 days | Not yet in CRM |
|---|---|---|---|---|
| a count | a count | a count | a count ([MQL method](07-mql-method.md)) | a count, a prospect list for sales |

The "not yet in CRM" group is the most useful output for a small team. It is a short, evidence-based list of organisations studying a product, handed to sales with context: which product, which documents, when.

### Design rules, decided in advance

- **Company level only.** Reverse-IP data identifies organisations, not people, and the match stays at that level.
- **Internal only.** The matched view lives with the commercial team and is never published.
- **The CRM is not complete.** If sales logs mainly the deals it pursues, the CRM undercounts early conversations. "Not in CRM" means "not logged", not "no contact".
- **Reverse-IP coverage is partial.** Many visits stay unidentified, so counts are a floor, not a total.
- **Correlation, still.** A company that engaged and later appears as an opportunity was not necessarily brought by the promotion. Report the overlap, never claim the deal.
- **Long horizons.** With sales cycles measured in quarters, the match is re-run over a rolling year, not judged on the promotion month.

### Open questions before building

- [ ] Which CRM export, and which fields identify an account reliably (domain, VAT ID, name)?
- [ ] Who owns the matched list on the commercial side, and how often do they want it?
- [ ] Is "new product inquiry" counted from the MQL inboxes (see the [MQL method](07-mql-method.md)) once that layer has data?
