#!/usr/bin/env python3
"""5277 ST摘帽/戴帽时点对齐审计: 三主线冻结脚本剔真实ST是否用当时状态.
只审计不改冻结定义, formal_pass=0. 证据: 代码行 + bs_aligned_v2 isST逐日变化统计
+ 5%涨跌停行为校验 + 当前快照(末日isST/meta现名)反事实误剔/误纳漏斗 + data-3y缺口.
依赖本地缓存 cache_full5_v2.npz / bs_aligned_v2.npz / bs_aligned.npz / meta.csv / data-3y csv.gz."""
import csv, gzip, os
from collections import Counter
import numpy as np
W = os.path.expanduser("~/workspace/18w-work")

# ---------- 1. 代码行证据 ----------
print("== CODE EVIDENCE ==")
for path, keys in [
    (os.path.expanduser("~/workspace/5200_task/run.py"), ["ISST", "~ISST"]),
    (f"{W}/548_qturn_lowcold.py", ["isST=b", "isST[en", "~isST[en]"]),
    (f"{W}/632_bidincseq_lowcold.py", ["isST=b", "isST[en", "~isST[en]"]),
    (f"{W}/03_align_bs.py", ["daily_bs", "isST = np.zeros", "isST[ti, si]"]),
]:
    lines = open(path).read().splitlines()
    print(f"-- {path} ({len(lines)} lines)")
    for i, ln in enumerate(lines, 1):
        if any(k in ln for k in keys):
            print(f"   L{i}: {ln.strip()[:130]}")

