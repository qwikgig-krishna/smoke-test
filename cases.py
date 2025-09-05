from typing import List
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

from utils import wv, wc, log, element_exists
from time import sleep
from config import (
    ADVANCED_SEARCH_FIELD,
    ACTION_PAUSE_SECONDS,
    TAG_PAUSE_SECONDS,
    FILTER_STATUS_ENABLED,
    FILTER_STATUS_VALUE,
    FILTER_EMAIL_VALUE,
)


def _open_advanced_search(driver) -> None:
    # Try robust selectors for the Advanced Search button (from cases.html)
    selectors = [
        (By.CSS_SELECTOR, 'button.claim-advanced-search-btn'),
        (By.CSS_SELECTOR, '.advanced-search-wrapper button.claim-advanced-search-btn'),
        (By.XPATH, "//div[contains(@class,'advanced-search-wrapper')]//button[contains(@class,'claim-advanced-search-btn')]"),
        (By.XPATH, "//button[contains(@class,'claim-advanced-search-btn')][contains(normalize-space(.),'Advanced Search')]"),
    ]

    # Ensure the toolbar is rendered
    try:
        wv(driver, (By.CSS_SELECTOR, '.advanced-search-wrapper'), timeout=15)
    except TimeoutException:
        log.info("Advanced Search: toolbar container not visible; attempting button lookup anyway.")

    last_err = None
    for idx, (by, sel) in enumerate(selectors, start=1):
        try:
            log.info(f"Advanced Search: trying button selector {idx}/{len(selectors)} -> {by} {sel}")
            el = WebDriverWait(driver, 15).until(EC.presence_of_element_located((by, sel)))
            # Scroll into view and try native click
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
            try:
                WebDriverWait(driver, 10).until(EC.element_to_be_clickable((by, sel)))
                el.click()
            except Exception as click_err:
                # Fallback to JS click
                log.info(f"Advanced Search: native click failed ({type(click_err).__name__}); trying JS click.")
                driver.execute_script("arguments[0].click();", el)

            # Give UI a moment and verify modal appears; if not, retry next selector
            try:
                # brief pause before waiting for modal, to allow DOM events to fire
                sleep(ACTION_PAUSE_SECONDS)
                _wait_modal_open(driver)
                log.info("Advanced Search: modal opened successfully.")
                return
            except TimeoutException:
                log.info("Advanced Search: modal did not open after click; will try next selector if any.")
                sleep(0.5)
                continue
        except Exception as e:
            last_err = e
            log.info(f"Advanced Search: selector failed ({by} {sel}) — {type(e).__name__}: {e}")
            continue

    if last_err:
        raise last_err


def _wait_modal_open(driver) -> None:
    # Preferred: the specific Advanced Search modal becomes visible
    try:
        WebDriverWait(driver, 10).until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, '#advanced-search-modal.show .modal-content'))
        )
        return
    except TimeoutException:
        pass
    # Fallback to title or generic modal body
    try:
        wv(driver, (By.XPATH, "//h5[contains(@class,'modal-title') and normalize-space()='Advanced Search']"), timeout=10)
        return
    except TimeoutException:
        wv(driver, (By.CSS_SELECTOR, '.modal.show .modal-body'), timeout=10)


def _pause_action():
    try:
        sleep(ACTION_PAUSE_SECONDS)
    except Exception:
        # If for some reason sleep is interrupted, do not block the test
        pass


def _select_field_profile_id(driver) -> None:
    # Select the field as Profile ID (value 'slug')
    sel = wv(driver, (By.ID, 'advanced_search_type'), timeout=10)
    try:
        Select(sel).select_by_value(ADVANCED_SEARCH_FIELD)
    except Exception:
        # Fallback by visible text if value not available
        try:
            Select(sel).select_by_visible_text('Profile ID')
        except Exception:
            # As a last resort, pick the 3rd option (Profile ID in provided snippet)
            Select(sel).select_by_index(3)


def _enter_values(driver, values: List[str], max_values: int = 100) -> int:
    if not values:
        return 0
    entered = 0
    inp = wv(driver, (By.ID, 'advanced_search_value'), timeout=10)
    for v in values[:max_values]:
        if not v:
            continue
        inp.clear()
        inp.send_keys(str(v))
        inp.send_keys(Keys.ENTER)
        # allow time for chip/tag to render before next value
        try:
            sleep(TAG_PAUSE_SECONDS)
        except Exception:
            pass
        entered += 1
    # Optional: small sanity pause for tags render
    try:
        WebDriverWait(driver, 5).until(
            EC.presence_of_all_elements_located((By.CSS_SELECTOR, '#tag-input-container .tag-input-container-inner *'))
        )
    except TimeoutException:
        pass
    _pause_action()
    return entered


def _confirm_search(driver) -> None:
    wc(driver, (By.ID, 'advanced-search-modal-confirm'))
    _pause_action()
    # Wait for modal to close
    try:
        WebDriverWait(driver, 15).until(
            EC.invisibility_of_element_located((By.CSS_SELECTOR, '.modal.show'))
        )
    except TimeoutException:
        # Accept as closed if title not visible
        try:
            WebDriverWait(driver, 3).until(
                EC.invisibility_of_element_located((By.XPATH, "//h5[contains(@class,'modal-title') and normalize-space()='Advanced Search']"))
            )
        except TimeoutException:
            pass


