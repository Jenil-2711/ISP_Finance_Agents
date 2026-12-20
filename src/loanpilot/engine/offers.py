"""Skill 13, compare-loan-offers: rank the offers a borrower can get by total cost, not headline rate.

Rules from docs/data-dictionary.md, section 5.9:
- An offer's rate is for the best credit band; the borrower's rate adds the premium for their
  band and the lender's type (pricing_adjustments.csv).
- A floating offer's rate is the benchmark on the date + spread. Its total cost assumes the
  benchmark stays at that level (stated in every result).
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from ..credit import credit_score_band
from ..rates import RateSource
from .costs import processing_fee, total_cost
from .schedule import constant_rate_schedule


@dataclass(frozen=True)
class OfferResult:
    offer_id: str
    lender_id: str
    rate_type: str
    rate_pct: Decimal  # the borrower's rate, premium included
    premium_pct: Decimal
    emi: Decimal
    processing_fee: Decimal  # before GST
    processing_fee_gst: Decimal
    other_charges: Decimal
    total_interest: Decimal
    total_cost: Decimal
    is_teaser: bool


@dataclass(frozen=True)
class OfferComparison:
    ranked: tuple[OfferResult, ...]  # cheapest total cost first
    dropped: tuple[tuple[str, str], ...]  # (offer_id, reason)
    assumption: str = "Floating rates are assumed to stay at today's benchmark for the whole loan. Processing fees include 18% GST."


def _yes(value: str) -> bool:
    return value.strip().lower() == "true"


def compare_offers(
    *,
    amount: Decimal,
    months: int,
    loan_type: str,
    balance_transfer: bool,
    credit_score: int,
    on: date,
    first_emi: date,
    offers: list[dict[str, str]],
    lender_types: dict[str, str],
    premiums: dict[tuple[str, str], Decimal],
    rates: RateSource,
    fixed_move_pct: Decimal = Decimal(0),
) -> OfferComparison:
    """`fixed_move_pct` moves every fixed offer by a market-wide move reported by verified news (engine/market_move.py); floating offers
    move through `rates`. Zero, the default, leaves the offers as the data has them."""
    band = credit_score_band(credit_score)
    ranked: list[OfferResult] = []
    dropped: list[tuple[str, str]] = []
    for o in offers:
        if o["loan_type"] != loan_type or _yes(o["is_balance_transfer"]) != balance_transfer:
            continue  # a different product, not a candidate at all
        oid = o["offer_id"]
        if not date.fromisoformat(o["valid_from"]) <= on <= date.fromisoformat(o["valid_to"]):
            dropped.append((oid, f"not valid on {on.isoformat()}"))
            continue
        if credit_score < int(o["min_credit_score"]):
            dropped.append((oid, f"needs a credit score of {o['min_credit_score']}"))
            continue
        if months > int(o["max_tenure_months"]):
            dropped.append((oid, f"maximum tenure is {o['max_tenure_months']} months"))
            continue
        lender = o["lender_id"]
        premium = premiums[(lender_types[lender], band)]
        if o["rate_type"] == "fixed":
            base = Decimal(o["fixed_rate_pct"]) + fixed_move_pct
        else:
            base = rates.benchmark_on(o["benchmark_type"], lender, on) + Decimal(o["spread_pct"])
        rate = base + premium
        sched = constant_rate_schedule(amount, rate, months, first_emi)
        fee = processing_fee(
            amount, Decimal(o["processing_fee_pct"]), Decimal(o["processing_fee_min_inr"]),
            Decimal(o["processing_fee_max_inr"]) if o["processing_fee_max_inr"] else None,
        )
        other = Decimal(o["other_charges_inr"])
        cost = total_cost(amount, sched, fee, other)
        ranked.append(OfferResult(oid, lender, o["rate_type"], rate, premium, sched.emi, fee, cost.gst, other,
                                  cost.total_interest, cost.total_cost, _yes(o["is_teaser"])))
    ranked.sort(key=lambda r: (r.total_cost, r.rate_pct, r.offer_id))
    return OfferComparison(tuple(ranked), tuple(dropped))
