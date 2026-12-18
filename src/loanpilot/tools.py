"""The only things an agent can do: a registry of engine functions with strict input rules.

An agent names a tool and gives arguments; the registry checks them against the tool's schema,
runs the function and returns a plain, JSON-safe result. An unknown tool, a missing or extra
argument or a wrong type is an error the agent is told about; the function never runs.
"""

import json
import math
from dataclasses import dataclass
from typing import Callable

from .engine.errors import MustHandOver
from .missing import MissingInformation
from .output_gates import OutputRefused, check_output
from .store import _plain


class ToolError(ValueError):
    """The call was refused or the tool failed; the message is safe to show the agent."""


class NeedsInformation(ToolError):
    """The tool needs a value only the person can give (ADR 0001). `what` and `why` say exactly what to ask for."""

    def __init__(self, tool: str, exc: MissingInformation):
        super().__init__(f"{tool} failed: {exc}")
        self.what, self.why = exc.what, exc.why


class ToolHandOver(ToolError):
    """The engine says it cannot go on and a person must look (negative amortisation, a loan past its maximum tenure, a failed base case)."""

    def __init__(self, tool: str, exc: MustHandOver):
        super().__init__(f"{tool} failed: {exc}")
        self.reason = str(exc)


_TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict}


def check_arguments(schema: dict, args: object, path: str = "arguments") -> None:
    """A small JSON-schema check: type, required, properties, additionalProperties, enum, items, minimum, maximum."""
    t = schema.get("type")
    if t:
        ok = isinstance(args, _TYPES[t]) and not (t in ("integer", "number") and isinstance(args, bool))
        if not ok:
            raise ToolError(f"{path} must be of type {t}")
    if "enum" in schema and args not in schema["enum"]:
        raise ToolError(f"{path} must be one of {schema['enum']}")
    if isinstance(args, float) and not math.isfinite(args):
        raise ToolError(f"{path} must be a finite number, not {args}")  # NaN and infinity slip past min/max checks
    if isinstance(args, (int, float)) and not isinstance(args, bool):
        if "minimum" in schema and args < schema["minimum"]:
            raise ToolError(f"{path} must be at least {schema['minimum']}")
        if "maximum" in schema and args > schema["maximum"]:
            raise ToolError(f"{path} must be at most {schema['maximum']}")
    if isinstance(args, dict):
        props = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in args:
                raise ToolError(f"{path}.{name} is required")
        if schema.get("additionalProperties") is False:
            extra = set(args) - set(props)
            if extra:
                raise ToolError(f"{path} has unexpected fields: {sorted(extra)}")
        for k, v in args.items():
            if k in props:
                check_arguments(props[k], v, f"{path}.{k}")
    if isinstance(args, list) and "items" in schema:
        for i, v in enumerate(args):
            check_arguments(schema["items"], v, f"{path}[{i}]")


EFFECTS = ("read_only", "run_state")  # the only effects a tool may have; nothing that changes the world is allowed


@dataclass(frozen=True)
class Tool:
    """A tool card: name, description, inputs and what it returns, plus its effect and the skill it carries out."""

    name: str
    description: str
    input_schema: dict
    fn: Callable[..., object]
    skill: str = ""  # the skill this tool carries out, e.g. "08 calculate-emi"
    returns: str = ""  # what comes back, in a sentence (the card's output)
    effect: str = "read_only"  # read_only: changes nothing. run_state: records something in this run only (the route, a reading).
    trusted_text: bool = False  # True only for our own repository text (the skills), which is not screened for hidden instructions

    def full_description(self) -> str:
        return self.description + (f" Returns: {self.returns}" if self.returns else "")

    def definition(self) -> dict:
        return {"name": self.name, "description": self.full_description(), "input_schema": self.input_schema}


class ToolRegistry:
    def __init__(self, tools: list[Tool] | None = None):
        self._tools: dict[str, Tool] = {}
        for t in tools or []:
            self.register(t)

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"tool {tool.name} is already registered")
        if tool.input_schema.get("type") != "object":
            raise ValueError("a tool's input schema must describe an object")
        if tool.effect not in EFFECTS:
            raise ValueError(f"tool {tool.name} has effect {tool.effect!r}; only {EFFECTS} are allowed (a tool may never change the world)")
        self._tools[tool.name] = tool

    def names(self) -> list[str]:
        return sorted(self._tools)

    def definitions(self, names: list[str] | None = None) -> list[dict]:
        chosen = names if names is not None else self.names()
        missing = [n for n in chosen if n not in self._tools]
        if missing:
            raise ValueError(f"unknown tools: {missing}")
        return [self._tools[n].definition() for n in chosen]

    def call(self, name: str, arguments: object, allowed: list[str] | None = None) -> object:
        """Run a tool; return a JSON-safe result. Raises ToolError for any refusal or failure."""
        if name not in self._tools or (allowed is not None and name not in allowed):
            raise ToolError(f"there is no tool called {name}")
        tool = self._tools[name]
        check_arguments(tool.input_schema, arguments)
        try:
            result = tool.fn(**arguments)  # type: ignore[arg-type]
        except ToolError:
            raise
        except MustHandOver as exc:  # typed, so an agent never has to read the words to know a person must look
            raise ToolHandOver(name, exc) from exc
        except MissingInformation as exc:  # must come before ValueError: the agent must stop and ask, and code can see that it did
            raise NeedsInformation(name, exc) from exc
        except (ValueError, KeyError, ArithmeticError) as exc:
            raise ToolError(f"{name} failed: {exc}") from exc
        out = _plain(result)
        json.dumps(out)  # a result that cannot be sent back is an error here, not later
        try:
            check_output(name, out)  # an impossible or oversized result is refused, never passed on
        except OutputRefused as exc:
            raise ToolError(str(exc)) from exc
        return out