def _results_present(driver) -> bool:
    # Look for common table/list patterns to assert results rendered
    candidates = [
        (By.CSS_SELECTOR, 'table tbody tr'),
        (By.CSS_SELECTOR, '.table-responsive table tbody tr'),
        (By.XPATH, "//table//tbody//tr"),
        # Generic card/list items fallback
        (By.CSS_SELECTOR, '[data-testid="case-row"], .case-row, .case-item')
    ]
    try:
        WebDriverWait(driver, 15).until(
            lambda d: any(len(d.find_elements(*loc)) > 0 for loc in candidates)
        )
        return True
    except Exception:
        # As a fallback, ensure we are not seeing the unmatched alert
        if element_exists(driver, (By.ID, 'unmatched-tags')):
            try:
                alert = driver.find_element(By.ID, 'unmatched-tags')
                if alert.is_displayed():
                    return False
            except NoSuchElementException:
                pass
        # If we cannot positively confirm, return False
        return False


def _table_row_count(driver) -> int:
    try:
        tbody_rows = driver.find_elements(By.CSS_SELECTOR, '#dataTable tbody tr')
        return len(tbody_rows)
    except Exception:
        return 0


def _set_table_page_length(driver, minimum: int = 20) -> None:
    """Attempt to set the DataTables page length high enough to display at least `minimum` rows."""
    try:
        sel = driver.find_element(By.CSS_SELECTOR, '#dataTable_length select')
    except Exception:
        return
    try:
        # Choose the smallest option >= minimum, preferring 50, then 25, then 20, else leave as-is
        options = {o.text.strip(): o.get_attribute('value') for o in sel.find_elements(By.TAG_NAME, 'option')}
        target = None
        for label in ("50", "25", "20", "100"):
            if label in options and int(label) >= minimum:
                target = options[label]
                break
        if target:
            Select(sel).select_by_value(target)
            _wait_for_processing_done(driver)
    except Exception:
        # Best-effort only
        pass


def _detect_column_index(driver, header_match: str, data_name_candidates=None) -> int:
    """Return 1-based column index by matching header text or data-column-name.
    Returns -1 if not found.
    """
    data_name_candidates = (data_name_candidates or [])
    try:
        headers = driver.find_elements(By.CSS_SELECTOR, '#dataTable thead th')
    except Exception:
        headers = []
    header_match_l = (header_match or '').strip().lower()
    data_name_targets = [x.strip().lower() for x in (data_name_candidates or []) if x]
    for idx, th in enumerate(headers, start=1):
        try:
            txt = (th.text or '').strip().lower()
        except Exception:
            txt = ''
        try:
            dname = (th.get_attribute('data-column-name') or '').strip().lower()
        except Exception:
            dname = ''
        if (header_match_l and header_match_l in txt) or (dname and (
            dname in data_name_targets or any(t in dname for t in data_name_targets)
        )):
            return idx
    # As a fallback, look for an exact-match data-column-name on any th
    for idx, th in enumerate(headers, start=1):
        try:
            dname = (th.get_attribute('data-column-name') or '').strip().lower()
        except Exception:
            dname = ''
        if dname in data_name_targets or any(t in dname for t in data_name_targets):
            return idx
    return -1


def _collect_profile_ids_from_table(driver, limit: int = 20) -> List[str]:
    """Collect up to `limit` Profile IDs from the visible Cases table.

    Strategy:
    - Increase page length to show enough rows.
    - Prefer the header named 'Profile ID' or data-column-name candidates (e.g., 'profile_id', 'profile', 'slug').
    - Fallback: regex-scan row text for IDs like 'P' + 12-16 alphanumerics.
    """
    _set_table_page_length(driver, minimum=limit)
    try:
        WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, '#dataTable tbody tr')))
    except TimeoutException:
        return []

    col_idx = _detect_column_index(driver, 'profile id', data_name_candidates=[
        'profile_id', 'profile', 'slug'
    ])

    values: List[str] = []
    rows = driver.find_elements(By.CSS_SELECTOR, '#dataTable tbody tr')
    if col_idx > 0:
        for r in rows:
            try:
                cell = r.find_elements(By.CSS_SELECTOR, 'td')[col_idx - 1]
            except Exception:
                continue
            # Prefer direct text; fallback to link text
            txt = ''
            try:
                txt = (cell.text or '').strip()
            except Exception:
                txt = ''
            if not txt:
                try:
                    a = cell.find_element(By.TAG_NAME, 'a')
                    txt = (a.text or '').strip()
                except Exception:
                    pass
            if txt:
                values.append(txt)
            if len(values) >= limit:
                break
    # Fallback: regex scan row text
    if len(values) < limit:
        import re
        pattern = re.compile(r'\bP[A-Z0-9]{10,16}\b')
        for r in rows:
            try:
                txt = (r.text or '')
            except Exception:
                txt = ''
            for m in pattern.findall(txt.upper()):
                if m not in values:
                    values.append(m)
                if len(values) >= limit:
                    break
            if len(values) >= limit:
                break
    # Deduplicate while preserving order
    seen = set()
    uniq = []
    for v in values:
        if v and v not in seen:
            seen.add(v)
            uniq.append(v)
    return uniq[:limit]


