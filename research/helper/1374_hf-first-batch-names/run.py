#!/usr/bin/env python3
"""1374 HF首批10只真实名单:按1370选取规则从1349清单机械落名(只列名单,不下载HF)。
输入(仓库内相对路径): ../1349_hf-minute-manifest/manifest_stocks_with_hf_size.csv
                     ../1349_hf-minute-manifest/manifest_stockdays.csv
规则(1370): 双源2+W4独占3+冷门独占5;SH/SZ各5;层内股日高/中/低档对称;
含小文件(<=3.5MB)与大文件(>=p90 11.1306MB)各>=1;2021-23/2024-26信号票各>=3、跨年>=1;
层x档x交易所内code升序中位取位,禁按收益挑票。全局约束不满足时做最小偏离修复:
在同槽位池内按距中位序位距离升序换入能修复且不破坏已满足约束者;
距离并列时取换入后大文件/两段/跨年覆盖余量较大者,再并列按槽位序。
"""
import csv, collections
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "1349_hf-minute-manifest"
SMALL_MB, LARGE_MB = 3.5, 11.1306  # 1370/1360口径

rows = list(csv.DictReader(open(SRC / "manifest_stocks_with_hf_size.csv", encoding="utf-8")))
for r in rows:
    r["n"] = int(r["n_stockdays"]); r["bytes"] = int(r["hf_file_bytes"]); r["mb"] = r["bytes"] / 1e6
days = list(csv.DictReader(open(SRC / "manifest_stockdays.csv", encoding="utf-8")))
years = defaultdict(set)
for d in days:
    years[d["code"]].add(int(d["date"][:4]))

print(f"INPUT stocks={len(rows)} stockdays={len(days)} bytes_sum={sum(r['bytes'] for r in rows)}")
print("FUNNEL sources", dict(collections.Counter(r["sources"] for r in rows)),
      "exchange", dict(collections.Counter(r["exchange"] for r in rows)))
cnt = collections.Counter(d["code"] for d in days)
print("CHECK n_stockdays_mismatch", sum(r["n"] != cnt[r["code"]] for r in rows),
      "hf_found_false", sum(r["hf_found"] != "True" for r in rows))

