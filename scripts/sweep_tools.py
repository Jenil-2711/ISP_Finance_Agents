"""Call the read-only tools on every loan and every borrower in dataset v1 and report any refusal or crash.

Run from the repo root: python scripts/sweep_tools.py
The last full run (16 Dec 2026): 14,959 tool calls, 0 false refusals by the output gates.
Expected, legitimate stops are listed (a lock-in, a tenure cap, a fixed-rate loan has no reset, a person-only value asked for). What matters is the last line: gate refusals and crashes must be 0.
"""
import csv, collections
from loanpilot.engine_tools import build_registry
from loanpilot.tools import ToolError
r=build_registry()
loans=[x['loan_id'] for x in csv.DictReader(open('data/v1/loans.csv'))]
bors=sorted({x['borrower_id'] for x in csv.DictReader(open('data/v1/loans.csv'))})
print(len(loans),len(bors))
errs=collections.Counter(); ex={}
def go(n,a):
    try: r.call(n,a)
    except ToolError as e:
        k=(n,str(e)[:110]); errs[k]+=1; ex.setdefault(k,a)
    except Exception as e:
        k=(n,'CRASH '+type(e).__name__+str(e)[:80]); errs[k]+=1; ex.setdefault(k,a)
for l in loans:
    for n in ['get_loan_overview','check_rules','run_standard_scenarios','scan_better_offers','get_linked_rate','get_loan_total_cost','get_next_reset','get_minimum_emi','get_moratorium_interest','check_same_lender_repricing']:
        go(n,{'loan_id':l})
    go('replan_part_prepayment',{'loan_id':l,'amount':50000}); go('compare_prepay_vs_invest',{'loan_id':l,'amount':50000})
    go('replan_rate_change',{'loan_id':l,'target_months':120,'fixed_rate_pct':9})
for b in bors:
    for n in ['get_borrower_overview']: go(n,{'borrower_id':b})
    go('prioritise_prepayment',{'borrower_id':b,'amount':100000}); go('replan_income_change',{'borrower_id':b,'new_monthly_income':30000}); go('replan_income_change',{'borrower_id':b,'new_monthly_income':900000})
    go('detect_life_events',{'borrower_id':b,'since':'2020-01-01'})
for k,v in errs.items(): print(v,k,ex[k])
bad = sum(v for (n, m), v in errs.items() if m.startswith("CRASH") or "impossibly" in m or "not a finite" in m or "not a number" in m or "no loan has" in m or "cannot be negative" in m or "not a sensible" in m)
print("gate refusals and crashes:", bad)
raise SystemExit(1 if bad else 0)
