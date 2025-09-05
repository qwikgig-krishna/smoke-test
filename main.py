import time
from utils import log, ensure_navbar_ready, send_slack_notification
from auth import login, verify_login_team_basis
from navigation import (
    goto_dashboard,
    goto_cases,
    goto_archived_cases,
    goto_communication,
    goto_settings,
    goto_agents,
    goto_audit_logs,
)
from dashboard import verify_dashboard_cards_and_visuals
from driver import build_driver
from cases import (
    advanced_search_by_profile_ids,
    run_case_filters,
    open_first_claimant_from_cases,
    open_case_details_from_claimant,
    open_files_tab_from_case_details,
    open_data_tab_from_case_details,
)

# ---------- Checklist ----------
def run_checklist(driver):
    results = []

    def run_step(title, fn):
        try:
            ok = fn()
            status = "PASS" if ok else "FAIL"
            log.info(f"[{status}] {title}")
            results.append((title, status))
        except Exception as e:
            log.error(f"[FAIL] {title} — {e}")
            results.append((title, "FAIL"))

    run_step("User is able to logged in on the team basis.", lambda: verify_login_team_basis(driver))
    run_step("User is able to redirect to the dashboard page from side menu.", lambda: goto_dashboard(driver))
    run_step(
        "Dashboard shows data in cards or visuals (values logged).",
        lambda: verify_dashboard_cards_and_visuals(driver)
    )
    run_step("User is able to redirect to the cases page from side menu.", lambda: goto_cases(driver))
    run_step("User is able to redirect to the Archived cases page from side menu.", lambda: goto_archived_cases(driver))
    run_step("User is able to redirect to the communication page from side menu.", lambda: goto_communication(driver))
    run_step("User is able to redirect to the settings page from side menu.", lambda: goto_settings(driver))
    run_step("User is able to redirect to the agents page from side menu.", lambda: goto_agents(driver))
    run_step("User is able to redirect to the audit logs page from side menu.", lambda: goto_audit_logs(driver))
    run_step(
        "User is able to Advanced Search multiple cases by Profile ID.",
        lambda: (goto_cases(driver) and advanced_search_by_profile_ids(driver))
    )
    def _filter_step():
        # Navigate to Cases, then refresh once before running filters
        if not goto_cases(driver):
            return False
        driver.refresh()
        try:
            ensure_navbar_ready(driver)
        except Exception:
            pass
        return run_case_filters(driver)

    run_step(
        "User is able to filter cases by Status and Email.",
        _filter_step,
    )
    run_step(
        "User is able to redirect to claimant page by clicking Unique Case ID.",
        lambda: (goto_cases(driver) and open_first_claimant_from_cases(driver))
    )
    run_step(
        "From claimant page, user is able to open Case Details via Unique Case ID.",
        lambda: open_case_details_from_claimant(driver)
    )
    run_step(
        "From case details page, user is able to open the Files tab and is redirected correctly.",
        lambda: open_files_tab_from_case_details(driver)
    )
    run_step(
        "From case details page, user is able to open the Data tab and is redirected correctly.",
        lambda: open_data_tab_from_case_details(driver)
    )

    log.info("-" * 70)
    passed = sum(1 for _, s in results if s == "PASS")
    failed = len(results) - passed
    lines = []
    lines.append("Smoke Test Summary")
    for title, status in results:
        line = f"{status:>4} | {title}"
        log.info(line)
        lines.append(line)
    log.info("-" * 70)
    final = f"Checklist summary: {passed} passed, {failed} failed, {len(results)} total"
    log.info(final)
    lines.append(final)
    return "\n".join(lines)

# ---------- Main ----------
def main():
    driver = build_driver()
    try:
        login(driver)
        summary = run_checklist(driver)
        send_slack_notification(summary)
        log.info("✅ Smoke test run completed.")
    finally:
        time.sleep(1)
        driver.quit()

if __name__ == "__main__":
    main()