# 层内股日档:三分位值(1/3,2/3序位值);W4退化(131只=3,8只=6)低/中同为3
thr = {}
for s in ("COLD+W4", "W4", "COLD"):
    a = sorted(r["n"] for r in rows if r["sources"] == s)
    thr[s] = (a[len(a) // 3], a[2 * len(a) // 3])
print("TIER_THRESHOLDS n_stockdays (1/3,2/3)=", thr)

def tier(r):
    lo, hi = thr[r["sources"]]
    if lo == hi:  # W4: n==3 为低/中同池, n==6 为高
        return "lowmid" if r["n"] == lo else "high" if r["n"] > hi else "low"
    return "low" if r["n"] <= lo else "mid" if r["n"] <= hi else "high"

print("FUNNEL layer_x_tier", dict(sorted(collections.Counter((r["sources"], tier(r)) for r in rows).items())))

# 槽位预先固定:层配额2/3/5,交易所SH5/SZ5(双源1/1,W4 1/2,冷门3/2),档位对称
SLOTS = [("P01", "COLD+W4", "low", "SH"), ("P02", "COLD+W4", "high", "SZ"),
         ("P03", "W4", "lowmid", "SZ"), ("P04", "W4", "lowmid", "SH"), ("P05", "W4", "high", "SZ"),
         ("P06", "COLD", "low", "SH"), ("P07", "COLD", "low", "SZ"), ("P08", "COLD", "mid", "SH"),
         ("P09", "COLD", "high", "SZ"), ("P10", "COLD", "high", "SH")]

pools, picks = {}, {}
for pid, s, t, ex in SLOTS:
    pool = sorted((r for r in rows if r["sources"] == s and tier(r) == t and r["exchange"] == ex),
                  key=lambda r: r["code"])
    pools[pid] = pool
    picks[pid] = pool[len(pool) // 2]  # code升序中位
    print(f"SLOT {pid} {s}/{t}/{ex} pool={len(pool)} median_idx={len(pool)//2} -> {picks[pid]['code']}")

def constraints(sel):
    v = list(sel.values())
    return {
        "small>=1": sum(r["mb"] <= SMALL_MB for r in v) >= 1,
        "large>=1": sum(r["mb"] >= LARGE_MB for r in v) >= 1,
        "seg2021-23>=3": sum(any(y <= 2023 for y in years[r["code"]]) for r in v) >= 3,
        "seg2024-26>=3": sum(any(y >= 2024 for y in years[r["code"]]) for r in v) >= 3,
        "crossyear>=1": sum(len(years[r["code"]]) >= 2 for r in v) >= 1,
    }

print("CONSTRAINTS initial_median", constraints(picks))
# 最小偏离修复:逐个未满足约束,跨槽位按距中位距离升序试换,不破坏已满足约束
for _ in range(10):
    cur = constraints(picks)
    failing = [k for k, ok in cur.items() if not ok]
    if not failing:
        break
    target = failing[0]
    def margin(sel):
        v = list(sel.values())
        return (sum(r["mb"] >= LARGE_MB for r in v),
                sum(any(y >= 2024 for y in years[r["code"]]) for r in v),
                sum(any(y <= 2023 for y in years[r["code"]]) for r in v),
                sum(len(years[r["code"]]) >= 2 for r in v))
    cands = []
    for si, (pid, s, t, ex) in enumerate(SLOTS):
        pool, med = pools[pid], len(pools[pid]) // 2
        for i, r in enumerate(pool):
            if r["code"] != picks[pid]["code"]:
                trial = dict(picks); trial[pid] = r
                cands.append((abs(i - med), tuple(-x for x in margin(trial)), si, pid, r))
    cands.sort(key=lambda x: (x[0], x[1], x[2], x[4]["code"]))
    done = False
    for dist, _m, si, pid, r in cands:
        trial = dict(picks); trial[pid] = r
        if len({x["code"] for x in trial.values()}) < 10:
            continue
        tc = constraints(trial)
        if tc[target] and all(tc[k] for k, ok in cur.items() if ok):
            print(f"REPAIR {target}: {pid} {picks[pid]['code']}->{r['code']} dist_from_median={dist}")
            picks = trial; done = True; break
    if not done:
        print(f"REPAIR_FAIL {target} no in-pool swap"); break
print("CONSTRAINTS final", constraints(picks))

sel = [picks[pid] for pid, *_ in SLOTS]
print("\nFIRST_BATCH_10")
for (pid, s, t, ex), r in zip(SLOTS, sel):
    ys = sorted(years[r["code"]])
    print(f"{pid} {r['code']} {ex} layer={s} tier={t} n_stockdays={r['n']} "
          f"hf_MB={r['mb']:.4f} bytes={r['bytes']} years={ys} {r['first_date']}..{r['last_date']} {r['hf_path']}")
tot_b = sum(r["bytes"] for r in sel); tot_n = sum(r["n"] for r in sel)
print(f"\nTOTAL download_bytes={tot_b} download_MB={tot_b/1e6:.4f} share_of_929={tot_b/sum(r['bytes'] for r in rows)*100:.4f}%")
print(f"TOTAL stockdays={tot_n} retention_MB_est={tot_n*240*24.75/1e6:.4f}-{tot_n*240*34.10/1e6:.4f} (240根/日,24.75/34.10B/行,承1370未核实)")
print("VERIFY layer", dict(collections.Counter(r["sources"] for r in sel)),
      "exchange", dict(collections.Counter(r["exchange"] for r in sel)),
      "tier", dict(collections.Counter(t for _, _, t, _ in SLOTS)),
      "small", sum(r["mb"] <= SMALL_MB for r in sel), "large", sum(r["mb"] >= LARGE_MB for r in sel),
      "segA", sum(any(y <= 2023 for y in years[r["code"]]) for r in sel),
      "segB", sum(any(y >= 2024 for y in years[r["code"]]) for r in sel),
      "crossyear", sum(len(years[r["code"]]) >= 2 for r in sel),
      "unique", len({r["code"] for r in sel}))
print("NOTE only names listed; no HF download performed")
