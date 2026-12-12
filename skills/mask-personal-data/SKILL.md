---
name: mask-personal-data
description: Replace names, PAN, Aadhaar, account numbers, phone numbers and addresses with placeholders before any text reaches the AI. Use on every document and free-text input.
---

# 02. Hide personal data

| | |
|---|---|
| **Group** | A. Taking in a loan |
| **Done by** | Code |
| **Engine code** | Built and tested: `loanpilot.privacy.mask`. Tests in `tests/test_engine_watching.py`. |

## When to use

- Before any document or typed text is given to the AI.
- Before anything is written to a log.

## Inputs

| Input | Type | Where it comes from |
|---|---|---|
| text | text | A document, a message from the person, or a log line |

## Steps

1. Find GSTINs first (2 digits + a PAN + 3 characters, e.g. `24ABCDE1234F1Z5`), then PAN numbers (5 letters, 4 digits, 1 letter, in any letter case, with or without spaces), and replace each with `[GSTIN-1]`, `[PAN-1]`, …
2. Find Aadhaar numbers (12 digits, often in groups of 4) and replace with `[AADHAAR-n]`.
3. Find bank account numbers (9 to 18 digits after a label such as "A/c" or "Account No.", or any bare run of 11 to 18 digits, which no rupee amount reaches) and IFSC codes (4 letters, `0`, 6 characters), and replace with `[ACCOUNT-n]` and `[IFSC-n]`. Loan amounts, rates and dates are left alone.
4. Find mobile numbers (10 digits starting 6 to 9, in any grouping of spaces or hyphens, with or without +91 or 0, but not right after ₹ or Rs; the same number written different ways gets one placeholder), landlines (`080-12345678`), email addresses (with a letter domain, so `ROI@8.50%` is left alone), UPI IDs (such as `name@okbank`), and PIN codes (6 digits after the word "PIN"), and replace them.
5. Refuse text over 300,000 characters (split it first), so masking always stays fast.
6. Replace the borrower's name and address with `[NAME]` and `[ADDRESS]` when they are known from the form or document header. Names match as whole words only, in any letter case ("Ram" is hidden, "Programme" is not).
7. Keep a private lookup table of placeholder → original value. It never goes to the AI or the logs.
8. Return the masked text and the count of each kind of item hidden.

## Output

Masked text, plus a private lookup table kept only by the code.

## Stop and hand over if

- Masking fails or raises an error: do not send the unmasked text anywhere.

## Related skills

- [read-loan-document](../read-loan-document/SKILL.md)
- [log-and-cap-cost](../log-and-cap-cost/SKILL.md)
- [screen-prompt-injection](../screen-prompt-injection/SKILL.md)

## Example

`Borrower PAN ABCDE1234F, A/c 001234567890` becomes `Borrower PAN [PAN-1], A/c [ACCOUNT-1]`.