# ---------- 2. 面板 isST 逐日语义 ----------
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
C, V = d["C"].astype(float), d["V"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
b = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
isST = b["isST"].astype(bool)
assert list(b["days"]) == days and list(b["syms"]) == syms
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
print(f"\n== PANEL == T={T} N={N} {days[0]}..{days[-1]} mainboard_syms={int(main.sum())}")
print(f"traded_cells={int(traded.sum())} isST_cells={int(isST.sum())} "
      f"isST&traded={int((isST&traded).sum())} isST&~traded={int((isST&~traded).sum())} "
      f"isST_share_of_traded={float((isST&traded).sum()/traded.sum()):.4f}")
print(f"syms_ever_ST={int(isST.any(0).sum())} syms_ST_lastday={int(isST[-1].sum())} "
      f"ST_count_firstday={int(isST[0].sum())} ST_count_median_day={float(np.median(isST.sum(1))):.0f} "
      f"ST_count_min_day={int(isST.sum(1).min())} ST_count_max_day={int(isST.sum(1).max())}")
for y in sorted(set(x[:4] for x in days)):
    idx = [t for t, x in enumerate(days) if x[:4] == y]
    print(f"  year {y}: days={len(idx)} ST_per_day_mean={float(isST[idx].sum(1).mean()):.1f} "
          f"ST_traded_cells={int((isST[idx]&traded[idx]).sum())}")

# bs_aligned (03_align_bs.py产物) 与 v2 对照: 同源逐日字段?
b0 = np.load(f"{W}/bs_aligned.npz", allow_pickle=False)
same_grid = list(b0["days"]) == days and list(b0["syms"]) == syms
print(f"bs_aligned.npz same_grid_as_v2={same_grid}", end="")
if same_grid:
    diff = int((b0["isST"].astype(bool) != isST).sum())
    print(f" isST_diff_cells={diff} ({diff/(T*N):.6f} of grid)")
else:
    print(f" shape={b0['isST'].shape} days {str(b0['days'][0])[:10]}..{str(b0['days'][-1])[:10]}")

# ---------- 3. 戴帽/摘帽转换 ----------
both = traded[1:] & traded[:-1]                      # 相邻两日均有成交
adj_up = int((both & (~isST[:-1]) & isST[1:]).sum()); adj_dn = int((both & isST[:-1] & (~isST[1:])).sum())
raw_up = int(((~isST[:-1]) & isST[1:]).sum()); raw_dn = int((isST[:-1] & (~isST[1:])).sum())
print(f"\n== TRANSITIONS == adjacent_traded_days dai_mao={adj_up} zhai_mao={adj_dn} "
      f"raw_grid dai_mao={raw_up} zhai_mao={raw_dn}")
# 按每只相邻成交日序列计转换 (戴帽/摘帽通常隔停牌, 相邻日历日口径会漏)
events = []  # (tag, sym, prev_traded_t, first_newstate_traded_t, flag_flip_t or None)
for j in range(N):
    ts = np.where(traded[:, j])[0]
    if len(ts) < 2: continue
    st = isST[ts, j]
    for a in range(1, len(ts)):
        if st[a] != st[a-1]:
            flip = next((t for t in range(ts[a-1]+1, ts[a]+1) if isST[t, j] == st[a]), None)
            events.append(("dai_mao" if st[a] else "zhai_mao", j, int(ts[a-1]), int(ts[a]), flip))
per_sym = Counter(j for _, j, *_ in events)
print(f"consecutive_traded_day_transitions={len(events)} "
      f"dai_mao={sum(e[0]=='dai_mao' for e in events)} zhai_mao={sum(e[0]=='zhai_mao' for e in events)} "
      f"syms_with_transition={len(per_sym)} syms_2plus={sum(v>=2 for v in per_sym.values())} "
      f"max_one_sym={max(per_sym.values()) if per_sym else 0}")
for tag in ("dai_mao", "zhai_mao"):
    ev = [e for e in events if e[0] == tag]
    gaps = Counter(e[3]-e[2] for e in ev)
    print(f"  {tag} n={len(ev)} by_month(first_newstate_traded)={dict(sorted(Counter(days[e[3]][5:7] for e in ev).items()))}")
    print(f"  {tag} by_year={dict(sorted(Counter(days[e[3]][:4] for e in ev).items()))} "
          f"traded_gap_days_hist={dict(sorted(gaps.items())[:8])} gap>10={sum(v for k,v in gaps.items() if k>10)}")
    # 标志翻转时点: 停牌期间先翻 vs 复牌成交日才翻
    print(f"  {tag} flag_flip_before_resume={sum(e[4] is not None and e[4]<e[3] for e in ev)} "
          f"flag_flip_on_resume_day={sum(e[4]==e[3] for e in ev)}")

# ---------- 4. 5%涨跌停行为校验 (PIT对齐的独立证据) ----------
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0
print("\n== LIMIT BEHAVIOUR |R|>5.5% share (ST 5% limit era check) ==")
for tag, lo, hi in [("2021-01-04..2026-07-03", "2021-01-04", "2026-07-03"),
                    ("2026-07-06..panel_end", "2026-07-06", days[-1])]:
    sel = np.array([lo <= x <= hi for x in days])
    for lab, sm in [("isST", isST), ("nonST", ~isST)]:
        m = traded & sm & sel[:, None] & main[None, :]
        m[:1] = False
        print(f"  {tag} {lab}: n={int(m.sum())} share_|R|>5.5%={float((np.abs(R[m])>0.055).mean()):.4f} "
              f"share_|R|>9.5%={float((np.abs(R[m])>0.095).mean()):.4f}")

# ---------- 5. 当前快照反事实漏斗 ----------
print("\n== SNAPSHOT COUNTERFACTUAL (traded & mainboard cells, full panel) ==")
base = traded & main[None, :]
pit_st = int((base & isST).sum()); pit_non = int((base & ~isST).sum())
print(f"funnel: traded_main_cells={int(base.sum())} PIT_ST(excluded)={pit_st} PIT_nonST(kept)={pit_non}")
def counterfactual(tag, snap):
    snap = np.asarray(snap, bool)
    wrong_excl = int((base & snap[None, :] & ~isST).sum())   # 快照ST但当时非ST: 误剔
    wrong_keep = int((base & ~snap[None, :] & isST).sum())   # 快照非ST但当时ST: 误纳
    print(f"  {tag}: snap_ST_syms={int(snap.sum())} wrong_exclude_cells={wrong_excl} "
          f"({wrong_excl/pit_non:.4f} of PIT-kept) wrong_keep_cells={wrong_keep} "
          f"({wrong_keep/pit_st:.4f} of PIT-ST) syms_wrong_excl={int(((base&snap[None,:]&~isST).any(0)).sum())} "
          f"syms_wrong_keep={int(((base&~snap[None,:]&isST).any(0)).sum())}")
counterfactual("lastday_isST_snapshot", isST[-1])
# meta.csv 现名含ST
meta_name = {}
with open(f"{W}/data/meta.csv", newline="") as f:
    for r in csv.DictReader(f):
        meta_name[r["code"].replace(".", "")] = r["name"]
snap_name = np.array(["ST" in meta_name.get(s, "") for s in syms])
print(f"  meta.csv rows={len(meta_name)} names_containing_ST={int(sum('ST' in v for v in meta_name.values()))} "
      f"panel_syms_matched={int(sum(s in meta_name for s in syms))}/{N}")
counterfactual("meta_current_name_ST", snap_name)
# 快照与末日isST一致性
print(f"  meta_name_ST vs lastday_isST syms_agree={int((snap_name==isST[-1]).sum())}/{N} "
      f"nameST_not_lastdayST={int((snap_name&~isST[-1]).sum())} lastdayST_not_nameST={int((~snap_name&isST[-1]).sum())}")

# ---------- 6. data-3y 2026-12-09起 isST 缺口 ----------
print("\n== DATA-3Y isST GAP ==")
path = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
rows = Counter(); empty = Counter(); vals = Counter()
with gzip.open(path, "rt", newline="") as f:
    rd = csv.DictReader(f)
    for r in rd:
        dt = r["date"][:10]
        if dt >= "2026-12-01":
            rows[dt] += 1
            if r["isST"] in ("", None): empty[dt] += 1
            else: vals[r["isST"]] += 1
for dt in sorted(rows):
    print(f"  {dt}: rows={rows[dt]} isST_empty={empty[dt]}")
print(f"  gap_from_2026-12-09: rows={sum(v for k,v in rows.items() if k>='2026-12-09')} "
      f"isST_empty={sum(v for k,v in empty.items() if k>='2026-12-09')} isST_values_dec={dict(vals)}")
print("\nformal_pass=0 (ST PIT alignment audit only; no frozen definition changed; no return rerun)")
