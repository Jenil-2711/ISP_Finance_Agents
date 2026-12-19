"""Run the eight demo cases through the real backend and write demo-cases/ (a README.md and record.json for each, and an index).

Run: python3 scripts/build_demo_cases.py            (all eight)
     python3 scripts/build_demo_cases.py DC03 DC05  (only these)
The cases and the values the person gives are in demo-cases/cases.json; everything else comes from the engine when the case runs.
"""

import sys

from loanpilot.demo_cases import write_all

if __name__ == "__main__":
    records = write_all(only=sys.argv[1:] or None)
    for case_id, rec in records.items():
        print(f"{case_id}: {rec['state']:<22} recommended: {(rec['proposal'] or {}).get('recommended')}")
