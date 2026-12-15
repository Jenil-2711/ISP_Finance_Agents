"""Tests for skills 37 and 38 (rule checks), skill 35 (same-lender repricing) and GST (R8)."""

from dataclasses import replace
from datetime import date
from decimal import Decimal as D

import pytest

from loanpilot.credit import credit_score_band
from loanpilot.dataset.config import AS_OF
from loanpilot.dataset.io import DATA_V1, load_rate_source, prepayments_by_loan, read_csv
from loanpilot.engine import PlanningRates, position_from_row, same_lender_repricing
from loanpilot.missing import MissingInformation
from loanpilot.engine.replan import charge, split_with_charge
from loanpilot.rules import GST_PCT, LENDER_LAYERS, RULES, SECONDARY, VERIFIED, find_breaches, gst_on, prepayment_charge


@pytest.fixture(scope="module")
def t():
    return {n: read_csv(DATA_V1 / f"{n}.csv") for n in ["loans", "lenders", "borrowers", "pricing_adjustments", "rate_table", "life_events"]}


@pytest.fixture(scope="module")
def loans(t):
    return {r["loan_id"]: r for r in t["loans"]}


@pytest.fixture(scope="module")
def ltype(t):
    return {l["lender_id"]: l["lender_type"] for l in t["lenders"]}


def check(loans, ltype, loan_id, on=AS_OF, kind="part_prepayment", amount=D("100000"), **changes):
    row = {**loans[loan_id], **changes}
    return prepayment_charge(row, ltype[row["lender_id"]], on, kind, amount)


# ---------------------------------------------------------------- rule statuses
def test_rule_statuses(t, ltype):
    assert all(RULES[f"R{i}"].status == VERIFIED for i in range(1, 8))
    assert RULES["R8"].status == SECONDARY and GST_PCT == 18
    from loanpilot.rules import classify
    for r in t["loans"]:  # every loan's rule list carries these statuses
        for rule in classify(r, ltype[r["lender_id"]]).rules:
            assert rule.status == (SECONDARY if rule.rule_id == "R8" else VERIFIED)


def test_every_nbfc_hfc_and_fintech_lender_has_a_layer(loans, ltype):
    non_banks = {lid for lid, kind in ltype.items() if kind in ("nbfc", "housing_finance_company", "fintech")}
    assert non_banks == set(LENDER_LAYERS)
    assert set(LENDER_LAYERS.values()) <= {"NBFC-UL", "NBFC-ML", "NBFC-BL"}
    for lender in ltype:  # a 2026 floating business loan from any lender gets a decision, never a hand-over
        d = check(loans, ltype, "LN00010", lender_id=lender)
        assert d.rules[0].rule_id == "R5"


# ---------------------------------------------------------------- 37 check-prepayment-charge-rules
def test_floating_personal_loans_never_pay_a_charge(t, ltype):
    for r in t["loans"]:
        if r["rate_type"] == "floating" and r["purpose"] == "personal":
            d = prepayment_charge(r, ltype[r["lender_id"]], AS_OF, "foreclosure", D("100000"))
            assert not d.allowed and d.total == 0 and not d.lock_in_applies, r["loan_id"]
            assert d.rules[0].rule_id == ("R2" if r["sanction_date"] >= "2026-01-01" else "R1")


def test_dc03_fixed_loan_pays_its_contract_charge_plus_gst(loans, ltype):
    d = check(loans, ltype, "LN00003")
    assert (d.allowed, d.pct, d.charge, d.gst, d.total) == (True, D("3.50"), D("3500.00"), D("630.00"), D("4130.00"))
    assert [r.rule_id for r in d.rules] == ["R4", "R8"]
    assert not d.in_lock_in  # the 12-month lock-in ended on 12 September 2026
    assert check(loans, ltype, "LN00003", on=date(2026, 6, 1)).in_lock_in


def test_dc03_foreclosure_uses_its_own_rate(loans, ltype):
    d = check(loans, ltype, "LN00003", kind="foreclosure", amount=D("604533.89"))
    assert d.pct == D("4.50") and d.charge == D("27204.03")


def test_dc08_business_loan_from_an_nbfc_ml_under_50_lakh(loans, ltype):
    d = check(loans, ltype, "LN00010")
    assert not d.allowed and d.total == 0 and not d.lock_in_applies
    assert "NBFC-ML" in d.reason and d.rules[0].rule_id == "R5"


