# 03: Missing and uncertain fields stop and ask

**What to build:** When a letter does not state a field, the draft marks it missing and never fills it. An unclear statement is marked uncertain with a reason. The reader lists exactly what it needs and waits. If the borrower pushes on, it explains why incomplete information is false and misleading, and still does not continue (ADR 0001).

**Blocked by:** 02

**Status:** done

- [x] A letter without a part-prepayment charge gives status missing and no value
- [x] An ambiguous sentence gives uncertain with the reason
- [x] The reader never writes zero or any default for a missing field
- [x] The reply lists each missing field in plain words
- [x] Insisting to continue gets an explanation and no calculation
- [x] The old zero default for an unknown MCLR repricing fee now stops and asks

## Comments

Done 15 Dec 2026. Reader: missing/uncertain statuses, `Draft.ask()`, `Draft.carry_on_anyway()` (always refuses, explains). Engine: `same_lender_repricing` raises `MissingInformation` when no conversion fee is given (new `src/loanpilot/missing.py`). Tests in `tests/agents/document_reader/test_reader.py` and `tests/test_rules.py`; 422 pass.