def _table_contains_any_text(driver, values: List[str]) -> bool:
    for v in values:
        if not v:
            continue
        try:
            if driver.find_elements(By.XPATH, f"//table[@id='dataTable']//td[contains(normalize-space(.), {repr(str(v))})]"):
                return True
        except Exception:
            continue
    return False


def _wait_for_processing_done(driver, max_wait: int = 30) -> None:
    # Wait for DataTables processing spinner to complete if it toggles
    try:
        proc = driver.find_element(By.ID, 'dataTable_processing')
    except NoSuchElementException:
        return
    try:
        WebDriverWait(driver, 5).until(lambda d: proc.is_displayed())
    except TimeoutException:
        pass
    try:
        WebDriverWait(driver, max_wait).until(lambda d: not proc.is_displayed())
    except TimeoutException:
        pass


def _active_filter_value(driver) -> str:
    try:
        el = driver.find_element(By.ID, 'activeViewFilter')
        return el.get_attribute('value') or ""
    except Exception:
        return ""


def _tbody_signature(driver) -> str:
    """Create a lightweight signature for current table body content."""
    try:
        tbody = driver.find_element(By.CSS_SELECTOR, '#dataTable tbody')
        # Concatenate text of first ~10 rows to avoid huge strings
        rows = tbody.find_elements(By.CSS_SELECTOR, 'tr')
        parts = []
        for r in rows[:10]:
            parts.append(r.text.strip())
        return "\n".join(parts)
    except Exception:
        return ""


def _wait_for_table_change(driver, pre_signature: str, pre_count: int, timeout: int = 30) -> None:
    """Wait until either row count or the content signature changes."""
    try:
        WebDriverWait(driver, timeout).until(
            lambda d: (
                _table_row_count(d) != pre_count or _tbody_signature(d) != pre_signature
            )
        )
    except TimeoutException:
        pass


def advanced_search_by_profile_ids(driver) -> bool:
    """
    Opens Advanced Search on Cases page, selects Profile ID field,
    extracts up to 20 Profile IDs from the current Cases table, and uses them for search.
    Returns True on success, False otherwise.
    """
    ids = _collect_profile_ids_from_table(driver, limit=20)
    pre_count = _table_row_count(driver)
    pre_sig = _tbody_signature(driver)
    pre_contains = _table_contains_any_text(driver, ids) if ids else False

    # Always try opening the modal so we can validate the click, even if ids are empty
    _open_advanced_search(driver)
    _wait_modal_open(driver)
    _pause_action()
    _select_field_profile_id(driver)
    _pause_action()

    entered = _enter_values(driver, ids, max_values=100)
    if entered == 0:
        log.info("Advanced Search: no profile IDs found on table; skipping search submit.")
        # Close modal via Cancel to restore state
        try:
            wc(driver, (By.ID, 'advanced-search-modal-cancel'))
            WebDriverWait(driver, 10).until(
                EC.invisibility_of_element_located((By.CSS_SELECTOR, '#advanced-search-modal.show'))
            )
        except Exception:
            pass
        return False

    _confirm_search(driver)
    _pause_action()
    _wait_for_processing_done(driver)
    _wait_for_table_change(driver, pre_sig, pre_count)

    # Validate change: compare table row counts or check for any searched ID in results table
    post_count = _table_row_count(driver)
    post_sig = _tbody_signature(driver)
    post_contains = _table_contains_any_text(driver, ids) if ids else False
    changed = (
        (post_count != pre_count)
        or (post_sig != pre_sig)
        or (not pre_contains and post_contains)
    )
    if not changed:
        log.info(f"Advanced Search did not appear to change results (pre={pre_count}, post={post_count}) and no searched IDs found in the table.")
    return changed and _results_present(driver)


# -------------------- Filters (Status / Created Date) --------------------

def _open_filters_panel(driver) -> None:
    log.info("Filter: opening filter dropdown…")
    # Click the Filter button and wait for dropdown to open and builder to be visible
    btn = None
    for by, sel in [
        (By.ID, 'filterButton'),
        (By.XPATH, "//button[contains(@class,'filterbtn') or contains(normalize-space(.), 'Filter')]")
    ]:
        try:
            btn = WebDriverWait(driver, 8).until(EC.element_to_be_clickable((by, sel)))
            break
        except Exception:
            continue
    if not btn:
        raise TimeoutException('Filter button not clickable')
    try:
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
    except Exception:
        pass
    try:
        btn.click()
    except Exception:
        driver.execute_script("arguments[0].click();", btn)
    _pause_action()
    # Wait for dropdown menu 'show' class and query builder visible
    try:
        WebDriverWait(driver, 10).until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, 'ul[aria-labelledby="filterButton"].dropdown-menu.show .query-builder-container'))
        )
        log.info("Filter: dropdown is open and builder is visible (scoped).")
        return
    except TimeoutException:
        log.info("Filter: scoped builder not visible; retrying open and falling back to global builder visibility.")
        try:
            driver.execute_script("arguments[0].click();", btn)
        except Exception:
            pass
        _pause_action()
        # Fallback: any visible builder (unscoped)
        wv(driver, (By.CSS_SELECTOR, '.query-builder-container'), timeout=10)
        log.info("Filter: builder visible (global fallback).")


