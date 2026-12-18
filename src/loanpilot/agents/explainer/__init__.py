"""Agent 5, the Explainer: turns the Planner's recommendation and the Monitor's verdict into a plain-language explanation.

slots.py       the slots: the only way a figure can get into the text, each holding one of the engine's exact values
explainer.py   the text check, the rendering with marks and sources, the fixed sentences, and the three-try loop ending in a figures table
explainer_eval.py  the explanation of every open loan's decision and verdict

Specification, tickets and reports: `Agents/explainer/` at the repository root. Role card: `Agents/explainer/role-card.md`.
"""
from .explainer import ExplainerOutcome, ExplainerSession, Figure, Paragraph, start_explainer  # noqa: F401
from .slots import SlotCatalog, build_catalog, inr  # noqa: F401
