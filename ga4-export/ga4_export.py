"""
GA4 monthly export
==================

What this does, in plain English:
  1. Connects to GA4 (your property) using a read-only service account.
  2. Pulls five reports comparing the previous full calendar month against
     the one before it.
  3. Saves everything as one Excel file (one tab per report) plus a CSV
     per report, into your output folder.
  4. Drops a dated copy into an "archive" subfolder so history builds up
     month over month, even though the main file gets overwritten each run.

You should not need to edit anything below except the CONFIG block right
underneath this comment. Everything else runs itself.

First version 18.08.2026, updated 21.08.2026.
MIT License (c) 2026 Valeriya Kushchuk
"""

# ============================================================================
# CONFIG — edit these three lines, then leave the rest of the file alone.
# ============================================================================

# Your GA4 numeric Property ID (confirmed from Admin > Property details).
PROPERTY_ID = "123456789"

# The FULL path to your service account key file, including the filename
# and the .json ending.
#
# To get this exactly right (spaces and all), don't retype it by hand:
#   1. Open File Explorer, go to the folder with the key file.
#   2. Right-click the file > "Copy as path".
#   3. Paste it below, between the quotes, replacing everything after r"
#      Keep the r in front of the quote — it stops Windows backslashes
#      from being misread.
KEY_FILE_PATH = r"C:\Users\you\ga4-export\your-key-file.json"

# Where the Excel file, CSVs, and archive folder should be saved.
# This folder (and an "archive" subfolder inside it) will be created
# automatically if they don't exist yet.
OUTPUT_FOLDER = r"C:\Users\you\Documents\GA4 exports"

# ============================================================================
# Nothing below this line needs editing.
# ============================================================================

import os
import sys
from datetime import date, timedelta
from pathlib import Path

try:
    import pandas as pd
    from google.oauth2 import service_account
    from google.analytics.data_v1beta import BetaAnalyticsDataClient
    from google.analytics.data_v1beta.types import (
        DateRange,
        Dimension,
        Metric,
        RunReportRequest,
    )
except ImportError as e:
    print("A required package is missing:", e)
    print("Run this in Command Prompt, then try again:")
    print("    pip install google-analytics-data pandas openpyxl")
    sys.exit(1)


# ----------------------------------------------------------------------------
# Date range calculation — previous full calendar month vs. the one before it
# ----------------------------------------------------------------------------

def month_bounds(any_day_in_month):
    """Return (first_day, last_day) of the calendar month containing any_day_in_month."""
    first_day = any_day_in_month.replace(day=1)
    if first_day.month == 12:
        next_month_first = first_day.replace(year=first_day.year + 1, month=1)
    else:
        next_month_first = first_day.replace(month=first_day.month + 1)
    last_day = next_month_first - timedelta(days=1)
    return first_day, last_day


today = date.today()
this_month_first = today.replace(day=1)
current_end = this_month_first - timedelta(days=1)          # last day of previous month
current_start, current_end = month_bounds(current_end)
prior_end = current_start - timedelta(days=1)                # last day of the month before that
prior_start, prior_end = month_bounds(prior_end)

CURRENT_LABEL = current_start.strftime("%Y-%m")
PRIOR_LABEL = prior_start.strftime("%Y-%m")

print(f"Current period : {current_start} to {current_end}  ({CURRENT_LABEL})")
print(f"Prior period   : {prior_start} to {prior_end}  ({PRIOR_LABEL})")


# ----------------------------------------------------------------------------
# GA4 connection
# ----------------------------------------------------------------------------

def get_client():
    if not os.path.exists(KEY_FILE_PATH):
        print(f"ERROR: key file not found at:\n  {KEY_FILE_PATH}")
        print("Check CONFIG at the top of this file — the path or filename is likely wrong.")
        sys.exit(1)
    credentials = service_account.Credentials.from_service_account_file(KEY_FILE_PATH)
    return BetaAnalyticsDataClient(credentials=credentials)


client = get_client()

