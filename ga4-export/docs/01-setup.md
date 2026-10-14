# 1. Setup: access to your GA4 data, once

Done once. You need **Administrator** (or Editor) access to the GA4 property, a Google account that can create a Google Cloud project, and a Windows PC where you can install Python.

If IT has to approve any of these, see [the IT request template](#template-request-to-it) at the bottom.

## Step 1. Find your GA4 property ID

In GA4: **Admin → Property → Property details.** Copy the number labelled **Property ID** (digits only, for example `123456789`).

## Step 2. Create a Google Cloud project and switch on the API

1. Go to **console.cloud.google.com** and sign in.
2. Top bar → project picker → **New project**. Give it a name like `ga4-export`. Create.
3. Search bar → **"Google Analytics Data API"** → open it → **Enable**.

No billing details were needed here. If Google asks for them, stop and check before entering any.

## Step 3. Create a read-only "service account"

A service account is a robot user that the script signs in as.

1. In the Cloud console: **IAM & Admin → Service accounts → Create service account.**
2. Name it, e.g. `ga4-reader`. Skip the optional role steps. Done.
3. Open the new account → **Keys → Add key → Create new key → JSON → Create.** A `.json` file downloads.
4. Copy the service account's **email address**. It ends in `iam.gserviceaccount.com`.

> **The key file works like a password.**
> - Keep it in one place on your PC.
> - Never email it or put it in a shared folder or a repository (this repository's `.gitignore` blocks `.json`, `.xlsx` and `.csv` files in the `ga4-export` folder).
> - Renaming it so the name says "this file is equivalent to a password" is a good habit.

## Step 4. Give the service account read access in GA4

In GA4: **Admin → Property → Property access management → + → Add users.** Paste the service account's email, choose **Viewer**, untick "Notify", and add.

## Step 5. Install Python

1. Download Python from **python.org** and run the installer.
2. **Tick "Add python.exe to PATH"** on the first screen. Missing this is the most common setup problem.
3. Check it: Windows key → type `cmd` → Enter → type `python --version`. You should see something like `Python 3.13.1`.

## Step 6. Clean up GA4's key events (recommended)

GA4 → **Admin → Events / Key events.** Unstar events that are dead or duplicated. Nine were unstarred here. The export no longer depends on the stars (see [lessons](03-lessons.md)), but cleaner key events make every GA4 report easier to read.

## If something goes wrong

| Message | Usually means |
|---|---|
| `python is not recognized` | Python isn't on the PATH: reinstall with the PATH box ticked |
| `403` / `PERMISSION_DENIED` | The service account isn't a Viewer on the property yet (Step 4), or the API isn't enabled (Step 2) |
| `key file not found` | The path in the script's CONFIG is wrong. Use **Copy as path** instead of typing it |
| `A required package is missing` | Run `pip install -r requirements.txt` in the script's folder |

## Template: request to IT

> Subject: Read-only Google Analytics API access for the monthly marketing report
>
> I'd like to automate the monthly Google Analytics export, which I currently do by hand. It needs:
> 1. Python installed on my PC, from python.org.
> 2. A Google Cloud project with the Google Analytics Data API enabled, which I can create myself.
> 3. A service account with read-only (Viewer) access to our GA4 property.
>
> The script only reads data. It runs on my PC once a month and saves an Excel file to a folder on my drive. The access key stays on my PC only. Is this OK, and is there anything I should do differently to fit our policies?
