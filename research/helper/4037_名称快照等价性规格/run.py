#!/usr/bin/env python3
"""4037 名称快照等价性验证规格:可算项实测(4033快照模式分类+锚点复算+isST变更频率)。
只读本地文件,不联网,不启用正式信号。规格全文见 report.md,此处打印冻结判据常量。"""
import csv, importlib.util, re
from collections import Counter
from pathlib import Path

W = Path.home() / "workspace"
SNAP = W / "4033_task/snapshot_2026-12-15.csv"
PANEL = W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
ANCHOR = "2026-12-08"
OUT = Path(__file__).resolve().parent / "output.txt"
lines = []
def p(s=""):
    lines.append(s); print(s)

# ---- 冻结规格常量(改任一项=新规格版本,N计数清零重来) ----
SPEC_N_DAYS = 20            # 连续交易日同日对照全过
SPEC_MIN_TRANSITIONS = 3    # 窗口内baostock isST逐只变更累计>=3且两方向各>=1,否则顺延
SPEC_MAX_MISMATCH = 0       # 逐只不一致容忍=0,不设一致率阈值
p(f"SPEC version=v1 mapping=name_contains_uppercase_ST_substring N_consecutive_trading_days={SPEC_N_DAYS} "
  f"min_transitions={SPEC_MIN_TRANSITIONS} min_each_direction=1 max_mismatch_per_day={SPEC_MAX_MISMATCH} "
  f"alignment=same_trading_day(snapshot_preopen_D_vs_baostock_isST_date_D) anchor_diff_day_counts_toward_N=0")

# ---- 4033 快照模式分类(互斥,按优先级) ----
rows = list(csv.DictReader(open(SNAP, encoding="utf-8")))
def classify(name):
    u = name.upper()
    if re.match(r"^\*ST", u): return "star_ST_prefix"
    if re.match(r"^ST", u): return "ST_prefix"
    if "退市" in name or name.endswith("退"): return "delisting_marker_no_ST_prefix"
    if "ST" in u: return "other_contains_ST"
    return "no_ST"
cats = Counter(classify(r["name"]) for r in rows)
p(f"SNAPSHOT file={SNAP.name} rows={len(rows)} dates={sorted(set(r['date'] for r in rows))} "
  f"name_empty={sum(1 for r in rows if not r['name'].strip())} dup_symbol={len(rows)-len(set(r['symbol'] for r in rows))}")
for k in ["star_ST_prefix", "ST_prefix", "delisting_marker_no_ST_prefix", "other_contains_ST", "no_ST"]:
    p(f"PATTERN {k}={cats.get(k,0)}")
p(f"PATTERN_CHECK sum={sum(cats.values())} substring_ST_total={sum(1 for r in rows if 'ST' in r['name'].upper())} "
  f"prefix_ST_total={cats.get('star_ST_prefix',0)+cats.get('ST_prefix',0)} "
  f"name_has_ST1_stored={sum(1 for r in rows if r['name_has_ST']=='1')} name_has_ST0_stored={sum(1 for r in rows if r['name_has_ST']=='0')} "
  f"stored_vs_substring_recompute_mismatch={sum(1 for r in rows if int(r['name_has_ST']) != int('ST' in r['name'].upper()))}")
# 重叠边缘标记(非互斥)
flags = {
    "contains_tui": [r for r in rows if "退" in r["name"]],
    "ends_tui": [r for r in rows if r["name"].endswith("退")],
    "star_anywhere": [r for r in rows if "*" in r["name"]],
    "lowercase_st": [r for r in rows if "st" in r["name"]],
    "fullwidth_ST": [r for r in rows if "ＳＴ" in r["name"]],
    "space_in_name": [r for r in rows if " " in r["name"] or "　" in r["name"]],
    "S_prefix_not_ST": [r for r in rows if re.match(r"^S(?!T)", r["name"].upper())],
    "XD_DR_prefix": [r for r in rows if re.match(r"^(XD|DR)", r["name"].upper())],
    "ascii_no_ST": [r for r in rows if re.search(r"[A-Za-z]", r["name"]) and "ST" not in r["name"].upper()],
}
for k, v in flags.items():
    p(f"EDGE_FLAG {k}={len(v)} examples={[(r['symbol'], r['name']) for r in v[:12]]}")

# ---- 锚点对照复算(差日,只作sanity,不计入N) ----
import pandas as pd
df = pd.read_csv(PANEL, usecols=["date", "symbol", "isST"], dtype={"symbol": str})
anc = df[(df["date"] == ANCHOR)].dropna(subset=["isST"])
amap = dict(zip(anc["symbol"], anc["isST"].astype(int)))
snap = {r["symbol"]: r for r in rows}
compared = [s for s in snap if s in amap]
mism = [(s, snap[s]["name"], int(snap[s]["name_has_ST"]), amap[s]) for s in compared
        if int(snap[s]["name_has_ST"]) != amap[s]]
p(f"ANCHOR_RECOMPUTE anchor_date={ANCHOR} snapshot_date=2026-12-15 gap_days=7 anchor_rows={len(anc)} "
  f"anchor_isST1={int((anc['isST']==1).sum())} compared={len(compared)} match={len(compared)-len(mism)} "
  f"mismatch={len(mism)} match_rate={(len(compared)-len(mism))/len(compared):.4f} "
  f"covered_without_anchor={len(snap)-len(compared)} anchor_not_in_snapshot={len([s for s in amap if s not in snap])} "
  f"counts_toward_N=0")
for m in mism:
    p(f"MISMATCH symbol={m[0]} name={m[1]} name_has_ST={m[2]} anchor_isST={m[3]}")

# ---- isST变更频率(给N与变更配额找依据;面板PIT isST,止2026-12-08) ----
d = df.dropna(subset=["isST"]).sort_values(["symbol", "date"]).copy()
d["prev"] = d.groupby("symbol")["isST"].shift()
tr = d[d["prev"].notna() & (d["isST"] != d["prev"])].copy()
tr["dir"] = tr.apply(lambda r: f"{int(r['prev'])}->{int(r['isST'])}", axis=1)
days = sorted(d["date"].unique())
p(f"ISST_HISTORY range={days[0]}..{days[-1]} trading_days={len(days)} transitions_total={len(tr)}")
for n in (20, 30, 60):
    win = days[-n:]; t = tr[tr["date"].isin(win)]
    p(f"TRANSITIONS last{n}_trading_days {win[0]}..{win[-1]} total={len(t)} "
      f"up_0to1={int((t['dir']=='0->1').sum())} down_1to0={int((t['dir']=='1->0').sum())} days_with={t['date'].nunique()}")
p(f"TRANSITIONS_BY_MONTH_2026 {tr[tr['date'].str.startswith('2026')].groupby(tr['date'].str[:7]).size().to_dict()}")

# ---- 不可算项 ----
p(f"BAOSTOCK installed={importlib.util.find_spec('baostock') is not None} same_day_crosscheck_done=0")
p("UNVERIFIED baostock_isST_same_day_values=未核实(未装库,4027) delisting_period_name_form=未核实(本快照退字0只) "
  "suspended_stock_name_freshness=未核实 new_listing_first_day_name=未核实 "
  "intraday_name_change_timing_vs_baostock_date=未核实 english_name_contains_ST_future_occurrence=未核实(本快照other_contains_ST=0)")
p("VERDICT spec_frozen=1 validation_started=0 consecutive_pass_days=0 signal_enabled=0 fail_closed_maintained=1 formal_pass=0")
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
