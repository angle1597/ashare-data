#!/usr/bin/env python3
"""5117: 2023 vs 2026长拖回撤构成对比审计(续5112),只审计,formal_pass=0,不立规则。
沿5112口径/数据: 62台账seed0,真实8槽链(cap_ent匹配空闲槽资金,各始0.125)、
出场事件时点NAV(在持槽按入场资金携带,无逐日MTM,持仓期内回撤低估);
周等权/B仅P2对照。对象=5112两年未修复长拖: 2023峰2023-02-15->谷2023-10-23、
2026峰2026-02-24->谷2026-11-03(0.5%成本,脚本内断言对账5112)。
逐月构成: 锚点序列=峰点 -> 峰后各日历月末(取<=月末最后事件NAV) -> 谷点 ->
谷后各月末 -> 年末点(2023-12-27/2026-11-30);相邻锚点为一段(首段峰->峰月末、
谷段上月末->谷日为残月段,余为整月段),段收益连乘=谷/峰或年末/谷(对数可加)。
每段: 段收益、段末NAV、段末距峰、出场笔数(closed且exit_date在(段首日,段末日],
未平仓标记单列)、出场净收益均值/负笔占比(0.5%成本,仅描述,槽位资金权重不同
故段NAV变化!=出场净收益简单平均)。
修复失败月(谷后段): 段末仍<峰(未修复)且(段收益<=0记stall,或段末未创谷后
新高记no_new_high);峰谷期内段收益>0但段末<峰记反弹未修复月。
可复跑: python3 run.py (台账默认5112同路径,可用LEDGER_62覆盖)"""
import csv, math, os, statistics as st
from calendar import monthrange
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
    prior = [p for p in series if p[0] < start]
    base = prior[-1] if prior else (f"{int(start[:4])-1}-12-31*", 1.0)
    seg = [base] + [p for p in series if p[0] >= start and (end_excl is None or p[0] < end_excl)]
    peak_i, mdd, pair = 0, 0.0, (0, 0)
    for i, (d, v) in enumerate(seg):
        if v > seg[peak_i][1]: peak_i = i
        if v/seg[peak_i][1]-1 < mdd: mdd, pair = v/seg[peak_i][1]-1, (peak_i, i)
    pi, ti = pair; peak, trough, end = seg[pi], seg[ti], seg[-1]
    rec = next(((i, seg[i]) for i in range(ti+1, len(seg)) if seg[i][1] >= peak[1]), None)
    d = lambda s: date.fromisoformat(s.rstrip("*"))
    return dict(base=base, end=end, cum=end[1]/base[1]-1, mdd=mdd, peak=peak, trough=trough,
                pt_days=(d(trough[0])-d(peak[0])).days, pt_events=ti-pi,
                trough_to_end_days=(d(end[0])-d(trough[0])).days,
                recover_to_end=end[1]/trough[1]-1, end_vs_peak=end[1]/peak[1]-1,
                recover_frac=(end[1]-trough[1])/(peak[1]-trough[1]) if peak[1] > trough[1] else float("nan"),
                recovered=rec is not None, rec_date=rec[1][0] if rec else "NONE",
                post_trough_max=max(seg[ti:], key=lambda p: p[1]))

series05, term05 = slot_series(0.005)
S05 = weekly(0.005)
wser05 = [(s["mon"], s["nav"]) for s in S05]; bser05 = [(s["mon"], s["navB"]) for s in S05]
print(f"\nTERMINAL slot@0.5%={term05:.6f} week_equal_final={S05[-1]['nav']:.6f} "
      f"B_final={S05[-1]['navB']:.6f} weeks={len(S05)} last_week_mon={S05[-1]['mon']}")

# ---- 断言对账5112: 2023/2026槽位峰谷/回撤/修复 + 终值 ----
EXP5112 = {2023: ("2023-02-15", 1.539913, "2023-10-23", 1.286541, -0.164537, 250, 78,
                  "2023-12-27", 1.377009, 0.070318, -0.105788),
           2026: ("2026-02-24", 3.093551, "2026-11-03", 2.154407, -0.303581, 252, 71,
                  "2026-11-30", 2.167654, 0.006149, -0.299299)}
yres = {}
for y in (2023, 2026):
    s = seg_peak_trough(series05, f"{y}-01-01", f"{y+1}-01-01"); yres[y] = s
    e = EXP5112[y]
    assert s["peak"][0] == e[0] and abs(s["peak"][1]-e[1]) < 5e-7, (y, s["peak"])
    assert s["trough"][0] == e[2] and abs(s["trough"][1]-e[3]) < 5e-7, (y, s["trough"])
    assert abs(s["mdd"]-e[4]) < 5e-7 and s["pt_days"] == e[5] and s["pt_events"] == e[6], y
    assert s["end"][0] == e[7] and abs(s["end"][1]-e[8]) < 5e-7, (y, s["end"])
    assert abs(s["recover_to_end"]-e[9]) < 5e-7 and abs(s["end_vs_peak"]-e[10]) < 5e-7, y
    assert not s["recovered"], y
