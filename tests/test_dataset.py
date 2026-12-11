"""Validation tests for synthetic dataset v1 (docs/data-dictionary.md, section 11)."""

import hashlib
import json
import re
import statistics
from collections import defaultdict
from datetime import date
from decimal import Decimal as D

import pytest

from loanpilot.credit import BANDS, credit_score_band
from loanpilot.dataset import config as C
from loanpilot.dataset.generate import build
from loanpilot.dataset.io import DATA_V1, contract_from_row, load_rate_source, prepayments_by_loan, read_csv
from loanpilot.dates import add_months, month_label, month_start
from loanpilot.simulation import MAX_TENURE_MONTHS, simulate

# Test bounds: every effective rate must stay inside these, at every date. Not used by the generator.
RATE_BOUNDS = {
    "home": (D("6.50"), D("11.00")),
    "car": (D("7.50"), D("12.50")),
    "education": (D("8.00"), D("13.00")),
    "personal": (D("10.00"), D("24.00")),
    "business": (D("9.00"), D("16.00")),
}
TENURE_BOUNDS = {"home": (12, 360), "car": (12, 84), "education": (60, 180), "personal": (12, 60), "business": (12, 120)}

FILES = [
    "benchmark_rates.csv", "borrowers.csv", "fee_schedule.csv", "lender_internal_rates.csv", "lenders.csv",
    "life_events.csv", "loan_offers.csv", "loans.csv", "pricing_adjustments.csv", "rate_table.csv", "manifest.json",
]


@pytest.fixture(scope="module")
def data():
    tables = {name[:-4]: read_csv(DATA_V1 / name) for name in FILES if name.endswith(".csv")}
    tables["manifest"] = json.loads((DATA_V1 / "manifest.json").read_text())
    return tables


@pytest.fixture(scope="module")
def rates():
    return load_rate_source()


@pytest.fixture(scope="module")
def lender_type(data):
    return {l["lender_id"]: l["lender_type"] for l in data["lenders"]}


@pytest.fixture(scope="module")
def table(data):
    return {(r["month"], r["lender_id"], r["loan_type"], r["rate_type"]): r for r in data["rate_table"]}


@pytest.fixture(scope="module")
def simulated(data, rates):
    prepayments = prepayments_by_loan(data["life_events"])
    return {l["loan_id"]: simulate(contract_from_row(l), rates, prepayments.get(l["loan_id"], []), C.AS_OF) for l in data["loans"]}


# --- version 1 is fixed -----------------------------------------------------------------------

def test_checksums_match():
    lines = (DATA_V1 / "SHA256SUMS").read_text().splitlines()
    listed = {}
    for line in lines:
        digest, name = line.split("  ")
        listed[name] = digest
    assert sorted(listed) == sorted(FILES)
    for name, digest in listed.items():
        assert hashlib.sha256((DATA_V1 / name).read_bytes()).hexdigest() == digest, f"{name} has changed"


def test_generator_reproduces_files_exactly():
    for name, text in build().items():
        assert (DATA_V1 / name).read_text(encoding="utf-8") == text, f"{name} differs from a fresh run"


def test_manifest(data):
    m = data["manifest"]
    assert m["dataset_version"] == "1.0"
    assert m["as_of"] == "2026-12-11"
    assert m["seed"] == C.SEED
    for name, count in m["row_counts"].items():
        assert len(data[name[:-4]]) == count


# --- real benchmark data ----------------------------------------------------------------------

def test_benchmark_matches_provided_table(data):
    rows = data["benchmark_rates"]
    assert [(r["effective_date"], r["repo_rate_pct"]) for r in rows] == [(d, r) for d, r, _ in C.REPO_HISTORY]
    assert all(r["source_url"] == C.REPO_SOURCE_URL for r in rows)
    # The change column in the source must equal the difference between consecutive rates.
    for (_, before, _), (_, after, change) in zip(C.REPO_HISTORY, C.REPO_HISTORY[1:]):
        assert D(after) - D(before) == D(change)
    assert C.REPO_HISTORY[0][2] == "-0.25"  # from 8.00% before 15 January 2015


def test_benchmark_covers_dataset_period(rates):
    assert rates.benchmark.repo_on(C.EARLIEST_SANCTION) == D("6.75")
    assert rates.benchmark.repo_on(C.AS_OF) == D("6.00")


