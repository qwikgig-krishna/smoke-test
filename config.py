"""
Central configuration for the smoke-test suite.

How to use:
- Update `BASE`, `EMAIL`, and `PASSWORD` to point at the target environment.
- You can tune timeouts and micro-pauses if your env is faster/slower.
- Leave lists empty (e.g., `ADVANCED_SEARCH_PROFILE_IDS = []`) to skip that check.

Notes on stability vs. speed:
- `DEFAULT_TIMEOUT` governs explicit waits (visibility/clickable). Lowering it makes
  failures surface faster but may cause flakes on slow CI. 20–30s is a safe range.
- `ACTION_PAUSE_SECONDS` and `TAG_PAUSE_SECONDS` are small sleeps to let the UI
  settle between interactions; keep them small but non‑zero for reliability.
"""

# Target environment + credentials
BASE = "https://ecs.qgsandbox.co.uk"  # Root URL for the app under test
STAGE_START_URL = f"{BASE}/case"      # Entry page post-login used by some flows
EMAIL = "testuser@yopmail.com"        # Test account username/email
PASSWORD = "testuser@yopmail.com"     # Test account password

# Global explicit wait timeout (seconds) used by WebDriverWait
# Tip: Use 20–30 in shared/staging envs; can reduce locally if snappy.
DEFAULT_TIMEOUT = 25

# Advanced Search configuration
# - `ADVANCED_SEARCH_FIELD` value must match the <option value> the UI expects.
#   For this project, 'slug' corresponds to the "Profile ID" field.
# - `ADVANCED_SEARCH_PROFILE_IDS` accepts up to ~100 IDs; the test will enter
#   each as a chip/tag and verify the table updates. Use realistic IDs for your env.
# - Set this list to [] to skip the Advanced Search step.
ADVANCED_SEARCH_FIELD = "slug"  # Field: Profile ID
ADVANCED_SEARCH_PROFILE_IDS = [  # Example IDs; replace with valid ones for your data
    "P0A0B0D6O0L3",
    "P0A0B3B6A2S3",
    "P0A0B5D1U9L2",
    "P0A0D1A5M3D0",
    "P0A0D2A8M1P8",
    "P0A0D4R1I8A8",
    "P0A0D5A9M8Y2",
    "P0A0D6R2I8A9",
    "P0A0D6R3I5A9",
    "P0A0D9N7A1N0",
    "P0A0D9R9I0A8",
    "P0A0L0A4N3S6",
    "P0A0L1A0N4W8",
    "P0A0L1L7A2N7",
    "P0A0L2A1N7H9",
    "P0A0L2I4S2O2",
    "P0A0L2I9S3O0",
    "P0A0L2I9S6O0",
    "P0A0L4L3A9N9",
    "P0A0L5A4N5S4",
    "P0A0L7I3S5O3",
    "P0A0L8A4N9T1",
    "P0A0L8A7M6G4",
    "P0A0L8L7I6S0",
    "P0A0M0A7N3D8",
    "P0A0M1I6R7H1",
    "P0A0M2A1N5D0",
    "P0A0M2A4N9D3",
    "P0A0M3A5N3D0",
    "P0A0M4Y9B9O5",
    "P0A0M8B2E1R0",
    "P0A0M9A5N3D6",
    "P0A0M9A9N1D2",
    "P0A0N0D0R0E5",
    "P0A0N0D1R8E7",
    "P0A0N1D8R3E6",
    "P0A0N1N7A8K3",
    "P0A0N2D3R3E9",
    "P0A0N2G6E4L5",
    "P0A0N3D0R8E7",
    "P0A0N3D6R5E1",
    "P0A0N3T4H9O7",
    "P0A0N4G2E3L9",
    "P0A0N4T0H9O7",
    "P0A0N4T3H7O4",
    "P0A0N5G2E5L2",
    "P0A0N5N0D3A1",
    "P0A0N6A3S0Q2",
    "P0A0N6T8H8O9",
    "P0A0N7D0R3E6",
]

# Timing configuration
# - `ACTION_PAUSE_SECONDS`: tiny settling delay after major UI actions (click/apply)
# - `TAG_PAUSE_SECONDS`: small delay after each chip/tag is added (Advanced Search)
#   Keep this small; with 50–100 IDs even 0.25s adds up.
ACTION_PAUSE_SECONDS = 2.0
TAG_PAUSE_SECONDS = 0.25

# Filters configuration
# Enable individual filters independently. The test opens the filter builder,
# applies the specified rule, and verifies that the results change.

# Status filter:
# - `FILTER_STATUS_VALUE` must match the visible option text in the Status dropdown
#   (e.g., "Created", "Open", "Closed", etc.).
FILTER_STATUS_ENABLED = True
FILTER_STATUS_VALUE = "Created"

# Created Date filter:
# - Uses operator "equal" against a single date string in YYYY-MM-DD format.
# - Works with flatpickr/text input; the test sends keys then applies.
FILTER_CREATED_DATE_ENABLED = False
FILTER_CREATED_DATE_VALUE = "2024-01-01"

# Email filter (optional):
# - If set to a non-empty string, the Email filter will use this value.
# - If left empty, the test auto-detects an Email from the current table rows.
FILTER_EMAIL_VALUE = "yopmail.com"