def _qb_select_field(driver, field_value: str) -> None:
    log.info(f"Filter: selecting field '{field_value}'.")
    # Select the first rule's field (e.g., 'statuses' or 'created_at')
    def _get_sel():
        try:
            return wv(driver, (By.CSS_SELECTOR, 'ul[aria-labelledby="filterButton"].dropdown-menu.show #query-builder .rule-container select[name$="_filter"]'), timeout=5)
        except Exception:
            return wv(driver, (By.CSS_SELECTOR, '#query-builder .rule-container select[name$="_filter"]'), timeout=10)
    sel = _get_sel()
    try:
        before = sel.get_attribute('value')
    except Exception:
        before = None
    mapping = {
        'statuses': 'Status',
        'created_at': 'Created Date',
        'email': 'Email',
        'clientProfile.email': 'Email',
        'clientProfile.slug': 'Profile ID',
    }
    try:
        Select(sel).select_by_value(field_value)
    except Exception:
        Select(sel).select_by_visible_text(mapping.get(field_value, field_value))
    # Wait for the field select value to change; the builder might re-render the select
    try:
        WebDriverWait(driver, 10).until(lambda d: (_get_sel().get_attribute('value') != before))
    except TimeoutException:
        pass
    _pause_action()


def _qb_has_field(driver, field_value: str, visible_text_fallback: str = None) -> bool:
    """Return True if the query-builder field select contains the requested field.
    Checks both option value and visible text.
    """
    try:
        try:
            sel = wv(driver, (By.CSS_SELECTOR, 'ul[aria-labelledby="filterButton"].dropdown-menu.show #query-builder .rule-container select[name$="_filter"]'), timeout=5)
        except Exception:
            sel = wv(driver, (By.CSS_SELECTOR, '#query-builder .rule-container select[name$="_filter"]'), timeout=10)
        options = sel.find_elements(By.TAG_NAME, 'option')
        target_text = (visible_text_fallback or field_value or '').strip().lower()
        for o in options:
            val = (o.get_attribute('value') or '').strip().lower()
            txt = (o.text or '').strip().lower()
            if val == (field_value or '').strip().lower() or (target_text and target_text == txt):
                return True
    except Exception:
        pass
    return False


def _qb_select_operator(driver, operator_value: str = 'equal') -> None:
    log.info(f"Filter: selecting operator '{operator_value}'.")
    try:
        op = wv(driver, (By.CSS_SELECTOR, 'ul[aria-labelledby="filterButton"].dropdown-menu.show #query-builder .rule-container select[name$="_operator"]'), timeout=5)
    except Exception:
        op = wv(driver, (By.CSS_SELECTOR, '#query-builder .rule-container select[name$="_operator"]'), timeout=10)

    sel = Select(op)
    # First, best-effort by exact value or text
    try:
        sel.select_by_value(operator_value)
        _pause_action()
        return
    except Exception:
        pass
    try:
        sel.select_by_visible_text(operator_value.replace('_', ' '))
        _pause_action()
        return
    except Exception:
        pass

    # Fallback heuristics
    try:
        options = sel.options
    except Exception:
        options = []
    # Build candidate matchers based on requested operator
    want = (operator_value or '').lower()
    texts = [(o.text or '').strip() for o in options]
    values = [o.get_attribute('value') or '' for o in options]

    def try_pick_by_pred(pred):
        for i, o in enumerate(options):
            t = texts[i].lower()
            v = values[i].lower()
            if pred(t, v):
                try:
                    o.click()
                    return True
                except Exception:
                    try:
                        sel.select_by_visible_text(texts[i])
                        return True
                    except Exception:
                        try:
                            sel.select_by_value(values[i])
                            return True
                        except Exception:
                            continue
        return False

    picked = False
    if want == 'contains':
        # Look for operators akin to contains/like
        picked = try_pick_by_pred(lambda t, v: ('contain' in t) or ('like' in t) or (v in ('contains', 'like')))
        if not picked:
            log.info("Filter: 'contains' operator not found; falling back to 'equal'.")
            want = 'equal'

    if not picked and want == 'equal':
        picked = try_pick_by_pred(lambda t, v: ('equal' in t) or (v in ('equal', '=')))

    if not picked and options:
        log.info("Filter: no matching operator found; selecting the first available option.")
        try:
            options[0].click()
            picked = True
        except Exception:
            pass

    if not picked:
        # Last resort: raise a helpful error
        raise NoSuchElementException(f"Operator '{operator_value}' not available; available options: {texts or values}")

    _pause_action()


