"""Tests for group A (skills 02, 03, 05, 06), group C (15-20) and the refinance maths (32-34)."""

from dataclasses import replace
from datetime import date
from decimal import Decimal as D

import pytest

from loanpilot.dataset.config import AS_OF
from loanpilot.dataset.io import DATA_V1, contract_from_row, load_rate_source, prepayments_by_loan, read_csv
from loanpilot.engine import (
    PlanningRates,
    benchmark_changes,
    break_even,
    break_even_margin,
    constant_rate_schedule,
    link_benchmark,
    loan_status,
    new_events,
    next_reset,
    position_from_row,
    run_off,
    scan_offers,
    should_alert,
    switching_cost,
)
from loanpilot.privacy import mask
from loanpilot.rules import SECONDARY, VERIFIED, classify
from loanpilot.validation import validate_loan

NAMES = ["loans", "borrowers", "loan_offers", "lenders", "pricing_adjustments", "life_events", "benchmark_rates", "lender_internal_rates"]


@pytest.fixture(scope="module")
def t():
    return {n: read_csv(DATA_V1 / f"{n}.csv") for n in NAMES}


@pytest.fixture(scope="module")
def rates():
    return load_rate_source()


@pytest.fixture(scope="module")
def planning(rates):
    return PlanningRates(rates, AS_OF)


@pytest.fixture(scope="module")
def loans(t):
    return {r["loan_id"]: r for r in t["loans"]}


@pytest.fixture(scope="module")
def lender_type(t):
    return {l["lender_id"]: l["lender_type"] for l in t["lenders"]}


@pytest.fixture(scope="module")
def pos(t, loans, planning, lender_type):
    pp = prepayments_by_loan(t["life_events"])
    return lambda i: position_from_row(loans[i], planning, AS_OF, pp.get(i, []), lender_type=lender_type[loans[i]["lender_id"]])


# ---------------------------------------------------------------- 02 mask-personal-data
DOC = (
    "Borrower: Ravi Kumar, PAN ABCDE1234F, Aadhaar 2345 6789 0123. Mobile +91 9876543210, email ravi.k@example.com.\n"
    "A/c No. 001234567890, IFSC SBIN0001234. Address: 12 MG Road, Ahmedabad, PIN 380009.\n"
    "Loan amount Rs 5500000.00 (Rs 55,00,000), 300 months, repo + 3.40%. PAN ABCDE1234F. Sanctioned 2021-03-10, loan LN00001."
)


def test_mask_hides_every_kind_of_personal_data():
    r = mask(DOC, names=["Ravi Kumar"], addresses=["12 MG Road, Ahmedabad"])
    for secret in ["Ravi Kumar", "ABCDE1234F", "2345 6789 0123", "9876543210", "ravi.k@example.com", "001234567890",
                   "SBIN0001234", "12 MG Road", "380009"]:
        assert secret not in r.text
    assert r.text.count("[PAN-1]") == 2  # the same value gets the same placeholder
    assert r.counts["PAN"] == 1


def test_mask_keeps_loan_facts():
    r = mask(DOC)
    for fact in ["5500000.00", "55,00,000", "300 months", "3.40%", "2021-03-10", "LN00001"]:
        assert fact in r.text


def test_mask_lookup_is_private():
    r = mask(DOC)
    assert r.lookup["[PAN-1]"] == "ABCDE1234F"
    assert "ABCDE1234F" not in repr(r)


# Review finding H5: formats the first masker missed, and names as whole words only.
def test_mask_catches_indian_formats_and_whole_names():
    text = ("call 98765 43210, +91 98765 43210 or 09876543210; pan abcde1234f; UPI ravi@okicici; "
            "IFSC sbin0001234. Programme: Ram met ram.")
    r = mask(text, names=["Ram"])
    for secret in ["98765 43210", "09876543210", "abcde1234f", "ravi@okicici", "sbin0001234", "Ram met", "met ram"]:
        assert secret not in r.text
    assert r.counts["MOBILE"] == 1  # one number, written three ways
    assert "Programme" in r.text  # "Ram" inside a word is not a name
    assert r.text.count("[NAME]") == 2  # "Ram" and "ram" are the same person


# ---------------------------------------------------------------- 03 validate-loan-details
def test_every_dataset_loan_is_valid(t):
    for r in t["loans"]:
        assert validate_loan(r) == [], r["loan_id"]


