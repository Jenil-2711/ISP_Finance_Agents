"""The Explainer (agent 5): the proposal in, a plain-language explanation out.

The AI reasons, code enforces (role card: Agents/explainer/role-card.md; grilling E1 to E11):
  * the AI writes sentences with `{slot}` tokens; CODE fills every figure from the engine's exact value, so no figure can come from the AI;
  * any digit, number word, fraction or percent sign the AI types itself is refused, and so is a slot that does not belong to the paragraph,
    a missing answer, a missing paragraph, and the phrases the role card forbids ("guaranteed", "you must", advice);
  * every figure is marked as an engine figure with its source, and the estimate note, the assumptions, an incomplete answer's need, a close
    option and the person's goal are FIXED sentences added by code, not left to the AI;
  * the number check (skill 40) still runs on the finished text, as a second line of defence;
  * three refused tries, the AI unreachable, or the cost cap end in a hand-over that shows the engine's figures as a plain table, no prose.
The Explainer has no tools and never decides: it explains what the Planner proposed and the Monitor found; the person decides.
"""

import re
from dataclasses import dataclass, field
from decimal import Decimal

from ...agent import Budget, HandOver, HandOverNeeded, RunLog, hand_over
from ...guards import screen_input, verify_numbers
from ...llm import MAX_TOKENS, MODEL_STRONG, LLMClient
from ...runtime import AgentRuntime
from ...money import inr
from ...store import KnownPersonalData, Store
from ...tools import ToolRegistry
from ..common import numbers_in
from ..planner.ranking import CLOSE_RS
from .slots import TEXT, SlotCatalog, build_catalog

MAX_TRIES = 3  # grilling E8: the role card and the route say three
MAX_PARAGRAPH = 1500  # a technical cap on one paragraph, for cost and readability (E3: no word limit)

ESTIMATE_NOTE = "Estimate. Confirm with your bank before you act. Not financial advice."
DECIDE_NOTE = "The AI suggests; you decide."
INCOMPLETE_NOTE = "This answer is not complete: I need {what}. Asking your current lender to move this loan to its repo-linked rate may be cheaper than switching."
FLOATING_NOTE = "Floating rates stay at today's benchmark for the rest of the loan."
CLOSE_NOTE = "{label} costs within " + inr(CLOSE_RS) + " of the recommended option on total cost, so treat the two as equal."

_SP = r"[\s\u00a0\-\u2010\u2011]+"  # any spacing or hyphen between the words of a phrase
FORBIDDEN = re.compile(
    r"\b(guarantee\w*|you" + _SP + r"must|you" + _SP + r"should|you" + _SP + r"ought|you" + _SP + r"(?:have|need)" + _SP + r"to|you(?:'d|" + _SP + r"would)" + _SP + r"better|"
    r"you" + _SP + r"are" + _SP + r"advised|i(?:'d|" + _SP + r"would)?" + _SP + r"advis\w*|i" + _SP + r"(?:strongly" + _SP + r")?recommend|risk(?:" + _SP + r")?free|zero" + _SP + r"risk|no" + _SP + r"risk|"
    r"sure" + _SP + r"to|surely|definitely|certainly|promise[ds]?|(?:cannot|can't|can" + _SP + r"not)" + _SP + r"(?:lose|go" + _SP + r"wrong)|no" + _SP + r"way" + _SP + r"to" + _SP + r"lose|"
    r"for" + _SP + r"sure|no" + _SP + r"brainer|switch" + _SP + r"now|go" + _SP + r"ahead" + _SP + r"and)\b", re.I)
_URL = re.compile(r"(https?://|www\.|\]\()", re.I)
_TOKEN = re.compile(r"\{([^{}]*)\}")
_TAG = re.compile(r"(?m)^\s*\[([dv]\d+)\][ \t]*")

