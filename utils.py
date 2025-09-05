import logging
import os
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    ElementClickInterceptedException,
    NoSuchElementException,
)

# Logging (console)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("smoke-test")


def _resolve_timeout(timeout):
    if timeout is not None:
        return timeout
    from config import DEFAULT_TIMEOUT  # local import to avoid cycles
    return DEFAULT_TIMEOUT


def wv(driver, locator, timeout=None):
    timeout = _resolve_timeout(timeout)
    return WebDriverWait(driver, timeout).until(EC.visibility_of_element_located(locator))


def wc(driver, locator, timeout=None):
    timeout = _resolve_timeout(timeout)
    el = WebDriverWait(driver, timeout).until(EC.element_to_be_clickable(locator))
    try:
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
        el.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", el)
    return el


def click_first_visible(driver, locators, timeout_each=4):
    last_err = None
    for by, sel in locators:
        try:
            el = WebDriverWait(driver, timeout_each).until(
                EC.element_to_be_clickable((by, sel))
            )
            try:
                driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
                el.click()
            except ElementClickInterceptedException:
                driver.execute_script("arguments[0].click();", el)
            return True
        except Exception as e:
            last_err = e
    if last_err:
        raise last_err


def ensure_navbar_ready(driver):
    wv(driver, (By.ID, "navbarSupportedContent"))


def on_login_page(driver):
    url = driver.current_url.lower()
    return any(x in url for x in ["/login", "/auth", "/signin"])


def element_exists(driver, locator):
    try:
        driver.find_element(*locator)
        return True
    except NoSuchElementException:
        return False


def goto_via_click_or_direct(driver, selectors, direct_urls, verify_pred, page_name, click_timeout_each=None):
    clicked = False
    try:
        if click_timeout_each is not None:
            clicked = click_first_visible(driver, selectors, timeout_each=click_timeout_each)
        else:
            clicked = click_first_visible(driver, selectors)
    except Exception as e:
        log.debug(f"{page_name}: click attempt skipped ({e})")

    if clicked:
        try:
            ensure_navbar_ready(driver)
        except TimeoutException:
            pass
        if verify_pred():
            return True

    for url in direct_urls:
        driver.get(url)
        try:
            ensure_navbar_ready(driver)
        except TimeoutException:
            pass
        if verify_pred():
            return True

    log.info(f"{page_name}: verification failed at URL: {driver.current_url}")
    return False


def send_slack_notification(message: str) -> None:
    """Sends a notification to a Slack channel via incoming webhook.

    Expects the environment variable `SLACK_WEBHOOK_URL` to be set.
    """
    try:
        webhook_url = os.getenv("SLACK_WEBHOOK_URL")
        if not webhook_url:
            log.warning("SLACK_WEBHOOK_URL not set. Skipping notification.")
            return
        # Lazy import to avoid hard dependency if not used
        try:
            import requests  # type: ignore
        except Exception as ie:
            log.error(f"Requests library not available for Slack notification: {ie}")
            return
        payload = {"text": message}
        response = requests.post(webhook_url, json=payload, timeout=10)
        response.raise_for_status()
        log.info("Slack notification sent successfully.")
    except Exception as e:
        log.error(f"Failed to send Slack notification: {e}")