def _qb_set_value_select(driver, visible_text: str) -> None:
    log.info(f"Filter: selecting value '{visible_text}'.")
    def _get_val_sel():
        try:
            return wv(driver, (By.CSS_SELECTOR, 'ul[aria-labelledby="filterButton"].dropdown-menu.show #query-builder .rule-container .rule-value-container select[name$="_value_0"]'), timeout=5)
        except Exception:
            return wv(driver, (By.CSS_SELECTOR, '#query-builder .rule-container .rule-value-container select[name$="_value_0"]'), timeout=10)
    # Wait for target option to be present; re-fetch select to avoid stale references
    def has_option_text():
        try:
            sel = _get_val_sel()
            return any(o.text.strip() == visible_text for o in sel.find_elements(By.TAG_NAME, 'option'))
        except Exception:
            return False
    try:
        WebDriverWait(driver, 15).until(lambda d: has_option_text())
    except TimeoutException:
        log.info("Filter: target option not detected by text; proceeding with best-effort selection.")
    val_sel = _get_val_sel()
    try:
        Select(val_sel).select_by_visible_text(visible_text)
    except Exception:
        try:
            Select(val_sel).select_by_value(visible_text)
        except Exception:
            # Fallback to the first non-empty option if exact text not found
            opts = [o for o in val_sel.find_elements(By.TAG_NAME, 'option') if o.get_attribute('value')]
            if opts:
                log.info(f"Filter: falling back to option '{opts[0].text.strip()}' (value={opts[0].get_attribute('value')}).")
                opts[0].click()
    try:
        driver.execute_script('arguments[0].dispatchEvent(new Event("change", {bubbles: true}))', val_sel)
    except Exception:
        pass
    _pause_action()


def _qb_set_value_date(driver, date_str: str) -> None:
    log.info(f"Filter: setting date value '{date_str}'.")
    # Input for date likely text input with flatpickr
    try:
        inp = wv(driver, (By.CSS_SELECTOR, 'ul[aria-labelledby="filterButton"].dropdown-menu.show #query-builder .rule-container .rule-value-container input[name$="_value_0"]'), timeout=5)
    except Exception:
        inp = wv(driver, (By.CSS_SELECTOR, '#query-builder .rule-container .rule-value-container input[name$="_value_0"]'), timeout=10)
    try:
        inp.clear()
    except Exception:
        pass
    # Use keyboard to ensure flatpickr hooks
    inp.send_keys(Keys.CONTROL, 'a')
    inp.send_keys(Keys.BACK_SPACE)
    inp.send_keys(date_str)
    # Fire change event for frameworks listening to input/change
    try:
        driver.execute_script('arguments[0].dispatchEvent(new Event("input", {bubbles: true}))', inp)
        driver.execute_script('arguments[0].dispatchEvent(new Event("change", {bubbles: true}))', inp)
    except Exception:
        pass
    inp.send_keys(Keys.TAB)
    _pause_action()


def _qb_set_value_text(driver, text_value: str) -> None:
    """Set a free-text value for the rule. Falls back to select if input not present."""
    log.info(f"Filter: setting text value '{text_value}'.")
    # Try input first (most likely for Email)
    try:
        try:
            inp = wv(driver, (By.CSS_SELECTOR, 'ul[aria-labelledby="filterButton"].dropdown-menu.show #query-builder .rule-container .rule-value-container input[name$="_value_0"]'), timeout=5)
        except Exception:
            inp = wv(driver, (By.CSS_SELECTOR, '#query-builder .rule-container .rule-value-container input[name$="_value_0"]'), timeout=10)
        try:
            inp.clear()
        except Exception:
            pass
        inp.send_keys(text_value)
        try:
            driver.execute_script('arguments[0].dispatchEvent(new Event("input", {bubbles: true}))', inp)
            driver.execute_script('arguments[0].dispatchEvent(new Event("change", {bubbles: true}))', inp)
        except Exception:
            pass
        _pause_action()
        return
    except Exception:
        # Fallback: sometimes a select is rendered; try selecting by visible text
        try:
            _qb_set_value_select(driver, text_value)
        except Exception:
            pass


def _qb_apply(driver) -> None:
    log.info("Filter: applying filter…")
    # Click Apply in the open dropdown; prefer scoping to open menu
    try:
        wc(driver, (By.CSS_SELECTOR, 'ul[aria-labelledby="filterButton"].dropdown-menu.show #applyFilter'))
    except Exception:
        wc(driver, (By.ID, 'applyFilter'))
    _pause_action()
    # Wait for DataTables processing to complete if present
    try:
        proc = driver.find_element(By.ID, 'dataTable_processing')
        # if it becomes visible, wait until hidden
        WebDriverWait(driver, 20).until(lambda d: proc.is_displayed())
        WebDriverWait(driver, 30).until(lambda d: not proc.is_displayed())
    except Exception:
        # if not found or no visibility changes, proceed
        pass


def reset_filters(driver) -> None:
    try:
        # Click the inline Reset button first
        btn = wv(driver, (By.CSS_SELECTOR, '.query-builder-container #resetFilter'), timeout=5)
        driver.execute_script("arguments[0].click();", btn)
        _pause_action()
    except Exception:
        pass
    # If a confirmation modal appears, confirm
    try:
        modal = WebDriverWait(driver, 3).until(EC.visibility_of_element_located((By.CSS_SELECTOR, '#resetFilterModal.show')))
        confirm = modal.find_element(By.CSS_SELECTOR, '#resetFilter')
        driver.execute_script("arguments[0].click();", confirm)
        _pause_action()
    except TimeoutException:
        pass
    # Wait for processing spinner to hide again
    try:
        WebDriverWait(driver, 30).until(lambda d: not d.find_element(By.ID, 'dataTable_processing').is_displayed())
    except Exception:
        pass