@pytest.mark.parametrize(
    "lender, amount, allowed",
    [
        ("L01", "9000000", False),  # public bank: never
        ("L05", "9000000", False),  # private bank: never
        ("L13", "5000000", False),  # small finance bank, up to 50 lakh: no
        ("L13", "5000001", True),  # small finance bank, above 50 lakh: lender policy
        ("L11", "5000000", False),  # NBFC-ML up to 50 lakh
        ("L11", "6000000", True),  # NBFC-ML above 50 lakh
        ("L10", "9000000", False),  # NBFC-UL: never
        ("L12", "100000", True),  # NBFC-BL: lender policy
    ],
)
def test_business_floating_rules_by_lender(loans, ltype, lender, amount, allowed):
    d = check(loans, ltype, "LN00010", lender_id=lender, sanctioned_amount_inr=amount)
    assert d.allowed == allowed
    assert d.lock_in_applies == allowed


def test_business_floating_before_2026_follows_the_contract(loans, ltype):
    d = check(loans, ltype, "LN00010", sanction_date="2025-06-01", first_emi_date="2025-07-05", lender_id="L01")
    assert d.allowed and d.pct == D("3.50") and d.rules[0].rule_id == "R4"


def test_unknown_lender_layer_hands_over(loans):
    with pytest.raises(ValueError, match="hand over"):
        prepayment_charge({**loans["LN00010"], "lender_id": "L99"}, "nbfc", AS_OF, "part_prepayment", D("1"))


# ---------------------------------------------------------------- 38 flag-rule-breaches
def test_dc08_contract_terms_are_flagged(loans, ltype):
    breaches = find_breaches(loans["LN00010"], ltype["L11"])
    assert {b.term.split(" ")[0] for b in breaches} == {"part_prepayment_charge_pct", "foreclosure_charge_pct", "lock_in_months"}
    assert all(b.rule.rule_id == "R5" for b in breaches)


def test_breaches_across_the_dataset(t, ltype):
    flagged = {}
    for r in t["loans"]:
        for b in find_breaches(r, ltype[r["lender_id"]]):
            flagged.setdefault(r["loan_id"], []).append(b)
    # Only floating business loans from 2026 break a rule (their contracts predate the rule check).
    for loan_id in flagged:
        r = next(x for x in t["loans"] if x["loan_id"] == loan_id)
        assert r["rate_type"] == "floating" and r["purpose"] == "business" and r["sanction_date"] >= "2026-01-01"
    assert len(flagged) == 20
    assert not any(b.rule.rule_id == "R6" for bs in flagged.values() for b in bs)  # no post-2019 bank loan on MCLR


def test_clean_loans_have_no_breaches(loans, ltype):
    for loan_id in ["LN00001", "LN00003", "LN00004", "LN00009"]:
        assert find_breaches(loans[loan_id], ltype[loans[loan_id]["lender_id"]]) == ()


def test_post_2019_bank_loan_on_mclr_is_flagged(loans, ltype):
    breaches = find_breaches({**loans["LN00004"], "benchmark_type": "mclr", "reset_frequency_months": "12"}, ltype["L01"])
    assert [b.rule.rule_id for b in breaches] == ["R6"]


# ---------------------------------------------------------------- R8 GST
def test_gst_helpers():
    assert gst_on(D("5000")) == D("900.00")
    assert charge(D("100000"), D("3.5")) == D("4130.00")
    prepaid = split_with_charge(D("104130"), D("3.5"))
    assert prepaid == D("100000.00") and prepaid + charge(prepaid, D("3.5")) <= D("104130")
    assert split_with_charge(D("50000"), D("0")) == D("50000.00")


# ---------------------------------------------------------------- allowed terms (used by every re-planning skill)
def test_allowed_terms_follow_the_rules_not_the_contract(loans, ltype):
    from loanpilot.rules import allowed_terms
    dc08 = allowed_terms(loans["LN00010"], ltype["L11"])
    assert (dc08.part_prepayment_pct, dc08.foreclosure_pct, dc08.lock_in_end) == (0, 0, None)
    dc03 = allowed_terms(loans["LN00003"], ltype["L10"])
    assert (dc03.part_prepayment_pct, dc03.foreclosure_pct, dc03.lock_in_end) == (D("3.50"), D("4.50"), date(2026, 9, 12))


def test_bank_loan_on_a_reference_rate_after_2019_is_flagged(loans, ltype):
    row = {**loans["LN00004"], "benchmark_type": "lender_reference_rate"}
    assert [b.rule.rule_id for b in find_breaches(row, ltype["L01"])] == ["R6"]


# ---------------------------------------------------------------- 35 check-same-lender-repricing
def positions_on(t, loans, ltype, on):
    rates = PlanningRates(load_rate_source(), on)
    pp = prepayments_by_loan(t["life_events"])
    out = {}
    for i, r in loans.items():
        if r["benchmark_type"] != "mclr" or r["first_emi_date"] > on.isoformat():
            continue
        try:
            out[i] = position_from_row(r, rates, on, [p for p in pp.get(i, []) if p.event_date <= on], lender_type=ltype[r["lender_id"]])
        except ValueError:  # already closed on that date
            continue
    return rates, out


