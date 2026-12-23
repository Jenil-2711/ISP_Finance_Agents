"""Skills 42 (record-decision), 43 (save-plan-baseline) and 47 (save-checkpoint): saved records.

For now records are JSON files in a folder; the deployed app will use Supabase with the same
fields. Records are never edited: a new record is added instead. Nothing with personal data is
saved: every key and value (numbers too) is checked with the masker first, using the borrower's
known names and addresses, and the record is refused if anything would be hidden.
"""

import json
import re
from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from .privacy import contains_personal_data


@dataclass(frozen=True)
class KnownPersonalData:
    """Names and addresses the masker cannot find by pattern; pass the borrower's own."""

    names: tuple[str, ...] = ()
    addresses: tuple[str, ...] = ()


class PersonalDataError(ValueError):
    """A record still contains personal data."""


def _plain(obj: object) -> object:
    if is_dataclass(obj):
        return _plain(asdict(obj))
    if isinstance(obj, dict):
        return {str(k): _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(v) for v in obj]
    if isinstance(obj, Decimal):
        return str(obj)
    if isinstance(obj, (date, datetime)):
        return obj.isoformat()
    return obj


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True)
class Decision:
    borrower_id: str
    loan_id: str
    event: str
    options_shown: tuple[str, ...]
    recommended: str
    chosen: str  # an option name, or "rejected"
    reason: str
    engine_version: str
    dataset_version: str
    numbers_shown: dict = field(default_factory=dict)
    decided_by: str = ""  # who decided, in words (backend/approval.py); never an account id or a name


class Store:
    def __init__(self, folder: Path):
        self.folder = Path(folder)
        for sub in ("decisions", "baselines", "checkpoints"):
            (self.folder / sub).mkdir(parents=True, exist_ok=True)

    # -- shared
    def _write_new(self, sub: str, record_id: str, record: dict, known: KnownPersonalData) -> None:
        if contains_personal_data(record, known.names, known.addresses):  # keys, text and numbers
            raise PersonalDataError("the record contains personal data; it was not saved")
        text = json.dumps(record, indent=2, sort_keys=True)
        path = self.folder / sub / f"{record_id}.json"
        if path.exists():
            raise FileExistsError(f"{record_id} already exists; records are never edited")
        path.write_text(text, encoding="utf-8")

    def _read(self, sub: str, record_id: str) -> dict:
        return json.loads((self.folder / sub / f"{record_id}.json").read_text(encoding="utf-8"))

    def _next_id(self, sub: str, prefix: str) -> str:
        return f"{prefix}-{len(list((self.folder / sub).glob('*.json'))) + 1:04d}"

    # -- 42 record-decision
    def record_decision(self, d: Decision, *, known: KnownPersonalData) -> str:
        if not d.chosen:
            raise ValueError("the decision has no chosen option")
        if d.chosen != d.recommended and not d.reason.strip():
            raise ValueError("an override or rejection needs a reason")
        decision_id = self._next_id("decisions", "DEC")
        self._write_new("decisions", decision_id, {"decision_id": decision_id, "saved_at": _now(), **_plain(d)}, known)
        return decision_id

    def decision(self, decision_id: str) -> dict:
        return self._read("decisions", decision_id)

    # -- 43 save-plan-baseline
    def save_baseline(self, loan_id: str, plan: dict, decision_id: str, *, known: KnownPersonalData) -> str:
        self.decision(decision_id)  # must exist
        baseline_id = self._next_id("baselines", "BL")
        previous = self.current_baseline(loan_id)
        self._write_new("baselines", baseline_id, {
            "baseline_id": baseline_id, "loan_id": loan_id, "decision_id": decision_id, "saved_at": _now(),
            "replaces": previous["baseline_id"] if previous else None, "plan": _plain(plan),
        }, known)
        return baseline_id

    def current_baseline(self, loan_id: str) -> dict | None:
        mine = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((self.folder / "baselines").glob("*.json"))]
        mine = [b for b in mine if b["loan_id"] == loan_id]
        return mine[-1] if mine else None  # older ones are kept, marked replaced by the newer one's "replaces"

    # -- 47 save-checkpoint
    def _checkpoint_paths(self, run_id: str) -> list[Path]:
        """This run's checkpoints only (RUN1 must not pick up RUN1-A), oldest first by number."""
        pattern = re.compile(re.escape(run_id) + r"-(\d+)\.json")
        found = [(int(m.group(1)), p) for p in (self.folder / "checkpoints").iterdir() if (m := pattern.fullmatch(p.name))]
        return [p for _, p in sorted(found)]

    def save_checkpoint(self, run_id: str, state: dict, *, known: KnownPersonalData) -> str:
        n = len(self._checkpoint_paths(run_id)) + 1
        checkpoint_id = f"{run_id}-{n:03d}"
        self._write_new("checkpoints", checkpoint_id, {"run_id": run_id, "saved_at": _now(), "state": _plain(state)}, known)
        return checkpoint_id

    def last_checkpoint(self, run_id: str) -> dict | None:
        paths = self._checkpoint_paths(run_id)
        return json.loads(paths[-1].read_text(encoding="utf-8")) if paths else None
