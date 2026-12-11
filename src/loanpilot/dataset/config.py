"""Fixed inputs of synthetic dataset v1. Changing anything here changes the dataset.

Ranges marked "to verify" in docs/data-dictionary.md are realistic choices, not checked
against published lender terms.
"""

from datetime import date

DATASET_VERSION = "1.0"
GENERATOR_VERSION = "1.0.0"
SEED = 20261211
AS_OF = date(2026, 12, 11)
EARLIEST_SANCTION = date(2016, 4, 1)
EXTERNAL_BENCHMARK_START = date(2019, 10, 1)  # banks: new floating loans linked to the repo rate
EMI_DAY = 5

BORROWER_COUNT = 1000
LENDER_COUNT = 16
RANDOM_SANCTION_LETTERS = 50

# --- Real data: RBI repo rate history, exactly as provided by the group -------------------
# Columns: effective date, repo rate (% a year), change (% points) as given in the source.
REPO_SOURCE_URL = "https://www.shriramfinance.in/fixed-deposit/articles/detailed-historical-repo-rate-trends-in-india"
REPO_HISTORY = [
    ("2015-01-15", "7.75", "-0.25"),
    ("2015-03-04", "7.50", "-0.25"),
    ("2015-06-02", "7.25", "-0.25"),
    ("2015-09-29", "6.75", "-0.50"),
    ("2016-04-05", "6.50", "-0.25"),
    ("2016-10-04", "6.25", "-0.25"),
    ("2017-08-02", "6.00", "-0.25"),
    ("2018-06-06", "6.25", "+0.25"),
    ("2018-08-01", "6.50", "+0.25"),
    ("2019-02-07", "6.25", "-0.25"),
    ("2019-04-04", "6.00", "-0.25"),
    ("2019-06-06", "5.75", "-0.25"),
    ("2019-08-07", "5.40", "-0.35"),
    ("2019-10-04", "5.15", "-0.25"),
    ("2020-03-27", "4.40", "-0.75"),
    ("2020-05-22", "4.00", "-0.40"),
    ("2020-08-06", "4.00", "0.00"),
    ("2020-10-09", "4.00", "0.00"),
    ("2022-05-04", "4.40", "+0.40"),
    ("2022-06-08", "4.90", "+0.50"),
    ("2022-08-05", "5.40", "+0.50"),
    ("2022-09-30", "5.90", "+0.50"),
    ("2022-12-07", "6.25", "+0.35"),
    ("2023-02-08", "6.50", "+0.25"),
    ("2023-06-08", "6.50", "0.00"),
    ("2024-10-09", "6.50", "0.00"),
    ("2024-12-06", "6.50", "0.00"),
    ("2025-02-07", "6.25", "-0.25"),
    ("2025-04-09", "6.00", "-0.25"),
    ("2025-06-06", "5.50", "-0.50"),
    ("2025-08-06", "5.50", "0.00"),
    ("2025-10-01", "5.50", "0.00"),
    ("2025-12-05", "5.25", "-0.25"),
    ("2026-02-06", "5.25", "0.00"),
    ("2026-04-08", "5.25", "0.00"),
    ("2026-06-05", "5.25", "0.00"),
    ("2026-08-05", "5.25", "0.00"),
    ("2026-10-07", "5.50", "+0.25"),
    ("2026-12-04", "6.00", "+0.50"),
]

# --- Lenders (fictional names) -------------------------------------------------------------
LENDERS = [
    ("L01", "Aravalli Bank", "public_bank"),
    ("L02", "Sonmarg Bank", "public_bank"),
    ("L03", "Chilika Bank", "public_bank"),
    ("L04", "Peacock Bank", "private_bank"),
    ("L05", "Tamarind Bank", "private_bank"),
    ("L06", "Kestrel Bank", "private_bank"),
    ("L07", "Monsoon Bank", "private_bank"),
    ("L08", "Banyan Home Finance", "housing_finance_company"),
    ("L09", "Courtyard Housing Finance", "housing_finance_company"),
    ("L10", "Saffron Credit", "nbfc"),
    ("L11", "Basalt Finance", "nbfc"),
    ("L12", "Lantern Finance", "nbfc"),
    ("L13", "Sparrow Small Finance Bank", "small_finance_bank"),
    ("L14", "Ember Small Finance Bank", "small_finance_bank"),
    ("L15", "Fernstack Loans", "fintech"),
    ("L16", "Larkline Credit", "fintech"),
]

