from selenium.webdriver.common.by import By
import time

from config import BASE
from utils import goto_via_click_or_direct


def goto_dashboard(driver):
    ok = goto_via_click_or_direct(
        driver,
        selectors=[
            (By.CSS_SELECTOR, 'a.nav-link[href="https://ecs.qgsandbox.co.uk/dashboard"]'),
            (By.CSS_SELECTOR, 'a.nav-link[href*="/dashboard"]'),
            (By.XPATH, '//span[normalize-space()="Dashboard"]/ancestor::a[contains(@class,"nav-link")]'),
        ],
        direct_urls=[f"{BASE}/dashboard"],
        verify_pred=lambda: "/dashboard" in driver.current_url.lower(),
        page_name="Dashboard",
        click_timeout_each=2,
    )
    if ok:
        time.sleep(3)
    return ok


def goto_cases(driver):
    return goto_via_click_or_direct(
        driver,
        selectors=[
            (By.CSS_SELECTOR, 'a.nav-link[href="https://ecs.qgsandbox.co.uk/case"]'),
            (By.CSS_SELECTOR, 'a.nav-link[href="/case"]'),
            (By.CSS_SELECTOR, 'a.nav-link[href*="/case"]'),
            (By.XPATH, '//span[normalize-space()="Cases"]/ancestor::a[contains(@class,"nav-link")]'),
        ],
        direct_urls=[f"{BASE}/case"],
        verify_pred=lambda: "/case" in driver.current_url.lower() and "/archived" not in driver.current_url.lower(),
        page_name="Cases",
    )


def goto_archived_cases(driver):
    return goto_via_click_or_direct(
        driver,
        selectors=[
            (By.CSS_SELECTOR, 'a.nav-link[href="https://ecs.qgsandbox.co.uk/case/archived-cases"]'),
            (By.CSS_SELECTOR, 'a.nav-link[href="/case/archived-cases"]'),
            (By.CSS_SELECTOR, 'a.nav-link[href*="/case/archived-cases"]'),
            (By.XPATH, '//span[normalize-space()="Archived Cases"]/ancestor::a[contains(@class,"nav-link")]'),
        ],
        direct_urls=[f"{BASE}/case/archived-cases"],
        verify_pred=lambda: "/case/archived-cases" in driver.current_url.lower(),
        page_name="Archived Cases",
    )


def goto_communication(driver):
    return goto_via_click_or_direct(
        driver,
        selectors=[
            (By.CSS_SELECTOR, 'a.nav-link[href="https://ecs.qgsandbox.co.uk/all-communications"]'),
            (By.CSS_SELECTOR, 'a.nav-link[href="/all-communications"]'),
            (By.CSS_SELECTOR, 'a.nav-link[href*="/all-communications"]'),
            (By.XPATH, '//span[normalize-space()="Communication"]/ancestor::a[contains(@class,"nav-link")]'),
        ],
        direct_urls=[f"{BASE}/all-communications"],
        verify_pred=lambda: "/all-communications" in driver.current_url.lower(),
        page_name="Communication",
    )


def goto_settings(driver):
    return goto_via_click_or_direct(
        driver,
        selectors=[
            (By.CSS_SELECTOR, 'a.nav-link[href="https://ecs.qgsandbox.co.uk/admin/profile"]'),
            (By.CSS_SELECTOR, 'a.nav-link[href="/admin/profile"]'),
            (By.CSS_SELECTOR, 'a.nav-link[href*="/admin/profile"]'),
            (By.XPATH, '//span[normalize-space()="Settings"]/ancestor::a[contains(@class,"nav-link")]'),
        ],
        direct_urls=[f"{BASE}/admin/profile"],
        verify_pred=lambda: "/admin/profile" in driver.current_url.lower(),
        page_name="Settings",
    )


def goto_agents(driver):
    return goto_via_click_or_direct(
        driver,
        selectors=[
            (By.CSS_SELECTOR, 'a.nav-link[href="/admin/members"]'),
            (By.CSS_SELECTOR, 'a.nav-link[href="https://ecs.qgsandbox.co.uk/admin/members"]'),
            (By.CSS_SELECTOR, 'a.nav-link[href*="/admin/members"]'),
            (By.XPATH, '//span[normalize-space()="Agents"]/ancestor::a[contains(@class,"nav-link")]'),
        ],
        direct_urls=[f"{BASE}/admin/members"],
        verify_pred=lambda: "/admin/members" in driver.current_url.lower(),
        page_name="Agents",
    )


def goto_audit_logs(driver):
    return goto_via_click_or_direct(
        driver,
        selectors=[
            (By.CSS_SELECTOR, 'a.nav-link[href*="/audit/log-update"]'),
            (By.XPATH, '//span[normalize-space()="Audit Logs"]/ancestor::a[contains(@class,"nav-link")]'),
        ],
        direct_urls=[f"{BASE}/audit/log-update?id=1", f"{BASE}/audit/log-update"],
        verify_pred=lambda: "/audit/log-update" in driver.current_url.lower(),
        page_name="Audit Logs",
    )
