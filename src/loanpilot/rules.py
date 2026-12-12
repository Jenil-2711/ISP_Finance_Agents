"""Group G and skill 05: the Indian rules that apply to a loan.

Rules R1-R7 were checked against official RBI sources on 12 December 2026 (decision D-027);
the sources are listed in docs/assumptions-and-rules.md. R8 (GST at 18%) is supported by lender
and tax sources but not yet by an official GST notification (D-026). Every result carries the
status of the rules it used.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .money import ZERO, to_paise

TO_VERIFY = "to verify"
VERIFIED = "verified"
SECONDARY = "secondary sources only"

DIRECTIONS_2025_START = date(2026, 1, 1)
EXTERNAL_BENCHMARK_START = date(2019, 10, 1)
BANK_TYPES = ("public_bank", "private_bank", "small_finance_bank")
NON_BANK_TYPES = ("housing_finance_company", "nbfc", "fintech")


@dataclass(frozen=True)
class Rule:
    rule_id: str
    text: str
    status: str = TO_VERIFY


RULES = {
    "R1": Rule("R1", "Banks and NBFCs may not charge foreclosure or part-prepayment charges on floating-rate term loans to individuals for purposes other than business (RBI 2012, 2014, 2019).", VERIFIED),
    "R2": Rule("R2", "RBI (Pre-payment Charges on Loans) Directions, 2025, para 5(i): for loans sanctioned or renewed on or after 1 January 2026, no pre-payment charges on floating-rate loans to individuals for non-business purposes, whatever the source of funds and without any minimum lock-in period.", VERIFIED),
    "R3": Rule("R3", "At a floating-rate reset on an EMI-based personal loan (home, car, education, personal), the lender must offer a higher EMI, a longer tenure or a mix, and the option to prepay; a switch to a fixed rate is offered at the lender's option since 1 October 2025. A longer tenure must not cause negative amortisation (RBI 2023, amended 2025).", VERIFIED),
    "R4": Rule("R4", "Fixed-rate loans: charges follow the lender's policy and must be disclosed in the sanction letter and loan agreement (and the Key Facts Statement); undisclosed charges may not be levied; for term loans the charge is on the amount prepaid (2025 Directions, paras 6 and 9).", VERIFIED),
    "R5": Rule("R5", "2025 Directions, para 5(ii): floating-rate business loans to individuals and MSEs sanctioned on or after 1 January 2026: no charges at all for commercial banks (not small finance banks) and NBFC-UL; no charges up to a sanctioned amount of Rs 50 lakh for small finance banks and NBFC-ML; otherwise the lender's disclosed policy applies. Where no charge is allowed, no lock-in either.", VERIFIED),
    "R6": Rule("R6", "Banks must link new floating-rate retail and MSE loans from 1 October 2019 to an external benchmark, reset at least every 3 months; existing MCLR loans continue until repayment or renewal (RBI, 4 September 2019).", VERIFIED),
    "R7": Rule("R7", "The external-benchmark rule covers banks only, so housing finance companies and NBFCs may price floating loans on their own reference rate.", VERIFIED),
    "R8": Rule("R8", "GST at 18% is charged on processing fees and on prepayment or foreclosure charges, not on the loan amount or interest.", SECONDARY),
}

GST_PCT = Decimal("18")  # R8, decision D-026
RS_50_LAKH = Decimal("5000000")

# NBFC layer of each made-up NBFC, HFC and fintech lender (decision D-025, proposed by Claude and
# open to change by the group). Banks need no layer. HFCs and fintech lenders are NBFCs.
LENDER_LAYERS = {
    "L08": "NBFC-ML",  # Banyan Home Finance (HFC)
    "L09": "NBFC-ML",  # Courtyard Housing Finance (HFC)
    "L10": "NBFC-UL",  # Saffron Credit
    "L11": "NBFC-ML",  # Basalt Finance (demo case DC08)
    "L12": "NBFC-BL",  # Lantern Finance
    "L15": "NBFC-BL",  # Fernstack Loans (fintech)
    "L16": "NBFC-BL",  # Larkline Credit (fintech)
}


def gst_on(amount: Decimal) -> Decimal:
    """GST on a fee or charge (R8)."""
    return to_paise(amount * GST_PCT / Decimal(100))


@dataclass(frozen=True)
class RuleCategory:
    rate_type: str
    purpose: str  # personal or business
    lender_type: str
    is_bank: bool
    sanctioned_on_or_after_2026: bool
    bank_loan_before_external_benchmark: bool
    rules: tuple[Rule, ...]

    @property
    def label(self) -> str:
        return " / ".join([
            self.rate_type, "individual", "business" if self.purpose == "business" else "non-business",
            "sanctioned on or after 1 Jan 2026" if self.sanctioned_on_or_after_2026 else "sanctioned before 1 Jan 2026",
            self.lender_type,
        ])

    @property
    def all_verified(self) -> bool:
        return all(r.status == VERIFIED for r in self.rules)


def classify(loan: dict[str, str], lender_type: str) -> RuleCategory:
    """Skill 05. Which rules apply, from the loan's rate type, purpose, sanction date and lender type.

    All borrowers in LoanPilot are individuals (salaried or self-employed); the loan's purpose,
    not the borrower's employment, decides whether the business-loan rules apply.
    """
    rate_type, purpose = loan["rate_type"], loan["purpose"]
    if purpose not in ("personal", "business"):
        raise ValueError("the purpose is unclear: ask the person whether the loan is for personal use or business")
    sanction = date.fromisoformat(loan["sanction_date"])
    is_bank = lender_type in BANK_TYPES
    ids = []
    if rate_type == "floating":
        if purpose == "personal":
            ids.append("R1")
            if sanction >= DIRECTIONS_2025_START:
                ids.append("R2")
            ids.append("R3")  # reset choices cover EMI-based personal-purpose loans only
        elif sanction >= DIRECTIONS_2025_START:
            ids.append("R5")
        else:
            ids.append("R4")  # business loans before 2026: the disclosed contract charge
        ids.append("R6" if is_bank else "R7")
    else:
        ids.append("R4")
    ids.append("R8")
    return RuleCategory(
        rate_type=rate_type,
        purpose=purpose,
        lender_type=lender_type,
        is_bank=is_bank,
        sanctioned_on_or_after_2026=sanction >= DIRECTIONS_2025_START,
        bank_loan_before_external_benchmark=rate_type == "floating" and is_bank and sanction < EXTERNAL_BENCHMARK_START,
        rules=tuple(RULES[i] for i in ids),
    )


# ---------------------------------------------------------------- 37 check-prepayment-charge-rules
@dataclass(frozen=True)
class ChargeDecision:
    kind: str  # part_prepayment or foreclosure
    allowed: bool  # may the lender charge anything?
    pct: Decimal  # the % that may be charged (0 when not allowed)
    charge: Decimal  # pct x base, before GST
    gst: Decimal
    lock_in_applies: bool
    in_lock_in: bool
    rules: tuple[Rule, ...]
    reason: str

    @property
    def total(self) -> Decimal:
        return self.charge + self.gst


def _business_floating_ban(lender_type: str, lender_id: str, sanctioned_amount: Decimal) -> tuple[bool, str]:
    """R5: is every pre-payment charge banned for this floating business loan (2026 onwards)?"""
    if lender_type in ("public_bank", "private_bank"):
        return True, "commercial bank: no charges on floating business loans"
    layer = LENDER_LAYERS.get(lender_id)
    if lender_type == "small_finance_bank" or layer == "NBFC-ML":
        who = "small finance bank" if lender_type == "small_finance_bank" else "NBFC-ML"
        if sanctioned_amount <= RS_50_LAKH:
            return True, f"{who}, sanctioned up to Rs 50 lakh: no charges"
        return False, f"{who}, sanctioned above Rs 50 lakh: the lender's disclosed policy applies"
    if layer == "NBFC-UL":
        return True, "NBFC-UL: no charges on floating business loans"
    if layer == "NBFC-BL":
        return False, "NBFC-BL: the lender's disclosed policy applies"
    raise ValueError(f"no NBFC layer recorded for lender {lender_id}; hand over")


@dataclass(frozen=True)
class AllowedTerms:
    """What the rules allow for a loan, whatever the contract says (skill 37)."""

    part_prepayment_pct: Decimal  # 0 when no charge is allowed
    foreclosure_pct: Decimal
    lock_in_end: date | None  # None when no lock-in may apply
    rules: tuple[Rule, ...]
    reason: str

    @property
    def charges_allowed(self) -> bool:
        return self.part_prepayment_pct > 0 or self.foreclosure_pct > 0


def _blank_zero(loan: dict[str, str], field: str) -> Decimal:
    """A missing or blank charge or lock-in means none (as the loan checks treat it)."""
    return Decimal((loan.get(field) or "").strip() or "0")


def in_lock_in(lock_in_end: date | None, on: date) -> bool:
    """The one lock-in test used everywhere: prepaying on `on` is not allowed before the lock-in ends."""
    return lock_in_end is not None and on < lock_in_end


def allowed_terms(loan: dict[str, str], lender_type: str) -> AllowedTerms:
    """Skill 37, part 1. The charges and lock-in the rules allow for this loan."""
    classify(loan, lender_type)  # checks the purpose is known
    sanction = date.fromisoformat(loan["sanction_date"])
    rate_type, purpose = loan["rate_type"], loan["purpose"]
    if rate_type == "floating" and purpose == "personal":
        rule_ids = ["R2"] if sanction >= DIRECTIONS_2025_START else ["R1"]
        allowed, reason = False, "floating-rate loan to an individual for a non-business purpose: no charges"
    elif rate_type == "floating" and sanction >= DIRECTIONS_2025_START:
        banned, reason = _business_floating_ban(lender_type, loan["lender_id"], Decimal(loan["sanctioned_amount_inr"]))
        rule_ids, allowed = ["R5"], not banned
    elif rate_type == "floating":
        rule_ids, allowed = ["R4"], True
        reason = "floating business loan sanctioned before 2026: the 2025 Directions do not apply; the disclosed contract charge applies"
    else:
        rule_ids, allowed = ["R4"], True
        reason = "fixed-rate loan: the disclosed contract charge applies"
    lock_months = int(_blank_zero(loan, "lock_in_months"))
    lock_end = _add_months(sanction, lock_months) if allowed and lock_months > 0 else None
    return AllowedTerms(
        _blank_zero(loan, "part_prepayment_charge_pct") if allowed else ZERO,
        _blank_zero(loan, "foreclosure_charge_pct") if allowed else ZERO,
        lock_end,
        tuple(RULES[i] for i in rule_ids),
        reason,
    )


def prepayment_charge(loan: dict[str, str], lender_type: str, on: date, kind: str, base_amount: Decimal) -> ChargeDecision:
    """Skill 37. May a part-prepayment or foreclosure charge be levied on `on`, and how much?

    base_amount: the amount prepaid (part-prepayment) or the outstanding paid off (foreclosure).
    The % comes from the contract (the disclosed charge); the rules decide whether it may be used.
    """
    if kind not in ("part_prepayment", "foreclosure"):
        raise ValueError("kind must be part_prepayment or foreclosure")
    if base_amount < 0:
        raise ValueError("the amount cannot be negative")
    terms = allowed_terms(loan, lender_type)
    pct = terms.part_prepayment_pct if kind == "part_prepayment" else terms.foreclosure_pct
    charge = to_paise(base_amount * pct / Decimal(100))
    rules = terms.rules + ((RULES["R8"],) if charge > 0 else ())
    return ChargeDecision(kind, pct > 0, pct, charge, gst_on(charge), terms.lock_in_end is not None,
                          in_lock_in(terms.lock_in_end, on), rules, terms.reason)


def _add_months(d: date, months: int) -> date:
    from .dates import add_months

    return add_months(d, months)


# ---------------------------------------------------------------- 38 flag-rule-breaches
@dataclass(frozen=True)
class Breach:
    loan_id: str
    rule: Rule
    term: str
    detail: str


def find_breaches(loan: dict[str, str], lender_type: str) -> tuple[Breach, ...]:
    """Contract terms the rules do not allow. These are flags for the person, not legal findings."""
    out: list[Breach] = []
    for kind, field in (("part_prepayment", "part_prepayment_charge_pct"), ("foreclosure", "foreclosure_charge_pct")):
        contract = _blank_zero(loan, field)
        if contract > 0:
            d = prepayment_charge(loan, lender_type, date.fromisoformat(loan["sanction_date"]), kind, Decimal(100))
            if not d.allowed:
                out.append(Breach(loan["loan_id"], d.rules[0], f"{field} = {contract}%", d.reason))
    if _blank_zero(loan, "lock_in_months") > 0:
        if allowed_terms(loan, lender_type).lock_in_end is None:
            out.append(Breach(loan["loan_id"], allowed_terms(loan, lender_type).rules[0], f"lock_in_months = {loan['lock_in_months']}",
                              "no lock-in may apply where pre-payment charges are not allowed"))
    sanction = date.fromisoformat(loan["sanction_date"])
    if (loan["rate_type"] == "floating" and lender_type in BANK_TYPES and sanction >= EXTERNAL_BENCHMARK_START
            and loan["benchmark_type"] in ("mclr", "lender_reference_rate")):
        out.append(Breach(loan["loan_id"], RULES["R6"], f"benchmark_type = {loan['benchmark_type']}",
                          "a bank loan sanctioned from 1 October 2019 must use an external benchmark"))
    return tuple(out)