BANK_TYPES = {"public_bank", "private_bank", "small_finance_bank"}

LOAN_TYPES = ["home", "car", "education", "personal", "business"]

PRODUCTS = {
    "public_bank": ["home", "car", "education", "personal", "business"],
    "private_bank": ["home", "car", "education", "personal", "business"],
    "housing_finance_company": ["home"],
    "nbfc": ["car", "education", "personal", "business"],
    "small_finance_bank": ["home", "car", "personal", "business"],
    "fintech": ["personal", "business"],
}

# How likely a borrower picks a lender of each type (relative weights).
LENDER_TYPE_WEIGHT = {
    "public_bank": 3.0,
    "private_bank": 3.0,
    "housing_finance_company": 1.5,
    "nbfc": 1.5,
    "small_finance_bank": 1.0,
    "fintech": 1.0,
}

# Where each lender type sits within a price range: 0 = cheapest end, 1 = dearest end.
PRICE_POSITION = {
    "public_bank": (0.00, 0.35),
    "private_bank": (0.15, 0.50),
    "housing_finance_company": (0.20, 0.55),
    "small_finance_bank": (0.40, 0.75),
    "nbfc": (0.45, 0.85),
    "fintech": (0.60, 1.00),
}

# --- Internal benchmarks (made up) -----------------------------------------------------------
# Internal rate for a month = repo rate in force 2 months earlier + a fixed lender margin.
INTERNAL_RATE_LAG_MONTHS = 2
MCLR_MARGIN = ("2.60", "3.00")  # banks
REFERENCE_RATE_MARGIN = ("3.00", "3.30")  # housing finance companies, NBFCs, fintechs

# --- Pricing for the best credit score band (made up) ----------------------------------------
# Floating: spread over the benchmark. Fixed: margin over the repo rate on the first of the month.
FLOATING_SPREAD = {
    "repo": {
        "home": ("2.50", "3.50"),
        "car": ("3.60", "5.20"),
        "education": ("4.10", "5.50"),
        "personal": ("6.10", "12.00"),
        "business": ("5.10", "7.50"),
    },
    "mclr": {
        "home": ("0.00", "0.60"),
        "car": ("0.90", "2.00"),
        "education": ("1.40", "2.50"),
        "personal": ("3.40", "8.00"),
        "business": ("2.40", "4.00"),
    },
    "lender_reference_rate": {
        "home": ("0.00", "0.30"),
        "car": ("0.50", "1.75"),
        "education": ("1.00", "2.20"),
        "personal": ("3.00", "12.00"),
        "business": ("2.00", "5.00"),
    },
}
FIXED_MARGIN = {
    "home": ("3.00", "3.60"),
    "car": ("3.50", "5.00"),
    "education": ("4.00", "5.50"),
    "personal": ("6.00", "15.00"),
    "business": ("5.00", "8.00"),
}
PRICE_STEP = "0.05"
MONTHLY_DRIFT_CHANCE = 0.10
MONTHLY_DRIFT_SIZE = 0.03

# Extra rate by credit score band, per lender type.
CREDIT_BANDS = ["750_and_above", "700_749", "650_699", "below_650"]
PREMIUM = {
    "public_bank": ["0.00", "0.10", "0.30", "0.60"],
    "private_bank": ["0.00", "0.10", "0.30", "0.60"],
    "small_finance_bank": ["0.00", "0.15", "0.40", "0.60"],
    "housing_finance_company": ["0.00", "0.15", "0.40", "0.65"],
    "nbfc": ["0.00", "0.25", "0.45", "0.65"],
    "fintech": ["0.00", "0.25", "0.45", "0.65"],
}

# --- Fees and contract terms (made up; typical values to verify) -----------------------------
# processing fee % range, minimum fee, maximum fee for banks (None = no cap), maximum for others
PROCESSING_FEE = {
    "home": (("0.25", "0.75"), "2000.00", "15000.00", None),
    "car": (("0.25", "1.00"), "1500.00", "10000.00", None),
    "education": (("0.00", "1.00"), "0.00", "10000.00", "10000.00"),
    "personal": (("1.00", "3.00"), "1000.00", None, None),
    "business": (("1.00", "2.50"), "5000.00", None, None),
}
# Fixed-rate contracts: part-prepayment %, foreclosure %, lock-in months
FIXED_CONTRACT = {
    "home": (("0.00", "2.00"), ("2.00", "3.00"), 0),
    "car": (("3.00", "5.00"), ("3.00", "5.00"), 6),
    "education": (("0.00", "2.00"), ("0.00", "2.00"), 0),
    "personal": (("2.00", "4.00"), ("3.00", "5.00"), 12),
    "business": (("2.00", "4.00"), ("2.00", "4.00"), 6),
}
# Floating-rate business contracts (floating loans for personal purposes carry no charges)
FLOATING_BUSINESS_CONTRACT = (("2.00", "4.00"), ("2.00", "4.00"), 6)
CHARGE_STEP = "0.50"

