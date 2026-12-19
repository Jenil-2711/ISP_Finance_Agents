"""Group D: re-planning after an event (skills 21-25 and 49).

All functions take a `Position` (where the loan stands) and a RateSource for the months ahead
(use `PlanningRates`, so future rates are a stated assumption). Charges and lock-in come from the
Position, which is built from the rule check (skill 37), so a charge or lock-in the rules forbid
is never used. These functions only calculate; the AI explains and the person decides.
"""

from dataclasses import dataclass, replace
from decimal import Decimal

from ..loan_math import emi, monthly_rate, months_to_repay
from ..money import ZERO, ceil_paise, to_paise
from ..profile import BorrowerProfile
from ..rules import GST_PCT, gst_on
from ..rates import RateSource
from ..simulation import MAX_TENURE_MONTHS
from .affordability import Affordability, affordability
from .position import Position, RunOff, emi_to_finish_in, next_period_rate, return_on_prepayment, run_off


# ---------------------------------------------------------------- shared
@dataclass(frozen=True)
class Option:
    name: str
    emi: Decimal  # the EMI the option starts with
    months: int  # EMIs still to pay
    end_date: str
    total_interest: Decimal  # interest over the rest of the loan
    extra_cost: Decimal = ZERO  # fees or charges paid up front
    note: str = ""
    affordability: str | None = None  # ok, stretched or not affordable, when a profile was given

    @property
    def total(self) -> Decimal:
        return self.total_interest + self.extra_cost


def _option(name: str, start_emi: Decimal, ro: RunOff, extra: Decimal = ZERO, note: str = "") -> Option:
    if ro.emi_raised:
        note = (note + " " if note else "") + "The EMI is raised later by the minimum-EMI rule (D-017)."
    return Option(name, start_emi, ro.months, ro.end_date.isoformat(), ro.total_interest, extra, note)


def charge(amount: Decimal, pct: Decimal) -> Decimal:
    """A prepayment or foreclosure charge, with 18% GST added (R8, D-026)."""
    base = to_paise(amount * pct / Decimal(100))
    return base + gst_on(base)


def split_with_charge(total: Decimal, pct: Decimal) -> Decimal:
    """How much of `total` reaches the loan when a pct charge plus GST is paid on the amount prepaid."""
    factor = 1 + pct / Decimal(100) * (1 + GST_PCT / Decimal(100))
    prepaid = to_paise(total / factor)
    while prepaid + charge(prepaid, pct) > total:  # rounding: never spend more than `total`
        prepaid -= Decimal("0.01")
    return prepaid


# ---------------------------------------------------------------- 21 replan-rate-change
def replan_rate_change(
    pos: Position,
    rates: RateSource,
    target_months: int | None = None,
    fixed_rate_pct: Decimal | None = None,
    fixed_switch_fee: Decimal = ZERO,
    profile: BorrowerProfile | None = None,
) -> tuple[Option, ...]:
    """Options after a rate change: keep the EMI, keep the end date, a mix, or switch to fixed.

    target_months: EMIs left to finish on the planned end date (default: the original end date).
    The "mix" EMI is halfway between the first two (decision D-024).
    """
    if target_months is None:
        target_months = pos.original_tenure_months - pos.emis_paid
    if target_months <= 0:
        raise ValueError("the original end date has already passed; give target_months")
    allowed = MAX_TENURE_MONTHS[pos.loan_type] - pos.emis_paid
    if target_months > allowed:
        raise ValueError(f"{target_months} more months would pass the {MAX_TENURE_MONTHS[pos.loan_type]}-month maximum "
                         f"for a {pos.loan_type} loan; at most {allowed} are left (D-017)")

    def status(e: Decimal) -> str | None:
        if profile is None:
            return None
        replaces = pos.loan_id if pos.loan_id in {l.loan_id for l in profile.loans} else None
        return affordability(profile, e, replaces_loan_id=replaces).status

    keep = run_off(pos, rates)
    options = [replace(_option("keep the EMI, change the tenure", pos.emi, keep), affordability=status(pos.emi))]

    end_emi = emi_to_finish_in(pos, rates, target_months)
    word = "raise" if end_emi > pos.emi else "lower" if end_emi < pos.emi else "keep"
    options.append(replace(_option(f"keep the end date, {word} the EMI", end_emi, run_off(pos, rates, end_emi)), affordability=status(end_emi)))

    if end_emi != pos.emi:
        mix_emi = ceil_paise((pos.emi + end_emi) / 2)
        options.append(replace(_option("a mix: EMI halfway", mix_emi, run_off(pos, rates, mix_emi)), affordability=status(mix_emi)))

    if fixed_rate_pct is not None:
        fixed_pos = pos.with_(terms=_fixed_terms(pos, fixed_rate_pct), last_rate_pct=fixed_rate_pct)
        fixed_emi = emi(pos.balance, fixed_rate_pct, keep.months)
        fixed_pos = fixed_pos.with_(emi=fixed_emi)
        if fixed_switch_fee < ZERO:
            raise ValueError("the switching fee cannot be negative")
        options.append(replace(_option(f"switch to fixed {fixed_rate_pct}%", fixed_emi, run_off(fixed_pos, rates), fixed_switch_fee,
                                       "Same number of months as keeping the EMI."), affordability=status(fixed_emi)))
    return tuple(options)


