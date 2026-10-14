# 2. Run it, check it, schedule it

## Fill in three lines

Open `ga4_export.py` in Notepad (right-click → **Open with → Notepad**). At the top is a **CONFIG** block:

1. `PROPERTY_ID`: your property ID from Step 1 of the setup.
2. `KEY_FILE_PATH`: **don't type this.** In File Explorer, right-click the key file → **Copy as path**, then paste it between the quotes. Keep the `r"` in front: it stops Windows backslashes from being misread.
3. `OUTPUT_FOLDER`: where the Excel file and the archive should go. It is created automatically.

Save with **Ctrl+S**.

> **Check the file name.** Windows hides file extensions by default, so a file saved as `ga4_export.py` can quietly become `ga4_export.py.py`. In File Explorer, turn on **View → File name extensions** and make sure the name is exactly `ga4_export.py`. A scheduled task looking for the right name will otherwise fail without telling you.

## Install the packages and run it once

Open Command Prompt, go to the script's folder and run:

```
cd "C:\Users\you\ga4-export"
pip install -r requirements.txt
python ga4_export.py
```

**What success looks like:**

```
Current period : 2026-07-01 to 2026-07-31  (2026-07)
Prior period   : 2026-06-01 to 2026-06-30  (2026-06)
Using 'keyEvents' as the key events metric for this property.
Pulling: Traffic overview...
Pulling: Acquisition...
Pulling: Landing pages...
Pulling: Events & conversions...
Pulling: Pages and screens...

Done.
```

It always reports on the **previous full month**, compared with the month before. A run in August reports July. That's intended.

**Output:**
- `GA4_Export.xlsx`, with five tabs, overwritten each run;
- a dated copy in `archive\`, so history builds up month by month;
- one CSV per tab.

## Don't trust it yet: check it against GA4 once

Before scheduling, pick two or three rows (your top channel, your top landing page, one event) and look up the same month in the GA4 interface. They should match. Debugging one month now is much easier than finding a problem after six unattended months.

## Schedule it: Windows Task Scheduler, monthly on the 1st

1. Windows key → **Task Scheduler** → **Create Basic Task**.
2. Name: `GA4 Monthly Export`. Trigger: **Monthly**, all months, day **1**.
3. Action: **Start a program.**
   - Program/script: `python` (or the full path that `where python` prints).
   - Add arguments: `ga4_export.py`.
   - **Start in:** the script's folder. This one matters; without it the script can't find itself.
4. Finish. Then right-click the task → **Properties**:
   - **Settings** tab → tick **"Run task as soon as possible after a scheduled start is missed."** If the laptop is off on the 1st, it runs when you next switch it on, instead of skipping the month.
   - **General** tab → "Run only when user is logged on" is the simple choice. "Run whether user is logged on or not" needs your Windows password stored in Task Scheduler.

**If you move the script's folder,** update "Start in". A moved folder made one monthly run fail silently here.