@pytest.mark.parametrize(
    "change, field",
    [
        ({"original_tenure_months": "120", "loan_type": "car", "purpose": "personal"}, "original_tenure_months"),
        ({"sanctioned_amount_inr": "0"}, "sanctioned_amount_inr"),
        ({"spread_pct": "40"}, "spread_pct"),
        ({"first_emi_date": "2021-03-01"}, "first_emi_date"),
        ({"sanction_date": "2027-01-01", "first_emi_date": "2027-02-05"}, "sanction_date"),
        ({"sanction_date": "2015-06-01", "first_emi_date": "2015-07-05"}, "sanction_date"),
        ({"fixed_rate_pct": "9.00"}, "fixed_rate_pct"),
        ({"moratorium_months": "12"}, "moratorium_months"),
        ({"reset_frequency_months": "6"}, "reset_frequency_months"),
        ({"purpose": "business"}, "purpose"),
        ({"benchmark_type": ""}, "benchmark_type"),
        ({"loan_type": "gold"}, "loan_type"),
    ],
)
def test_validation_catches_each_problem(loans, change, field):
    problems = validate_loan({**loans["LN00001"], **change})
    assert field in {p.field for p in problems}


@pytest.mark.parametrize("field, value", [("sanction_date", "2021-03-30"), ("first_emi_date", "2021-04-29")])
def test_days_29_to_31_are_refused_clearly(loans, field, value):
    problems = validate_loan({**loans["LN00001"], field: value})
    assert any(p.field == field and "days 1 to 28" in p.reason for p in problems)


@pytest.mark.parametrize("value", ["abc", "-1", "999"])
def test_lock_in_months_is_checked(loans, value):
    assert "lock_in_months" in {p.field for p in validate_loan({**loans["LN00003"], "lock_in_months": value})}


def test_validation_reports_every_problem_at_once(loans):
    record = {**loans["LN00001"], "sanctioned_amount_inr": "", "original_tenure_months": "999", "spread_pct": "-1"}
    fields = {p.field for p in validate_loan(record)}
    assert {"sanctioned_amount_inr", "original_tenure_months", "spread_pct"} <= fields


def test_fixed_loan_must_not_have_a_benchmark(loans):
    assert "benchmark_type" in {p.field for p in validate_loan({**loans["LN00003"], "benchmark_type": "repo"})}


# ---------------------------------------------------------------- 05 classify-loan-for-rules
def test_dc08_business_loan_rules(loans, lender_type):
    c = classify(loans["LN00010"], lender_type["L11"])
    assert c.label == "floating / individual / business / sanctioned on or after 1 Jan 2026 / nbfc"
    assert [r.rule_id for r in c.rules] == ["R5", "R7", "R8"]  # no R3: reset choices cover personal-purpose loans only
    assert all(r.status == VERIFIED for r in c.rules if r.rule_id != "R8")  # checked against RBI (D-027)
    assert next(r for r in c.rules if r.rule_id == "R8").status == SECONDARY and not c.all_verified


def test_floating_personal_and_fixed_rules(loans, lender_type):
    assert [r.rule_id for r in classify(loans["LN00004"], lender_type["L01"]).rules] == ["R1", "R3", "R6", "R8"]
    assert [r.rule_id for r in classify(loans["LN00003"], lender_type["L10"]).rules] == ["R4", "R8"]


def test_business_loans_before_2026_get_r4_not_r5(t, lender_type):
    old = [r for r in t["loans"] if r["rate_type"] == "floating" and r["purpose"] == "business" and r["sanction_date"] < "2026-01-01"]
    assert old
    for r in old:
        ids = [x.rule_id for x in classify(r, lender_type[r["lender_id"]]).rules]
        assert ids[0] == "R4" and "R5" not in ids and "R3" not in ids, r["loan_id"]


def test_no_business_loan_is_given_reset_rights(t, lender_type):
    for r in t["loans"]:
        if r["purpose"] == "business":
            assert "R3" not in [x.rule_id for x in classify(r, lender_type[r["lender_id"]]).rules]


def test_fixed_bank_loan_is_not_flagged_for_the_benchmark_rule(loans, lender_type):
    fixed = {**loans["LN00003"], "lender_id": "L01", "sanction_date": "2018-01-10", "first_emi_date": "2018-02-05"}
    assert not classify(fixed, lender_type["L01"]).bank_loan_before_external_benchmark


def test_old_bank_loan_is_flagged_for_the_external_benchmark_rule(t, lender_type):
    mclr = next(r for r in t["loans"] if r["benchmark_type"] == "mclr")
    assert classify(mclr, lender_type[mclr["lender_id"]]).bank_loan_before_external_benchmark