SYSTEM = """You are the Explainer of LoanPilot. You turn a proposal that the calculation engine, the Planner and the Refinance Monitor have already worked out into a short explanation in plain words that a borrower can read. You never calculate, never change the proposal, never decide and never give financial, tax or legal advice: the person decides.
How to write:
- Write one paragraph for each tag you are given (for example [d1] or [v1]). Start each paragraph on its own line with its tag in square brackets.
- Begin each paragraph with the answer in one plain sentence, using the slot that holds the answer.
- Put EVERY figure, date and option name in with its slot, written exactly as {slot.name}. Code fills in the engine's exact value. Never type a digit, a number word (such as "twenty" or "thousand"), a fraction or a percent sign yourself: anything you type like that is refused.
- Use only the slots listed under that paragraph's own tag.
- A figure of an alternative or of an offer must come with that option's or offer's name slot in the same paragraph, so that the person sees what it belongs to. The slots starting base. are the plan if nothing changes.
- You are shown each slot's value so that you can say truthfully whether a payment is higher or lower, or a loan ends sooner or later. Say so only if the values show it.
- A sentence that names an alternative option (its label slot) may use only that option's figures, or the base. figures; to compare it with the recommended option, say so in a separate sentence that names the recommended option.
- Use short sentences and everyday words. Say what the person gives up with the proposal, and what is not known. Do not repeat the estimate note or the assumptions: code adds them.
- Never use the words guaranteed, you must, you should, risk-free, sure to or definitely.
- Write plain English text only: no lists, no headings, no markup, no web addresses."""


# ---------------------------------------------------------------- the result
@dataclass(frozen=True)
class Figure:
    n: int
    slot: str
    display: str
    source: str


@dataclass(frozen=True)
class Paragraph:
    tag: str
    title: str
    parts: tuple[tuple[str, object], ...]  # ("text", words) | ("term", an engine text) | ("figure", n)

    def plain(self, figures: dict[int, str]) -> str:
        return "".join(p if k in ("text", "term") else figures[p] for k, p in self.parts)


@dataclass
class ExplainerOutcome:
    status: str  # "ready" or "handed_over"
    paragraphs: tuple[Paragraph, ...] = ()
    figures: tuple[Figure, ...] = ()
    notes: tuple[str, ...] = ()  # fixed sentences added by code: an incomplete answer, a close option, the goal, rule flags
    assumptions: tuple[str, ...] = ()
    estimate: str = ESTIMATE_NOTE + " " + DECIDE_NOTE
    number_check_passed: bool = False
    tries: int = 0
    fallback: tuple[dict, ...] = ()  # the engine's figures as a table, when it could not explain
    handover: HandOver | None = None
    cost: Decimal = Decimal(0)

    def text(self) -> str:
        fig = {f.n: f.display for f in self.figures}
        return "\n\n".join(p.plain(fig) for p in self.paragraphs)


# ---------------------------------------------------------------- checking the AI's text
def parse(text: str, catalog: SlotCatalog) -> tuple[dict[str, str], list[str]]:
    """Split the reply into one paragraph per tag and check each. Returns (paragraphs, problems); no problems means it may be used."""
    problems: list[str] = []
    tags = list(_TAG.finditer(text))
    if not tags:
        return {}, ["start each paragraph on its own line with its tag in square brackets, for example [" + (catalog.tags() or ["d1"])[0] + "]"]
    if text[: tags[0].start()].strip():
        problems.append("there is text before the first tag; write only tagged paragraphs")
    paras: dict[str, str] = {}
    for i, m in enumerate(tags):
        body = text[m.end(): tags[i + 1].start() if i + 1 < len(tags) else len(text)].strip()
        tag = m.group(1)
        if tag not in catalog.answers:
            problems.append(f"[{tag}] is not a paragraph of this case; the tags are {', '.join('[' + t + ']' for t in catalog.tags())}")
        elif tag in paras:
            problems.append(f"[{tag}] appears twice; write one paragraph for each tag")
        else:
            paras[tag] = body
    for tag in catalog.tags():
        if tag not in paras:
            problems.append(f"write a paragraph for [{tag}] ({catalog.titles[tag]})")
    for tag, body in paras.items():
        problems += [f"[{tag}] {p}" for p in _check_paragraph(tag, body, catalog)]
    return paras, problems


def _prefix(name: str) -> str:
    return name.rsplit(".", 1)[0]


