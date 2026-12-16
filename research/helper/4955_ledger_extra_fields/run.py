#!/usr/bin/env python3
"""HELPER 4955: 台账附加5字段补齐(续4949)。只补导不测收益不调参,缺失fail-closed留空标HOLD。
字段 gross_ret/cost_rate/slot_weight/isST_entry/sealed_entry, 扩展台账=9+5=14字段。
口径(4948/4949 report + 原脚本核实):
 548/632 net=r-0.005 加法(COST=0.005) -> gross=net+0.005; CAP=10000整手
   sh=int(CAP//(o*100))*100, slot_weight=f=sh*o/CAP (原脚本有,台账未带);
   isST_entry/sealed_entry 由面板 cache_full5_v2+bs_aligned_v2 点时值补
   (isST[en,i]; sealed近似 o>=1.095*Cf[t-1,i], 原脚本跳过规则同式,真封板未核实)。
 W4 net=(1+gross)*0.995-1 乘法 -> gross=(1+net)/0.995-1, 与 exit/entry-1 交叉核;
   isST/sealed 由 data-3y 日线按 code+entry_date 点时join(sealed近似 open/prev_close-1>=9.8%);
   slot_weight: 4943为入场日等权篮子、无逐笔整手f, 口径不同不混填 -> HOLD留空。
 62 纸面未平: gross不可得HOLD; cost_rate=0.005(引擎 cap*=(1+r-cost)加法,预定档);
   slot_weight: 8槽引擎权重随槽净值漂移、纸面首批槽分配未记录(1/8仅初始名义) -> HOLD;
   isST_entry: candidates.csv isST为信号日值非入场日, data-3y入场日isST缺失(gap),
   daily_bs.parquet本地无parquet引擎未核实 -> fail-closed HOLD;
   sealed_entry: candidates.csv entry_limitup_sealed(luS近似 R>=9.5%且收≈高)直抄,真封板未核实。
"""
import csv, os
import numpy as np
import pandas as pd

H = os.path.expanduser("~")
OUT = os.path.dirname(os.path.abspath(__file__))
B48 = f"{H}/workspace/goals/goal-4/hidden_files/helper-0957-1216/4948_ledger_export_62_548"
B49 = f"{H}/workspace/goals/goal-4/hidden_files/helper-0957-1216/4949_ledger_export_632_w4"
F9 = ["candidate_id","code","signal_date","entry_date","entry_price",
      "exit_date","exit_price","net_ret","status_label"]
F5 = ["gross_ret","cost_rate","slot_weight","isST_entry","sealed_entry"]
CAP, COST = 10000.0, 0.005

