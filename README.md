Smoke Test Automation for ECS Case Pages

Overview
- Purpose: End-to-end smoke checks for ECS web app areas related to Cases, including Advanced Search, Filters, and navigation between Cases, Claimant Profile, and Case Details.
- Tech: Python + Selenium (Firefox via webdriver_manager). Logging to console for quick triage.
- Notifications: Optional Slack webhook posts a run summary at the end.

What It Checks
- Login: Verifies the user is authenticated and the app shows post-login markers.
- Side-menu Navigation: Dashboard, Cases, Archived Cases, Communication, Settings, Agents, Audit Logs.
- Advanced Search (Cases page):
  - Opens the Advanced Search modal.
  - Selects the “Profile ID” field.
  - Scrapes up to 20 Profile IDs from the current Cases table and enters them as tags.
  - Clicks Search, waits for DataTable to refresh, and verifies the results actually change.
- Filters (Cases page):
  - Status filter: Uses the embedded query builder to select Status equal to <value> and verifies table content changes.
  - Email filter: Selects Email contains <value>. Value is auto-detected from the table (or can be set in config). If none is found, the email check is skipped without failing the step.
  - Filters respect a visible processing spinner and also check a table “signature” to avoid false positives.
- Claimant Profile Navigation:
  - Clicks the first UniqueCaseID link in the Cases table and verifies the URL starts with `/case/claimant-profile`.
- Case Details Navigation from Claimant:
  - On the claimant profile page, clicks the Unique Case ID link back to the specific case (e.g., `/case/{id}/notes`), then verifies the browser actually lands on that URL.
- Files Tab from Case Details:
  - From any case details page (e.g., `/case/{id}/notes`), clicks the Files tab/link (e.g., `/case/{id}/files`) and verifies the browser lands on the link's target without hardcoding the case ID.
- Data Tab from Case Details:
  - From any case details page, clicks the Data tab/link (e.g., `/case/{id}/data`) and verifies the browser lands on the link's target without hardcoding the case ID.
- Dashboard Data Check:
  - After redirecting to Dashboard, detects card counters and charts, logs the values found, and passes if any non-empty data is present.

Repository Structure
- `config.py`: Central configuration (URLs, credentials, Advanced Search values, filter settings, timing).
- `driver.py`: WebDriver builder (Firefox). Uses `webdriver_manager` to fetch geckodriver.
- `auth.py`: Login utilities and verification.
- `navigation.py`: Side-menu navigation helpers.
- `cases.py`: Advanced Search, Filters, and navigation tests for Cases and Claimant pages.
- `utils.py`: Common Selenium helpers and logging.
- `main.py`: Orchestrates the smoke checklist and reports PASS/FAIL per step.
- `dashboard.py`: Dashboard validations for cards and visuals.
- `cases.html`: Static reference snapshot of the Cases page DOM to align selectors (not executed).

Prerequisites
- Python 3.9+ (tested against 3.10)
- Firefox installed locally
- Internet access to your ECS environment

Install Dependencies
- Create a virtual environment (recommended):
  - `python3 -m venv .venv && source .venv/bin/activate`
- Install packages:
  - `pip install -r requirements.txt`

Configuration
- Open `config.py` and adjust as needed:
  - `BASE`, `STAGE_START_URL`: Your environment base URL and start route (defaults to Cases).
  - `EMAIL`, `PASSWORD`: Credentials to authenticate.
  - `DEFAULT_TIMEOUT`: Global wait fallback.
  - Advanced Search:
    - `ADVANCED_SEARCH_FIELD = "slug"` (Profile ID). Leave as-is unless testing other fields.
    - Profile IDs are scraped from the Cases table (no list in config needed).
    - Timing: `ACTION_PAUSE_SECONDS` (default 2.0) between major actions; `TAG_PAUSE_SECONDS` (default 0.25) between tag entries.
  - Filters:
    - `FILTER_STATUS_ENABLED = True`, `FILTER_STATUS_VALUE = "Created"` (choose a valid status label from your tenant). Operator is `equal`.
    - `FILTER_EMAIL_VALUE = ""` (optional) — when empty, the test auto-detects an email from the current table; operator is `contains`.
  - Slack Notifications (optional):
    - Set environment variable `SLACK_WEBHOOK_URL` to an incoming webhook URL to receive the run summary in Slack.

Run the Smoke Test
- Activate your virtual environment and run:
  - `python3 main.py`
- The console logs each step with PASS/FAIL and a summary.
 - If `SLACK_WEBHOOK_URL` is set, a summary block is posted to Slack after completion.

How We Verify “Real” Updates
- Spinner-aware waits: Observes `#dataTable_processing` when present.
- Content signature: Captures a lightweight signature of the table body (first ~10 rows) before an action, then waits for either row count or signature to change after an action. This avoids passing while results are still loading.
- For Advanced Search, we also check whether any of the searched Profile IDs appear post-search if they weren’t present before.
- For Filters, we also compare a hidden `#activeViewFilter` value (when available) to detect applied filters.

Common Issues & Tips
- The Advanced Search button doesn’t click:
  - The code uses multiple selectors and JS click fallback, and waits for the dedicated modal (`#advanced-search-modal.show`). If it still fails, confirm the button class (`claim-advanced-search-btn`) is present in your environment.
- Results don’t appear to change:
  - Increase `ACTION_PAUSE_SECONDS` to 3–4 seconds and re-run. Some environments need more time for heavy tables.
  - Ensure the Cases table shows enough visible Profile IDs; increase page length and confirm the Profile ID column is visible.
- Geckodriver errors:
  - Ensure Firefox is installed. `webdriver_manager` auto-downloads the driver; if behind a proxy, configure your environment accordingly.
