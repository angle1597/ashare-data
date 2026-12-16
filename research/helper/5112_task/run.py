#!/usr/bin/env python3
"""5112: 槽位逐年回撤峰谷与修复审计(续5107),只审计,formal_pass=0,不立规则。
沿5107口径/数据: 真实8槽链(cap_ent匹配空闲槽资金,各始0.125)、出场事件时点NAV
(在持槽按入场资金携带,无逐日MTM,持仓期内回撤低估);周等权(ISO入场周净收益均值
连乘,点位=该周周一)/B(周和/8连乘)为记账近似非真实组合,时点基准不同只并列。
扩展: 2021-2026逐年年内最大回撤(运行峰从年基线起,基线=上年末前末点,2021基线
=期初1.0)的峰日/谷日、峰谷日历天数与事件数(峰后至谷含谷的点位数)、谷后至年末
修复幅度(年末/谷-1)、年末距峰(年末/峰-1)、修复占比((年末-谷)/(峰-谷))、
年末前是否修复回峰(谷后年内首个>=峰值的点位日期,无则NONE;2026年末=11-30末点,
12月未核实)。断言对账5107逐年段累计/年内最大回撤(0.5%,槽位/周等权/B六年)。
可复跑: python3 run.py (台账默认5107同路径,可用LEDGER_62覆盖)"""
import csv, math, os, statistics as st
from collections import defaultdict
from datetime import date