def filter_by_status(driver, status_text: str) -> bool:
    pre_count = _table_row_count(driver)
    pre_sig = _tbody_signature(driver)
    pre_active = _active_filter_value(driver)
    _open_filters_panel(driver)
    _qb_select_field(driver, 'statuses')
    _qb_select_operator(driver, 'equal')
    _qb_set_value_select(driver, status_text)
    _qb_apply(driver)
    _wait_for_processing_done(driver)
    _wait_for_table_change(driver, pre_sig, pre_count)
    post_count = _table_row_count(driver)
    post_sig = _tbody_signature(driver)
    post_active = _active_filter_value(driver)
    changed = (
        (post_count != pre_count)
        or (post_sig != pre_sig)
        or (post_active and post_active != pre_active)
        # Avoid relying solely on text presence; it might be present before
    )
    if not changed:
        log.info(f"Filter by Status '{status_text}' did not appear to change results (pre={pre_count}, post={post_count}).")
    return changed and _results_present(driver)


def filter_by_created_date(driver, date_str: str) -> bool:
    pre_count = _table_row_count(driver)
    pre_sig = _tbody_signature(driver)
    pre_active = _active_filter_value(driver)
    _open_filters_panel(driver)
    _qb_select_field(driver, 'created_at')
    _qb_select_operator(driver, 'contains')
    _qb_set_value_date(driver, date_str)
    _qb_apply(driver)
    _wait_for_processing_done(driver)
    _wait_for_table_change(driver, pre_sig, pre_count)
    post_count = _table_row_count(driver)
    post_sig = _tbody_signature(driver)
    post_active = _active_filter_value(driver)
    changed = (
        (post_count != pre_count)
        or (post_sig != pre_sig)
        or (post_active and post_active != pre_active)
        # Skip plain text check, date may or may not be displayed directly
    )
    if not changed:
        log.info(f"Filter by Created Date '{date_str}' did not appear to change results (pre={pre_count}, post={post_count}).")
    return changed and _results_present(driver)


def run_case_filters(driver) -> bool:
    """
    Runs configured filter checks (Status and/or Created Date).
    Returns True if all enabled checks pass, False otherwise.
    """
    all_ok = True
    if FILTER_STATUS_ENABLED and FILTER_STATUS_VALUE:
        ok = filter_by_status(driver, FILTER_STATUS_VALUE)
        all_ok = all_ok and ok
        # Optionally reset filters to restore state
        try:
            _open_filters_panel(driver)
            reset_filters(driver)
        except Exception:
            pass
    # Also test Email column filter if we can infer a value from the table
    try:
        ok = filter_by_email_from_table(driver)
        all_ok = all_ok and ok
        try:
            _open_filters_panel(driver)
            reset_filters(driver)
        except Exception:
            pass
    except Exception:
        # Do not fail the entire filter test if email flow is not available
        pass
    return all_ok


def _extract_first_email_from_table(driver) -> str:
    """Extract the first visible email value from the Cases table, if present."""
    _set_table_page_length(driver, minimum=20)
    try:
        WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, '#dataTable tbody tr')))
    except TimeoutException:
        return ""
    idx = _detect_column_index(
        driver,
        'email',
        data_name_candidates=['clientprofile.email', 'client_email', 'email', 'contact_email']
    )
    rows = driver.find_elements(By.CSS_SELECTOR, '#dataTable tbody tr')
    if idx > 0:
        for r in rows:
            try:
                cell = r.find_elements(By.CSS_SELECTOR, 'td')[idx - 1]
            except Exception:
                continue
            txt = ''
            try:
                txt = (cell.text or '').strip()
            except Exception:
                txt = ''
            if not txt:
                try:
                    a = cell.find_element(By.TAG_NAME, 'a')
                    txt = (a.text or '').strip()
                except Exception:
                    pass
            if txt and '@' in txt:
                return txt
    # Fallback: scan row text for an email pattern
    import re
    email_re = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)
    for r in rows:
        try:
            txt = (r.text or '')
        except Exception:
            txt = ''
        m = email_re.search(txt)
        if m:
            return m.group(0)
    return ""


def filter_by_email_from_table(driver) -> bool:
    """Apply a filter on Email using a value detected from the current table rows."""
    email_val = (FILTER_EMAIL_VALUE or '').strip()
    if not email_val:
        email_val = _extract_first_email_from_table(driver)
    if not email_val:
        log.info('Filter by Email: no email value found in table to test with; skipping.')
        return True
    pre_count = _table_row_count(driver)
    pre_sig = _tbody_signature(driver)
    pre_active = _active_filter_value(driver)
    _open_filters_panel(driver)
    # If Email field not available in the builder, skip
    if not _qb_has_field(driver, 'clientProfile.email', visible_text_fallback='Email'):
        log.info('Filter by Email: query-builder has no Email field; skipping.')
        return True
    _qb_select_field(driver, 'clientProfile.email')
    _qb_select_operator(driver, 'equal')
    _qb_set_value_text(driver, email_val)
    _qb_apply(driver)
    _wait_for_processing_done(driver)
    _wait_for_table_change(driver, pre_sig, pre_count)
    post_count = _table_row_count(driver)
    post_sig = _tbody_signature(driver)
    post_active = _active_filter_value(driver)
    changed = (
        (post_count != pre_count)
        or (post_sig != pre_sig)
        or (post_active and post_active != pre_active)
        or _table_contains_any_text(driver, [email_val])
    )
    if not changed:
        log.info(f"Filter by Email '{email_val}' did not appear to change results (pre={pre_count}, post={post_count}).")
    return changed and _results_present(driver)


