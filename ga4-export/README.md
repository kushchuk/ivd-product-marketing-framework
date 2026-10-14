# GA4 monthly export for non-developers

**How does a marketer who isn't a developer get Google Analytics 4 data out automatically every month, without a paid connector and without IT doing it for them?**

One Python script, a free Google API and Windows Task Scheduler. On the 1st of each month it saves last month's GA4 data, compared with the month before, as an Excel file with five tabs, plus a dated archive copy. The guides are written for someone who has never used the command line.

*Part of [ivd-product-marketing-framework](../README.md): the backup route for the GA4 data the framework uses.*

> **The script is the version used in real monthly reporting since August 2026,** with the property ID and file paths replaced by placeholders. It needs your own GA4 property and a service-account key to run (see the setup guide).

## What you get each month

| Tab | What it answers |
|---|---|
| **Traffic overview** | Sessions, users, new users, engaged sessions, engagement rate, duration and key events, day by day for both months |
| **Acquisition** | Channel and source/medium, this month vs last, with change and % change |
| **Landing pages** | Where sessions started |
| **Events & conversions** | **Every** event by channel, with its key-event count alongside |
| **Pages and screens** | Total views per page, whatever page people arrived on |

## The guides

| | |
|---|---|
| [1. Setup](docs/01-setup.md) | GA4 property ID, a Google Cloud project, a read-only service account, Python, done once. Includes a request-to-IT template |
| [2. Run and schedule](docs/02-run-and-schedule.md) | Fill in three lines, run once, **check against the GA4 interface**, then schedule for the 1st of each month |
| [3. Lessons](docs/03-lessons.md) | Seven silent gaps: a key-event filter that dropped the main lead signal, landing pages vs page views, a renamed metric, a moved folder, a `.py.py` file name, bot traffic, and why one manual check matters |

## In use

- **Live since August 2026,** replacing the manual GA4 export (one month was missed when the folder moved; see lessons).
- **A v2 patch fixed two silent gaps** found while building the monthly report: document downloads missing from the events tab, and no page-view data.
- **The GA4 property was cleaned up along the way:** nine dead or duplicate key events were unstarred.
- **Now the backup route.** Since late September 2026, a data platform with a daily GA4 sync ([search data platform](../docs/10-search-data-platform.md)) is the primary source for reporting; this export is the fallback if that sync fails.

## How it was built

**My part:**
- set up the Google Cloud project, the service account and GA4 access by following the guides;
- ran the IT request;
- set up Task Scheduler;
- checked the numbers against the GA4 interface;
- unstarred the dead key events.

**Claude's part (Anthropic), under my direction:**
- wrote the script, the setup and run guides, and the IT request;
- wrote the v2 patch after reading a real export and finding the two gaps.

**IT** helped with access.

---
Part of ivd-product-marketing-framework · MIT License · © 2026 Valeriya Kushchuk
