"""Generate synthetic dataset v1 into data/v1/.

Run:  python -m loanpilot.dataset.generate

The output depends only on config.py and this file: one seeded random generator, no clock,
sorted rows and fixed number formatting. A checksum test fails if any file changes.
"""

import csv
import hashlib
import io
import json
import math
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_FLOOR, Decimal
from pathlib import Path

from ..credit import BANDS, credit_score_band
from ..dates import add_months, month_label, month_start, months_between
from ..loan_math import emi
from ..money import ZERO, fmt, round_to, to_paise
from ..rates import BenchmarkHistory, InternalRates, RateSource, RateTerms
from ..rng import Rng
from ..simulation import MAX_TENURE_MONTHS, LoanContract, Prepayment, simulate
from . import config as C
from .io import DATA_V1

D = Decimal
STEP = D(C.PRICE_STEP)


# ----------------------------------------------------------------------------------------------
# Output helpers
# ----------------------------------------------------------------------------------------------

def csv_text(columns: list[str], rows: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({c: ("" if row.get(c) is None else row[c]) for c in columns})
    return buffer.getvalue()


def bool_text(value: bool) -> str:
    return "true" if value else "false"


def opt_fmt(value: Decimal | None) -> str:
    return "" if value is None else fmt(value)


def months_from(start: date, end: date) -> list[date]:
    months = []
    current = month_start(start)
    while current <= month_start(end):
        months.append(current)
        current = add_months(current, 1)
    return months


def lerp_step(low: str, high: str, position: float) -> Decimal:
    lo, hi = D(low), D(high)
    value = round_to(lo + (hi - lo) * D(repr(position)), STEP)
    return min(max(value, lo), hi)


# ----------------------------------------------------------------------------------------------
# Generator
# ----------------------------------------------------------------------------------------------

@dataclass
class Lender:
    lender_id: str
    name: str
    lender_type: str

    @property
    def is_bank(self) -> bool:
        return self.lender_type in C.BANK_TYPES


class Generator:
    def __init__(self):
        self.rng = Rng(C.SEED)
        self.months = months_from(C.EARLIEST_SANCTION, C.AS_OF)
        self.lenders = [Lender(*row) for row in C.LENDERS]
        self.lender_by_id = {l.lender_id: l for l in self.lenders}
        self.benchmark = BenchmarkHistory([(date.fromisoformat(d), D(r)) for d, r, _ in C.REPO_HISTORY])

    # --- rates -----------------------------------------------------------------------------

    def build_internal_rates(self):
        self.internal_rows = []
        values = {}
        for lender in self.lenders:
            low, high = C.MCLR_MARGIN if lender.is_bank else C.REFERENCE_RATE_MARGIN
            margin = self.rng.decimal_step(low, high, C.PRICE_STEP)
            kind = "mclr_1y" if lender.is_bank else "reference_rate"
            for month in self.months:
                repo = self.benchmark.repo_on(add_months(month, -C.INTERNAL_RATE_LAG_MONTHS))
                rate = repo + margin
                values[(lender.lender_id, month)] = rate
                self.internal_rows.append(
                    {"lender_id": lender.lender_id, "rate_kind": kind, "effective_date": month.isoformat(), "rate_pct": fmt(rate)}
                )
        self.rates = RateSource(self.benchmark, InternalRates(values))

    def floating_benchmark_type(self, lender: Lender, d: date) -> str:
        if not lender.is_bank:
            return "lender_reference_rate"
        return "repo" if d >= C.EXTERNAL_BENCHMARK_START else "mclr"

    def build_rate_table(self):
        """Each lender's price for its best credit band, per loan type, rate type and month."""
        self.table: dict[tuple[date, str, str, str], tuple[str | None, Decimal]] = {}
        self.rate_table_rows = []
        for lender in self.lenders:
            low, high = C.PRICE_POSITION[lender.lender_type]
            for loan_type in C.PRODUCTS[lender.lender_type]:
                for rate_type in ("fixed", "floating"):
                    position = self.rng.uniform(low, high)
                    for month in self.months:
                        if self.rng.chance(C.MONTHLY_DRIFT_CHANCE):
                            move = C.MONTHLY_DRIFT_SIZE if self.rng.chance(0.5) else -C.MONTHLY_DRIFT_SIZE
                            position = min(max(position + move, low), high)
                        relative = position
                        if rate_type == "floating":
                            benchmark_type = self.floating_benchmark_type(lender, month)
                            s_low, s_high = C.FLOATING_SPREAD[benchmark_type][loan_type]
                            value = lerp_step(s_low, s_high, relative)
                        else:
                            benchmark_type = None
                            m_low, m_high = C.FIXED_MARGIN[loan_type]
                            value = self.benchmark.repo_on(month) + lerp_step(m_low, m_high, relative)
                        self.table[(month, lender.lender_id, loan_type, rate_type)] = (benchmark_type, value)
                        self.rate_table_rows.append(
                            {
                                "month": month_label(month),
                                "lender_id": lender.lender_id,
                                "loan_type": loan_type,
                                "rate_type": rate_type,
                                "benchmark_type": benchmark_type,
                                "spread_pct": fmt(value) if rate_type == "floating" else None,
                                "fixed_rate_pct": fmt(value) if rate_type == "fixed" else None,
                            }
                        )

    def premium(self, lender_type: str, score: int) -> Decimal:
        return D(C.PREMIUM[lender_type][BANDS.index(credit_score_band(score))])

    # --- fees --------------------------------------------------------------------------------

    def build_fee_schedule(self):
        self.fees: dict[tuple[str, str, str], dict] = {}
        for lender in self.lenders:
            low, high = C.PRICE_POSITION[lender.lender_type]
            for loan_type in C.PRODUCTS[lender.lender_type]:
                for rate_type in ("fixed", "floating"):
                    position = self.rng.uniform(low, high)
                    (f_low, f_high), fee_min, bank_max, other_max = C.PROCESSING_FEE[loan_type]
                    fee_max = bank_max if lender.is_bank else other_max
                    if rate_type == "fixed":
                        part_range, fore_range, lock_in = C.FIXED_CONTRACT[loan_type]
                    elif loan_type == "business":
                        part_range, fore_range, lock_in = C.FLOATING_BUSINESS_CONTRACT
                    else:
                        part_range, fore_range, lock_in = ("0.00", "0.00"), ("0.00", "0.00"), 0
                    self.fees[(lender.lender_id, loan_type, rate_type)] = {
                        "lender_id": lender.lender_id,
                        "loan_type": loan_type,
                        "rate_type": rate_type,
                        "processing_fee_pct": lerp_step(f_low, f_high, position),
                        "processing_fee_min_inr": D(fee_min),
                        "processing_fee_max_inr": D(fee_max) if fee_max is not None else None,
                        "part_prepayment_charge_pct": round_to(D(part_range[0]) + (D(part_range[1]) - D(part_range[0])) * D(repr(position)), D(C.CHARGE_STEP)),
                        "foreclosure_charge_pct": round_to(D(fore_range[0]) + (D(fore_range[1]) - D(fore_range[0])) * D(repr(position)), D(C.CHARGE_STEP)),
                        "lock_in_months": lock_in,
                    }

    def processing_fee(self, fee: dict, amount: Decimal, extra_pct: Decimal = ZERO) -> Decimal:
        value = to_paise(amount * (fee["processing_fee_pct"] + extra_pct) / 100)
        value = max(value, fee["processing_fee_min_inr"])
        if fee["processing_fee_max_inr"] is not None:
            value = min(value, fee["processing_fee_max_inr"])
        return value

    # --- borrowers -------------------------------------------------------------------------

    def random_borrower(self, borrower_id: str) -> dict:
        tier = self.rng.weighted(*C.CITY_TIERS)
        employment = self.rng.weighted(*C.EMPLOYMENT)
        age = self.rng.randint(23, 62)
        income = C.MEDIAN_INCOME[tier] * C.EMPLOYMENT_INCOME_FACTOR[employment] * math.exp(self.rng.normal(0.0, 0.55))
        income = min(max(income, C.INCOME_RANGE[0]), C.INCOME_RANGE[1])
        income = D(round(income / 100) * 100)
        score = round(735 + 25 * math.log(float(income) / 55000) + self.rng.normal(0.0, 50.0))
        score = min(max(score, 300), 900)
        expenses = D(round(float(income) * self.rng.uniform(0.30, 0.55) / 100) * 100)
        savings = D(round(float(income) * self.rng.uniform(0.5, 10.0) / 100) * 100)
        return {
            "borrower_id": borrower_id,
            "age": age,
            "city_tier": tier,
            "employment_type": employment,
            "monthly_net_income_inr": income,
            "monthly_expenses_inr": expenses,
            "liquid_savings_inr": savings,
            "credit_score": score,
            "is_demo_case": False,
            "demo_case_id": None,
        }

    # --- loans -------------------------------------------------------------------------------

    def pick_loan_type(self, borrower: dict) -> str:
        weights = []
        for loan_type in C.LOAN_TYPES:
            w = C.LOAN_TYPE_WEIGHT[loan_type]
            if loan_type == "business":
                w = 0.5 if borrower["employment_type"] == "self_employed_business" else 0.0
            elif borrower["employment_type"] == "self_employed_business":
                w = w * 0.5 / 0.9
            weights.append(w)
        return self.rng.weighted(C.LOAN_TYPES, weights)

    def pick_lender(self, loan_type: str) -> Lender:
        options = [l for l in self.lenders if loan_type in C.PRODUCTS[l.lender_type]]
        return self.rng.weighted(options, [C.LENDER_TYPE_WEIGHT[l.lender_type] for l in options])

    def price(self, lender: Lender, loan_type: str, rate_type: str, sanction: date, score_at_sanction: int):
        benchmark_type, value = self.table[(month_start(sanction), lender.lender_id, loan_type, rate_type)]
        value = value + self.premium(lender.lender_type, score_at_sanction)
        if rate_type == "floating":
            if benchmark_type == "mclr":
                reset = self.rng.weighted(*C.MCLR_RESET_CHOICES)
            elif benchmark_type == "repo":
                reset = C.REPO_RESET_MONTHS
            else:
                reset = C.REFERENCE_RESET_MONTHS
            return benchmark_type, value, None, reset
        return None, None, value, None

    def build_loan(self, loan_id, borrower, lender, loan_type, rate_type, sanction, tenure, moratorium,
                   amount, score_at_sanction, reset_override=None):
        benchmark_type, spread, fixed, reset = self.price(lender, loan_type, rate_type, sanction, score_at_sanction)
        if reset_override is not None and rate_type == "floating":
            reset = reset_override
        fee = self.fees[(lender.lender_id, loan_type, rate_type)]
        first_emi = date(sanction.year, sanction.month, C.EMI_DAY)
        first_emi = add_months(first_emi, 1 + moratorium)
        return {
            "loan_id": loan_id,
            "borrower_id": borrower["borrower_id"],
            "lender_id": lender.lender_id,
            "loan_type": loan_type,
            "purpose": "business" if loan_type == "business" else "personal",
            "sanction_date": sanction,
            "first_emi_date": first_emi,
            "sanctioned_amount_inr": amount,
            "original_tenure_months": tenure,
            "moratorium_months": moratorium if loan_type == "education" else None,
            "rate_type": rate_type,
            "benchmark_type": benchmark_type,
            "spread_pct": spread,
            "fixed_rate_pct": fixed,
            "reset_frequency_months": reset,
            "credit_score_at_sanction": score_at_sanction,
            "processing_fee_paid_inr": self.processing_fee(fee, amount),
            "part_prepayment_charge_pct": fee["part_prepayment_charge_pct"],
            "foreclosure_charge_pct": fee["foreclosure_charge_pct"],
            "lock_in_months": fee["lock_in_months"],
            "sanction_letter_id": None,
        }

    def contract(self, loan: dict) -> LoanContract:
        terms = RateTerms(
            lender_id=loan["lender_id"],
            sanction_date=loan["sanction_date"],
            rate_type=loan["rate_type"],
            benchmark_type=loan["benchmark_type"],
            spread_pct=loan["spread_pct"],
            fixed_rate_pct=loan["fixed_rate_pct"],
            reset_frequency_months=loan["reset_frequency_months"],
        )
        return LoanContract(
            loan_type=loan["loan_type"],
            sanctioned_amount=loan["sanctioned_amount_inr"],
            original_tenure_months=loan["original_tenure_months"],
            moratorium_months=loan["moratorium_months"] or 0,
            first_emi_date=loan["first_emi_date"],
            terms=terms,
        )

    def random_loan(self, loan_id: str, borrower: dict, loan_type: str, emi_budget: Decimal):
        lender = self.pick_lender(loan_type)
        rate_type = "floating" if self.rng.chance(C.FLOATING_SHARE[loan_type]) else "fixed"
        tenure = self.rng.weighted(*C.TENURE_CHOICES[loan_type])
        moratorium = self.rng.choice(C.MORATORIUM_CHOICES) if loan_type == "education" else 0
        score_at_sanction = min(max(borrower["credit_score"] + round(self.rng.normal(0.0, 35.0)), 300), 900)

        for _ in range(200):
            # first EMI between (as_of month - (tenure - 6)) and the as_of month
            latest_first = date(C.AS_OF.year, C.AS_OF.month, C.EMI_DAY)
            if latest_first > C.AS_OF:
                latest_first = add_months(latest_first, -1)
            back = self.rng.randint(0, tenure - 6)
            first_emi = add_months(latest_first, -back)
            sanction_month = add_months(month_start(first_emi), -1 - moratorium)
            if sanction_month < C.EARLIEST_SANCTION:
                continue
            sanction = date(sanction_month.year, sanction_month.month, self.rng.randint(1, 28))

            _, spread, fixed, _ = self.price(lender, loan_type, rate_type, sanction, score_at_sanction)
            if rate_type == "floating":
                benchmark_type = self.floating_benchmark_type(lender, sanction)
                rate = self.rates.benchmark_on(benchmark_type, lender.lender_id, sanction) + spread
            else:
                rate = fixed
            r = rate / D(1200)
            growth = (1 + r) ** tenure
            principal = emi_budget * (growth - 1) / (r * growth)
            if loan_type == "education":
                principal = principal / (1 + rate / 100 * moratorium / 12)
            low, high = C.AMOUNT_RANGE[loan_type]
            unit = D(1000) if loan_type in ("personal", "car") else D(10000)
            principal = min(max(principal, D(low)), D(high))
            principal = (principal / unit).to_integral_value(rounding=ROUND_FLOOR) * unit

            loan = self.build_loan(loan_id, borrower, lender, loan_type, rate_type, sanction, tenure, moratorium,
                                   principal, score_at_sanction)
            prepayments = self.random_prepayments(loan)
            state = self.try_simulate(loan, prepayments)
            if state is None and prepayments:
                prepayments = []
                state = self.try_simulate(loan, prepayments)
            if state is not None:
                return loan, prepayments, state
        raise RuntimeError(f"could not build an active loan for {loan_id}")

    def try_simulate(self, loan: dict, prepayments: list[Prepayment]):
        try:
            state = simulate(self.contract(loan), self.rates, prepayments, C.AS_OF)
        except ValueError:
            return None
        if state.closed_on is not None or state.emis_paid == 0 or state.outstanding_principal <= ZERO:
            return None
        return state

    def random_prepayments(self, loan: dict) -> list[Prepayment]:
        if not self.rng.chance(0.15):
            return []
        start = max(add_months(loan["first_emi_date"], 3), add_months(loan["sanction_date"], loan["lock_in_months"]))
        end = add_months(C.AS_OF, -1)
        if start > end:
            return []
        span = months_between(start, end)
        count = 1 if self.rng.chance(0.7) else 2
        offsets = sorted({self.rng.randint(0, span) for _ in range(count)})
        prepayments: list[Prepayment] = []
        for offset in offsets:
            month = add_months(month_start(start), offset)
            event_date = date(month.year, month.month, self.rng.randint(10, 28))
            if event_date < start or event_date > end:
                continue
            try:
                state = simulate(self.contract(loan), self.rates, prepayments, event_date)
            except ValueError:
                return []
            if state.closed_on is not None or state.emis_paid == 0:
                return []
            fraction = D(repr(round(self.rng.uniform(0.05, 0.20), 4)))
            amount = (state.outstanding_principal * fraction / 1000).to_integral_value(rounding=ROUND_FLOOR) * 1000
            if amount < 10000:
                continue
            option = self.rng.weighted(["reduce_tenure", "reduce_emi"], [0.75, 0.25])
            prepayments.append(Prepayment(event_date, amount, option))
        return prepayments

    # --- life events -------------------------------------------------------------------------

    def income_events(self, borrower: dict) -> list[dict]:
        count = self.rng.weighted([0, 1, 2, 3], [0.35, 0.35, 0.20, 0.10])
        span = (C.AS_OF - C.EARLIEST_SANCTION).days - 31
        days = sorted({self.rng.randint(0, span) for _ in range(count)})
        dates = [date.fromordinal(C.EARLIEST_SANCTION.toordinal() + d) for d in days]
        events = []
        income = borrower["monthly_net_income_inr"]
        for event_date in reversed(dates):
            factor = self.rng.uniform(1.03, 1.25) if self.rng.chance(0.9) else self.rng.uniform(0.70, 0.95)
            events.append({"borrower_id": borrower["borrower_id"], "event_date": event_date, "event_type": "income_change",
                           "new_monthly_net_income_inr": income})
            income = D(max(round(float(income) / factor / 100) * 100, C.INCOME_RANGE[0]))
        return list(reversed(events))

    def bonus_events(self, borrower: dict) -> list[dict]:
        if borrower["employment_type"] != "salaried" or not self.rng.chance(0.5):
            return []
        events = []
        for year in (2024, 2025, 2026):
            event_date = date(year, 3, 31)
            if event_date > C.AS_OF:
                continue
            amount = D(round(float(borrower["monthly_net_income_inr"]) * self.rng.uniform(0.5, 2.0) / 1000) * 1000)
            events.append({"borrower_id": borrower["borrower_id"], "event_date": event_date, "event_type": "bonus",
                           "amount_inr": amount})
        return events

    # --- demo cases --------------------------------------------------------------------------

    DEMO_BORROWERS = [
        # id, demo id, age, tier, employment, income, expenses, savings, credit score
        ("B0001", "DC01", 38, "tier_1", "salaried", 220000, 80000, 600000, 792),
        ("B0002", "DC02", 52, "tier_2", "salaried", 120000, 50000, 300000, 765),
        ("B0003", "DC03", 31, "tier_1", "salaried", 95000, 45000, 150000, 712),
        ("B0004", "DC04", 41, "tier_2", "salaried", 140000, 55000, 450000, 760),
        ("B0005", "DC05", 36, "tier_1", "salaried", 150000, 60000, 250000, 750),
        ("B0006", "DC06", 44, "tier_1", "self_employed_professional", 200000, 70000, 500000, 745),
        ("B0007", "DC07", 39, "tier_1", "salaried", 260000, 90000, 800000, 760),
        ("B0008", "DC08", 47, "tier_2", "self_employed_business", 180000, 65000, 400000, 725),
    ]
    DEMO_LOANS = [
        # borrower, lender, loan type, rate type, sanction date, amount, tenure, score at sanction
        ("B0001", "L13", "home", "floating", date(2021, 3, 10), 5500000, 300, 655),
        ("B0002", "L05", "home", "floating", date(2019, 11, 20), 1200000, 96, 760),
        ("B0003", "L10", "personal", "fixed", date(2025, 9, 12), 800000, 48, 705),
        ("B0004", "L01", "home", "floating", date(2023, 7, 3), 4000000, 240, 770),
        ("B0005", "L04", "home", "floating", date(2021, 11, 18), 3500000, 180, 745),
        ("B0006", "L08", "home", "floating", date(2022, 5, 20), 4500000, 240, 740),
        ("B0007", "L02", "home", "floating", date(2020, 12, 1), 5000000, 240, 760),
        ("B0007", "L06", "car", "fixed", date(2024, 8, 10), 900000, 60, 760),
        ("B0007", "L15", "personal", "fixed", date(2025, 4, 15), 600000, 36, 760),
        ("B0008", "L11", "business", "floating", date(2026, 2, 16), 2500000, 60, 720),
    ]
    DEMO_EVENTS = [
        ("B0004", date(2026, 11, 28), "bonus", 300000),
    ]

    # --- offers ------------------------------------------------------------------------------

    def headline(self, offer: dict, on: date) -> Decimal:
        if offer["rate_type"] == "fixed":
            return offer["fixed_rate_pct"]
        return self.rates.benchmark_on(offer["benchmark_type"], offer["lender_id"], on) + offer["spread_pct"]

    def make_offer(self, lender: Lender, loan_type: str, rate_type: str, balance_transfer: bool, month: date,
                   valid_from: date, valid_to: date) -> dict:
        benchmark_type, value = self.table[(month, lender.lender_id, loan_type, rate_type)]
        fee = self.fees[(lender.lender_id, loan_type, rate_type)]
        low, high = C.OTHER_CHARGES[loan_type]
        other = self.rng.decimal_step(low, high, "500") if high != "0" else D(0)
        return {
            "lender_id": lender.lender_id,
            "loan_type": loan_type,
            "rate_type": rate_type,
            "benchmark_type": benchmark_type,
            "spread_pct": value if rate_type == "floating" else None,
            "fixed_rate_pct": value if rate_type == "fixed" else None,
            "processing_fee_pct": fee["processing_fee_pct"],
            "processing_fee_min_inr": fee["processing_fee_min_inr"],
            "processing_fee_max_inr": fee["processing_fee_max_inr"],
            "other_charges_inr": to_paise(other),
            "min_credit_score": C.MIN_SCORE_BY_LENDER_TYPE[lender.lender_type] + (C.BALANCE_TRANSFER_EXTRA_SCORE if balance_transfer else 0),
            "max_tenure_months": MAX_TENURE_MONTHS[loan_type],
            "is_balance_transfer": balance_transfer,
            "is_teaser": False,
            "teaser_discount_pct": None,
            "valid_from": valid_from,
            "valid_to": valid_to,
        }

    def build_offers(self):
        as_of_month = month_start(C.AS_OF)
        regular = []
        for lender in self.lenders:
            for loan_type in C.PRODUCTS[lender.lender_type]:
                for rate_type in ("fixed", "floating"):
                    regular.append(self.make_offer(lender, loan_type, rate_type, False, as_of_month, C.OFFER_VALID_FROM, C.OFFER_VALID_TO))
                    if loan_type in C.BALANCE_TRANSFER_TYPES:
                        regular.append(self.make_offer(lender, loan_type, rate_type, True, as_of_month, C.OFFER_VALID_FROM, C.OFFER_VALID_TO))

        expired = []
        chosen = set()
        while len(chosen) < C.EXPIRED_OFFER_COUNT:
            chosen.add(self.rng.randint(0, len(regular) - 1))
        for index in sorted(chosen):
            base = regular[index]
            lender = self.lender_by_id[base["lender_id"]]
            expired.append(self.make_offer(lender, base["loan_type"], base["rate_type"], base["is_balance_transfer"],
                                           month_start(C.EXPIRED_VALID_FROM), C.EXPIRED_VALID_FROM, C.EXPIRED_VALID_TO))

        teasers = []
        for loan_type, rate_type, balance_transfer, extra_fee in C.TEASERS:
            group = [o for o in regular if o["loan_type"] == loan_type and o["rate_type"] == rate_type and o["is_balance_transfer"] == balance_transfer]
            lowest = min(self.headline(o, C.AS_OF) for o in group)
            base = self.rng.choice(group)
            discount = self.headline(base, C.AS_OF) - lowest + D(C.TEASER_MARGIN_BELOW_LOWEST)
            teaser = dict(base)
            if rate_type == "floating":
                teaser["spread_pct"] = base["spread_pct"] - discount
            else:
                teaser["fixed_rate_pct"] = base["fixed_rate_pct"] - discount
            teaser["processing_fee_pct"] = base["processing_fee_pct"] + D(extra_fee)
            teaser["other_charges_inr"] = base["other_charges_inr"] + D(C.TEASER_EXTRA_OTHER_CHARGES)
            teaser["is_teaser"] = True
            teaser["teaser_discount_pct"] = discount
            teasers.append(teaser)

        offers = regular + expired + teasers
        for number, offer in enumerate(offers, start=1):
            offer["offer_id"] = f"OF{number:04d}"
        self.offers = offers

    # --- main --------------------------------------------------------------------------------

    def run(self):
        self.build_internal_rates()
        self.build_rate_table()
        self.build_fee_schedule()

        borrowers = []
        for (bid, demo_id, age, tier, employment, income, expenses, savings, score) in self.DEMO_BORROWERS:
            borrowers.append({
                "borrower_id": bid, "age": age, "city_tier": tier, "employment_type": employment,
                "monthly_net_income_inr": D(income), "monthly_expenses_inr": D(expenses), "liquid_savings_inr": D(savings),
                "credit_score": score, "is_demo_case": True, "demo_case_id": demo_id,
            })
        for number in range(len(self.DEMO_BORROWERS) + 1, C.BORROWER_COUNT + 1):
            borrowers.append(self.random_borrower(f"B{number:04d}"))
        by_id = {b["borrower_id"]: b for b in borrowers}

        loans, states, events = [], {}, []
        loan_number = 0

        for (bid, lid, loan_type, rate_type, sanction, amount, tenure, score_at_sanction) in self.DEMO_LOANS:
            loan_number += 1
            loan = self.build_loan(f"LN{loan_number:05d}", by_id[bid], self.lender_by_id[lid], loan_type, rate_type,
                                   sanction, tenure, 0, D(amount), score_at_sanction, reset_override=3 if rate_type == "floating" else None)
            state = self.try_simulate(loan, [])
            if state is None:
                raise RuntimeError(f"demo loan {loan['loan_id']} is not active on as_of")
            loans.append(loan)
            states[loan["loan_id"]] = state
        for bid, event_date, event_type, amount in self.DEMO_EVENTS:
            events.append({"borrower_id": bid, "event_date": event_date, "event_type": event_type, "amount_inr": D(amount)})

        for borrower in borrowers[len(self.DEMO_BORROWERS):]:
            count = self.rng.weighted(*C.LOANS_PER_BORROWER)
            budget_share = self.rng.uniform(0.20, 0.50)
            emi_budget = D(repr(round(float(borrower["monthly_net_income_inr"]) * budget_share / count, 2)))
            for _ in range(count):
                loan_type = self.pick_loan_type(borrower)
                loan_number += 1
                loan, prepayments, state = self.random_loan(f"LN{loan_number:05d}", borrower, loan_type, emi_budget)
                loans.append(loan)
                states[loan["loan_id"]] = state
                for p in prepayments:
                    events.append({"borrower_id": borrower["borrower_id"], "loan_id": loan["loan_id"], "event_date": p.event_date,
                                   "event_type": "part_prepayment", "amount_inr": p.amount, "prepayment_option": p.option})
            events.extend(self.income_events(borrower))
            events.extend(self.bonus_events(borrower))

        # Sanction letters: every demo loan plus a fixed random set of other loans.
        demo_loan_ids = {l["loan_id"] for l in loans if by_id[l["borrower_id"]]["is_demo_case"]}
        others = [l["loan_id"] for l in loans if l["loan_id"] not in demo_loan_ids]
        picked = set()
        while len(picked) < C.RANDOM_SANCTION_LETTERS:
            picked.add(self.rng.choice(others))
        letter_number = 0
        for loan in loans:
            if loan["loan_id"] in demo_loan_ids or loan["loan_id"] in picked:
                letter_number += 1
                loan["sanction_letter_id"] = f"SL{letter_number:04d}"

        self.build_offers()

        events.sort(key=lambda e: (e["event_date"], e["borrower_id"], e.get("loan_id") or "", e["event_type"]))
        for number, event in enumerate(events, start=1):
            event["event_id"] = f"EV{number:05d}"

        self.borrowers, self.loans, self.states, self.events = borrowers, loans, states, events

    # --- writing -----------------------------------------------------------------------------

    def files(self) -> dict[str, str]:
        out: dict[str, str] = {}

        out["benchmark_rates.csv"] = csv_text(
            ["effective_date", "repo_rate_pct", "source_url"],
            [{"effective_date": d, "repo_rate_pct": r, "source_url": C.REPO_SOURCE_URL} for d, r, _ in C.REPO_HISTORY],
        )
        out["lenders.csv"] = csv_text(
            ["lender_id", "lender_name", "lender_type"],
            [{"lender_id": l.lender_id, "lender_name": l.name, "lender_type": l.lender_type} for l in self.lenders],
        )
        out["lender_internal_rates.csv"] = csv_text(
            ["lender_id", "rate_kind", "effective_date", "rate_pct"],
            sorted(self.internal_rows, key=lambda r: (r["lender_id"], r["rate_kind"], r["effective_date"])),
        )
        out["rate_table.csv"] = csv_text(
            ["month", "lender_id", "loan_type", "rate_type", "benchmark_type", "spread_pct", "fixed_rate_pct"],
            sorted(self.rate_table_rows, key=lambda r: (r["month"], r["lender_id"], r["loan_type"], r["rate_type"])),
        )
        out["pricing_adjustments.csv"] = csv_text(
            ["lender_type", "credit_score_band", "premium_pct"],
            sorted(
                [{"lender_type": t, "credit_score_band": b, "premium_pct": fmt(D(C.PREMIUM[t][i]))}
                 for t in C.PREMIUM for i, b in enumerate(BANDS)],
                key=lambda r: (r["lender_type"], r["credit_score_band"]),
            ),
        )
        out["fee_schedule.csv"] = csv_text(
            ["lender_id", "loan_type", "rate_type", "processing_fee_pct", "processing_fee_min_inr", "processing_fee_max_inr",
             "part_prepayment_charge_pct", "foreclosure_charge_pct", "lock_in_months"],
            [
                {**f, "processing_fee_pct": fmt(f["processing_fee_pct"]), "processing_fee_min_inr": fmt(f["processing_fee_min_inr"]),
                 "processing_fee_max_inr": opt_fmt(f["processing_fee_max_inr"]),
                 "part_prepayment_charge_pct": fmt(f["part_prepayment_charge_pct"]),
                 "foreclosure_charge_pct": fmt(f["foreclosure_charge_pct"])}
                for _, f in sorted(self.fees.items())
            ],
        )
        out["borrowers.csv"] = csv_text(
            ["borrower_id", "age", "city_tier", "employment_type", "monthly_net_income_inr", "monthly_expenses_inr",
             "liquid_savings_inr", "credit_score", "is_demo_case", "demo_case_id"],
            [
                {**b, "monthly_net_income_inr": fmt(b["monthly_net_income_inr"]), "monthly_expenses_inr": fmt(b["monthly_expenses_inr"]),
                 "liquid_savings_inr": fmt(b["liquid_savings_inr"]), "is_demo_case": bool_text(b["is_demo_case"])}
                for b in sorted(self.borrowers, key=lambda b: b["borrower_id"])
            ],
        )
        loan_columns = [
            "loan_id", "borrower_id", "lender_id", "loan_type", "purpose", "sanction_date", "first_emi_date",
            "sanctioned_amount_inr", "original_tenure_months", "moratorium_months", "rate_type", "benchmark_type",
            "spread_pct", "fixed_rate_pct", "reset_frequency_months", "credit_score_at_sanction", "processing_fee_paid_inr",
            "part_prepayment_charge_pct", "foreclosure_charge_pct", "lock_in_months", "emi_inr", "outstanding_principal_inr",
            "remaining_tenure_months", "sanction_letter_id",
        ]
        loan_rows = []
        for loan in sorted(self.loans, key=lambda l: l["loan_id"]):
            state = self.states[loan["loan_id"]]
            loan_rows.append({
                **loan,
                "sanction_date": loan["sanction_date"].isoformat(),
                "first_emi_date": loan["first_emi_date"].isoformat(),
                "sanctioned_amount_inr": fmt(loan["sanctioned_amount_inr"]),
                "spread_pct": opt_fmt(loan["spread_pct"]),
                "fixed_rate_pct": opt_fmt(loan["fixed_rate_pct"]),
                "processing_fee_paid_inr": fmt(loan["processing_fee_paid_inr"]),
                "part_prepayment_charge_pct": fmt(loan["part_prepayment_charge_pct"]),
                "foreclosure_charge_pct": fmt(loan["foreclosure_charge_pct"]),
                "emi_inr": fmt(state.emi),
                "outstanding_principal_inr": fmt(state.outstanding_principal),
                "remaining_tenure_months": state.remaining_tenure_months,
            })
        out["loans.csv"] = csv_text(loan_columns, loan_rows)
        out["loan_offers.csv"] = csv_text(
            ["offer_id", "lender_id", "loan_type", "rate_type", "benchmark_type", "spread_pct", "fixed_rate_pct",
             "processing_fee_pct", "processing_fee_min_inr", "processing_fee_max_inr", "other_charges_inr", "min_credit_score",
             "max_tenure_months", "is_balance_transfer", "is_teaser", "teaser_discount_pct", "valid_from", "valid_to"],
            [
                {**o, "spread_pct": opt_fmt(o["spread_pct"]), "fixed_rate_pct": opt_fmt(o["fixed_rate_pct"]),
                 "processing_fee_pct": fmt(o["processing_fee_pct"]), "processing_fee_min_inr": fmt(o["processing_fee_min_inr"]),
                 "processing_fee_max_inr": opt_fmt(o["processing_fee_max_inr"]), "other_charges_inr": fmt(o["other_charges_inr"]),
                 "is_balance_transfer": bool_text(o["is_balance_transfer"]), "is_teaser": bool_text(o["is_teaser"]),
                 "teaser_discount_pct": opt_fmt(o["teaser_discount_pct"]), "valid_from": o["valid_from"].isoformat(),
                 "valid_to": o["valid_to"].isoformat()}
                for o in sorted(self.offers, key=lambda o: o["offer_id"])
            ],
        )
        out["life_events.csv"] = csv_text(
            ["event_id", "borrower_id", "loan_id", "event_date", "event_type", "amount_inr", "new_monthly_net_income_inr",
             "prepayment_option"],
            [
                {**e, "event_date": e["event_date"].isoformat(), "amount_inr": opt_fmt(e.get("amount_inr")),
                 "new_monthly_net_income_inr": opt_fmt(e.get("new_monthly_net_income_inr"))}
                for e in sorted(self.events, key=lambda e: e["event_id"])
            ],
        )

        row_counts = {name: text.count("\n") - 1 for name, text in sorted(out.items())}
        manifest = {
            "dataset_version": C.DATASET_VERSION,
            "generator_version": C.GENERATOR_VERSION,
            "as_of": C.AS_OF.isoformat(),
            "earliest_sanction_date": C.EARLIEST_SANCTION.isoformat(),
            "seed": C.SEED,
            "row_counts": row_counts,
        }
        out["manifest.json"] = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
        sums = "".join(f"{hashlib.sha256(out[name].encode('utf-8')).hexdigest()}  {name}\n" for name in sorted(out))
        out["SHA256SUMS"] = sums
        return out


def build() -> dict[str, str]:
    generator = Generator()
    generator.run()
    return generator.files()


def main(folder: Path = DATA_V1) -> None:
    files = build()
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (folder / name).write_text(text, encoding="utf-8", newline="")
    for name in sorted(files):
        print(f"{name}: {files[name].count(chr(10))} lines")


if __name__ == "__main__":
    main()