def _check_paragraph(tag: str, body: str, catalog: SlotCatalog) -> list[str]:
    out: list[str] = []
    if not body:
        return ["is empty"]
    if len(body) > MAX_PARAGRAPH:
        out.append(f"is longer than {MAX_PARAGRAPH} characters; make it shorter")
    own = catalog.owned_by(tag)
    used = _TOKEN.findall(body)
    for name in dict.fromkeys(used):
        if name not in catalog.slots:
            out.append(f"uses {{{name}}}, which is not a slot")
        elif name not in own:
            out.append(f"uses {{{name}}}, which belongs to another paragraph; use only slots that start with {tag}.")
        elif catalog.slots[name].requires and catalog.slots[name].requires not in used and ".alt" not in name:
            out.append(f"uses {{{name}}}, so it must also use {{{catalog.slots[name].requires}}} to say which offer it belongs to")
    if catalog.answers[tag] not in used:
        out.append(f"must state the answer with {{{catalog.answers[tag]}}}")
    if "}{" in body:
        out.append("has two slots with nothing between them; put a word between figures")
    words = _TOKEN.sub(" ", body)
    if "{" in words or "}" in words:
        out.append("has a stray brace; a slot is written {like.this} and nothing else may use braces")
    found = numbers_in(words)
    if found:
        out.append("has numbers or non-English letters written by you (" + ", ".join(repr(n) for n in dict.fromkeys(found)) + "); never type a digit, a number word, a fraction or a percent sign: use a slot")
    bad = sorted({m.group(0).lower() for m in FORBIDDEN.finditer(words)})
    if bad:
        out.append("uses words that are not allowed (" + ", ".join(repr(b) for b in bad) + ")")
    if re.search(r"[<>*#_`]", words) or _URL.search(words):
        out.append("has markup or a web address; write plain text only")
    for sentence in re.split(r"(?<=[.!?])\s+", body):
        out += _check_sentence(sentence, catalog.slots)
    return out


def _check_sentence(sentence: str, slots: dict) -> list[str]:
    """Which option a figure belongs to must be clear from its own sentence.
    (1) The figures of an alternative may appear only in a sentence that names that alternative.
    (2) A sentence that names an alternative may not use the recommended option's figures unless it names the recommended option too.
    The base (the plan if nothing changes) is exempt: it is unambiguous. Direction words ("higher", "sooner") cannot be checked by code."""
    names = [n for n in _TOKEN.findall(sentence) if n in slots]
    named = {_prefix(n) for n in names if n.endswith(".label")}
    figures = {_prefix(n) for n in names if not n.endswith(".label") and slots[n].kind != TEXT}
    problems = []
    for p in sorted(figures):
        if ".alt" in p and p not in named:
            problems.append(f"has figures of {p} in a sentence that does not name it: use {{{p}.label}} in the same sentence")
    if any(".alt" in p for p in named):
        for p in sorted(figures):
            if p.endswith(".rec") and p not in named:
                problems.append(f"has figures of {p} in a sentence that names an alternative: name {{{p}.label}} too, or use them in a separate sentence")
    return problems


# ---------------------------------------------------------------- rendering
def render(paras: dict[str, str], catalog: SlotCatalog) -> tuple[tuple[Paragraph, ...], tuple[Figure, ...]]:
    """Fill the slots. Numbers, dates and percentages become numbered figures marked as engine figures, and so does any engine text that contains a number
    (the Monitor's reasons and teaser note); option names and engine texts without a number stay plain terms."""
    figures: dict[str, Figure] = {}
    out: list[Paragraph] = []
    for tag in catalog.tags():
        parts: list[tuple[str, object]] = []
        for piece in re.split(r"(\{[^{}]*\})", paras[tag]):
            m = _TOKEN.fullmatch(piece)
            if not m:
                if piece:
                    parts.append(("text", piece))
                continue
            slot = catalog.slots[m.group(1)]
            if slot.kind == TEXT and not re.search(r"\d", slot.display):
                parts.append(("term", slot.display))
            else:
                if slot.name not in figures:
                    figures[slot.name] = Figure(len(figures) + 1, slot.name, slot.display, slot.source)
                parts.append(("figure", figures[slot.name].n))
        out.append(Paragraph(tag, catalog.titles[tag], tuple(parts)))
    return tuple(out), tuple(figures.values())


def number_check(paragraphs, figures, catalog: SlotCatalog) -> list[str]:
    """Skill 40 on the AI's finished paragraphs: every number must be one of the engine's values (a second line of defence; slots make a failure unlikely).
    The fixed sentences are the engine's and code's own words, not the AI's, so they are not checked here."""
    fig = {f.n: f.display for f in figures}
    text = "\n".join(p.plain(fig) for p in paragraphs)
    money, percent, counts, dates = catalog.allowed_numbers(extra_money=(CLOSE_RS,))
    try:
        check = verify_numbers(text, money=money, percent=percent, counts=counts, dates=dates)
    except ValueError as exc:  # a text too long to check
        return [str(exc)]
    return [f"{f.text!r} is not one of the engine's figures" for f in check.unmatched]


