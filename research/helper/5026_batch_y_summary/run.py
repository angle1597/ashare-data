import os
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
items=[("5022","5022_portfolio_corr4"),("5023","5023_62_ledger_years"),("5024","5024_62_crowding"),("5025","5025_ledger_overlap")]
for num,d in items:
    for f in ("report.md","run.py","output.txt"):
        p=os.path.join(base,d,f)
        print(num,f,os.path.getsize(p) if os.path.exists(p) else "MISSING")
print("formal_pass=0 no_new_passing_candidate paper 62/548/632 HOLD 0/30")