# --- Borrowers --------------------------------------------------------------------------------
CITY_TIERS = (["tier_1", "tier_2", "tier_3"], [0.40, 0.35, 0.25])
EMPLOYMENT = (
    ["salaried", "self_employed_professional", "self_employed_business"],
    [0.65, 0.15, 0.20],
)
MEDIAN_INCOME = {"tier_1": 85000, "tier_2": 55000, "tier_3": 38000}
EMPLOYMENT_INCOME_FACTOR = {"salaried": 1.0, "self_employed_professional": 1.3, "self_employed_business": 1.2}
INCOME_RANGE = (15000, 1000000)

# --- Loans ------------------------------------------------------------------------------------
LOANS_PER_BORROWER = ([1, 2, 3], [0.60, 0.30, 0.10])
LOAN_TYPE_WEIGHT = {"home": 0.30, "car": 0.20, "education": 0.10, "personal": 0.30, "business": 0.10}
FLOATING_SHARE = {"home": 0.90, "car": 0.20, "education": 0.50, "personal": 0.05, "business": 0.50}
AMOUNT_RANGE = {
    "home": (500000, 20000000),
    "car": (200000, 3000000),
    "education": (200000, 5000000),
    "personal": (50000, 2500000),
    "business": (200000, 10000000),
}
TENURE_CHOICES = {
    "home": ([60, 120, 180, 240, 300, 360], [0.05, 0.15, 0.25, 0.30, 0.15, 0.10]),
    "car": ([12, 24, 36, 48, 60, 72, 84], [0.03, 0.07, 0.20, 0.25, 0.30, 0.10, 0.05]),
    "education": ([60, 84, 120, 144, 180], [0.20, 0.25, 0.30, 0.15, 0.10]),
    "personal": ([12, 24, 36, 48, 60], [0.10, 0.25, 0.30, 0.20, 0.15]),
    "business": ([12, 24, 36, 60, 84, 120], [0.10, 0.15, 0.25, 0.25, 0.15, 0.10]),
}
MORATORIUM_CHOICES = [12, 18, 24, 30, 36, 42, 48, 54, 60]
MCLR_RESET_CHOICES = ([6, 12], [0.30, 0.70])
REPO_RESET_MONTHS = 3
REFERENCE_RESET_MONTHS = 3

# --- Offers -----------------------------------------------------------------------------------
MIN_SCORE_BY_LENDER_TYPE = {
    "public_bank": 700,
    "private_bank": 700,
    "housing_finance_company": 675,
    "small_finance_bank": 650,
    "nbfc": 650,
    "fintech": 650,
}
BALANCE_TRANSFER_EXTRA_SCORE = 25
BALANCE_TRANSFER_TYPES = ["home", "personal", "business"]
OTHER_CHARGES = {
    "home": ("10000", "25000"),
    "car": ("0", "2000"),
    "education": ("0", "0"),
    "personal": ("0", "0"),
    "business": ("5000", "15000"),
}
OFFER_VALID_FROM = date(2026, 12, 1)
OFFER_VALID_TO = date(2027, 2, 28)
EXPIRED_OFFER_COUNT = 10
EXPIRED_VALID_FROM = date(2026, 9, 1)
EXPIRED_VALID_TO = date(2026, 11, 30)
# Teaser offers: (loan type, rate type, is balance transfer, extra processing fee %)
TEASERS = [
    ("home", "floating", True, "1.00"),
    ("home", "fixed", False, "1.00"),
    ("car", "fixed", False, "1.50"),
    ("personal", "fixed", False, "2.00"),
    ("personal", "fixed", True, "2.00"),
    ("business", "floating", False, "1.50"),
]
TEASER_MARGIN_BELOW_LOWEST = "0.10"
TEASER_EXTRA_OTHER_CHARGES = "10000"
