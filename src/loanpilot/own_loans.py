"""A signed-in person's own loans, made from the letters they confirmed (D-085).

The shared service holds the frozen dataset and never changes. Each person's loans live in a copy of it, made only for them, so every screen,
tool and agent works on their loan exactly as on any other, and nobody else's request, case or count can meet it.

  * The loan's terms come from the letter the person confirmed. What a letter cannot say (income, expenses, savings, credit score, the kind of
    lender when LoanPilot does not know it) is asked for, never assumed (ADR 0001).
  * The balance is the engine's, from the letter's schedule. That is right only if every EMI was paid on time and nothing extra was paid, so the
    person must say so; if not, the loan is not added.
  * A loan on the own rate (MCLR or a reference rate) of a lender that is not in the data: LoanPilot has no history of that rate, so the person gives
    the rate they pay today. That is enough while the loan has not had a reset; after one, only if they say the rate has been the same since the start.
  * A loan the engine or the rules cannot work with is refused with the reason, before anything is saved.
  * IDs: borrowers from B9001 and loans from LN90001, a range the dataset never uses. The account id is kept in the store only.
"""

import copy
import threading
from datetime import date
from decimal import Decimal, InvalidOperation
from types import SimpleNamespace

from .agents.document_reader.reader import KEYS, letter_today, to_loan_record
from .dataset.io import contract_from_row
from .dates import add_months, month_start
from .engine import PlanningRates, loan_status
from .rates import InternalRates, RateSource
from .service import LoanPilotService
from .validation import validate_loan

FIRST_BORROWER, FIRST_LOAN, LAST_BORROWER, LAST_LOAN = 9001, 90001, 9999, 99999
EMPLOYMENT = ("salaried", "self_employed_professional", "self_employed_business")
LENDER_TYPES = ("public_bank", "private_bank", "small_finance_bank", "housing_finance_company", "nbfc", "fintech")
MOST_LOANS = 10  # for one person
LENDERS_OWN = ("mclr", "lender_reference_rate")  # benchmarks each lender sets for itself
LOAN_COLUMNS = ("lender_id", "loan_type", "purpose", "sanction_date", "first_emi_date", "sanctioned_amount_inr", "original_tenure_months", "moratorium_months", "rate_type",
                "benchmark_type", "spread_pct", "fixed_rate_pct", "reset_frequency_months", "credit_score_at_sanction", "processing_fee_paid_inr", "part_prepayment_charge_pct",
                "foreclosure_charge_pct", "lock_in_months", "sanction_letter_id")


class CannotAdd(ValueError):
    """The loan was not added; the message says why, in words for the person."""


def is_own(item_id: str | None) -> bool:
    """Is this the ID of a person's own borrower or loan (not one of the dataset's)?"""
    s = str(item_id or "")
    number = s[2:] if s.startswith("LN") else s[1:] if s.startswith("B") else ""
    return number.isdigit() and int(number) >= (FIRST_LOAN if s.startswith("LN") else FIRST_BORROWER)


def _rupees(value, what: str, *, above_zero: bool = False) -> str:
    text = str(value if value is not None else "").replace(",", "").replace("₹", "").strip()
    try:
        d = Decimal(text)
    except InvalidOperation:
        raise CannotAdd(f"Please give {what} as a number of rupees.") from None
    if not d.is_finite() or d < 0 or d > Decimal(10) ** 10 or (above_zero and d == 0):
        raise CannotAdd(f"Please give {what} as a number of rupees{' above zero' if above_zero else ', 0 or more'}.")
    return f"{d:.2f}"


def check_about(about: dict) -> dict:
    """What only the person can say about themselves, checked. Raises CannotAdd naming the first thing that is missing or wrong."""
    score = str(about.get("credit_score") if about.get("credit_score") is not None else "").strip()
    if not score.isdigit() or not 300 <= int(score) <= 900:
        raise CannotAdd("Please give your credit score, a number from 300 to 900.")
    if about.get("employment_type") not in EMPLOYMENT:
        raise CannotAdd("Please say whether you are salaried or self-employed.")
    return {"monthly_net_income_inr": _rupees(about.get("monthly_income"), "your monthly income after tax", above_zero=True),
            "monthly_expenses_inr": _rupees(about.get("monthly_expenses"), "your monthly expenses, without EMIs"),
            "liquid_savings_inr": _rupees(about.get("savings"), "your savings"),
            "credit_score": str(int(score)), "employment_type": about["employment_type"]}


