# Amazon Scraper Configuration
# Edit this file to change your settings

# ============================================
# AMAZON ACCOUNT CREDENTIALS
# ============================================
AMAZON_EMAIL = "isammlyndalagh@gmail.com"
AMAZON_PASSWORD = "123456789"

# ============================================
# DEFAULT PRODUCT SETTINGS
# ============================================
DEFAULT_ASIN = "B09B94RL1R"  # Amazon Echo Dot
DEFAULT_MAX_PAGES = 5

# ============================================
# SCRAPING SETTINGS
# ============================================
# Wait times (in seconds)
WAIT_BETWEEN_PAGES = 3
WAIT_AFTER_CLICK = 4
WAIT_FOR_REVIEWS = 2

# Browser settings
HEADLESS_MODE = False  # Set to True to hide browser window
BROWSER_WINDOW_SIZE = "maximized"  # or "1920,1080"

# ============================================
# OUTPUT SETTINGS
# ============================================
DEFAULT_OUTPUT_PREFIX = "amazon_reviews"

# Excel formatting
EXCEL_WRAP_TEXT = True
EXCEL_BOLD_HEADERS = True
EXCEL_AUTO_WIDTH = True

# ============================================
# ADVANCED SETTINGS
# ============================================
# Duplicate detection
CHECK_DUPLICATE_REVIEWS = True
MAX_DUPLICATE_CHECK_REVIEWERS = 3

# Debugging
SAVE_DEBUG_PAGES = True
VERBOSE_LOGGING = True

# ============================================
# NOTES
# ============================================
# - Change AMAZON_EMAIL and AMAZON_PASSWORD to your Amazon account
# - Change DEFAULT_ASIN to scrape different products
# - Set HEADLESS_MODE = True to run browser in background
# - Increase DEFAULT_MAX_PAGES to scrape more reviews