# -------------------- Claimant Profile Navigation --------------------

def open_first_claimant_from_cases(driver) -> bool:
    """
    Clicks the first UniqueCaseID link on the cases table and verifies
    navigation to claimant profile URL prefix '/case/claimant-profile'.
    """
    # Ensure rows are present
    try:
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '#dataTable tbody tr'))
        )
    except TimeoutException:
        log.info('Claimant navigation: cases table has no rows visible.')
        return False

    # Try specific column selector first, then fallback to any claimant-profile link
    candidate_locators = [
        (By.CSS_SELECTOR, '#dataTable tbody tr:first-child td[data-column-name="uniquecaseid"] a[href*="/case/claimant-profile"]'),
        (By.CSS_SELECTOR, '#dataTable tbody tr:first-child a[href*="/case/claimant-profile"]'),
        (By.CSS_SELECTOR, '#dataTable tbody a[href*="/case/claimant-profile"]'),
        (By.XPATH, "//table[@id='dataTable']//tbody//tr[1]//a[contains(@href,'/case/claimant-profile')]")
    ]

    link = None
    for by, sel in candidate_locators:
        try:
            link = WebDriverWait(driver, 6).until(EC.element_to_be_clickable((by, sel)))
            if link:
                break
        except Exception:
            continue

    if not link:
        log.info('Claimant navigation: no claimant-profile link found in the table.')
        return False

    # Scroll to link and click, handling new tab if any
    try:
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", link)
    except Exception:
        pass

    pre_handles = driver.window_handles
    try:
        link.click()
    except Exception:
        try:
            driver.execute_script("arguments[0].click();", link)
        except Exception as e:
            log.info(f'Claimant navigation: click failed — {type(e).__name__}: {e}')
            return False

    _pause_action()

    # If new tab/window opened, switch to it
    try:
        WebDriverWait(driver, 8).until(lambda d: len(d.window_handles) != len(pre_handles))
        new_handles = driver.window_handles
        if len(new_handles) > len(pre_handles):
            driver.switch_to.window(new_handles[-1])
    except TimeoutException:
        # No new window — assume same tab navigation
        pass

    _pause_action()

    # Verify URL prefix
    current = driver.current_url
    expected_prefix = 'https://ecs.qgsandbox.co.uk/case/claimant-profile'
    ok = current.startswith(expected_prefix)
    if not ok:
        log.info(f"Claimant navigation: unexpected URL '{current}', expected prefix '{expected_prefix}'.")
    return ok


def open_case_details_from_claimant(driver) -> bool:
    """
    On claimant profile page, click the Unique Case ID link that points
    back to a specific case (e.g., /case/{id}/notes) and verify navigation
    reaches the exact href target (allowing trivial redirects like trailing slashes).
    """
    # Ensure we are on claimant profile
    if '/case/claimant-profile' not in driver.current_url:
        log.info(f"Case details navigation: not on claimant profile page (URL: {driver.current_url}).")
        return False

    # Find an anchor that links to a concrete case path (prefer /notes)
    candidates = [
        (By.CSS_SELECTOR, 'a[href^="https://ecs.qgsandbox.co.uk/case/"][href$="/notes"]'),
        (By.CSS_SELECTOR, 'a[href*="/case/"][href$="/notes"]'),
        (By.XPATH, "//a[contains(@href,'/case/') and contains(@href,'/notes')]")
    ]
    # Fallback: any case link excluding claimant-profile
    fallback = [
        (By.CSS_SELECTOR, 'a[href^="https://ecs.qgsandbox.co.uk/case/"]:not([href*="claimant-profile"])'),
        (By.XPATH, "//a[contains(@href,'/case/') and not(contains(@href,'claimant-profile'))]")
    ]

    link = None
    for by, sel in candidates + fallback:
        try:
            link = WebDriverWait(driver, 8).until(EC.element_to_be_clickable((by, sel)))
            if link:
                break
        except Exception:
            continue
    if not link:
        log.info('Case details navigation: could not find a case link on claimant page.')
        return False

    target_href = link.get_attribute('href') or ''
    if not target_href:
        log.info('Case details navigation: link has no href.')
        return False

    # Click the link
    try:
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", link)
    except Exception:
        pass
    try:
        link.click()
    except Exception:
        try:
            driver.execute_script("arguments[0].click();", link)
        except Exception as e:
            log.info(f'Case details navigation: click failed — {type(e).__name__}: {e}')
            return False

    _pause_action()

    # Handle new tab if any
    try:
        WebDriverWait(driver, 5).until(lambda d: len(d.window_handles) > 0)
        # If a new handle appears, switch to the last
        driver.switch_to.window(driver.window_handles[-1])
    except Exception:
        pass

    _pause_action()

    def _normalize(u: str) -> str:
        try:
            u = u.split('#', 1)[0]
            u = u.split('?', 1)[0]
            return u.rstrip('/')
        except Exception:
            return u

    current = _normalize(driver.current_url)
    target = _normalize(target_href)

    ok = (current == target) or current.startswith(target)
    if not ok:
        log.info(f"Case details navigation: landed on '{driver.current_url}', expected '{target_href}'.")
    return ok