LEDGER = os.environ.get("LEDGER_62", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv"))
rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed"]
openr = [r for r in rows if r["status"] != "closed"]
assert max(abs(float(r["net_r_05"]) - (float(r["gross_r"]) - 0.005)) for r in closed) < 1e-9
print(f"ledger={LEDGER}")
print(f"ledger rows={len(rows)} closed={len(closed)} open={len(openr)} "
      f"entry {min(r['entry_date'] for r in rows)}..{max(r['entry_date'] for r in rows)} "
      f"exit {min(r['exit_date'] for r in rows)}..{max(r['exit_date'] for r in rows)}")
for i, r in enumerate(rows):
    r["_idx"] = i; r["_gross"] = float(r["gross_r"]); r["_cap"] = float(r["cap_ent"])
    r["_net"] = r["_gross"] - 0.005
    iso = date.fromisoformat(r["entry_date"]).isocalendar(); r["_wk"] = (iso[0], iso[1])
    r["_year"] = r["entry_date"][:4]

def wk_mon(w): return date.fromisocalendar(w[0], w[1], 1)
def tstat(xs):
    return st.mean(xs)/(st.stdev(xs)/math.sqrt(len(xs))) if len(xs) > 1 and st.stdev(xs) > 0 else float("nan")

free = [(0.125, i) for i in range(8)]; chains = defaultdict(list); pending = []
maxerr = 0.0; unmatched = 0
for idx, r in enumerate(rows):
    still = []
    for ed, ca, slot in pending:
        (free.append((ca, slot)) if ed <= r["entry_date"] else still.append((ed, ca, slot)))
    pending = still
    j = min(range(len(free)), key=lambda k: abs(free[k][0]-r["_cap"]))
    err = abs(free[j][0]-r["_cap"]); maxerr = max(maxerr, err)
    if err > 1e-5: unmatched += 1
    slot = free.pop(j)[1]; r["_slot"] = slot; chains[slot].append(idx)
    if r["status"] == "closed":
        pending.append((r["exit_date"], r["_cap"]*(1+r["_gross"]-0.005), slot))
print(f"CHAINS lens={[len(chains[i]) for i in sorted(chains)]} max_match_err={maxerr:.2e} unmatched={unmatched}")

def slot_series(tc):
    cap = {i: 0.125 for i in range(8)}; exits = []
    for slot, idxs in chains.items():
        c = 0.125
        for idx in idxs:
            r = rows[idx]
            f = (r["_gross"]-tc) if r["status"] == "closed" else r["_gross"]
            c *= (1+f); exits.append((r["exit_date"], idx, c))
    exits.sort(key=lambda x: (x[0], x[1])); merged = []
    for d, idx, c in exits:
        cap[rows[idx]["_slot"]] = c
        if merged and merged[-1][0] == d: merged[-1] = (d, sum(cap.values()))
        else: merged.append((d, sum(cap.values())))
    return merged, sum(cap.values())

def weekly(cost=0.005):
    wk = defaultdict(list)
    for r in closed: wk[r["_wk"]].append(r["_gross"]-cost)
    out, nav, navB = [], 1.0, 1.0
    for w in sorted(wk):
        wr = st.mean(wk[w]); nav *= 1+wr; navB *= 1+sum(wk[w])/8
        out.append(dict(wk=w, ret=wr, nav=nav, navB=navB, n=len(wk[w]), tot=sum(wk[w]),
                        mon=wk_mon(w).isoformat()))
    return out

def seg_peak_trough(series, start, end_excl=None):
    """段[start,end_excl): 基线=start前末点(无则期初1.0,日期标*);年内最大回撤
    运行峰从基线起;峰谷间隔/修复按段内点位序列(含基线)计算。"""
    prior = [p for p in series if p[0] < start]
    base = prior[-1] if prior else (f"{int(start[:4])-1}-12-31*", 1.0)
    seg = [base] + [p for p in series if p[0] >= start and (end_excl is None or p[0] < end_excl)]
    peak_i, mdd, pair = 0, 0.0, (0, 0)
    for i, (d, v) in enumerate(seg):
        if v > seg[peak_i][1]: peak_i = i
        if v/seg[peak_i][1]-1 < mdd: mdd, pair = v/seg[peak_i][1]-1, (peak_i, i)
    pi, ti = pair; peak, trough, end = seg[pi], seg[ti], seg[-1]
    rec = next(((i, seg[i]) for i in range(ti+1, len(seg)) if seg[i][1] >= peak[1]), None)
    post_max = max(seg[ti:], key=lambda p: p[1])
    d = lambda s: date.fromisoformat(s.rstrip("*"))
    return dict(base=base, end=end, cum=end[1]/base[1]-1, mdd=mdd, peak=peak, trough=trough,
                npts=len(seg)-1, pt_days=(d(trough[0])-d(peak[0])).days, pt_events=ti-pi,
                trough_to_end_days=(d(end[0])-d(trough[0])).days,
                recover_to_end=end[1]/trough[1]-1, end_vs_peak=end[1]/peak[1]-1,
                recover_frac=(end[1]-trough[1])/(peak[1]-trough[1]) if peak[1] > trough[1] else float("nan"),
                recovered=rec is not None,
                rec_date=rec[1][0] if rec else "NONE",
                rec_days=(d(rec[1][0])-d(trough[0])).days if rec else -1,
                rec_events=(rec[0]-ti) if rec else -1,
                post_trough_max=post_max)

def fmt(label, s):
    return (f"{label}: base={s['base'][0]}({s['base'][1]:.6f}) end={s['end'][0]}({s['end'][1]:.6f}) "
            f"cum={s['cum']:+.6f} maxDD={s['mdd']:+.6f} peak={s['peak'][0]}({s['peak'][1]:.6f}) "
            f"trough={s['trough'][0]}({s['trough'][1]:.6f}) pt_days={s['pt_days']} pt_events={s['pt_events']} "
            f"trough_to_end_days={s['trough_to_end_days']} recover_to_end={s['recover_to_end']:+.6f} "
            f"end_vs_peak={s['end_vs_peak']:+.6f} recover_frac={s['recover_frac']:+.6f} "
            f"recovered_before_yearend={int(s['recovered'])} rec_date={s['rec_date']} "
            f"rec_days_from_trough={s['rec_days']} rec_events={s['rec_events']} "
            f"post_trough_max={s['post_trough_max'][0]}({s['post_trough_max'][1]:.6f}) npts={s['npts']}")

YEARS = list(range(2021, 2027))
series05, term05 = slot_series(0.005)
S05 = weekly(0.005)
wser05 = [(s["mon"], s["nav"]) for s in S05]; bser05 = [(s["mon"], s["navB"]) for s in S05]
print(f"\nTERMINAL slot@0.5%={term05:.6f} week_equal_final={S05[-1]['nav']:.6f} "
      f"B_final={S05[-1]['navB']:.6f} weeks={len(S05)} last_week_mon={S05[-1]['mon']}")

print("\n== yearly intra-year maxDD peak/trough/recovery @0.5%: slot vs week_equal vs B ==")
yres = {}
for y in YEARS:
    a, b = f"{y}-01-01", f"{y+1}-01-01"
    sl, we, bb = (seg_peak_trough(series05, a, b), seg_peak_trough(wser05, a, b),
                  seg_peak_trough(bser05, a, b))
    yres[y] = (sl, we, bb)
    print(fmt(f"YEAR{y} slot", sl)); print(fmt(f"YEAR{y} week_equal", we)); print(fmt(f"YEAR{y} B_sum/8", bb))
    rs = [r for r in closed if r["_year"] == str(y)]
    wk = defaultdict(list)
    for r in rs: wk[r["_wk"]].append(r["_net"])
    sw = [s for s in S05 if s["wk"][0] == y]
    print(f"YEAR{y} sample: entry_closed={len(rs)} entry_iso_weeks={len(wk)} "
          f"net_mean={st.mean([r['_net'] for r in rs]):+.6f} "
          f"week_equal_t={tstat([s['ret'] for s in sw]):+.4f} B_t={tstat([s['tot']/8 for s in sw]):+.4f} "
          f"week_neg={sum(s['ret']<0 for s in sw)}/{len(sw)}")

# ---- 断言对账5107逐年段累计/年内最大回撤 @0.5% (5107 output.txt YEAR行) ----
EXP5107 = {  # year: ((slot_cum,slot_mdd),(week_cum,week_mdd),(B_cum,B_mdd))
 2021: ((0.163734,-0.100015),(0.718208,-0.187148),(0.241045,-0.090906)),
 2022: ((0.138631,-0.119154),(-0.203700,-0.394693),(0.073201,-0.115087)),
 2023: ((0.039202,-0.164537),(-0.076119,-0.417717),(0.093036,-0.141293)),
 2024: ((0.181517,-0.226605),(-0.088365,-0.424405),(0.101019,-0.214253)),
 2025: ((0.577382,-0.120981),(3.910449,-0.146071),(0.956544,-0.077999)),
 2026: ((-0.155351,-0.303581),(-0.503467,-0.599344),(-0.150298,-0.237348)),
}
for y in YEARS:
    for k in range(3):
        assert abs(yres[y][k]["cum"]-EXP5107[y][k][0]) < 5e-7, (y, k, yres[y][k]["cum"])
        assert abs(yres[y][k]["mdd"]-EXP5107[y][k][1]) < 5e-7, (y, k, yres[y][k]["mdd"])
assert abs(term05 - 2.167654) < 5e-7, term05
print("\nASSERT5107 OK: yearly cum/maxDD slot/week_equal/B 2021-2026 @0.5% all match 5107; terminal=2.167654")
for lab, k in (("slot", 0), ("week_equal", 1), ("B_sum/8", 2)):
    rec = [y for y in YEARS if yres[y][k]["recovered"]]
    print(f"SUMMARY {lab}: recovered_before_yearend_years={rec} count={len(rec)}/6 "
          f"pt_days={[yres[y][k]['pt_days'] for y in YEARS]} "
          f"end_vs_peak={[round(yres[y][k]['end_vs_peak'],6) for y in YEARS]}")

print("\n== cost sensitivity: slot yearly maxDD peak/trough/recovery ==")
for tc in (0.0025, 0.005, 0.01):
    ser, term = slot_series(tc); S = weekly(tc)
    print(f"COST tc={tc:.4f} slot_terminal_incl_open_mark={term:.6f} "
          f"week_equal_final={S[-1]['nav']:.6f} B_final={S[-1]['navB']:.6f}")
    for y in YEARS:
        s = seg_peak_trough(ser, f"{y}-01-01", f"{y+1}-01-01")
        print(f"COSTYEAR tc={tc:.4f} Y{y} slot_cum={s['cum']:+.6f} slot_maxDD={s['mdd']:+.6f} "
              f"peak={s['peak'][0]} trough={s['trough'][0]} pt_days={s['pt_days']} "
              f"recover_to_end={s['recover_to_end']:+.6f} end_vs_peak={s['end_vs_peak']:+.6f} "
              f"recovered={int(s['recovered'])} rec_date={s['rec_date']}")

print("\n== segments 2021-23 / 2024-26 and full-period @0.5% ==")
for lab, a, b in (("SEG2021-23", "2021-01-01", "2024-01-01"), ("SEG2024-26", "2024-01-01", None),
                  ("FULL", "2021-01-01", None)):
    print(fmt(f"{lab} slot", seg_peak_trough(series05, a, b)))
    print(fmt(f"{lab} week_equal", seg_peak_trough(wser05, a, b)))
    print(fmt(f"{lab} B_sum/8", seg_peak_trough(bser05, a, b)))
allw = [s["ret"] for s in S05]
print(f"WEEKALL week_equal: weeks={len(allw)} ret_mean={st.mean(allw):+.6f} t={tstat(allw):+.4f} "
      f"neg={sum(x<0 for x in allw)}/{len(allw)}")
print("\nNOTE slot NAV=event-time true 8-slot chains(cap_ent matched); no daily MTM, intra-holding "
      "drawdown understated, peak/trough are event dates not daily extremes; week_equal/B accounting "
      "approximations, timing bases differ (exit date vs entry-week Monday), pt_events not comparable across calibers")
print("NOTE 2021 partial (first entry 2021-03-31, baseline=initial 1.0); 2026 ends 2026-11-30, Dec not verified; "
      "recovered_before_yearend for 2026 means by 2026-11-30; open 3 marked gross, no exit cost")
print("NOTE single seed0; 30-seed distribution, control group rerun and rolling OOS not verified in this item")
print("formal_pass=0")
