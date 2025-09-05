from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

from config import STAGE_START_URL, EMAIL, PASSWORD
from utils import ensure_navbar_ready, on_login_page, element_exists, log


def login(driver):
    driver.get(STAGE_START_URL)

    # Interstitial (“Enter Claim”) if present — check quickly and non-blocking
    try:
        # If we're already on a post-login route, skip
        url = (driver.current_url or '').lower()
        if any(p in url for p in ("/dashboard", "/case")):
            raise TimeoutException()
        # Try a very short wait; do not stall if absent
        enter_claim = WebDriverWait(driver, 1).until(
            EC.element_to_be_clickable((By.XPATH, '//*[self::a or self::button][contains(translate(normalize-space(.),"ENTER CLAIM","enter claim"),"enter claim")]'))
        )
        try:
            driver.execute_script("arguments[0].click();", enter_claim)
        except Exception:
            enter_claim.click()
        log.info("Clicked 'Enter Claim' and continued.")
    except TimeoutException:
        pass

    # Fill login if visible; otherwise assume already authenticated
    try:
        email_input = WebDriverWait(driver, 8).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, 'input[name="email"], #email'))
        )
        pwd_input = driver.find_element(By.CSS_SELECTOR, 'input[name="password"], #password')

        email_input.clear(); email_input.send_keys(EMAIL)
        pwd_input.clear(); pwd_input.send_keys(PASSWORD)

        try:
            submit_btn = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"], input[type="submit"]')
            driver.execute_script("arguments[0].click();", submit_btn)
        except Exception:
            pwd_input.submit()
    except TimeoutException:
        pass

    ensure_navbar_ready(driver)


def verify_login_team_basis(driver):
    try:
        ensure_navbar_ready(driver)
    except TimeoutException:
        log.info(f"Login check: navbar not ready. URL: {driver.current_url}")
        return False

    if on_login_page(driver):
        log.info(f"Login check: still on login route. URL: {driver.current_url}")
        return False

    any_marker = (
        element_exists(driver, (By.ID, "logout-form")) or
        element_exists(driver, (By.XPATH, '//span[contains(@class,"hide-menu-text") and contains(.,"Sahil")]')) or
        element_exists(driver, (By.CSS_SELECTOR, 'a.nav-link[href*="/dashboard"]')) or
        element_exists(driver, (By.CSS_SELECTOR, 'a.nav-link[href*="/case"]')) or
        element_exists(driver, (By.CSS_SELECTOR, 'a.nav-link[href*="/admin/profile"]'))
    )
    if not any_marker:
        log.info("Login check: no post-login markers found (logout form / username / known menu links).")

    return any_marker