assert abs(term05 - 2.167654) < 5e-7, term05
print("ASSERT5112 OK: 2023/2026 slot peak/trough/maxDD/pt_days/pt_events/end/recovery match 5112; terminal=2.167654")

def month_ends_between(d0, d1):
    """(d0,d1)内日历月末日期(iso),不含两端。"""
    out, y, m = [], int(d0[:4]), int(d0[5:7])
    while True:
        me = date(y, m, monthrange(y, m)[1]).isoformat()
        if me >= d1: break
        if me > d0: out.append(me)
        m += 1
        if m > 12: y, m = y+1, 1
    return out

def nav_at(series, d):
    """<=d最后事件NAV(日期,值)。"""
    cand = [p for p in series if p[0] <= d]
    return cand[-1]

def monthly(year, series):
    s = seg_peak_trough(series, f"{year}-01-01", f"{year+1}-01-01")
    peak, trough, end = s["peak"], s["trough"], s["end"]
    anchors = [("peak", peak)]
    for me in month_ends_between(peak[0], trough[0]):
        p = nav_at(series, me); anchors.append((f"m{me[5:7]}end", (me, p[1])))
    anchors.append(("trough", trough))
    for me in month_ends_between(trough[0], end[0]):
        p = nav_at(series, me); anchors.append((f"m{me[5:7]}end", (me, p[1])))
    if anchors[-1][1][0] != end[0]:
        anchors.append(("yearend", end))
    segs = []
    post_max = trough[1]
    for k in range(1, len(anchors)):
        (lab0, (d0, v0)), (lab1, (d1, v1)) = anchors[k-1], anchors[k]
        phase = "peak_trough" if d1 <= trough[0] else "post_trough"
        ex = [r for r in closed if d0 < r["exit_date"] <= d1]
        op = [r for r in openr if d0 < r["exit_date"] <= d1]
        seg = dict(lab=f"{lab0}->{lab1}", d0=d0, d1=d1, v0=v0, v1=v1, ret=v1/v0-1,
                   logret=math.log(v1/v0), vs_peak=v1/peak[1]-1, phase=phase,
                   n_exit=len(ex), n_open=len(op),
                   exit_net_mean=st.mean([r["_net"] for r in ex]) if ex else float("nan"),
                   exit_neg=sum(r["_net"] < 0 for r in ex))
        if phase == "post_trough":
            seg["stall"] = int(seg["ret"] <= 0)
            seg["no_new_high"] = int(v1 <= post_max)
            post_max = max(post_max, v1)
        else:
            seg["rebound_unrepaired"] = int(seg["ret"] > 0 and v1 < peak[1])
        segs.append(seg)
    return s, segs

for y in (2023, 2026):
    s, segs = monthly(y, series05)
    print(f"\n== {y} peak={s['peak'][0]}({s['peak'][1]:.6f}) trough={s['trough'][0]}({s['trough'][1]:.6f}) "
          f"maxDD={s['mdd']:+.6f} pt_days={s['pt_days']} pt_events={s['pt_events']} "
          f"end={s['end'][0]}({s['end'][1]:.6f}) recover_to_end={s['recover_to_end']:+.6f} "
          f"end_vs_peak={s['end_vs_peak']:+.6f} recover_frac={s['recover_frac']:+.6f} recovered=0 "
          f"post_trough_max={s['post_trough_max'][0]}({s['post_trough_max'][1]:.6f}) ==")
    for g in segs:
        extra = (f"stall={g['stall']} no_new_high={g['no_new_high']}" if g["phase"] == "post_trough"
                 else f"rebound_unrepaired={g['rebound_unrepaired']}")
        print(f"MONTH {y} {g['phase']} {g['lab']} {g['d0']}..{g['d1']} nav {g['v0']:.6f}->{g['v1']:.6f} "
              f"ret={g['ret']:+.6f} logret={g['logret']:+.6f} vs_peak={g['vs_peak']:+.6f} "
              f"exits={g['n_exit']} open_marked={g['n_open']} exit_net_mean={g['exit_net_mean']:+.6f} "
              f"exit_neg={g['exit_neg']}/{g['n_exit']} {extra}")
    for phase in ("peak_trough", "post_trough"):
        gs = [g for g in segs if g["phase"] == phase]
        down = [g for g in gs if g["ret"] < 0]; up = [g for g in gs if g["ret"] > 0]
        gross_down_log = sum(g["logret"] for g in down); gross_up_log = sum(g["logret"] for g in up)
        net_log = sum(g["logret"] for g in gs)
        worst = sorted(gs, key=lambda g: g["logret"])[:3]
        ex = [r for r in closed if (s["peak"][0] < r["exit_date"] <= s["trough"][0] if phase == "peak_trough"
                                     else s["trough"][0] < r["exit_date"] <= s["end"][0])]
        print(f"COMPOSE {y} {phase}: segs={len(gs)} down={len(down)} up={len(up)} "
              f"net_ret={math.exp(net_log)-1:+.6f} net_log={net_log:+.6f} gross_down_log={gross_down_log:+.6f} "
              f"gross_up_log={gross_up_log:+.6f} "
              f"worst3={[ (g['lab'], round(g['ret'],6)) for g in worst]} "
              f"worst3_share_of_gross_down_log={(sum(g['logret'] for g in worst if g['logret']<0)/gross_down_log if gross_down_log else float('nan')):.6f} "
              f"exits={len(ex)} exit_net_mean={(st.mean([r['_net'] for r in ex]) if ex else float('nan')):+.6f} "
              f"exit_neg={sum(r['_net']<0 for r in ex)}/{len(ex)}")
    pt = [g for g in segs if g["phase"] == "peak_trough"]
    post = [g for g in segs if g["phase"] == "post_trough"]
    print(f"REPAIRFAIL {y}: peak_trough_rebound_unrepaired_months={[g['lab'] for g in pt if g['rebound_unrepaired']]} "
          f"post_trough_segs={len(post)} stall_months={[g['lab'] for g in post if g['stall']]} "
          f"no_new_high_months={[g['lab'] for g in post if g['no_new_high']]} "
          f"all_post_below_peak={int(all(g['v1'] < s['peak'][1] for g in post))}")
    rs = [r for r in closed if r["_year"] == str(y)]
    sw = [x for x in S05 if x["wk"][0] == y]
    print(f"SAMPLE {y}: entry_closed={len(rs)} entry_iso_weeks={len(set(r['_wk'] for r in rs))} "
          f"week_equal_t={tstat([x['ret'] for x in sw]):+.4f} week_neg={sum(x['ret']<0 for x in sw)}/{len(sw)}")