def test_internal_rates_follow_repo_with_fixed_margin(data, rates, lender_type):
    margins = defaultdict(set)
    for r in data["lender_internal_rates"]:
        month = date.fromisoformat(r["effective_date"])
        repo = rates.benchmark.repo_on(add_months(month, -C.INTERNAL_RATE_LAG_MONTHS))
        margins[r["lender_id"]].add(D(r["rate_pct"]) - repo)
        bank = lender_type[r["lender_id"]] in C.BANK_TYPES
        assert r["rate_kind"] == ("mclr_1y" if bank else "reference_rate")
    for lender_id, values in margins.items():
        assert len(values) == 1
        low, high = C.MCLR_MARGIN if lender_type[lender_id] in C.BANK_TYPES else C.REFERENCE_RATE_MARGIN
        assert D(low) <= values.pop() <= D(high)


# --- links and required fields ----------------------------------------------------------------

def test_links(data, lender_type):
    borrowers = {b["borrower_id"] for b in data["borrowers"]}
    loans = {l["loan_id"]: l for l in data["loans"]}
    assert len(data["borrowers"]) == 1000 and len(data["lenders"]) == 16
    assert 1400 <= len(data["loans"]) <= 1600
    for l in data["loans"]:
        assert l["borrower_id"] in borrowers
        assert l["loan_type"] in C.PRODUCTS[lender_type[l["lender_id"]]]
    for e in data["life_events"]:
        assert e["borrower_id"] in borrowers
        if e["loan_id"]:
            assert loans[e["loan_id"]]["borrower_id"] == e["borrower_id"]
    for o in data["loan_offers"]:
        assert o["loan_type"] in C.PRODUCTS[lender_type[o["lender_id"]]]


def test_floating_and_fixed_fields(data, lender_type):
    for l in data["loans"]:
        if l["rate_type"] == "floating":
            assert l["benchmark_type"] and l["spread_pct"] and l["reset_frequency_months"] and not l["fixed_rate_pct"]
            sanction = date.fromisoformat(l["sanction_date"])
            if lender_type[l["lender_id"]] in C.BANK_TYPES:
                expected = "repo" if sanction >= C.EXTERNAL_BENCHMARK_START else "mclr"
            else:
                expected = "lender_reference_rate"
            assert l["benchmark_type"] == expected
        else:
            assert l["rate_type"] == "fixed"
            assert l["fixed_rate_pct"] and not l["benchmark_type"] and not l["spread_pct"] and not l["reset_frequency_months"]
        assert (l["moratorium_months"] != "") == (l["loan_type"] == "education")
        assert l["purpose"] == ("business" if l["loan_type"] == "business" else "personal")


def test_dates(data):
    for l in data["loans"]:
        sanction = date.fromisoformat(l["sanction_date"])
        first_emi = date.fromisoformat(l["first_emi_date"])
        assert C.EARLIEST_SANCTION <= sanction < first_emi <= C.AS_OF
        assert first_emi.day == C.EMI_DAY
    for e in data["life_events"]:
        assert date.fromisoformat(e["event_date"]) <= C.AS_OF
    for r in data["rate_table"]:
        assert r["month"] <= month_label(C.AS_OF)


# --- pricing and rates ------------------------------------------------------------------------

def test_loan_price_follows_rate_table_and_premium(data, table, lender_type):
    premium = {(p["lender_type"], p["credit_score_band"]): D(p["premium_pct"]) for p in data["pricing_adjustments"]}
    assert len(premium) == 24
    for l in data["loans"]:
        row = table[(l["sanction_date"][:7], l["lender_id"], l["loan_type"], l["rate_type"])]
        extra = premium[(lender_type[l["lender_id"]], credit_score_band(int(l["credit_score_at_sanction"])))]
        if l["rate_type"] == "floating":
            assert row["benchmark_type"] == l["benchmark_type"]
            assert D(l["spread_pct"]) == D(row["spread_pct"]) + extra
        else:
            assert D(l["fixed_rate_pct"]) == D(row["fixed_rate_pct"]) + extra


def test_every_effective_rate_within_bounds(data, simulated):
    for l in data["loans"]:
        low, high = RATE_BOUNDS[l["loan_type"]]
        for rate in simulated[l["loan_id"]].rates_used:
            assert low <= rate <= high, (l["loan_id"], rate)


def test_tenure_within_bounds(data, simulated):
    for l in data["loans"]:
        low, high = TENURE_BOUNDS[l["loan_type"]]
        assert low <= int(l["original_tenure_months"]) <= high
        state = simulated[l["loan_id"]]
        assert state.emis_paid + state.remaining_tenure_months <= MAX_TENURE_MONTHS[l["loan_type"]]