class OwnLoans:
    def __init__(self, svc: LoanPilotService, store):
        self.svc, self.store, self._lock = svc, store, threading.RLock()
        self.people: dict[str, dict] = {}  # borrower id -> {"user", "about", "loans": [record, ...]}
        self._views: dict[str, LoanPilotService] = {}
        for item in store.owned_items("profile"):
            self.people[item["item_id"]] = {"user": item["user_id"], "about": item["record"], "loans": []}
        for item in store.owned_items("loan"):
            person = self.people.get(item["record"].get("row", {}).get("borrower_id"))
            if person:
                person["loans"].append(item["record"])

    # ---------------------------------------------------------------- whose is it, and which service answers for it
    def borrower_of(self, item_id: str) -> str | None:
        """The own borrower behind a borrower or loan ID, or None when there is none."""
        if not item_id.startswith("LN"):
            return item_id if item_id in self.people else None
        return next((b for b, p in list(self.people.items()) if any(l["row"]["loan_id"] == item_id for l in p["loans"])), None)

    def may_see(self, item_id: str, user: str | None) -> bool:
        """The dataset is for everyone; a person's own borrower and loans are for them alone."""
        if not is_own(item_id):
            return True
        borrower = self.borrower_of(item_id)
        return bool(user and borrower and self.people[borrower]["user"] == user)

    def service_for(self, item_id: str | None) -> LoanPilotService:
        """The person's own copy for one of their IDs, the shared service for anything else (which answers "there is no loan ..." for an unknown ID)."""
        if not item_id or not is_own(item_id):
            return self.svc
        with self._lock:
            borrower = self.borrower_of(item_id)
            if borrower is None:
                return self.svc
            if borrower not in self._views:
                person = self.people[borrower]
                self._views[borrower] = self._view(borrower, person["about"], person["loans"])
            return self._views[borrower]

    def person(self, user: str) -> tuple[str, dict] | None:
        return next(((b, p) for b, p in list(self.people.items()) if p["user"] == user), None)

    def lender_known(self, name: str | None) -> bool:
        return self._lender_id(name) is not None

    def _lender_id(self, name: str | None) -> str | None:
        wanted = " ".join(str(name or "").lower().split())
        return next((i for i, n in self.svc.lender_name.items() if " ".join(n.lower().split()) == wanted), None)

    def asks_rate(self, terms: dict) -> dict:
        """Does this letter's loan need today's rate from the person, and has it already had a reset (so that one rate may not be the whole story)?"""
        follows_own = str(terms.get("benchmark") or "").lower() in LENDERS_OWN and str(terms.get("rate_type") or "").lower() == "floating"
        if not follows_own or self.lender_known(terms.get("lender")):
            return {"rate": False, "unchanged": False}
        try:
            reset = add_months(date.fromisoformat(terms["sanction_date"]), int(terms["reset"])) <= self.svc.as_of
        except (KeyError, ValueError):
            reset = True
        return {"rate": True, "unchanged": reset}

    def _rates_with(self, loans: list[dict]) -> RateSource:
        """The data's rates, and for each loan on an unknown lender's own rate the one rate the person gave, for every month it can be asked for."""
        rows = dict(self.svc.base_rates.internal._rows)
        for l in loans:
            if l.get("own_benchmark"):
                month = month_start(date.fromisoformat(l["row"]["sanction_date"]))
                end = add_months(max(self.svc.as_of, date.fromisoformat(l["row"]["first_emi_date"])), 12)
                while month <= end:
                    rows[(l["row"]["lender_id"], month)] = Decimal(l["own_benchmark"])
                    month = add_months(month, 1)
        return RateSource(self.svc.base_rates.benchmark, InternalRates(rows))

    def _view(self, borrower: str, about: dict, loans: list[dict]) -> LoanPilotService:
        """A copy of the shared service that also holds this person and their loans. The dataset's own tables are never touched."""
        other = copy.copy(self.svc)
        me = {"borrower_id": borrower, "is_demo_case": "false", "demo_case_id": "", **about}
        rows = [l["row"] for l in loans]
        other.t = {**self.svc.t, "loans": [*self.svc.t["loans"], *rows], "borrowers": [*self.svc.t["borrowers"], me]}
        other.loans = {**self.svc.loans, **{r["loan_id"]: r for r in rows}}
        other.borrowers = {**self.svc.borrowers, borrower: me}
        other.lender_type = {**self.svc.lender_type, **{l["row"]["lender_id"]: l["lender_type"] for l in loans}}
        other.lender_name = {**self.svc.lender_name, **{l["row"]["lender_id"]: l["lender_name"] for l in loans}}
        if any(l.get("own_benchmark") for l in loans):
            other.base_rates = self._rates_with(loans)
            other.rates = PlanningRates(other.base_rates, self.svc.as_of)
        return other

    # ---------------------------------------------------------------- adding a loan
    def add(self, user: str, letter_id: str, terms: dict, about: dict, lender_type: str | None, paid_on_time: bool, rate_today=None,
            rate_unchanged: bool = False) -> tuple[str, str]:
        """Add the loan of one confirmed letter; returns (borrower id, loan id). The same letter is never added twice. Raises CannotAdd."""
        facts = check_about(about)
        with self._lock:
            found = self.person(user)
            borrower, person = found if found else (self._next_id("profile", "B", FIRST_BORROWER, LAST_BORROWER), {"user": user, "about": facts, "loans": []})
            for l in person["loans"]:
                if l["letter_id"] == letter_id:
                    return borrower, l["row"]["loan_id"]
            if len(person["loans"]) >= MOST_LOANS:
                raise CannotAdd(f"You already have {MOST_LOANS} loans here, the most for one person.")
            if paid_on_time is not True:
                raise CannotAdd("LoanPilot works out your balance from the letter, which is right only if every EMI was paid on time and nothing extra was paid. "
                                "If that is not so, it would be guessing, so the loan was not added.")
            loan_id = self._next_id("loan", "LN", FIRST_LOAN, LAST_LOAN)
            record = self._record(letter_id, loan_id, borrower, terms, lender_type, len(person["loans"]), rate_today, rate_unchanged)
            loans = [*person["loans"], record]
            self._try_out(borrower, facts, loans, record)
            self.store.set_owner("profile", borrower, user, facts)
            self.store.set_owner("loan", loan_id, user, record)
            self.people[borrower] = {"user": user, "about": facts, "loans": loans}
            self._views.pop(borrower, None)
            return borrower, loan_id

    def _next_id(self, kind: str, prefix: str, first: int, last: int) -> str:
        used = [int(i["item_id"][len(prefix):]) for i in self.store.owned_items(kind)]
        n = max(used, default=first - 1) + 1
        if n > last:
            raise CannotAdd("LoanPilot has no room for another loan right now.")
        return f"{prefix}{n}"

    def _record(self, letter_id: str, loan_id: str, borrower: str, terms: dict, lender_type: str | None, nth: int, rate_today, rate_unchanged: bool) -> dict:
        row = to_loan_record({k: SimpleNamespace(value=terms.get(k)) for k in KEYS})
        problems = validate_loan(row, letter_today())
        if problems:
            raise CannotAdd(f"The letter's details do not pass the checks: {problems[0].field.replace('_', ' ')} {problems[0].reason}.")
        name = str(terms.get("lender") or "").strip()
        lender_id = self._lender_id(name)
        if lender_id:
            lender_type = self.svc.lender_type[lender_id]
        elif lender_type not in LENDER_TYPES:
            raise CannotAdd(f"Please say what kind of lender {name or 'your lender'} is: the rules for charges depend on it.")
        else:
            lender_id = f"L9{nth}"
        row["sanctioned_amount_inr"] = f"{Decimal(row['sanctioned_amount_inr']):.2f}"
        row = {**dict.fromkeys(LOAN_COLUMNS, ""), **row, "loan_id": loan_id, "borrower_id": borrower, "lender_id": lender_id}
        record = {"letter_id": letter_id, "lender_name": name, "lender_type": lender_type, "row": row}
        asks = self.asks_rate(terms)
        if asks["rate"]:
            record["own_benchmark"] = self._own_benchmark(name, row, rate_today)
            if asks["unchanged"] and rate_unchanged is not True:
                raise CannotAdd(f"This loan follows {name}'s own rate and has had a reset since it started, and LoanPilot does not have that rate's history. It can only "
                                "work out what you owe if your rate has been the same since the start. If it has changed, it would be guessing, so the loan was not added.")
        return record

    @staticmethod
    def _own_benchmark(name: str, row: dict, rate_today) -> str:
        """The lender's own rate today: what the person pays less the letter's spread."""
        text = str(rate_today if rate_today is not None else "").replace("%", "").strip()
        try:
            rate = Decimal(text)
        except InvalidOperation:
            raise CannotAdd(f"Please give the interest rate you pay today, in % a year. This loan follows {name}'s own rate, which LoanPilot does not know.") from None
        spread = Decimal(row.get("spread_pct") or "0")
        if not rate.is_finite() or not 0 < rate <= 36:
            raise CannotAdd("Please give the interest rate you pay today as a number between 0 and 36, such as 8.75.")
        if rate <= spread:
            raise CannotAdd(f"The rate you pay today must be more than the letter's spread of {spread}%: it is the lender's own rate plus that spread.")
        return str(rate - spread)

    def _try_out(self, borrower: str, facts: dict, loans: list[dict], record: dict) -> None:
        """The engine's own balance, EMI and months go into the row, then every page of the loan is worked out once. What fails is refused here."""
        row = record["row"]
        try:
            s = loan_status(contract_from_row(row), self._rates_with(loans), self.svc.as_of, self.svc.as_of)
            if s.balance <= 0:
                raise CannotAdd("By its letter, this loan is already paid off, so there is nothing to plan.")
            row.update(emi_inr=str(s.emi), outstanding_principal_inr=str(s.balance), remaining_tenure_months=str(s.months_left_at_current_rate))
            view = self._view(borrower, facts, loans)
            view.borrower_overview(borrower)
            view.loan_overview(row["loan_id"])
            view.rate_story(row["loan_id"])
            view.loan_charts(row["loan_id"])
            view.rules_panel(row["loan_id"])
        except CannotAdd:
            raise
        except (ValueError, KeyError, ArithmeticError) as exc:
            raise CannotAdd(f"LoanPilot cannot plan this loan yet ({exc}). Nothing was added and nothing was guessed.") from exc
