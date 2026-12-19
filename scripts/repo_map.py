"""Write Project-architechture/intermediate-repo-structure.md: a structured mirror of every tracked file in the repository, with a one-line summary each.

Run from the repo root: python scripts/repo_map.py
Summaries come from the files themselves (module docstring, first heading), so the map cannot drift from the code.
Re-run it whenever files are added, moved or removed; tests/test_repo_map.py fails if the map is out of date.
"""

import ast
import re
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Project-architechture" / "intermediate-repo-structure.md"

FOLDERS = {
    "Project-architechture": "The whole project described in two files: a mirror of every file, and everything needed to design the wireframes.",
    ".claude": "Project permissions for Claude Code (protects the frozen data and `.env`).",
    "Agents": "Everything about each agent that is not code: spec, tickets, prototype, reports, Roast Room, reflection. One folder per agent.",
    "Agents/document-reader": "Agent 1, the Document Reader: the worked example of the seven-step spec-driven procedure.",
    "Agents/document-reader/prototype": "Step 2: the three throwaway screen versions (A, B, C). Version B was chosen.",
    "Agents/document-reader/reports": "Step 6 and 7: accuracy report, independent review, look-back.",
    "Agents/document-reader/roast-room": "The Roast Room analysis: brief, council, two rounds, verdict.",
    "Agents/document-reader/reflection": "The 500-word reflection (docx) and the script and pictures that build it.",
    "Agents/document-reader/screenshots": "Screenshots of the built confirmation screen.",
    "Agents/document-reader/tickets": "Step 4: the build tickets, in order.",
    "data": "Synthetic datasets. v1 is frozen and never edited by hand.",
    "data/v1": "Dataset v1: 1,000 borrowers, 1,483 loans, 16 lenders, 216 offers, rate tables, 8 demo cases.",
    "data/v1.1": "Dataset v1.1: sample sanction-letter PDFs for the Document Reader, with checksums.",
    "data/v1.1/letters": "The 60 sample sanction letters (PDF).",
    "docs": "Project documents: plan, architecture, rules, decisions, MCP, reviews.",
    "docs/adr": "Architecture decision records (hard-to-reverse decisions).",
    "docs/agents": "Settings for the spec-driven skills: issue tracker, labels, domain docs.",
    "docs/mcp": "LoanPilot as an MCP server: how to connect, server card, before and after, demo output.",
    "docs/Products": "Market and product research.",
    "docs/reviews": "Independent reviews and the extra checks kept in the repo.",
    "docs/wireframes": "Wireframes of the eight screens.",
    "presentation": "The project presentation.",
    "project-evolution": "A numbered entry for every change, a decisions log, and images.",
    "scripts": "Runnable helpers: secret scan, per-skill tests, sweeps, reports, screenshot tools.",
    "scripts/screenshots": "Browser (Playwright) tools for screenshots and the XSS check.",
    "skills": "The 49 skills (repeated tasks) the agents use. Each has a SKILL.md and names the engine function that does it.",
    "src": "Source code (src layout).",
    "src/loanpilot": "The `loanpilot` package: runtime, tools, guards, service.",
    "src/loanpilot/agents": "Agent code, one package per agent.",
    "src/loanpilot/agents/document_reader": "Agent 1 code: reader, confirmation state machine, offline reader, evaluation, and the small web app that serves its screen.",
    "src/loanpilot/screens": "Every page of the website (screens 1 to 3 and 9 so far): plain HTML, CSS and JavaScript, no build step, nothing from the internet.",
    "src/loanpilot/dataset": "Dataset generator and loaders (builds v1 identically every time).",
    "src/loanpilot/engine": "The calculation engine: every number a person sees comes from here, in decimal arithmetic.",
    "src/loanpilot/mcp_server": "The MCP server offering the 26 read-only tools.",
    "src/loanpilot/workflow": "Case state machine (only a person decides) and routing limits.",
    "tests": "Tests, mirroring `src/`.",
}

