#!/usr/bin/env python3
"""4826 preregistration: score<60 exclusion x ex-ante feature gate.
Frozen before 09:25 on 2026-12-16. Synthetic validation only; real ledger 0 rows.
Score is exclusion-only, never a buy signal / ranking.
"""
from datetime import datetime, time, date

MAIN_PREFIX = ("600","601","603","605","000","001","002","003")
WINDOW_START, WINDOW_END = time(9,25), time(9,35)  # inclusive, Asia/Shanghai, same trading day

def gate(r):
    # pos60<=0.3 and prior10<=0 and 0.6<=turnover_pct<=0.9 ; missing -> not pass
    vals = (r.get("pos60"), r.get("prior10"), r.get("turnover_pct"))
    if any(v is None for v in vals):
        return False, True
    return (vals[0] <= 0.3 and vals[1] <= 0 and 0.6 <= vals[2] <= 0.9), False

def evaluate(rows, exec_dt, snapshot_date):
    """Return status + funnel/2x2 counts. Any timing/zero failure: no counts are usable."""
    base = {"status": None, "usable": False}
    if exec_dt.date() != snapshot_date:
        return {**base, "status": "LATE_REJECT_WHOLE_DAY_STALE_SNAPSHOT"}
    if exec_dt.time() < WINDOW_START:
        return {**base, "status": "NOT_YET_FAIL_CLOSED_BEFORE_0925"}
    if exec_dt.time() > WINDOW_END:
        return {**base, "status": "LATE_REJECT_WHOLE_DAY_AFTER_0935"}
    if len(rows) == 0:
        return {**base, "status": "FAIL_CLOSED_ZERO_ROWS"}

    c = dict(total=len(rows), non_mainboard=0, st_or_isst_missing=0, score_missing=0,
             eligible=0, excluded_lt60=0, retained_ge60=0, gate_pass=0, gate_fail=0,
             gate_missing=0, excl_and_gate=0, excl_not_gate=0,
             retained_and_gate=0, retained_not_gate=0)
    for r in rows:
        if not str(r["code"]).startswith(MAIN_PREFIX):
            c["non_mainboard"] += 1; continue
        if r.get("isST") is not False:          # True or missing: fail-closed
            c["st_or_isst_missing"] += 1; continue
        if r.get("score") is None:
            c["score_missing"] += 1; continue
        c["eligible"] += 1
        excluded = r["score"] < 60              # ==60 retained; >=60 gives no buy/rank signal
        passed, missing = gate(r)
        c["gate_missing"] += int(missing)
        c["excluded_lt60" if excluded else "retained_ge60"] += 1
        c["gate_pass" if passed else "gate_fail"] += 1
        key = ("excl" if excluded else "retained") + ("_and_gate" if passed else "_not_gate")
        c[key] += 1
    if c["eligible"] == 0:
        return {**base, "status": "FAIL_CLOSED_ZERO_ELIGIBLE", **c}
    # Frozen ratios (denominator 0 -> None/NA, never 0%)
    c["excl_share_of_gate"] = c["excl_and_gate"]/c["gate_pass"] if c["gate_pass"] else None
    c["gate_share_of_excl"] = c["excl_and_gate"]/c["excluded_lt60"] if c["excluded_lt60"] else None
    c["retained_gate_share_of_eligible"] = c["retained_and_gate"]/c["eligible"]
    assert c["excl_and_gate"]+c["excl_not_gate"] == c["excluded_lt60"]
    assert c["retained_and_gate"]+c["retained_not_gate"] == c["retained_ge60"]
    assert c["excl_and_gate"]+c["retained_and_gate"] == c["gate_pass"]
    return {**base, "status": "OK_CROSS_COUNT_ONLY_NOT_BUY_SIGNAL", "usable": True, **c}

def R(code, score, pos60, prior10, turn, isST=False):
    return dict(code=code, score=score, pos60=pos60, prior10=prior10, turnover_pct=turn, isST=isST)

synthetic = [
    R("600001",55,0.20,-0.01,0.70),   # excl & gate
    R("600002",70,0.20,-0.01,0.70),   # retained & gate (observation only)
    R("600003",55,0.50,-0.01,0.70),   # excl \ gate
    R("600004",70,0.50, 0.02,0.95),   # retained \ gate
    R("600005",59,0.30, 0.00,0.60),   # boundary: excl & gate
    R("600006",60,0.30, 0.00,0.90),   # boundary: score==60 retained & gate
    R("600007",80,None,-0.01,0.70),   # retained \ gate, feature missing
    R("688001",80,0.20,-0.01,0.70),   # non-mainboard removed
    R("000001",80,0.20,-0.01,0.70,True),  # ST removed
    R("000002",80,0.20,-0.01,0.70,None),  # isST missing removed
    R("000003",None,0.20,-0.01,0.70),     # score missing removed
]
d = date(2026,12,16)
cases = {
  "A_qualified_cross_0926": evaluate(synthetic, datetime(2026,12,16,9,26), d),
  "B_zero_rows_0926":       evaluate([],        datetime(2026,12,16,9,26), d),
  "C_late_0936":            evaluate(synthetic, datetime(2026,12,16,9,36), d),
  "D_early_real_0611_zero": evaluate([],        datetime(2026,12,16,6,11), d),
  "E_stale_snapshot":       evaluate(synthetic, datetime(2026,12,16,9,26), date(2026,12,15)),
}
for name, res in cases.items():
    print(name, res)

a = cases["A_qualified_cross_0926"]
assert (a["total"],a["eligible"],a["excluded_lt60"],a["retained_ge60"],a["gate_pass"],a["gate_fail"]) == (11,7,3,4,4,3)
assert (a["excl_and_gate"],a["excl_not_gate"],a["retained_and_gate"],a["retained_not_gate"]) == (2,1,2,2)
assert (a["non_mainboard"],a["st_or_isst_missing"],a["score_missing"],a["gate_missing"]) == (1,2,1,1)
assert cases["B_zero_rows_0926"]["status"] == "FAIL_CLOSED_ZERO_ROWS"
assert cases["C_late_0936"]["status"].startswith("LATE_REJECT_WHOLE_DAY")
assert cases["D_early_real_0611_zero"]["status"].startswith("NOT_YET_FAIL_CLOSED")
assert cases["E_stale_snapshot"]["status"].startswith("LATE_REJECT_WHOLE_DAY")
print("real_ledger_rows=0 real_status=NOT_YET_FAIL_CLOSED_BEFORE_0925 formal_pass=0")
print("ALL_SYNTHETIC_ASSERTS_PASS")