- Headless mode:
  - The browser runs headful (visible) by default. For CI, you can enable headless by adding the `-headless` argument in `driver.py` (Firefox options).
- Remote WebDriver:
  - To use a Selenium Grid or `selenium/standalone-firefox`, set `SELENIUM_REMOTE_URL` (e.g., `http://localhost:4444/wd/hub`). The driver will connect remotely instead of launching a local browser.

Extending the Suite
- Additional Advanced Search fields: Add analogous routines in `cases.py` using `_select_field_*` patterns and reuse `_enter_values()`.
- More Filters: Use the query builder helpers (`_qb_select_field`, `_qb_select_operator`, `_qb_set_value_select/_date`) to compose scenarios, then gate via `config.py`.
- Stricter assertions: If you want, add checks that each visible result row matches the applied criteria (e.g., status equality per row).

Support
- If a step fails, inspect the console logs (they include the failing selector or URL mismatch). Share those lines to quickly adjust selectors or waits specific to your tenant.


Technical Test Logic
- Orchestration: `main.py` runs a checklist of steps. Each step is a function that returns `True` (pass) or `False` (fail). Any raised exception is treated as a fail and logged.
- Login check: `auth.verify_login_team_basis(driver)` waits for the navbar, ensures you are not on a login route, and then checks for post-login markers such as logout form, username, or known menu links.
- Navigation steps: functions in `navigation.py` (e.g., `goto_cases`, `goto_dashboard`) try clickable side-menu selectors first; if that fails, they navigate directly to a constructed URL. A `verify_pred` confirms the target page by inspecting the current URL.
- Dashboard data check: `dashboard.verify_dashboard_cards_and_visuals(driver)` waits for the dashboard area, collects card counters (like `.claim-counter`) and attempts to read Chart.js datasets from visible canvases, logs summaries, and passes if any data is present.
- Advanced Search: `cases.advanced_search_by_profile_ids(driver)` opens the modal with robust selectors, selects field `slug` (Profile ID), scrapes up to 20 IDs from the current Cases table and enters them as tags, confirms, then waits for processing to complete. It compares table pre/post row count and a lightweight “tbody signature” to verify actual change; it also optionally checks if any searched ID now appears in the table.
- Filters: `cases.run_case_filters(driver)` applies the Status and Email filters using a query-builder interface. For each filter, it selects field and operator (Status: equal; Email: contains), sets value (Email auto-detected unless overridden), applies, waits for the datatable spinner to finish, and compares pre/post counts, signatures, and a hidden `#activeViewFilter` marker. If the Email value cannot be detected or the Email field is not available, the Email check is skipped without failing the step.
- Claimant navigation: `cases.open_first_claimant_from_cases(driver)` finds and clicks a `/case/claimant-profile` link (handling new tabs) and validates URL prefix.
- Case details from claimant: `cases.open_case_details_from_claimant(driver)` ensures you are on claimant profile, finds a link to `/case/{id}/notes`, clicks, normalizes URLs (strips query/hash/trailing slash), and verifies the navigation reached the target.
- Files tab from case: `cases.open_files_tab_from_case_details(driver)` ensures you are on a case page, finds a link to `/case/{id}/files`, clicks, and verifies the landed URL matches the link's href (ID-agnostic).
- Data tab from case: `cases.open_data_tab_from_case_details(driver)` ensures you are on a case page, finds a link to `/case/{id}/data`, clicks, and verifies the landed URL matches the link's href (ID-agnostic).

Pass/Fail Criteria
- Step-level result: A step logs `PASS` if its function returns `True`. It logs `FAIL` if the function returns `False` or raises an exception. `main.py` prints a final summary of total passed/failed.
- Login: Passes if navbar is ready, you are not on a login route, and any post-login marker exists; otherwise fails.
- Navigation items: Pass when `verify_pred` on the URL succeeds after click or direct navigation; otherwise fail.
- Advanced Search: Pass when at least one of these indicates change and rows are present: row count changed, tbody signature changed, or no IDs were present before but one of the searched IDs appears after. If the modal cannot open, tags cannot be entered, or results do not change, it fails.
- Status filter: Pass when row count/signature/`#activeViewFilter` indicate a change and rows remain present. If the builder cannot open/apply or no change is detected, it fails.
- Email filter: Pass when row count/signature/`#activeViewFilter` indicate a change and rows remain present (and optionally when the email value appears in the table). If no email value is available to test with or the field is not present, the check is skipped and does not cause a failure.

Performance Notes
- Enter Claim button is handled quickly with a 1s wait and JS-click fallback to avoid startup stalls.
- After reaching Dashboard, the flow waits 3 seconds to allow widgets and charts to settle before reading data.

Synchronization & Assertions Used
- Explicit waits: `utils.wv` waits for element visibility; `utils.wc` waits for clickability and clicks (with JS click fallback).
- Spinner-aware waits: Observes `#dataTable_processing` to wait for loading to finish after actions.
- Content change detection: Captures a “tbody signature” (first ~10 rows’ text) and row count before/after; considers either changing as evidence of new results.
- Active filter marker: Reads hidden `#activeViewFilter` value (when available) as an additional signal that a filter is applied.
- URL checks: Navigation is validated via URL substring/prefix checks; claimant flow also handles new tab/window switching.

What Causes a Failure Technically
- A required UI element never becomes visible/clickable within timeout (e.g., modal button, filter controls, table rows).
- An action completes but no evidence of data change is observed (same row count and signature, and no marker/ID presence change).
- The current URL does not match the expected predicate/prefix after navigation.
- Any unexpected exception during interactions (e.g., stale element, missing selector) bubbles up to `main.py` and is recorded as `FAIL` for that step.