print("\n== cost sensitivity: 2023/2026 slot peak/trough + monthly down-seg count ==")
for tc in (0.0025, 0.005, 0.01):
    ser, term = slot_series(tc); S = weekly(tc)
    print(f"COST tc={tc:.4f} slot_terminal_incl_open_mark={term:.6f} "
          f"week_equal_final={S[-1]['nav']:.6f} B_final={S[-1]['navB']:.6f}")
    for y in (2023, 2026):
        s, segs = monthly(y, ser)
        pt = [g for g in segs if g["phase"] == "peak_trough"]
        post = [g for g in segs if g["phase"] == "post_trough"]
        print(f"COSTYEAR tc={tc:.4f} Y{y} slot_cum={s['cum']:+.6f} slot_maxDD={s['mdd']:+.6f} "
              f"peak={s['peak'][0]} trough={s['trough'][0]} pt_days={s['pt_days']} "
              f"recover_to_end={s['recover_to_end']:+.6f} end_vs_peak={s['end_vs_peak']:+.6f} "
              f"recovered={int(s['recovered'])} pt_down_segs={sum(g['ret']<0 for g in pt)}/{len(pt)} "
              f"post_stall_segs={sum(g['stall'] for g in post)}/{len(post)}")

print("\n== segments 2021-23 / 2024-26 and full-period slot @0.5% (P2) ==")
for lab, a, b in (("SEG2021-23", "2021-01-01", "2024-01-01"), ("SEG2024-26", "2024-01-01", None),
                  ("FULL", "2021-01-01", None)):
    s = seg_peak_trough(series05, a, b)
    print(f"{lab} slot: base={s['base'][0]}({s['base'][1]:.6f}) end={s['end'][0]}({s['end'][1]:.6f}) "
          f"cum={s['cum']:+.6f} maxDD={s['mdd']:+.6f} peak={s['peak'][0]} trough={s['trough'][0]} "
          f"pt_days={s['pt_days']} end_vs_peak={s['end_vs_peak']:+.6f} recovered={int(s['recovered'])}")
allw = [x["ret"] for x in S05]
print(f"WEEKALL week_equal: weeks={len(allw)} ret_mean={st.mean(allw):+.6f} t={tstat(allw):+.4f} "
      f"neg={sum(x<0 for x in allw)}/{len(allw)}")
print("\nNOTE slot NAV=event-time true 8-slot chains(cap_ent matched); no daily MTM, intra-holding "
      "drawdown understated, peak/trough/month-end NAV are event dates not daily extremes; "
      "monthly segs anchored peak->month-ends->trough->month-ends->yearend, first/trough segs partial months")
print("NOTE 2026 ends 2026-11-30, Dec not verified, repair judged by 2026-11-30; open 3 marked gross, "
      "no exit cost, counted separately not in exits; exit_net_mean unweighted by slot capital, descriptive only")
print("NOTE single seed0; 30-seed distribution, control group rerun and rolling OOS not verified in this item")
print("formal_pass=0")