def premium(t, ltype, loans, loan_id):
    prem = {(p["lender_type"], p["credit_score_band"]): D(p["premium_pct"]) for p in t["pricing_adjustments"]}
    b = next(x for x in t["borrowers"] if x["borrower_id"] == loans[loan_id]["borrower_id"])
    return prem[(ltype[loans[loan_id]["lender_id"]], credit_score_band(int(b["credit_score"])))]


def reprice(p, rates, rate_table, premium_pct):
    """Repricing with the conversion fee given by the person (zero here); a missing fee stops (ADR 0001)."""
    return same_lender_repricing(p, rates, rate_table, premium_pct, D("0"))


@pytest.fixture(scope="module")
def mclr_today(t, loans, ltype):
    return positions_on(t, loans, ltype, AS_OF)


def test_repricing_uses_the_lenders_repo_spread(t, loans, ltype, mclr_today):
    rates, positions = mclr_today
    loan_id = sorted(positions)[0]
    p = positions[loan_id]
    rp = reprice(p, rates, t["rate_table"], premium(t, ltype, loans, loan_id))
    row = next(r for r in t["rate_table"] if r["month"] == "2026-12" and r["lender_id"] == p.terms.lender_id
               and r["loan_type"] == p.loan_type and r["rate_type"] == "floating")
    assert rp.new_spread_pct == D(row["spread_pct"]) + premium(t, ltype, loans, loan_id)
    assert rp.new_rate_pct == D("6.00") + rp.new_spread_pct  # repo 6.00% since 4 December 2026
    assert rp.conversion_fee == 0


def test_no_mclr_loan_gains_from_repricing_right_after_the_hikes(t, loans, ltype, mclr_today):
    rates, positions = mclr_today
    assert len(positions) == 129
    for loan_id, p in positions.items():
        rp = reprice(p, rates, t["rate_table"], premium(t, ltype, loans, loan_id))
        assert not rp.margin.passed, loan_id


def test_repricing_pays_when_repo_pricing_was_cheaper(t, loans, ltype):
    # Positions and rates on the same past date (April 2022, repo at 4.00%), with that month's rate table.
    rates, positions = positions_on(t, loans, ltype, date(2022, 4, 1))
    assert positions
    results = [reprice(p, rates, t["rate_table"], premium(t, ltype, loans, i)) for i, p in positions.items()]
    assert any(r.margin.passed for r in results)
    assert all(r.new_rate_pct == D("4.00") + r.new_spread_pct for r in results)


def test_repricing_says_who_may_switch(t, loans, ltype, mclr_today):
    # Expected straight from the data: a personal-purpose floating loan never pays a charge, so it may
    # switch; an older business loan may switch only if its contract has no charges.
    rates, positions = mclr_today
    for loan_id, p in positions.items():
        row = loans[loan_id]
        free = row["purpose"] == "personal" or (D(row["part_prepayment_charge_pct"]) == 0 and D(row["foreclosure_charge_pct"]) == 0)
        rp = reprice(p, rates, t["rate_table"], premium(t, ltype, loans, loan_id))
        assert rp.eligible == free, loan_id
    assert any(reprice(p, rates, t["rate_table"], D("0")).eligible for p in positions.values())


def test_repricing_is_not_open_during_a_lock_in(t, loans, ltype, mclr_today):  # second review N17
    rates, positions = mclr_today
    p = next(p for p in positions.values() if p.part_prepayment_charge_pct == 0 and p.foreclosure_charge_pct == 0)
    held = p.with_(lock_in_end=date(2100, 1, 1))
    assert not reprice(held, rates, t["rate_table"], D("0")).eligible


def test_repricing_refuses_a_repo_loan(t, loans, ltype):
    rates = PlanningRates(load_rate_source(), AS_OF)
    p = position_from_row(loans["LN00004"], rates, AS_OF, lender_type=ltype["L01"])
    with pytest.raises(ValueError, match="MCLR"):
        reprice(p, rates, t["rate_table"], D("0"))


def test_repricing_without_the_fee_stops_and_asks_instead_of_using_zero(t, loans, ltype, mclr_today):  # ADR 0001
    rates, positions = mclr_today
    loan_id = sorted(positions)[0]
    with pytest.raises(MissingInformation, match="fee your lender charges"):
        same_lender_repricing(positions[loan_id], rates, t["rate_table"], premium(t, ltype, loans, loan_id))