def test_unclear_purpose_asks_the_person(loans, lender_type):
    with pytest.raises(ValueError, match="ask the person"):
        classify({**loans["LN00001"], "purpose": ""}, lender_type["L13"])


# ---------------------------------------------------------------- 06 link-benchmark-rate
def test_dc05_sanction_rate(loans, rates):
    link = link_benchmark(contract_from_row(loans["LN00005"]).terms, rates, stated_rate_pct=D("6.95"))
    assert link.benchmark_on_sanction == D("4.00") and link.sanction_rate_pct == D("6.95") and link.matches_stated_rate


def test_link_flags_a_different_stated_rate(loans, rates):
    assert link_benchmark(contract_from_row(loans["LN00005"]).terms, rates, D("7.25")).matches_stated_rate is False


def test_link_refuses_a_date_before_the_history(loans, rates):
    terms = replace(contract_from_row(loans["LN00005"]).terms, sanction_date=date(2010, 1, 1))
    with pytest.raises(ValueError, match="does not cover"):
        link_benchmark(terms, rates)


# ---------------------------------------------------------------- 15 detect-benchmark-change
def test_december_repo_hike_is_found(t):
    changes = benchmark_changes(date(2026, 11, 30), AS_OF, t["benchmark_rates"], t["lender_internal_rates"], t["loans"])
    repo = [c for c in changes if c.benchmark_type == "repo"]
    assert len(repo) == 1
    hike = repo[0]
    assert (hike.effective_date, hike.old_pct, hike.new_pct, hike.change_pct) == (date(2026, 12, 4), D("5.50"), D("6.00"), D("0.50"))
    assert {"LN00001", "LN00002", "LN00004", "LN00005"} <= set(hike.affected_loans)
    assert "LN00003" not in hike.affected_loans  # fixed rate
    assert len(hike.affected_loans) == sum(1 for r in t["loans"] if r["benchmark_type"] == "repo")


def test_mclr_and_reference_rate_changes_are_found(t):
    changes = benchmark_changes(date(2016, 4, 1), AS_OF, t["benchmark_rates"], t["lender_internal_rates"], t["loans"])
    internal = [c for c in changes if c.lender_id is not None]
    assert {c.benchmark_type for c in internal} == {"mclr", "lender_reference_rate"}
    for c in internal:
        assert c.old_pct != c.new_pct
        for loan_id in c.affected_loans:
            row = next(r for r in t["loans"] if r["loan_id"] == loan_id)
            assert row["lender_id"] == c.lender_id and row["benchmark_type"] == c.benchmark_type


def test_no_changes_in_a_quiet_window(t):
    changes = benchmark_changes(date(2026, 12, 4), AS_OF, t["benchmark_rates"], t["lender_internal_rates"], t["loans"])
    assert all(c.benchmark_type != "repo" for c in changes)


def test_a_gap_in_rate_data_stops_the_check(t):
    internal = [r for r in t["lender_internal_rates"] if not (r["lender_id"] == "L01" and r["effective_date"] == "2026-06-01")]
    with pytest.raises(ValueError, match="gap"):
        benchmark_changes(date(2026, 1, 1), AS_OF, t["benchmark_rates"], internal, t["loans"])


# ---------------------------------------------------------------- 16 calculate-next-reset-rate
def test_dc05_next_reset_picks_up_the_hike(loans, rates):
    info = next_reset(contract_from_row(loans["LN00005"]).terms, AS_OF, rates, AS_OF)
    assert info.current_rate_pct == D("8.45")
    assert info.next_reset == date(2027, 2, 18) and info.next_rate_pct == D("8.95") and info.change_pct == D("0.50")


def test_dc01_already_reset(loans, rates):
    info = next_reset(contract_from_row(loans["LN00001"]).terms, AS_OF, rates, AS_OF)
    assert info.last_reset == date(2026, 12, 10) and info.current_rate_pct == D("9.40") == info.next_rate_pct


def test_fixed_loan_has_no_reset(loans, rates):
    with pytest.raises(ValueError):
        next_reset(contract_from_row(loans["LN00003"]).terms, AS_OF, rates, AS_OF)


# ---------------------------------------------------------------- 17 detect-life-events
def test_dc04_bonus_is_picked_up(t):
    (event,) = new_events("B0004", date(2026, 11, 1), AS_OF, t["life_events"])
    assert event.event_type == "bonus" and event.amount == D("300000.00") and event.event_date == date(2026, 11, 28)