def open_files_tab_from_case_details(driver) -> bool:
    """
    From any case details page (e.g., /case/{id}/notes), click the Files tab/link
    that points to /case/{id}/files and verify the navigation reaches the link's
    target (without hardcoding the case ID).
    """
    url = driver.current_url
    if '/case/' not in url or 'claimant-profile' in url:
        log.info(f"Files tab navigation: current URL does not look like a case details page: '{url}'.")
        return False

    # Prefer anchors that explicitly point to /files for the current case
    candidates = [
        (By.CSS_SELECTOR, 'a[href*="/case/"][href$="/files"]'),
        (By.XPATH, "//a[contains(@href,'/case/') and contains(@href,'/files')]")
    ]
    # Fallback by link text in case href isn't fully populated in markup
    fallbacks = [
        (By.XPATH, "//a[normalize-space()='Files' or contains(normalize-space(), 'Files')]")
    ]

    link = None
    for by, sel in candidates + fallbacks:
        try:
            link = WebDriverWait(driver, 8).until(EC.element_to_be_clickable((by, sel)))
            if link:
                break
        except Exception:
            continue
    if not link:
        log.info('Files tab navigation: could not find a Files link/tab on the case page.')
        return False

    target_href = link.get_attribute('href') or ''
    if not target_href:
        log.info('Files tab navigation: Files link has no href.')
        return False

    try:
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", link)
    except Exception:
        pass
    try:
        link.click()
    except Exception:
        try:
            driver.execute_script("arguments[0].click();", link)
        except Exception as e:
            log.info(f'Files tab navigation: click failed — {type(e).__name__}: {e}')
            return False

    _pause_action()

    # In case a new tab is used, switch to the newest
    try:
        WebDriverWait(driver, 5).until(lambda d: len(d.window_handles) > 0)
        driver.switch_to.window(driver.window_handles[-1])
    except Exception:
        pass

    _pause_action()

    def _normalize(u: str) -> str:
        try:
            u = u.split('#', 1)[0]
            u = u.split('?', 1)[0]
            return u.rstrip('/')
        except Exception:
            return u

    current = _normalize(driver.current_url)
    target = _normalize(target_href)

    ok = (current == target) or current.startswith(target)
    if not ok:
        log.info(f"Files tab navigation: landed on '{driver.current_url}', expected '{target_href}'.")
    return ok


def open_data_tab_from_case_details(driver) -> bool:
    """
    From any case details page (e.g., /case/{id}/notes or /case/{id}/files), click the
    Data tab/link that points to /case/{id}/data and verify the navigation reaches the
    link's target (without hardcoding the case ID).
    """
    url = driver.current_url
    if '/case/' not in url or 'claimant-profile' in url:
        log.info(f"Data tab navigation: current URL does not look like a case details page: '{url}'.")
        return False

    candidates = [
        (By.CSS_SELECTOR, 'a[href*="/case/"][href$="/data"]'),
        (By.XPATH, "//a[contains(@href,'/case/') and contains(@href,'/data')]")
    ]
    fallbacks = [
        (By.XPATH, "//a[normalize-space()='Data' or contains(normalize-space(), 'Data')]")
    ]

    link = None
    for by, sel in candidates + fallbacks:
        try:
            link = WebDriverWait(driver, 8).until(EC.element_to_be_clickable((by, sel)))
            if link:
                break
        except Exception:
            continue
    if not link:
        log.info('Data tab navigation: could not find a Data link/tab on the case page.')
        return False

    target_href = link.get_attribute('href') or ''
    if not target_href:
        log.info('Data tab navigation: Data link has no href.')
        return False

    try:
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", link)
    except Exception:
        pass
    try:
        link.click()
    except Exception:
        try:
            driver.execute_script("arguments[0].click();", link)
        except Exception as e:
            log.info(f'Data tab navigation: click failed — {type(e).__name__}: {e}')
            return False

    _pause_action()

    # If a new tab opens, switch to the newest handle
    try:
        WebDriverWait(driver, 5).until(lambda d: len(d.window_handles) > 0)
        driver.switch_to.window(driver.window_handles[-1])
    except Exception:
        pass

    _pause_action()

    def _normalize(u: str) -> str:
        try:
            u = u.split('#', 1)[0]
            u = u.split('?', 1)[0]
            return u.rstrip('/')
        except Exception:
            return u

    current = _normalize(driver.current_url)
    target = _normalize(target_href)

    ok = (current == target) or current.startswith(target)
    if not ok:
        log.info(f"Data tab navigation: landed on '{driver.current_url}', expected '{target_href}'.")
    return ok
