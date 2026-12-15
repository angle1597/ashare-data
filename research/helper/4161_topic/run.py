#!/usr/bin/env python3
"""4161 真实ST剔除审计: ST名单来源与时点PIT核对. 只本地读, 不推, 不编数, formal_pass=0."""
import csv, gzip, os, hashlib
from collections import Counter, defaultdict
import numpy as np

W = os.path.expanduser("~/workspace")
print("4161 真实ST剔除审计 (paper only, 不下单, formal_pass=0)")

# --- A. 名称快照 (sina_hq_name_snapshot, 2026-12-15) ---
snap_path = f"{W}/4138_task/snapshot_2026-12-15_4138.csv"
rows = list(csv.DictReader(open(snap_path, encoding="utf-8")))
sha = hashlib.sha256(open(snap_path, "rb").read()).hexdigest()
syms = [r["symbol"] for r in rows]
recomp_mismatch = sum(1 for r in rows if int("ST" in r["name"]) != int(r["name_has_ST"]))
st_snap = {r["symbol"] for r in rows if r["name_has_ST"] == "1"}
star_st = sum(1 for r in rows if r["name"].startswith("*ST"))
plain_st = sum(1 for r in rows if r["name"].startswith("ST"))
other_st = sorted(r["symbol"] + ":" + r["name"] for r in rows
                  if "ST" in r["name"] and not r["name"].startswith(("ST", "*ST")))
print(f"A_SNAPSHOT file=4138_task/snapshot_2026-12-15_4138.csv rows={len(rows)} sha256={sha}")
print(f"A_SNAPSHOT dates={sorted(set(r['date'] for r in rows))} sources={sorted(set(r['source'] for r in rows))} "
      f"fetch_ts_min={min(r['fetch_ts'] for r in rows)} fetch_ts_max={max(r['fetch_ts'] for r in rows)}")
print(f"A_SNAPSHOT dup_symbol={len(syms)-len(set(syms))} name_empty={sum(1 for r in rows if not r['name'])} "
      f"name_has_ST1={len(st_snap)} name_has_ST0={len(rows)-len(st_snap)} recompute_mismatch={recomp_mismatch}")
print(f"A_SNAPSHOT starST_prefix={star_st} ST_prefix={plain_st} ST_not_prefix={len(other_st)}{other_st[:10]}")

# 同日八份快照一致性
others = ["4033_task/snapshot_2026-12-15.csv", "4072_task/snapshot_2026-12-15.csv",
          "4083_task/snapshot_2026-12-15_run2.csv", "4113_task/snapshot_2026-12-15_midday.csv",
          "4119_task/snapshot_2026-12-15_afternoon.csv", "4123_task/snapshot_2026-12-15_evening.csv",
          "4133_task/snapshot_2026-12-15_late.csv"]
for rel in others:
    p = f"{W}/{rel}"
    if not os.path.exists(p):
        print(f"A_COMPARE {rel} exists=0 未核实"); continue
    pr = list(csv.DictReader(open(p, encoding="utf-8")))
    pst = {r["symbol"] for r in pr if r["name_has_ST"] == "1"}
    print(f"A_COMPARE {rel} rows={len(pr)} name_has_ST1={len(pst)} st_symdiff_vs_4138={len(pst ^ st_snap)}")

# --- B. baostock 对齐缓存 bs_aligned_v2 (PIT isST 主源) ---
z = np.load(f"{W}/18w-work/bs_aligned_v2.npz", allow_pickle=True)
isST, days, bsyms = z["isST"], [str(d) for d in z["days"]], [str(s) for s in z["syms"]]
print(f"B_BS_ALIGNED file=18w-work/bs_aligned_v2.npz shape={isST.shape} days={days[0]}..{days[-1]} syms={len(bsyms)}")
for d in days[-6:]:
    i = days.index(d)
    print(f"B_BS_DAY date={d} isST1={int(isST[i].sum())} isST0={int((~isST[i]).sum())}")
trans_up = trans_down = 0
for i in range(1, len(days)):
    trans_up += int((isST[i] & ~isST[i-1]).sum())
    trans_down += int((~isST[i] & isST[i-1]).sum())
ever_st = int(isST.any(axis=0).sum())
print(f"B_BS_TRANSITIONS dai_mao_0to1_events={trans_up} zhai_mao_1to0_events={trans_down} ever_ST_syms={ever_st} "
      f"note=逐日变化证明非现名回填(现名回填则transitions=0)")
last_i = len(days) - 1
bs_last_st = {bsyms[j] for j in range(len(bsyms)) if isST[last_i, j]}
print(f"B_VS_A last_bs_date={days[last_i]} bs_isST1={len(bs_last_st)} snap_name_ST1={len(st_snap)} "
      f"both={len(bs_last_st & st_snap)} bs_only={sorted(bs_last_st - st_snap)} snap_only={sorted(st_snap - bs_last_st)} "
      f"note=时点差{days[last_i]}vs2026-12-15,差异含真实戴摘帽与口径差,未逐只核实不归因")

# --- C. data-3y 面板 isST 列 (本地段=bs_aligned_v2, 新浪补数段留空) ---
gz = f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
per_day = defaultdict(Counter); src_day = defaultdict(Counter); all_syms = set()
with gzip.open(gz, "rt", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        d = r["date"]; all_syms.add(r["symbol"])
        per_day[d]["rows"] += 1
        per_day[d]["isST1" if r["isST"] == "1" else "isST0" if r["isST"] == "0" else "isST_blank"] += 1
        src_day[d][r["source"]] += 1
ds = sorted(per_day)
print(f"C_PANEL file=data-3y/{os.path.basename(gz)} days={ds[0]}..{ds[-1]} ndays={len(ds)} syms_ever={len(all_syms)}")
for d in ds[-8:]:
    c = per_day[d]
    print(f"C_PANEL_DAY date={d} rows={c['rows']} isST1={c['isST1']} isST0={c['isST0']} isST_blank={c['isST_blank']} sources={dict(src_day[d])}")
blank_days = [d for d in ds if per_day[d]["isST_blank"] > 0]
print(f"C_PANEL_BLANK days_with_blank_isST={blank_days} "
      f"blank_rows_total={sum(per_day[d]['isST_blank'] for d in ds)} note=新浪补数段无isST字段留空未冒充(manifest)")

# --- D. 2026-12-14 gap 文件: 无 isST 列 ---
gap = f"{W}/data-3y/gap_20261214.csv"
with open(gap, encoding="utf-8") as f:
    hdr = f.readline().strip(); n = sum(1 for _ in f)
print(f"D_GAP file=data-3y/gap_20261214.csv header={hdr} rows={n} has_isST_col={'isST' in hdr}")

print("PIT_VERDICT baostock_aligned_isST_PIT_until=" + days[-1] +
      " panel_isST_blank_from=" + (blank_days[0] if blank_days else "none") +
      " gap_2026-12-14_no_isST=1 name_snapshot_only_current_2026-12-15_not_backfillable=1")
print("EXCLUSION_RULE 真实剔除只能用当日PIT isST; 2026-12-09起无PIT isST时fail-closed(不进槽/标未核实), 禁现名删历史(幸存者偏差)")
print("SUMMARY snap_ST1=%d bs_last_ST1=%d both=%d bs_only=%d snap_only=%d transitions_up=%d down=%d ever_ST=%d formal_pass=0"
      % (len(st_snap), len(bs_last_st), len(bs_last_st & st_snap), len(bs_last_st - st_snap),
         len(st_snap - bs_last_st), trans_up, trans_down, ever_st))
print("formal_pass=0")