def test_loan_state_matches_fresh_simulation(data, simulated):
    for l in data["loans"]:
        state = simulated[l["loan_id"]]
        assert state.closed_on is None
        assert D(l["emi_inr"]) == state.emi
        assert D(l["outstanding_principal_inr"]) == state.outstanding_principal
        assert int(l["remaining_tenure_months"]) == state.remaining_tenure_months
        assert state.outstanding_principal > 0 and state.remaining_tenure_months >= 1


def test_processing_fee_follows_schedule(data):
    fees = {(f["lender_id"], f["loan_type"], f["rate_type"]): f for f in data["fee_schedule"]}
    for l in data["loans"]:
        f = fees[(l["lender_id"], l["loan_type"], l["rate_type"])]
        value = (D(l["sanctioned_amount_inr"]) * D(f["processing_fee_pct"]) / 100).quantize(D("0.01"))
        value = max(value, D(f["processing_fee_min_inr"]))
        if f["processing_fee_max_inr"]:
            value = min(value, D(f["processing_fee_max_inr"]))
        assert D(l["processing_fee_paid_inr"]) == value
        for column in ("part_prepayment_charge_pct", "foreclosure_charge_pct", "lock_in_months"):
            assert l[column] == f[column]


# --- offers -----------------------------------------------------------------------------------

def headline(offer, rates):
    if offer["rate_type"] == "fixed":
        return D(offer["fixed_rate_pct"])
    return rates.benchmark_on(offer["benchmark_type"], offer["lender_id"], C.AS_OF) + D(offer["spread_pct"])


def test_offers_match_rate_table(data, table):
    fees = {(f["lender_id"], f["loan_type"], f["rate_type"]): f for f in data["fee_schedule"]}
    for o in data["loan_offers"]:
        row = table[(o["valid_from"][:7], o["lender_id"], o["loan_type"], o["rate_type"])]
        column = "spread_pct" if o["rate_type"] == "floating" else "fixed_rate_pct"
        fee = D(fees[(o["lender_id"], o["loan_type"], o["rate_type"])]["processing_fee_pct"])
        if o["is_teaser"] == "true":
            assert D(o[column]) == D(row[column]) - D(o["teaser_discount_pct"])
            assert D(o["teaser_discount_pct"]) > 0
            assert D(o["processing_fee_pct"]) > fee
        else:
            assert D(o[column]) == D(row[column])
            assert o["teaser_discount_pct"] == ""
            assert D(o["processing_fee_pct"]) == fee
        assert o["valid_from"] < o["valid_to"]


def test_offers_include_expired_and_teasers(data):
    expired = [o for o in data["loan_offers"] if date.fromisoformat(o["valid_to"]) < C.AS_OF]
    teasers = [o for o in data["loan_offers"] if o["is_teaser"] == "true"]
    assert len(expired) == C.EXPIRED_OFFER_COUNT
    assert len(teasers) == len(C.TEASERS)


def test_teaser_has_lowest_headline_in_its_group(data, rates):
    open_offers = [o for o in data["loan_offers"] if date.fromisoformat(o["valid_to"]) >= C.AS_OF]
    for t in (o for o in open_offers if o["is_teaser"] == "true"):
        group = [o for o in open_offers if (o["loan_type"], o["rate_type"], o["is_balance_transfer"]) ==
                 (t["loan_type"], t["rate_type"], t["is_balance_transfer"]) and o["is_teaser"] == "false"]
        assert headline(t, rates) < min(headline(o, rates) for o in group)


def test_open_offer_headlines_within_bounds(data, rates):
    for o in data["loan_offers"]:
        if date.fromisoformat(o["valid_to"]) >= C.AS_OF:
            low, high = RATE_BOUNDS[o["loan_type"]]
            assert low <= headline(o, rates) <= high, o["offer_id"]


# --- events -----------------------------------------------------------------------------------

def test_event_fields(data):
    loans = {l["loan_id"]: l for l in data["loans"]}
    for e in data["life_events"]:
        if e["event_type"] == "part_prepayment":
            assert e["loan_id"] and e["amount_inr"] and e["prepayment_option"] in ("reduce_tenure", "reduce_emi")
            loan = loans[e["loan_id"]]
            unlocked = add_months(date.fromisoformat(loan["sanction_date"]), int(loan["lock_in_months"]))
            assert date.fromisoformat(e["event_date"]) >= unlocked
        elif e["event_type"] == "bonus":
            assert e["amount_inr"] and not e["loan_id"] and not e["new_monthly_net_income_inr"]
        else:
            assert e["event_type"] == "income_change"
            assert e["new_monthly_net_income_inr"] and not e["loan_id"] and not e["amount_inr"]