def _fixed_terms(pos: Position, fixed_rate_pct: Decimal):
    return replace(pos.terms, rate_type="fixed", benchmark_type=None, spread_pct=None,
                   fixed_rate_pct=fixed_rate_pct, reset_frequency_months=None)


# ---------------------------------------------------------------- 22 replan-part-prepayment
@dataclass(frozen=True)
class PrepaymentPlan:
    amount: Decimal
    charge: Decimal
    no_prepayment: Option
    reduce_tenure: Option
    reduce_emi: Option
    prepaid: Decimal = ZERO  # what reaches the loan: the amount minus the charge and its GST

    @property
    def net_saving_reduce_tenure(self) -> Decimal:
        return self.no_prepayment.total_interest - self.reduce_tenure.total_interest - self.charge

    @property
    def net_saving_reduce_emi(self) -> Decimal:
        return self.no_prepayment.total_interest - self.reduce_emi.total_interest - self.charge


def _refuse_in_lock_in(pos: Position) -> None:
    if pos.in_lock_in:
        raise ValueError(f"{pos.loan_id} is in its lock-in until {pos.lock_in_end.isoformat()}: prepaying is not allowed yet")


def replan_part_prepayment(pos: Position, rates: RateSource, amount: Decimal) -> PrepaymentPlan:
    """Prepay with `amount` right after the last EMI paid. Compares reducing the tenure with reducing the EMI.

    `amount` is all the money the person spends, charge included (decision D-054, the same meaning as in prepay-or-invest and which-loan-first):
    the charge the rules allow (from the Position) plus GST is taken out of it, and what is left reaches the loan.
    """
    if amount <= ZERO:
        raise ValueError("the prepayment must be more than zero")
    _refuse_in_lock_in(pos)
    prepaid = split_with_charge(amount, pos.part_prepayment_charge_pct)
    if prepaid >= pos.balance:
        raise ValueError("this would close the loan: that is a foreclosure, not a part-prepayment")
    fee = charge(prepaid, pos.part_prepayment_charge_pct)
    base = run_off(pos, rates)
    after = pos.with_(balance=pos.balance - prepaid)
    tenure = run_off(after, rates)
    rate = next_period_rate(pos, rates)
    months_left = months_to_repay(pos.balance, rate, pos.emi)
    lower_emi = emi(after.balance, rate, months_left)
    reduced = run_off(after.with_(emi=lower_emi), rates)
    return PrepaymentPlan(
        amount, fee,
        _option("no prepayment", pos.emi, base),
        _option("prepay, keep the EMI, finish sooner", pos.emi, tenure, fee),
        _option("prepay, keep the tenure, lower EMI", lower_emi, reduced, fee),
        prepaid,
    )


# ---------------------------------------------------------------- 23 compare-prepay-vs-invest
@dataclass(frozen=True)
class PrepayVsInvest:
    usable: Decimal  # money used, after keeping the buffer
    prepaid: Decimal  # goes to the loan (usable minus the charge)
    charge: Decimal
    horizon_months: int  # compared at the end of the loan as it stands (D-024)
    months_saved: int
    interest_saved: Decimal
    prepay_value: Decimal  # what the freed-up EMIs grow to by the horizon
    invest_value: Decimal  # what the lump sum grows to by the horizon
    annual_return_pct: Decimal
    return_basis: str  # "before tax" or "after tax", as given by the person

    @property
    def net_interest_saved(self) -> Decimal:
        """Interest saved minus the charge (skill 23, step 2)."""
        return self.interest_saved - self.charge

    @property
    def difference(self) -> Decimal:
        """Positive: investing ends ahead. Negative: prepaying ends ahead."""
        return self.invest_value - self.prepay_value