def test_events_come_in_date_order_and_bad_events_stop(t):
    events = new_events("B0004", date(2016, 1, 1), AS_OF, t["life_events"])
    assert [e.event_date for e in events] == sorted(e.event_date for e in events)
    bad = [{**t["life_events"][0], "borrower_id": "B9999", "event_type": "bonus", "amount_inr": "", "event_date": "2026-12-01"}]
    with pytest.raises(ValueError, match="without an amount"):
        new_events("B9999", date(2026, 11, 1), AS_OF, bad)


# ---------------------------------------------------------------- 32-34 refinance maths
def test_switching_cost_parts():
    c = switching_cost(D("1000000"), D("5000"), D("10000"), D("2"))
    # GST 18% on the fee and the foreclosure charge (D-026): 0.18 x (5,000 + 20,000) = 4,500
    assert (c.foreclosure_charge, c.gst, c.total, c.gst_included) == (D("20000.00"), D("4500.00"), D("39500.00"), True)
    free = switching_cost(D("1000000"), D("5000"), D("10000"), D("0"))
    assert free.foreclosure_charge == 0 and free.gst == D("900.00")


def test_switching_cost_refuses_negatives():  # second review N16
    for args in [(D("-1"), D("0"), D("0"), D("0")), (D("1000"), D("-5"), D("0"), D("0")), (D("1000"), D("0"), D("-5"), D("0"))]:
        with pytest.raises(ValueError):
            switching_cost(*args)


def test_break_even_adds_up(pos, planning):
    p = pos("LN00001")
    be = break_even(p, planning, D("8.35"), D("47000"))
    old = run_off(p, planning)
    assert be.months_left == old.months
    new = constant_rate_schedule(p.balance, D("8.35"), old.months, p.next_due)
    assert be.total_saving == old.total_paid - new.total_payments  # every month's saving, added up
    assert be.new_emi == new.emi
    assert be.net_saving == be.total_saving - D("47000")
    running, first = D(0), None
    for m in range(old.months):
        running += old.payments[m] - new.rows[m].payment
        if first is None and running >= D("47000"):
            first = m + 1
    assert first is not None and be.break_even_month == first
    before = sum(old.payments[m] - new.rows[m].payment for m in range(first - 1))
    assert before < D("47000")  # one month earlier it had not yet paid off


def test_no_saving_means_never(pos, planning):
    p = pos("LN00002")
    be = break_even(p, planning, D("8.45") + D("1"), D("12000"))
    assert be.break_even_month is None
    assert not break_even_margin(be).passed


def test_margin_limits(pos, planning):
    p = pos("LN00001")
    early = break_even_margin(break_even(p, planning, D("8.35"), D("47000")))
    assert early.passed
    late = break_even_margin(break_even(p, planning, D("9.30"), D("200000")))
    assert not late.passed


def test_should_alert():
    assert should_alert(D("1000"), None)
    assert not should_alert(D("1150"), D("1000"))
    assert should_alert(D("1250"), D("1000"))


# ---------------------------------------------------------------- 18 scan-better-offers
@pytest.fixture(scope="module")
def scan(t, rates, lender_type, pos):
    premiums = {(p["lender_type"], p["credit_score_band"]): D(p["premium_pct"]) for p in t["pricing_adjustments"]}
    score = {b["borrower_id"]: int(b["credit_score"]) for b in t["borrowers"]}

    def run(loan_id, borrower_id, foreclosure=None):
        p = pos(loan_id) if foreclosure is None else pos(loan_id).with_(foreclosure_charge_pct=foreclosure)
        return scan_offers(p, rates, AS_OF, score[borrower_id], t["loan_offers"], lender_type, premiums)
    return run


def test_dc01_switching_pays(scan):
    r = scan("LN00001", "B0001")
    assert r.current_rate_pct == D("9.40")  # after the 10 December reset
    assert r.candidates and r.reason is None
    best = r.candidates[0]
    assert best.new_rate_pct < r.current_rate_pct and best.margin.passed
    nets = [c.break_even.net_saving for c in r.candidates]
    assert nets == sorted(nets, reverse=True)


def test_dc02_too_late_to_switch(scan):
    r = scan("LN00002", "B0002")
    assert r.candidates == () and "11 months left" in r.reason