# GA4 renamed the "conversions" metric to "keyEvents". Depending on the
# property's state, one or the other is the working name. Work out which
# one this property accepts, once, and reuse it everywhere below.
def resolve_key_event_metric_name():
    for candidate in ("keyEvents", "conversions"):
        try:
            client.run_report(RunReportRequest(
                property=f"properties/{PROPERTY_ID}",
                dimensions=[Dimension(name="date")],
                metrics=[Metric(name=candidate)],
                date_ranges=[DateRange(start_date=str(current_start), end_date=str(current_start))],
            ))
            return candidate
        except Exception:
            continue
    print("ERROR: neither 'keyEvents' nor 'conversions' worked as a metric name.")
    print("This usually means the service account doesn't have Viewer access yet,")
    print("or the API isn't enabled. See docs/01-setup.md (If something goes wrong).")
    sys.exit(1)


KEY_EVENT_METRIC = resolve_key_event_metric_name()
print(f"Using '{KEY_EVENT_METRIC}' as the key events metric for this property.")


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------

def run_report(dimension_names, metric_names, start_date, end_date):
    """Run one GA4 report for one date range, return a pandas DataFrame."""
    request = RunReportRequest(
        property=f"properties/{PROPERTY_ID}",
        dimensions=[Dimension(name=d) for d in dimension_names],
        metrics=[Metric(name=m) for m in metric_names],
        date_ranges=[DateRange(start_date=str(start_date), end_date=str(end_date))],
        limit=100000,
    )
    response = client.run_report(request)

    rows = []
    for row in response.rows:
        record = {}
        for i, dim_name in enumerate(dimension_names):
            record[dim_name] = row.dimension_values[i].value
        for i, metric_name in enumerate(metric_names):
            value = row.metric_values[i].value
            try:
                value = float(value)
                if value.is_integer():
                    value = int(value)
            except ValueError:
                pass
            record[metric_name] = value
        rows.append(record)

    columns = list(dimension_names) + list(metric_names)
    return pd.DataFrame(rows, columns=columns)


def compare_periods(dimension_names, metric_names):
    """Run the same report for both periods and merge into one comparison table."""
    current_df = run_report(dimension_names, metric_names, current_start, current_end)
    prior_df = run_report(dimension_names, metric_names, prior_start, prior_end)

    merged = pd.merge(
        current_df, prior_df,
        on=dimension_names, how="outer",
        suffixes=(f" ({CURRENT_LABEL})", f" ({PRIOR_LABEL})"),
    )

    for m in metric_names:
        cur_col = f"{m} ({CURRENT_LABEL})"
        pri_col = f"{m} ({PRIOR_LABEL})"
        merged[cur_col] = merged[cur_col].fillna(0)
        merged[pri_col] = merged[pri_col].fillna(0)

        change_col = f"{m} change"
        pct_col = f"{m} % change"
        merged[change_col] = merged[cur_col] - merged[pri_col]
        merged[pct_col] = merged.apply(
            lambda r: (r[change_col] / r[pri_col] * 100) if r[pri_col] else None,
            axis=1,
        )

    # Sort by the current period's first metric, largest first
    sort_col = f"{metric_names[0]} ({CURRENT_LABEL})"
    merged = merged.sort_values(sort_col, ascending=False).reset_index(drop=True)
    return merged


# ----------------------------------------------------------------------------
# Report 1 — Traffic overview by date (a running trend, not a comparison)
# ----------------------------------------------------------------------------

print("Pulling: Traffic overview...")
traffic_metrics = [
    "sessions", "totalUsers", "newUsers", "engagedSessions",
    "engagementRate", "averageSessionDuration", KEY_EVENT_METRIC,
]
traffic_current = run_report(["date"], traffic_metrics, current_start, current_end)
traffic_current["Period"] = CURRENT_LABEL
traffic_prior = run_report(["date"], traffic_metrics, prior_start, prior_end)
traffic_prior["Period"] = PRIOR_LABEL
traffic_overview = pd.concat([traffic_prior, traffic_current], ignore_index=True)
traffic_overview["date"] = pd.to_datetime(traffic_overview["date"], format="%Y%m%d")
traffic_overview = traffic_overview.sort_values("date").reset_index(drop=True)
traffic_overview = traffic_overview[["date", "Period"] + traffic_metrics]