def prepay_vs_invest(
    pos: Position,
    rates: RateSource,
    amount: Decimal,
    annual_return_pct: Decimal,
    return_basis: str,
    available_savings: Decimal | None = None,
    keep_buffer: Decimal = ZERO,
) -> PrepayVsInvest:
    """Both paths pay the same each month until the prepaid loan ends; after that the prepay path
    invests each freed-up payment. Values are compared at the end of the loan without prepayment.

    The assumed return must come from the person; it is never chosen here.
    """
    if return_basis not in ("before tax", "after tax"):
        raise ValueError('return_basis must be "before tax" or "after tax"')
    if amount <= ZERO or keep_buffer < ZERO:
        raise ValueError("the amount must be more than zero and the buffer cannot be negative")
    if available_savings is None:
        usable = amount - keep_buffer  # the buffer comes out of this money
    else:
        usable = min(amount, available_savings - keep_buffer)
    if usable <= ZERO:
        raise ValueError("nothing is left after keeping the buffer")
    _refuse_in_lock_in(pos)
    pct = pos.part_prepayment_charge_pct
    prepaid = split_with_charge(usable, pct)
    if prepaid >= pos.balance:
        raise ValueError("this would close the loan: compare foreclosure instead")
    fee = charge(prepaid, pct)  # a few paise of rounding may be left over, never overspent

    base = run_off(pos, rates)
    after = run_off(pos.with_(balance=pos.balance - prepaid), rates)
    horizon = base.months
    i = monthly_rate(annual_return_pct)
    prepay_value = ZERO
    for m in range(1, horizon + 1):
        freed = base.payments[m - 1] - (after.payments[m - 1] if m <= after.months else ZERO)
        prepay_value += freed * (1 + i) ** (horizon - m)
    invest_value = usable * (1 + i) ** horizon
    return PrepayVsInvest(
        usable, prepaid, fee, horizon, base.months - after.months,
        base.total_interest - after.total_interest,
        to_paise(prepay_value), to_paise(invest_value), annual_return_pct, return_basis,
    )


# ---------------------------------------------------------------- 24 replan-income-drop
@dataclass(frozen=True)
class IncomeDropPlan:
    before: Affordability
    after: Affordability
    stretch_options: tuple[tuple[str, Option, Option], ...]  # (loan_id, keep, stretched to the maximum)
    after_stretching_all: Affordability


def replan_income_drop(
    old_profile: BorrowerProfile,
    new_profile: BorrowerProfile,
    positions: dict[str, Position],
    rates: RateSource,
) -> IncomeDropPlan:
    """Affordability before and after, and what stretching each loan to its maximum tenure does."""
    before = affordability(old_profile)
    after = affordability(new_profile)
    options = []
    stretched_total = ZERO
    for loan_id in sorted(positions):
        pos = positions[loan_id]
        keep = run_off(pos, rates)
        allowed = MAX_TENURE_MONTHS[pos.loan_type] - pos.emis_paid
        longest_emi = emi_to_finish_in(pos, rates, allowed) if allowed > 0 else pos.emi
        if longest_emi >= pos.emi:
            stretched = keep
            longest_emi = pos.emi
        else:
            stretched = run_off(pos.with_(emi=longest_emi), rates)
        options.append((loan_id, _option("keep", pos.emi, keep), _option("stretch to the maximum tenure", longest_emi, stretched)))
        stretched_total += pos.emi - longest_emi
    # Affordability if every listed loan is stretched: the same profile, with the lower EMIs.
    after_all = affordability(replace(new_profile, loans=()), new_profile.total_emi - stretched_total)
    return IncomeDropPlan(before, after, tuple(options), after_all)


