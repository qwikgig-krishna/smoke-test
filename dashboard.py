from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

from utils import log, wv


def _collect_card_counters(driver):
    counters = []
    try:
        els = driver.find_elements(By.CSS_SELECTOR, '.dashboard .claim-counter')
        for idx, el in enumerate(els, start=1):
            try:
                txt = (el.text or '').strip()
            except Exception:
                txt = ''
            label = None
            # Try to fetch a nearby label if present
            try:
                container = el.find_element(By.XPATH, './ancestor::div[contains(@class,"dashboard-dtl")]')
                try:
                    label_el = container.find_element(By.CSS_SELECTOR, '.claim-status-redirect, .fw-medium, .mb-0')
                    label = (label_el.text or '').strip() or None
                except Exception:
                    label = None
            except Exception:
                pass
            counters.append({'index': idx, 'label': label, 'value': txt})
    except Exception:
        pass
    # Also check any communication counters if present
    try:
        els = driver.find_elements(By.CSS_SELECTOR, '.dashboard .comm-count, .comm-count')
        for el in els:
            try:
                txt = (el.text or '').strip()
            except Exception:
                txt = ''
            counters.append({'index': None, 'label': el.get_attribute('id') or 'comm-count', 'value': txt})
    except Exception:
        pass
    return counters


def _try_get_chart_data(driver, canvas_el):
    script = r"""
        var el = arguments[0];
        var inst = null;
        try {
            if (window.Chart && Chart.getChart) {
                inst = Chart.getChart(el) || Chart.getChart(el && el.id);
            }
            if (!inst && window.Chart && Chart.instances) {
                var arr = Array.isArray(Chart.instances) ? Chart.instances : Object.values(Chart.instances || {});
                inst = (arr || []).find(function(i){ return i && i.canvas === el; }) || null;
            }
        } catch (e) {}
        if (inst && inst.data) {
            var ds = (inst.data.datasets || []).map(function(d){
                return { label: d && d.label || '', data: (d && d.data) ? d.data.slice(0, 10) : [] };
            });
            return { labels: inst.data.labels || [], datasets: ds };
        }
        return null;
    """
    try:
        return driver.execute_script(script, canvas_el)
    except Exception:
        return None


def verify_dashboard_cards_and_visuals(driver) -> bool:
    """
    Verifies that dashboard cards/visuals have loaded some data.
    Passes if any counters contain digits (not empty) or any chart has datasets.
    Logs the detected values for quick visibility.
    """
    # Ensure we're on dashboard and it is visible
    if '/dashboard' not in (driver.current_url or '').lower():
        log.info(f"Dashboard data check: not on dashboard (URL: {driver.current_url}).")
        return False
    try:
        wv(driver, (By.CSS_SELECTOR, '.dashboard'))
    except TimeoutException:
        log.info('Dashboard data check: .dashboard container not visible.')
        return False

    # Wait briefly for counters/charts to populate
    try:
        WebDriverWait(driver, 10).until(
            lambda d: (
                len(d.find_elements(By.CSS_SELECTOR, '.dashboard .claim-counter')) > 0
                or len(d.find_elements(By.CSS_SELECTOR, '.dashboard canvas')) > 0
            )
        )
    except TimeoutException:
        log.info('Dashboard data check: no counters or canvases detected.')
        return False

    counters = _collect_card_counters(driver)
    charts_info = []
    try:
        canvases = [c for c in driver.find_elements(By.CSS_SELECTOR, '.dashboard canvas') if c.is_displayed()]
    except Exception:
        canvases = []
    for cv in canvases:
        data = _try_get_chart_data(driver, cv)
        charts_info.append({'id': cv.get_attribute('id'), 'data': data})

    # Print out data
    if counters:
        log.info('Dashboard cards:')
        for c in counters[:12]:  # avoid spamming
            label = c['label'] or f"Card {c['index']}"
            log.info(f" - {label}: {c['value']}")
    if charts_info:
        log.info('Dashboard visuals:')
        for ch in charts_info:
            cid = ch['id'] or '<canvas>'
            d = ch['data']
            if d and isinstance(d, dict):
                # Summarize first dataset
                try:
                    ds = d.get('datasets') or []
                    first = ds[0] if ds else {}
                    label = first.get('label') or 'dataset-0'
                    values = first.get('data') or []
                    log.info(f" - {cid}: {label} first values: {values}")
                except Exception:
                    log.info(f" - {cid}: dataset present (unable to summarize)")
            else:
                log.info(f" - {cid}: canvas present (no dataset introspection)")

    # Determine pass condition: any counter has digits or any chart returned dataset info
    any_counter_data = any((c.get('value') or '').strip() for c in counters)
    any_chart_data = any((ch.get('data') and isinstance(ch.get('data'), dict)) for ch in charts_info)
    if not (any_counter_data or any_chart_data):
        log.info('Dashboard data check: no non-empty counter text or chart data detected.')
        return False
    return True