def _safe(texts) -> list[str]:
    """The Planner's reasons are an AI's words (checked there only for numbers). Before they reach the model or the figures table, drop any that
    use a forbidden phrase, markup, a web address or a hidden instruction."""
    return [t for t in texts if not FORBIDDEN.search(t) and not re.search(r"[<>*#_`]", t) and not _URL.search(t) and screen_input(t).clean and not numbers_in(t)]


# ---------------------------------------------------------------- the session
@dataclass
class ExplainerSession:
    planner: object | None
    monitor: object | None
    runtime: AgentRuntime
    catalog: SlotCatalog = field(init=False)
    tries: int = 0
    cost: Decimal = Decimal(0)
    _ran: bool = False

    def __post_init__(self):
        if self.planner is None and self.monitor is None:
            raise ValueError("there is nothing to explain: give the Planner's outcome, the Monitor's outcome, or both")
        if self.planner is not None and not (self.planner.status == "ready" and self.planner.recommendations):
            raise ValueError("the Planner has no recommendation to explain")
        if self.monitor is not None and not self.monitor.verdicts:
            raise ValueError("the Monitor has no verdict to explain")
        self.catalog = build_catalog(self.planner, self.monitor)

    def run(self, run_id: str) -> ExplainerOutcome:
        """Write the explanation. Raises HandOverNeeded when it must stop; use `run_or_hand_over` to save a checkpoint and the figures table too."""
        if self._ran:
            raise ValueError("an Explainer session runs once; start a new one")
        self._ran = True
        problems: list[str] = []
        for attempt in range(1, MAX_TRIES + 1):
            self.tries = attempt
            result = self.runtime.run(f"{run_id}-try{attempt}", SYSTEM, self._prompt(problems), agent="explainer")
            self.cost += result.cost
            paras, problems = parse(result.text, self.catalog)
            if problems:
                continue
            paragraphs, figures = render(paras, self.catalog)
            notes = self._notes()
            problems = number_check(paragraphs, figures, self.catalog)
            if problems:
                continue
            return ExplainerOutcome("ready", paragraphs, figures, notes, self._assumptions(), number_check_passed=True, tries=attempt, cost=self.cost)
        raise HandOverNeeded(f"the explanation did not pass the check {MAX_TRIES} times in a row", "explainer", "a person must read the engine's figures")

    def run_or_hand_over(self, run_id: str, store: Store, log: RunLog, known: KnownPersonalData | None = None) -> ExplainerOutcome:
        """Run; on any stop condition save a checkpoint and return a hand-over with the engine's figures as a plain table (grilling E4)."""
        try:
            return self.run(run_id)
        except HandOverNeeded as err:
            state = {"done": [], "tries": self.tries, "skill": "39 explain-result"}
            h = hand_over(store, log, run_id, "explain the proposal", state, err, known=known or self.runtime.known)
            return ExplainerOutcome("handed_over", notes=self._notes(), assumptions=self._assumptions(), tries=self.tries, fallback=self._fallback(), handover=h, cost=self.cost)

    # ------------------------------------------------------------ what the AI is shown
    def _prompt(self, problems: list[str]) -> str:
        lines = [f"The person's case. Write one paragraph for each of these tags: {', '.join('[' + t + ']' for t in self.catalog.tags())}.", ""]
        for tag in self.catalog.tags():
            lines.append(f"[{tag}] {self.catalog.titles[tag]}. The answer slot is {{{self.catalog.answers[tag]}}}. Slots you may use (value shown for your understanding; write only the slot):")
            lines += [f"  {{{s.name}}} = {s.display}  ({s.meaning})" for s in self.catalog.owned_by(tag).values()]
            for rec in (self.planner.recommendations if self.planner is not None and tag.startswith("d") else ()):
                if tag == f"d{self.planner.recommendations.index(rec) + 1}":
                    reasons, changes = _safe(rec.reasons), _safe(rec.would_change_if)
                    if reasons:
                        lines.append("  The Planner's reasons: " + " ".join(reasons))
                    if changes:
                        lines.append("  What would change it: " + " ".join(changes))
            lines.append("")
        if problems:
            lines += ["Your last attempt was refused for these reasons. Write it again, fixing every one:"] + [f"- {p}" for p in problems]
        return "\n".join(lines)

    # ------------------------------------------------------------ the fixed sentences (code, never the AI)
    def _notes(self) -> tuple[str, ...]:
        notes: list[str] = []
        if self.planner is not None:
            # the goal note is about ranking options by cost; a loan order or an income drop is not ranked by the person's goal
            if self.planner.goal_note and any(r.decision.kind == "options" for r in self.planner.recommendations):
                notes.append(self.planner.goal_note)
            for rec in self.planner.recommendations:
                notes += [CLOSE_NOTE.format(label=c.label) for c in rec.decision.candidates if c.id in rec.close_with]
                if rec.option.note:  # an engine caveat on the recommended option (for example a later EMI raise)
                    notes.append(rec.option.note)
            notes += list(self.planner.rule_notes)
        if self.monitor is not None:
            for v in self.monitor.verdicts:
                if v.incomplete and v.needs:
                    notes.append(f"{v.loan_id}: " + INCOMPLETE_NOTE.format(what=v.needs[0][0]))
        return tuple(dict.fromkeys(notes))

    def _assumptions(self) -> tuple[str, ...]:
        out: list[str] = []
        if self.planner is not None:
            out += list(self.planner.assumptions)
        if self.monitor is not None:
            out += [v.best_offer["break_even"]["assumption"] for v in self.monitor.verdicts if v.best_offer and v.best_offer["break_even"].get("assumption")]
            if self.monitor.verdicts and not out:
                out.append(FLOATING_NOTE)  # a Stay or a Wait is also judged with benchmarks held at today's value
        return tuple(dict.fromkeys(out))

    # ------------------------------------------------------------ the figures table, when it could not explain
    def _fallback(self) -> tuple[dict, ...]:
        """The engine's figures and reasons, laid out with no prose of ours. The Planner's reasons are shown only if they pass the same screens."""
        tables: list[dict] = []
        if self.planner is not None:
            for rec in self.planner.recommendations:
                d = rec.decision
                rows = []
                for c in d.candidates:
                    row = {"option": c.label, "recommended": c.id == rec.recommended, **{k: str(v) for k, v in c.figures.items() if not isinstance(v, (list, dict, bool))}}
                    if "loans" in c.figures:  # an income-drop plan: each loan's own figures
                        row["loans"] = [{k: str(v) for k, v in x.items()} for x in c.figures["loans"]]
                    if c.affordability:
                        row["affordability"] = c.affordability
                    if c.flagged:
                        row["left_out"] = c.flagged
                    rows.append(row)
                tables.append({"title": d.title, "source": "the Planner", "rows": rows, "reasons": _safe(rec.reasons)})
        if self.monitor is not None:
            for v in self.monitor.verdicts:
                row = {"verdict": v.verdict + (" (incomplete)" if v.incomplete else ""), "reasons": list(v.reasons)}
                if v.lock_in_end:
                    row["lock_in_end"] = v.lock_in_end
                if v.teaser_note:
                    row["teaser_note"] = v.teaser_note
                if v.best_offer:
                    row["offer"] = v.best_offer["offer_id"]
                    row |= {k: str(x) for k, x in v.best_offer["break_even"].items() if k != "assumption"}
                tables.append({"title": f"Should you switch {v.loan_id}?", "source": "the Refinance Monitor", "rows": [row], "reasons": list(v.reasons)})
        return tuple(tables)


def start_explainer(client: LLMClient, planner, monitor, log: RunLog, budget: Budget, known: KnownPersonalData = KnownPersonalData(), *,
                    model: str = MODEL_STRONG, **kw) -> ExplainerSession:
    """Build the Explainer's runtime (no tools) and session. Give the Planner's outcome, the Monitor's outcome, or both."""
    kw.setdefault("max_tokens", MAX_TOKENS)  # a long multi-decision explanation, after the model's thinking, must not be cut short on every try
    runtime = AgentRuntime(client, ToolRegistry(), log, budget, known, model=model, **kw)
    return ExplainerSession(planner, monitor, runtime)