# ---------------------------------------------------------------- 25 replan-income-rise
def replan_income_rise(
    pos: Position,
    rates: RateSource,
    raises_pct: tuple[Decimal, ...] = (Decimal(5), Decimal(10), Decimal(20)),
    extra_emi: Decimal | None = None,
    profile: BorrowerProfile | None = None,
) -> tuple[Option, ...]:
    """What raising the EMI by each % (or by a chosen amount) does to months left and interest.

    With the borrower's profile (new income), each option also says whether it stays affordable.
    """
    def status(e: Decimal) -> str | None:
        if profile is None:
            return None
        replaces = pos.loan_id if pos.loan_id in {l.loan_id for l in profile.loans} else None
        return affordability(profile, e, replaces_loan_id=replaces).status

    base = run_off(pos, rates)
    out = [replace(_option("current EMI", pos.emi, base), affordability=status(pos.emi))]
    if any(p <= 0 for p in raises_pct) or (extra_emi is not None and extra_emi <= ZERO):
        raise ValueError("a rise must be more than zero")
    steps = [(f"EMI +{p}%", ceil_paise(pos.emi * (1 + p / Decimal(100)))) for p in raises_pct]
    if extra_emi is not None:
        steps.append((f"EMI +₹{extra_emi}", pos.emi + extra_emi))
    for name, new_emi in steps:
        out.append(replace(_option(name, new_emi, run_off(pos.with_(emi=new_emi), rates)), affordability=status(new_emi)))
    return tuple(out)


# ---------------------------------------------------------------- 49 prioritise-loan-prepayment
@dataclass(frozen=True)
class PrepaymentChoice:
    loan_id: str
    prepaid: Decimal
    charge: Decimal
    interest_saved: Decimal
    return_pct: Decimal  # yearly return from prepaying this loan, after the charge
    closes_loan: bool

    @property
    def net_saving(self) -> Decimal:
        return self.interest_saved - self.charge


TIE_PCT = Decimal("0.10")


def prioritise_prepayment(
    positions: dict[str, Position],
    rates: RateSource,
    amount: Decimal,
) -> tuple[tuple[PrepaymentChoice, ...], tuple[tuple[str, str], ...]]:
    """Rank loans by the yearly return of putting the whole `amount` into each one, after charges.

    Total interest saved is shown too, but it is not used for ranking: it favours loans with many
    years left and so does not compare loans fairly. The return does.
    Charges and lock-in come from each Position (the rule check). Loans the rules keep in a lock-in
    are dropped, and so is a loan where the amount is too much for a part-prepayment but not enough
    to close it with its foreclosure charge.
    Returns (ranked choices, dropped loans with the reason).
    """
    if amount <= ZERO:
        raise ValueError("the amount must be more than zero")
    ranked: list[PrepaymentChoice] = []
    dropped: list[tuple[str, str]] = []
    for loan_id in sorted(positions):
        pos = positions[loan_id]
        if pos.in_lock_in:
            dropped.append((loan_id, f"in its lock-in until {pos.lock_in_end.isoformat()}"))
            continue
        base = run_off(pos, rates)
        close_charge = charge(pos.balance, pos.foreclosure_charge_pct)
        to_close = pos.balance + close_charge
        if amount >= to_close:
            ranked.append(PrepaymentChoice(loan_id, pos.balance, close_charge, base.total_interest,
                                           return_on_prepayment(to_close, list(base.payments)), True))
            continue
        prepaid = split_with_charge(amount, pos.part_prepayment_charge_pct)
        if prepaid >= pos.balance:
            dropped.append((loan_id, f"₹{amount} is more than a part-prepayment can take, but closing the loan needs ₹{to_close} "
                                     "including its foreclosure charge"))
            continue
        after = run_off(pos.with_(balance=pos.balance - prepaid), rates)
        freed = [base.payments[m] - (after.payments[m] if m < after.months else ZERO) for m in range(base.months)]
        fee = charge(prepaid, pos.part_prepayment_charge_pct)
        ranked.append(PrepaymentChoice(loan_id, prepaid, fee, base.total_interest - after.total_interest,
                                       return_on_prepayment(prepaid + fee, freed), False))

    return order_choices(ranked), tuple(dropped)


def order_choices(choices: list[PrepaymentChoice]) -> tuple[PrepaymentChoice, ...]:
    """Highest return first. Within 0.10 points of each other, a loan with no charge goes first;
    repeat until nothing moves, so a free loan can pass several charged ones within 0.10 points."""
    ranked = sorted(choices, key=lambda c: (-c.return_pct, c.loan_id))
    moved = True
    while moved:
        moved = False
        for i in range(len(ranked) - 1):
            a, b = ranked[i], ranked[i + 1]
            if a.return_pct - b.return_pct <= TIE_PCT and a.charge > ZERO and b.charge == ZERO:
                ranked[i], ranked[i + 1] = b, a
                moved = True
    return tuple(ranked)