def test_income_matches_latest_income_change(data):
    latest = {}
    for e in sorted(data["life_events"], key=lambda e: e["event_date"]):
        if e["event_type"] == "income_change":
            latest[e["borrower_id"]] = e["new_monthly_net_income_inr"]
    for b in data["borrowers"]:
        if b["borrower_id"] in latest:
            assert b["monthly_net_income_inr"] == latest[b["borrower_id"]]


# --- sensible patterns ------------------------------------------------------------------------

def test_better_credit_pays_less(data):
    for loan_type in ("home", "personal"):
        rates_by_band = defaultdict(list)
        for l in data["loans"]:
            if l["loan_type"] == loan_type and l["rate_type"] == ("floating" if loan_type == "home" else "fixed"):
                value = D(l["spread_pct"] or l["fixed_rate_pct"])
                rates_by_band[credit_score_band(int(l["credit_score_at_sanction"]))].append(float(value))
        assert statistics.mean(rates_by_band["750_and_above"]) < statistics.mean(rates_by_band["650_699"])


def test_larger_loans_go_to_higher_incomes(data):
    income = {b["borrower_id"]: float(b["monthly_net_income_inr"]) for b in data["borrowers"]}
    for loan_type in ("home", "personal"):
        pairs = [(income[l["borrower_id"]], float(l["sanctioned_amount_inr"])) for l in data["loans"] if l["loan_type"] == loan_type]
        x, y = zip(*pairs)
        assert statistics.correlation(x, y) > 0.3


def test_credit_score_rises_with_income(data):
    x = [float(b["monthly_net_income_inr"]) for b in data["borrowers"]]
    y = [float(b["credit_score"]) for b in data["borrowers"]]
    assert statistics.correlation(x, y) > 0


# --- privacy ----------------------------------------------------------------------------------

PATTERNS = {
    "id": r"(B\d{4}|L\d{2}|LN\d{5}|EV\d{5}|OF\d{4}|SL\d{4}|DC\d{2})?",
    "date": r"(\d{4}-\d{2}-\d{2})?",
    "month": r"\d{4}-\d{2}",
    "number": r"(-?\d+(\.\d{2})?)?",
    "word": r"([a-z0-9_]+)?",
}
COLUMN_KIND = {
    "lender_name": None, "source_url": None,
    "borrower_id": "id", "lender_id": "id", "loan_id": "id", "event_id": "id", "offer_id": "id",
    "sanction_letter_id": "id", "demo_case_id": "id", "month": "month",
}


def column_kind(name: str) -> str | None:
    if name in COLUMN_KIND:
        return COLUMN_KIND[name]
    if "date" in name or name in ("valid_from", "valid_to"):
        return "date"
    if name.endswith(("_inr", "_pct", "_months")) or name in ("age", "credit_score", "credit_score_at_sanction", "min_credit_score"):
        return "number"
    return "word"


def test_no_personal_looking_data(data):
    for name, rows in data.items():
        if name == "manifest":
            continue
        for row in rows:
            for column, value in row.items():
                kind = column_kind(column)
                if kind is not None:
                    assert re.fullmatch(PATTERNS[kind], value), (name, column, value)
    assert [l["lender_name"] for l in data["lenders"]] == [name for _, name, _ in C.LENDERS]


# --- demo cases and sanction letters ----------------------------------------------------------

def test_demo_cases(data):
    demo = {b["borrower_id"]: b["demo_case_id"] for b in data["borrowers"] if b["is_demo_case"] == "true"}
    assert demo == {f"B{n:04d}": f"DC{n:02d}" for n in range(1, 9)}
    assert all(b["demo_case_id"] == "" for b in data["borrowers"] if b["is_demo_case"] == "false")
    with_loans = {l["borrower_id"] for l in data["loans"]}
    assert set(demo) <= with_loans


def test_sanction_letter_ids(data):
    ids = [l["sanction_letter_id"] for l in data["loans"] if l["sanction_letter_id"]]
    assert len(ids) == len(set(ids)) == 60
    demo = {b["borrower_id"] for b in data["borrowers"] if b["is_demo_case"] == "true"}
    assert all(l["sanction_letter_id"] for l in data["loans"] if l["borrower_id"] in demo)