# ----------------------------------------------------------------------------
# Report 2 — Acquisition (channel + source/medium)
# ----------------------------------------------------------------------------

print("Pulling: Acquisition...")
acquisition = compare_periods(
    ["sessionDefaultChannelGroup", "sessionSourceMedium"],
    ["sessions", "totalUsers", "newUsers", "engagementRate",
     "averageSessionDuration", KEY_EVENT_METRIC],
)

# ----------------------------------------------------------------------------
# Report 3 — Landing pages & content
# ----------------------------------------------------------------------------

print("Pulling: Landing pages...")
landing_pages = compare_periods(
    ["landingPage"],
    ["sessions", "totalUsers", "engagementRate",
     "averageSessionDuration", "bounceRate", KEY_EVENT_METRIC],
)

# ----------------------------------------------------------------------------
# Report 4 — Events & conversions (ALL events, with key-event counts alongside)
# ----------------------------------------------------------------------------
# Changed 21.08.2026: this used to keep only rows that were currently marked as
# key events in GA4. That silently dropped file_download, form_submit and
# form_start — file_download is the headline lead signal in the monthly report,
# so losing it made the export unusable for that purpose. We now keep every
# event and still carry the key-event count as its own column, so nothing is
# lost and the report no longer depends on which events happen to be starred.
# ----------------------------------------------------------------------------

print("Pulling: Events & conversions...")
events_conversions = compare_periods(
    ["eventName", "sessionDefaultChannelGroup"],
    ["eventCount", KEY_EVENT_METRIC],
)

if events_conversions.empty:
    print("NOTE: no event rows returned. That would be unusual — check the property ID.")

# ----------------------------------------------------------------------------
# Report 5 — Pages and screens (all page views, not just landing pages)
# ----------------------------------------------------------------------------
# Added 21.08.2026. "Landing pages" only counts sessions that STARTED on a page.
# The monthly report needs total views per page — that is what tells us how the
# news section performed, which the landing-pages report cannot answer.
# ----------------------------------------------------------------------------

print("Pulling: Pages and screens...")
pages_and_screens = compare_periods(
    ["pagePath"],
    ["screenPageViews", "totalUsers", "userEngagementDuration", KEY_EVENT_METRIC],
)

# ----------------------------------------------------------------------------
# Save everything
# ----------------------------------------------------------------------------

output_folder = Path(OUTPUT_FOLDER)
archive_folder = output_folder / "archive"
output_folder.mkdir(parents=True, exist_ok=True)
archive_folder.mkdir(parents=True, exist_ok=True)

main_xlsx = output_folder / "GA4_Export.xlsx"
archive_xlsx = archive_folder / f"GA4_Export_{CURRENT_LABEL}.xlsx"

sheets = {
    "Traffic overview": traffic_overview,
    "Acquisition": acquisition,
    "Landing pages": landing_pages,
    "Events & conversions": events_conversions,
    "Pages and screens": pages_and_screens,
}

for target in (main_xlsx, archive_xlsx):
    with pd.ExcelWriter(target, engine="openpyxl") as writer:
        for sheet_name, df in sheets.items():
            df.to_excel(writer, sheet_name=sheet_name, index=False)

csv_names = {
    "Traffic overview": "GA4_Export_traffic_overview.csv",
    "Acquisition": "GA4_Export_acquisition.csv",
    "Landing pages": "GA4_Export_landing_pages.csv",
    "Events & conversions": "GA4_Export_events_conversions.csv",
    "Pages and screens": "GA4_Export_pages_and_screens.csv",
}
for sheet_name, df in sheets.items():
    df.to_csv(output_folder / csv_names[sheet_name], index=False)

print()
print("Done.")
print(f"Excel file (overwritten each run): {main_xlsx}")
print(f"Archived copy for this month:      {archive_xlsx}")
print(f"CSVs saved in:                     {output_folder}")