def test_a_foreclosure_charge_makes_switching_harder(scan):
    # As if the rules allowed a charge on DC01 (they do not): the bigger the charge, the fewer offers pass.
    free, small, big = scan("LN00001", "B0001"), scan("LN00001", "B0001", D("1")), scan("LN00001", "B0001", D("4"))
    assert free.candidates[0].cost.foreclosure_charge == 0
    assert len(free.candidates) > len(small.candidates) > 0
    assert small.candidates[0].cost.foreclosure_charge > 0
    assert small.candidates[0].break_even.break_even_month > free.candidates[0].break_even.break_even_month
    assert small.candidates[0].break_even.net_saving < free.candidates[0].break_even.net_saving
    assert big.candidates == () and big.reason == "no lower-rate offer passes the break-even check"


def test_scan_says_when_no_offer_is_cheaper(scan, pos, rates, t, lender_type):
    premiums = {(p["lender_type"], p["credit_score_band"]): D(p["premium_pct"]) for p in t["pricing_adjustments"]}
    cheap = pos("LN00001").with_(terms=replace(pos("LN00001").terms, spread_pct=D("0.50")))  # 6.50%: below every offer
    r = scan_offers(cheap, rates, AS_OF, 800, t["loan_offers"], lender_type, premiums)
    assert r.candidates == () and r.reason == "no offer has a lower rate than the current loan"


# ---------------------------------------------------------------- 20 report-loan-status
def test_dc05_status(loans, rates):
    s = loan_status(contract_from_row(loans["LN00005"]), rates, AS_OF, AS_OF)
    assert (s.rate_now_pct, s.emi, s.emis_paid, s.months_left_at_current_rate) == (D("8.45"), D("31361.24"), 61, 162)
    assert s.balance == D(loans["LN00005"]["outstanding_principal_inr"])
    assert s.months_left_projected == 171  # the next reset (18 Feb 2027) brings the December hike
    assert s.change_from_original_months == 61 + 171 - 180
    assert s.interest_paid_so_far > 0


# ---------------------------------------------------------------- second review
@pytest.mark.parametrize("text, kind", [
    ("GSTIN 24ABCDE1234F1Z5", "GSTIN"),  # N3: holds the PAN inside it
    ("PAN ABCDE 1234 F", "PAN"),
    ("call 98 76 54 32 10", "MOBILE"),
    ("call 9876-543-210", "MOBILE"),
    ("office 080-12345678", "MOBILE"),  # a landline is hidden too
])
def test_mask_catches_more_formats(text, kind):
    r = mask(text)
    assert r.counts and all(ch not in r.text for ch in ["1234", "5432", "43-2", "12345678"])


@pytest.mark.parametrize("text", ["ROI@8.50% p.a.", "Repo@5.50%+3.40%", "EMI Rs.31,361@8.45%", "Rs 75000 25000 and Rs.60000-90000",
                                  "Loan LN00001, EMI 40287.44, tenure 300 months, sanctioned 2021-03-10"])
def test_mask_leaves_loan_facts_alone(text):  # N7
    assert mask(text).text == text


def test_mask_is_fast_on_long_text():  # N18
    import time
    start = time.perf_counter()
    mask("a." * 25000)
    mask("1" * 50000)
    assert time.perf_counter() - start < 2
    with pytest.raises(ValueError):
        mask("x" * 400_000)


def test_scan_respects_the_lock_in(t, lender_type, rates, planning):  # N5
    premiums = {(p["lender_type"], p["credit_score_band"]): D(p["premium_pct"]) for p in t["pricing_adjustments"]}
    row = next(r for r in t["loans"] if r["loan_id"] == "LN00902")  # fixed personal loan, in lock-in until 2027
    p = position_from_row(row, planning, AS_OF, lender_type=lender_type[row["lender_id"]])
    assert p.in_lock_in
    r = scan_offers(p, rates, AS_OF, 800, t["loan_offers"], lender_type, premiums)
    assert r.candidates == () and "lock-in" in r.reason


@pytest.mark.parametrize("field", ["lock_in_months", "part_prepayment_charge_pct", "foreclosure_charge_pct"])
def test_blank_charges_pass_checks_and_rules_alike(loans, lender_type, field):  # N8
    from loanpilot.rules import allowed_terms, find_breaches
    row = {**loans["LN00003"], field: ""}
    assert validate_loan(row) == []
    terms = allowed_terms(row, lender_type["L10"])  # must not crash
    if field == "lock_in_months":
        assert terms.lock_in_end is None
    else:
        assert (terms.part_prepayment_pct if field.startswith("part") else terms.foreclosure_pct) == 0
    find_breaches(row, lender_type["L10"])
    missing = {k: v for k, v in loans["LN00003"].items() if k != field}
    allowed_terms(missing, lender_type["L10"])
