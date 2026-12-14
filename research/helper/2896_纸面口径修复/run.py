#!/usr/bin/env python3
"""2896 纸面口径校验器：对2886三处不一致的转录夹具应全部检出，合规例应通过。
唯一口径见 report.md。夹具数字逐字转录自2886 report.md（2026-12-14），非新行情数据。
"""
import json, hashlib, pathlib
HERE = pathlib.Path(__file__).parent

# ---- 唯一口径常量 ----
CAL = dict(signal_date="pool_data_date_close", pool_timing="after_close_on_signal_date",
           entry="next_trading_day_close_raw", exit="entry_plus_10_trading_days_close_raw",
           net_formula="gross_r-0.005", trade_key=["strategy_id","signal_date","code"],
           candidate_key=["strategy_id","signal_date","code"], slots="K=1_seed_recorded")

def snapshot_id(codes, elig_n, gate):
    return hashlib.sha256(("|".join(sorted(codes))+f"|{elig_n}|{gate}").encode()).hexdigest()[:12]

def validate(rows, pools):
    """rows: 台账行; pools: {(source,signal_date): dict(codes,elig_n,gate)} 引擎/日志池快照。
    返回错误列表[(code,detail)]。"""
    errs = []
    # V2 同信号日池矛盾：不同来源同 signal_date 的池快照必须一致（空池须显式一行，不得缺页代替）
    by_date = {}
    for (src, d), p in pools.items():
        by_date.setdefault(d, {})[src] = tuple(sorted(p["codes"]))
    for d, m in by_date.items():
        if len(set(m.values())) > 1:
            errs.append(("POOL_CONFLICT", f"signal_date={d} pools={m}"))
    seen = set()
    for r in rows:
        key = (r["strategy_id"], r["signal_date"], r["code"])
        if key in seen:  # V4 重复行
            errs.append(("DUPLICATE_ROW", str(key)))
        seen.add(key)
        # V1 信号日错位：行代码必须在所标 signal_date 的池内；若恰在前一日池内，标注疑错位
        pool = pools.get((r["source"], r["signal_date"])) or pools.get(("engine", r["signal_date"]))
        if pool is not None and r["code"] not in pool["codes"]:
            prev = [d for (s, d), p in pools.items() if s == "engine" and d < r["signal_date"] and r["code"] in p["codes"]]
            errs.append(("SIGNAL_DATE_MISMATCH",
                         f"{r['source']} {r['signal_date']} {r['code']} not in pool{sorted(pool['codes'])}"
                         + (f"; in earlier pool {max(prev)} (suspected 1-day shift, unverified)" if prev else "")))
        # V3 入场价口径：必须 next_trading_day close；open 一律拒
        if r.get("entry_price_type") != "close":
            errs.append(("ENTRY_PRICE_TYPE", f"{r['source']} {r['code']} entry {r.get('entry_date')} "
                         f"type={r.get('entry_price_type')} price={r.get('entry_price')} != required close"))
        if r.get("entry_date") and r.get("next_trading_day") and r["entry_date"] != r["next_trading_day"]:
            errs.append(("ENTRY_DATE", f"{r['code']} entry={r['entry_date']} != next_trading_day={r['next_trading_day']}"))
        # V5 必填字段 fail-closed
        for f in ("strategy_id","signal_date","code","pool_snapshot_id","data_asof","status"):
            if not r.get(f):
                errs.append(("MISSING_FIELD", f"{key} {f}"))
    # V3b 同一笔（同信号日+代码+入场日）多来源入场价必须一致
    by_trade = {}
    for r in rows:
        if r.get("entry_price") is not None:
            by_trade.setdefault((r["signal_date"], r["code"], r["entry_date"]), {})[r["source"]] = r["entry_price"]
    for k, m in by_trade.items():
        if len(set(m.values())) > 1:
            lo, hi = min(m.values()), max(m.values())
            errs.append(("ENTRY_PRICE_CONFLICT", f"{k} prices={m} diff={(lo/hi-1)*100:.2f}%"))
    return errs

