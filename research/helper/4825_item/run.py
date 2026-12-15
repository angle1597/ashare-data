"""4825: 62 slippage ledger real-entry fields + 09:27/09:32 reconciliation drill.
Synthetic only; real paper ledger stays 0/30, nothing booked to it.
Slippage% = adverse (fill vs 09:27 price); fill proxied by 09:32 price.
Buy: (fill-p0927)/p0927 ; Sell: (p0927-fill)/p0927. >0.15% -> downgrade mark (drill only).
Sealed limit-up: fill=None, slippage=NA, deferred=1, booked=0.
"""
THRESH=0.0015
REAL_BEFORE=(0,30)
# fields: date, code, direction, signal_price, p0927, p0932, fill_price, slippage_pct, sealed_deferred, downgrade_mark
CASES=[
 dict(date="SYNTHETIC",code="SYN001",direction="buy",signal_price=10.00,p0927=10.00,p0932=10.01,sealed=False),
 dict(date="SYNTHETIC",code="SYN002",direction="buy",signal_price=10.00,p0927=10.00,p0932=10.02,sealed=False),
 dict(date="SYNTHETIC",code="SYN003",direction="buy",signal_price=10.00,p0927=11.00,p0932=11.00,sealed=True),
]
def reconcile(c):
    if c["sealed"]:
        return dict(**c,fill_price=None,slippage_pct=None,sealed_deferred=1,downgrade_mark=0,booked_synthetic=0,booked_real=0)
    fill=c["p0932"]
    slip=((fill-c["p0927"])/c["p0927"] if c["direction"]=="buy" else (c["p0927"]-fill)/c["p0927"])
    return dict(**c,fill_price=fill,slippage_pct=slip*100,sealed_deferred=0,
                downgrade_mark=int(slip>THRESH),booked_synthetic=1,booked_real=0)
rows=[reconcile(c) for c in CASES]
# assertions
assert abs(rows[0]["slippage_pct"]-0.10)<1e-9 and rows[0]["downgrade_mark"]==0 and rows[0]["booked_synthetic"]==1
assert abs(rows[1]["slippage_pct"]-0.20)<1e-9 and rows[1]["downgrade_mark"]==1 and rows[1]["booked_synthetic"]==1
assert rows[2]["fill_price"] is None and rows[2]["slippage_pct"] is None and rows[2]["sealed_deferred"]==1 and rows[2]["booked_synthetic"]==0
real_after=(REAL_BEFORE[0]+sum(r["booked_real"] for r in rows),30)
assert real_after==(0,30), real_after
print("HELPER 4825 synthetic 09:27/09:32 slippage reconciliation drill (续4819)")
print("fields=date,code,direction,signal_price,p0927,p0932,fill_price,slippage_pct,sealed_deferred,downgrade_mark")
print(f"threshold_one_side=0.1500% rule=slippage>threshold triggers downgrade_mark (drill only) real_ledger_before={REAL_BEFORE[0]}/{REAL_BEFORE[1]}")
for r in rows:
    slip="NA" if r["slippage_pct"] is None else f"{r['slippage_pct']:.4f}%"
    fill="None" if r["fill_price"] is None else f"{r['fill_price']:.2f}"
    print(f"{r['date']} {r['code']} {r['direction']} signal={r['signal_price']:.2f} p0927={r['p0927']:.2f} p0932={r['p0932']:.2f} fill={fill} slippage={slip} sealed_deferred={r['sealed_deferred']} downgrade_mark={r['downgrade_mark']} booked_synthetic={r['booked_synthetic']} booked_real={r['booked_real']}")
print(f"summary: synthetic_cases=3 booked_synthetic={sum(r['booked_synthetic'] for r in rows)} deferred={sum(r['sealed_deferred'] for r in rows)} downgrade_marks={sum(r['downgrade_mark'] for r in rows)}")
print(f"real_ledger_after_drill={real_after[0]}/{real_after[1]} assert_real_unchanged=PASS")
print("formal_pass=0 strategy_return_tested=0")