def read(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def write(name, rows):
    with open(f"{OUT}/{name}", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=F9+F5); w.writeheader(); w.writerows(rows)

def counts(tag, rows):
    c = {k: sum(1 for r in rows if str(r[k]).strip() != "") for k in F5}
    print(f"[{tag}] rows={len(rows)} 附加5字段非空={c} (分母{len(rows)})")
    return c

led = {"62": read(f"{B48}/ledger_62.csv"), "548": read(f"{B48}/ledger_548.csv"),
       "632": read(f"{B49}/632_ledger.csv"), "W4": read(f"{B49}/w4_ledger.csv")}
for tag, n in [("62",2),("548",153),("632",35),("W4",111)]:
    assert len(led[tag]) == n, (tag, len(led[tag]))
    print(f"[{tag}] 输入行数断言 {len(led[tag])}=={n} OK")
for rows in led.values():
    for r in rows:
        for k in F5: r[k] = ""

# ---------- 面板(548/632 isST/sealed/slot 点时补) ----------
d = np.load(f"{H}/workspace/18w-work/data/cache_full5_v2.npz", allow_pickle=False)
O, C = d["O"].astype(float), d["C"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
b = np.load(f"{H}/workspace/18w-work/bs_aligned_v2.npz", allow_pickle=False)
isST = b["isST"].astype(bool)
assert list(b["days"]) == days and list(b["syms"]) == syms
day_idx = {x: i for i, x in enumerate(days)}
sym_idx = {s: i for i, s in enumerate(syms)}
Cf = C.copy()
for t in range(1, len(days)):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
print(f"[面板] T={len(days)} N={len(syms)} {days[0]}..{days[-1]}")

def panel_fill(tag, rows):
    matched = price_ok = 0; fs = []
    for r in rows:
        t = day_idx.get(r["entry_date"])
        i = next((sym_idx[s] for s in (f"sz{r['code']}", f"sh{r['code']}") if s in sym_idx), None)
        if t is None or i is None or t == 0:
            continue
        o = float(O[t, i])
        if not np.isfinite(o) or o <= 0:
            continue
        matched += 1
        if abs(o - float(r["entry_price"])) < 5e-5: price_ok += 1
        sh = int(CAP // (o * 100)) * 100
        r["slot_weight"] = repr(float(sh * o / CAP)); fs.append(sh * o / CAP)
        r["isST_entry"] = int(bool(isST[t, i]))
        r["sealed_entry"] = int(bool(o >= 1.095 * Cf[t-1, i]))
    print(f"[{tag}] 面板join匹配={matched}/{len(rows)} entry_price与面板open一致(<5e-5)={price_ok} "
          f"slot_weight f范围=[{min(fs):.4f},{max(fs):.4f}] isST_entry值集={sorted({str(r['isST_entry']) for r in rows})} "
          f"sealed_entry值集={sorted({str(r['sealed_entry']) for r in rows})}")

# ---------- 548/632: gross/cost 加法 ----------
for tag in ("548", "632"):
    for r in led[tag]:
        r["gross_ret"] = repr(float(r["net_ret"]) + COST)
        r["cost_rate"] = COST
    panel_fill(tag, led[tag])
    print(f"[{tag}] gross_ret=net_ret+0.005(加法口径还原) cost_rate=0.005")

# ---------- W4: gross 乘法 + data-3y join ----------
maxdiff = 0.0
for r in led["W4"]:
    g = (1 + float(r["net_ret"])) / (1 - COST) - 1
    r["gross_ret"] = repr(g); r["cost_rate"] = COST
    maxdiff = max(maxdiff, abs(g - (float(r["exit_price"]) / float(r["entry_price"]) - 1)))
print(f"[W4] gross_ret=(1+net_ret)/0.995-1(乘法口径) cost_rate=0.005; "
      f"与exit/entry-1最大差={maxdiff:.2e}(台账价4dp/net6dp舍入)")
df = pd.read_csv(f"{H}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz",
                 dtype={"code": str}, usecols=["date","code","open","prev_close","isST"])
df["date"] = df["date"].astype(str).str[:10]
lk = {(r.code, r.date): r for r in df.itertuples()}
matched = isst_na = 0; gaps = []
for r in led["W4"]:
    x = lk.get((r["code"], r["entry_date"]))
    if x is None: continue
    matched += 1
    if pd.isna(x.isST): isst_na += 1
    else: r["isST_entry"] = int(x.isST)
    gap = float(x.open) / float(x.prev_close) - 1; gaps.append(gap)
    r["sealed_entry"] = int(gap >= 0.098)
print(f"[W4] data-3y join匹配={matched}/111 isST缺失={isst_na} isST_entry值集={sorted({str(r['isST_entry']) for r in led['W4']})} "
      f"sealed_entry(9.8%近似,未核实)值集={sorted({str(r['sealed_entry']) for r in led['W4']})} 入场gap范围=[{min(gaps):.4f},{max(gaps):.4f}]")
print("[W4] slot_weight HOLD留空: 4943入场日等权篮子无逐笔整手f, 1/当日信号数口径不同不混填")

# ---------- 62: 纸面未平 ----------
cand = {r["code"]: r for r in read(f"{H}/workspace/goals/goal-4/hidden_files/"
        "helper-run-20261211-1427/10-62/62_cold_final/candidates.csv")}
for r in led["62"]:
    r["cost_rate"] = COST  # 预定档, 引擎加法 cap*=(1+r-cost)
    c = cand[r["code"]]
    r["sealed_entry"] = int(c["entry_limitup_sealed"] == "True")
    x = lk.get((r["code"], r["entry_date"]))
    print(f"[62] {r['code']} entry={r['entry_date']} candidates信号日isST={c['isST']}(非入场日,不填) "
          f"entry_limitup_sealed={c['entry_limitup_sealed']} data-3y入场行={'有' if x else '无'} "
          f"data-3y isST={'缺失' if x is not None and pd.isna(x.isST) else (x.isST if x else '无行')}")
print("[62] gross_ret HOLD(纸面未平,exit/net空) slot_weight HOLD(8槽权重漂移+纸面槽分配未记录) "
      "isST_entry HOLD fail-closed(信号日值≠入场日,data-3y入场isST缺失,daily_bs.parquet无本地引擎未核实)")

# ---------- 写出 + 统计 ----------
allrows = []
for tag, name in [("62","ledger_62_ext.csv"),("548","ledger_548_ext.csv"),
                  ("632","ledger_632_ext.csv"),("W4","ledger_w4_ext.csv")]:
    write(name, led[tag]); counts(tag, led[tag]); allrows += led[tag]
write("ledger_all_ext.csv", allrows)
tot = counts("ALL", allrows)
print(f"[ALL] 扩展台账 ledger_all_ext.csv 行数={len(allrows)}=2+153+35+111 字段={len(F9+F5)}(9+5)")
print("cost_rate统一0.005但口径不同: 548/632/62加法 net=gross-0.005(62引擎1+r-cost), "
      "W4乘法 net=(1+gross)*0.995-1; 跨候选比较net须先还原gross")
print("sealed_entry全为近似(548/632 o>=1.095*前收; W4 gap>=9.8%; 62 luS R>=9.5%且收≈高),真封板未核实")
print("formal_pass=0 不测收益不调参 新参数0")