# ---- 2886夹具（转录，来源2886 report.md逐行核对表/池构成对照）----
POOLS_2886 = {
    ("engine","2026-12-02"): dict(codes=["sz001234","sz002942"], elig_n=None, gate="closed"),
    ("engine","2026-12-03"): dict(codes=["sz001223","sz001234","sz002999"], elig_n=None, gate="open"),
    ("engine","2026-12-08"): dict(codes=["sh603900","sz001234","sz002999"], elig_n=2822, gate="open"),
    ("63","2026-12-09"):     dict(codes=[], elig_n=None, gate=None),          # 63日志池=0
    ("2685","2026-12-09"):   dict(codes=["sh603900","sz001234","sz002999"], elig_n=None, gate=None),
}
def row(src, sd, code, ed, price, ptype, nxt):
    return dict(strategy_id="cold62", source=src, signal_date=sd, code=code, entry_date=ed,
                entry_price=price, entry_price_type=ptype, next_trading_day=nxt,
                pool_snapshot_id="fixture", data_asof=sd, status="candidate")
ROWS_2886 = [
    row("2685","2026-12-03","sz001234","2026-12-04",20.23,"open","2026-12-04"),   # 例1组
    row("2685","2026-12-03","sz002942","2026-12-04",14.15,"open","2026-12-04"),   # 例1:不在12-03池
    row("63","2026-12-08","sz001234","2026-12-09",19.72,"close","2026-12-09"),   # 例3组
    row("2685","2026-12-08","sz001234","2026-12-09",20.00,"open","2026-12-09"),   # 例3:差-1.40%
]
# 合规例：2886中唯一完全对齐的12-08池（63口径，T+1收盘）；价格为2886转录值
ROWS_OK = [row("63","2026-12-08","sz001234","2026-12-09",19.72,"close","2026-12-09"),
           row("63","2026-12-08","sz002999","2026-12-09",5.11,"close","2026-12-09")]
POOLS_OK = {("engine","2026-12-08"): POOLS_2886[("engine","2026-12-08")],
            ("63","2026-12-08"): dict(codes=["sh603900","sz001234","sz002999"], elig_n=2822, gate="open")}

def main():
    e1 = validate(ROWS_2886, POOLS_2886)
    e2 = validate(ROWS_OK, POOLS_OK)
    codes = sorted({c for c, _ in e1})
    print("CALIBER", json.dumps(CAL, ensure_ascii=False))
    print(f"FIXTURE_2886 errors={len(e1)} codes={codes}")
    for c, d in e1: print(" ", c, d)
    print(f"COMPLIANT_1208 errors={len(e2)} {e2}")
    checks = {
        "case1_signal_shift_detected": any(c == "SIGNAL_DATE_MISMATCH" and "sz002942" in d for c, d in e1),
        "case2_pool_conflict_1209_detected": any(c == "POOL_CONFLICT" and "2026-12-09" in d for c, d in e1),
        "case3_entry_price_detected": any(c == "ENTRY_PRICE_CONFLICT" and "-1.40%" in d for c, d in e1),
        "compliant_passes": len(e2) == 0,
    }
    print("CHECKS", json.dumps(checks))
    assert all(checks.values()), "validator failed to detect 2886 cases"
    res = dict(item=2896, caliber=CAL, fixture_errors=[{"code": c, "detail": d} for c, d in e1],
               compliant_errors=e2, checks=checks, trials="1 scheme x (2886 3 cases + 1 compliant case); no rule/threshold scan",
               formal_pass=0, unverified=["2886错位真因", "面板外12-09..12-11 mask/elig/门", "出场/实现收益(已平仓0笔)", "真实滑点"])
    (HERE / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print("formal_pass=0")

if __name__ == "__main__":
    main()
