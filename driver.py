import os
import shutil
from selenium import webdriver
from selenium.webdriver.firefox.service import Service as FFService
from webdriver_manager.firefox import GeckoDriverManager


def build_driver():
    options = webdriver.FirefoxOptions()
    options.add_argument("--width=1600")
    options.add_argument("--height=900")
    # Run headful (visible browser) by default

    # If a remote Selenium endpoint is provided, use it (works with selenium/standalone-* images)
    remote_url = os.getenv("SELENIUM_REMOTE_URL")
    if remote_url:
        return webdriver.Remote(command_executor=remote_url, options=options)

    # Prefer system geckodriver if available (useful in containers without network)
    gecko_path = os.getenv("GECKODRIVER") or shutil.which("geckodriver")
    if gecko_path:
        service = FFService(executable_path=gecko_path)
    else:
        # Fallback to webdriver-manager download if allowed
        service = FFService(GeckoDriverManager().install())

    return webdriver.Firefox(service=service, options=options)
