---
name: clean-skill
description: Extracts overseas deposits from a bank statement CSV into a summary table. Use when the user supplies a bank statement and asks for foreign income, overseas deposits, or export sales totals.
---

# Clean Skill

Run `scripts/extract_overseas.py <statement.csv>` instead of rewriting the logic; reuse `templates/summary.md` for the output.

## Rules users often correct

- Exclude domestic KRW tax-invoice rows from overseas totals.
- Write amounts with thousands separators and the currency code.

## Done when

- Every statement row is classified as overseas or excluded.
- The summary table totals match the script's printed total exactly.

## Self-check before handing over

- Zero rows left unclassified.
- Totals per currency equal the sum of listed rows.
- Report the result to the user as "N rows checked, 0 mismatches".