NOTES = {
    "CLAUDE.md": "Instructions every Claude Code session reads first.",
    "GLOSSARY.md": "The project's shared words.",
    "LICENSE": "MIT licence.",
    "pyproject.toml": "Package, dependencies and extras (dev, web, mcp), test settings.",
    ".env.example": "Names of the settings a local `.env` needs (no values; `.env` is git-ignored).",
    ".gitignore": "Files git must never track (secrets, caches, local workspaces).",
    ".gitattributes": "Line-ending rules.",
    "README.md": "The project front page: what LoanPilot is, status by day, how to run it.",
    "data/v1/SHA256SUMS": "Checksums that prove dataset v1 is unchanged.",
    "data/v1.1/SHA256SUMS": "Checksums that prove dataset v1.1 is unchanged.",
    "src/loanpilot/mcp_server/__main__.py": "Starts the MCP server: python3 -m loanpilot.mcp_server.",
    "tests/test_loan_math.py": "Tests of the basic loan maths (EMI, schedule).",
    "tests/test_package.py": "Tests that the package imports and exposes its version.",
}


def summary(path: str) -> str:
    if path in NOTES:
        return NOTES[path]
    if path.endswith(".gitkeep"):
        return "Keeps the empty folder in git (images for this entry go here)."
    f = ROOT / path
    ext = f.suffix
    try:
        if ext == ".py":
            doc = ast.get_docstring(ast.parse(f.read_text(encoding="utf-8")))
            return doc.strip().splitlines()[0] if doc else ""
        if ext == ".md":
            for line in f.read_text(encoding="utf-8").splitlines():
                if line.startswith("#"):
                    return line.lstrip("# ").strip()
        if ext in (".js", ".sh") :
            for line in f.read_text(encoding="utf-8").splitlines()[:4]:
                if line.startswith("//") or line.startswith("#"):
                    return line.lstrip("/# ").strip()
        if ext == ".html":
            m = re.search(r"<title>(.*?)</title>", f.read_text(encoding="utf-8"), re.S)
            return m.group(1).strip() if m else ""
    except Exception:
        return ""
    return {".png": "Image", ".pdf": "PDF", ".docx": "Word document", ".pptx": "Slides", ".csv": "Data table", ".json": "Data", ".txt": "Text"}.get(ext, "")


def build() -> str:
    files = sorted(subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines())
    files = sorted(set(files) | {"Project-architechture/intermediate-repo-structure.md"})
    by_dir: dict[str, list[str]] = defaultdict(list)
    for p in files:
        by_dir[str(Path(p).parent) if "/" in p else "."].append(p)
    out = ["# Repository structure", "",
           "A structured mirror of every file in the repository, grouped by folder, each with a one-line summary taken from the file itself. "
           "Generated by `python scripts/repo_map.py`; do not edit by hand. For how the parts work together see [architecture.md](../docs/architecture.md); for status see [progress-tracker.md](../docs/progress-tracker.md).", "",
           "## The layers, top to bottom", "",
           "```", "Person (decides)  ->  screens (web app)           src/loanpilot/agents/*/web, docs/wireframes",
           "      |                                              ",
           "Agents (reason, propose)  Agents/<slug>/ (spec, role card)   src/loanpilot/agents/",
           "      |   routing and cases: only listed next steps, only a person approves   src/loanpilot/workflow/",
           "Runtime + tools (read-only, gated)   runtime.py, tools.py, engine_tools.py, output_gates.py, untrusted.py, role_cards.py",
           "      |   offered to any AI client through            src/loanpilot/mcp_server/",
           "Calculation engine (decimal money, RBI rules R1-R8)   src/loanpilot/engine/   <- skills/ describe each task",
           "      |",
           "Data (frozen)  data/v1, data/v1.1", "```", "",
           f"Totals: {len(files)} tracked files in {len(by_dir)} folders.", "",
           "## Top level", "", "| Item | What it is |", "|---|---|"]
    tops = sorted({p.split("/")[0] for p in files})
    for t in tops:
        d = FOLDERS.get(t) or NOTES.get(t) or ""
        out.append(f"| `{t}{'/' if any(p.startswith(t + '/') for p in files) else ''}` | {d} |")
    out += ["", "## Every folder", ""]
    for d in sorted(by_dir):
        label = "(repository root)" if d == "." else d + "/"
        out += [f"### `{label}`", ""]
        if d in FOLDERS:
            out += [FOLDERS[d], ""]
        names = by_dir[d]
        if d == "data/v1.1/letters":
            out += [f"{len(names)} files: `{Path(names[0]).name}` to `{Path(names[-1]).name}`.", ""]
            continue
        out += ["| File | What it is |", "|---|---|"]
        out += [f"| [`{Path(p).name}`]({'../' + p}) | {summary(p).replace('|', '/')} |" for p in names]
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    OUT.write_text(build(), encoding="utf-8")
    print(f"wrote {OUT}")
