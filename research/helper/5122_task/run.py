#!/usr/bin/env python3
"""5122: 2026集中深跌三段逐笔构成审计(续5117),只审计,formal_pass=0,不立规则不扫阈值。
对象=5117的2026峰2026-02-24->谷2026-11-03峰谷期内最差3段(锚点段,0.5%成本):
  3月段 m02end->m03end (2026-02-28,2026-03-31] 段收益-8.41% 出场15笔
  6月段 m05end->m06end (2026-05-31,2026-06-30] 段收益-12.40% 出场10笔
  10月段 m09end->m10end (2026-09-30,2026-10-31] 段收益-7.34% 出场9笔
三段占2026峰谷期毛下跌对数72.51%(5117)。本项逐笔列三段出场并算单笔尾部份额。
沿5117口径/数据: 62台账seed0,真实8槽链(cap_ent匹配空闲槽资金,各始0.125)、
出场事件时点NAV(在持槽按入场资金携带,无逐日MTM)。
尾部份额双口径,定义写清:
  A 未加权: 每笔净收益 net=gross-0.005;净和=sum(net);负贡献和=sum(net|net<0);
    最差k笔=net最小的k笔;share_neg=最差k笔net和/负贡献和(同号,正值);
    share_net=|最差k笔net和|/|净和|(净和为负时>share_neg,因正笔抵消);
    残余=剔除最差k笔后的净和/均值/胜率。
  B 资金加权(NAV贡献): 每笔贡献 contrib=cap_ent*net(cap_ent=入场槽位资金,
    以初始NAV=1计);段内sum(contrib)=段NAV变化(脚本断言对账,因入场不改变
    槽位携带资金、出场才更新);最差k笔按contrib最小排序(与A排序可不同);
    share_neg_w=最差k笔contrib和/负contrib和;残余contrib同理。
胜率=net>0笔数/总笔数(net=0记既非胜非负,本三段无此情形亦照此定义)。
可复跑: cd 本目录 && python3 run.py > output.txt (台账默认5117同路径,可用LEDGER_62覆盖)"""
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
    r["_net"] = r["_gross"] - 0.005; r["_contrib"] = r["_cap"] * r["_net"]
    iso = date.fromisoformat(r["entry_date"]).isocalendar(); r["_wk"] = (iso[0], iso[1])
    r["_year"] = r["entry_date"][:4]

def wk_mon(w): return date.fromisocalendar(w[0], w[1], 1)
def tstat(xs):
    return st.mean(xs)/(st.stdev(xs)/math.sqrt(len(xs))) if len(xs) > 1 and st.stdev(xs) > 0 else float("nan")

# ---- 真实8槽链重构(同5117) ----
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
        out.append(dict(wk=w, ret=wr, nav=nav, navB=navB, n=len(wk[w]),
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
    d = lambda s: date.fromisoformat(s.rstrip("*"))
    return dict(base=base, end=end, cum=end[1]/base[1]-1, mdd=mdd, peak=peak, trough=trough,
                pt_days=(d(trough[0])-d(peak[0])).days, pt_events=ti-pi,
                recover_to_end=end[1]/trough[1]-1, end_vs_peak=end[1]/peak[1]-1,
                recover_frac=(end[1]-trough[1])/(peak[1]-trough[1]) if peak[1] > trough[1] else float("nan"))

def nav_at(series, d):
    return [p for p in series if p[0] <= d][-1]

series05, term05 = slot_series(0.005)
S05 = weekly(0.005)
print(f"\nTERMINAL slot@0.5%={term05:.6f} week_equal_final={S05[-1]['nav']:.6f} "
      f"B_final={S05[-1]['navB']:.6f} weeks={len(S05)} last_week_mon={S05[-1]['mon']}")

# ---- 三段定义与5117对账断言 ----
# (标签, 段首日(不含), 段末日(含), 5117段收益, 出场笔数, 出场净均值, 负笔数, 段首NAV, 段末NAV)
SEGS = [("2026-03seg", "2026-02-28", "2026-03-31", -0.084109, 15, -0.048904, 13, 3.091451, 2.831432),
        ("2026-06seg", "2026-05-31", "2026-06-30", -0.123999, 10, -0.075997, 9, 2.730680, 2.392078),
        ("2026-10seg", "2026-09-30", "2026-10-31", -0.073376, 9, -0.048926, 6, 2.361715, 2.188422)]
s26 = seg_peak_trough(series05, "2026-01-01", "2027-01-01")
assert s26["peak"][0] == "2026-02-24" and abs(s26["peak"][1]-3.093551) < 5e-7
assert s26["trough"][0] == "2026-11-03" and abs(s26["trough"][1]-2.154407) < 5e-7
assert abs(s26["mdd"]-(-0.303581)) < 5e-7 and s26["pt_days"] == 252 and s26["pt_events"] == 71
assert abs(term05 - 2.167654) < 5e-7
seg_exits = {}
for lab, d0, d1, exp_ret, exp_n, exp_mean, exp_neg, exp_v0, exp_v1 in SEGS:
    v0, v1 = nav_at(series05, d0)[1], nav_at(series05, d1)[1]
    ex = [r for r in closed if d0 < r["exit_date"] <= d1]
    seg_exits[lab] = ex
    assert abs(v1/v0-1-exp_ret) < 5e-7, (lab, v1/v0-1)
    assert abs(v0-exp_v0) < 5e-7 and abs(v1-exp_v1) < 5e-7, lab
    assert len(ex) == exp_n, (lab, len(ex))
    assert abs(st.mean([r["_net"] for r in ex])-exp_mean) < 5e-7, lab
    assert sum(r["_net"] < 0 for r in ex) == exp_neg, lab
    # 资金加权贡献和 = 段NAV变化(入场不改变携带资金)
    assert abs(sum(r["_contrib"] for r in ex)-(v1-v0)) < 1e-6, (lab, sum(r["_contrib"] for r in ex), v1-v0)
# 三段占毛下跌对数72.51%: 5117 gross_down_log=-0.408824, worst3_share=0.725136
log3 = sum(math.log(nav_at(series05, d1)[1]/nav_at(series05, d0)[1]) for _, d0, d1, *_ in SEGS)
assert abs(log3/(-0.408824)-0.725136) < 2e-6, log3/(-0.408824)
print("ASSERT5117 OK: 2026 peak/trough/maxDD/pt_days/pt_events/terminal match 5117; "
      "three segs ret/nav/exits/exit_net_mean/exit_neg match 5117 MONTH rows; "
      f"three-seg logret={log3:+.6f} share_of_gross_down_log(-0.408824)={log3/(-0.408824):.6f}; "
      "sum(cap_ent*net)=seg NAV delta each seg")

def audit(lab, ex):
    """逐笔清单(按出场日)+A未加权/B资金加权尾部份额+胜率+剔最差残余。"""
    ex_sorted = sorted(ex, key=lambda r: (r["exit_date"], r["_idx"]))
    rank_net = {r["_idx"]: i+1 for i, r in enumerate(sorted(ex, key=lambda r: r["_net"]))}
    rank_w = {r["_idx"]: i+1 for i, r in enumerate(sorted(ex, key=lambda r: r["_contrib"]))}
    nets = [r["_net"] for r in ex]; contribs = [r["_contrib"] for r in ex]
    n = len(ex); win = sum(x > 0 for x in nets); neg = sum(x < 0 for x in nets)
    net_sum, neg_sum, pos_sum = sum(nets), sum(x for x in nets if x < 0), sum(x for x in nets if x > 0)
    w_sum = sum(contribs); w_neg = sum(x for x in contribs if x < 0); w_pos = sum(x for x in contribs if x > 0)
    print(f"\n== {lab} exits={n} win={win}/{n} win_rate={win/n:.6f} neg={neg}/{n} "
          f"net_mean={st.mean(nets):+.6f} net_median={st.median(nets):+.6f} "
          f"net_min={min(nets):+.6f} net_max={max(nets):+.6f} "
          f"net_sum={net_sum:+.6f} neg_sum={neg_sum:+.6f} pos_sum={pos_sum:+.6f} "
          f"contrib_sum={w_sum:+.6f} contrib_neg_sum={w_neg:+.6f} contrib_pos_sum={w_pos:+.6f} ==")
    for r in ex_sorted:
        print(f"TRADE {lab} seq={r['seq']} code={r['code']} entry={r['entry_date']} exit={r['exit_date']} "
              f"hold_days={r['hold_days']} defer_days={r['defer_days']} gross={r['_gross']:+.6f} "
              f"net05={r['_net']:+.6f} cap_ent={r['_cap']:.8f} contrib={r['_contrib']:+.6f} "
              f"rank_worst_net={rank_net[r['_idx']]} rank_worst_contrib={rank_w[r['_idx']]}")
    for basis, key, tot, negtot in (("A_net", "_net", net_sum, neg_sum),
                                    ("B_contrib", "_contrib", w_sum, w_neg)):
        worst = sorted(ex, key=lambda r: r[key])
        for k in (1, 3, 5):
            wk = worst[:k]; wsum = sum(r[key] for r in wk)
            rest = worst[k:]
            rest_nets = [r["_net"] for r in rest]
            print(f"TAIL {lab} {basis} worst{k}: codes={[r['code'] for r in wk]} "
                  f"sum={wsum:+.6f} share_of_neg={wsum/negtot:.6f} "
                  f"share_of_abs_net_sum={abs(wsum)/abs(tot):.6f} "
                  f"residual_n={len(rest)} residual_sum={tot-wsum:+.6f} "
                  f"residual_net_mean={(st.mean(rest_nets) if rest_nets else float('nan')):+.6f} "
                  f"residual_win={sum(x>0 for x in rest_nets)}/{len(rest)} "
                  f"residual_win_rate={(sum(x>0 for x in rest_nets)/len(rest) if rest else float('nan')):.6f}")
    return ex

all_ex = []
for lab, d0, d1, *_ in SEGS:
    v0, v1 = nav_at(series05, d0)[1], nav_at(series05, d1)[1]
    print(f"\nSEG {lab} ({d0},{d1}] nav {v0:.6f}->{v1:.6f} ret={v1/v0-1:+.6f} "
          f"logret={math.log(v1/v0):+.6f} nav_delta={v1-v0:+.6f}")
    audit(lab, seg_exits[lab])
    all_ex += seg_exits[lab]

print(f"\nSEG COMBINED three segs exits={len(all_ex)} "
      f"nav_delta_sum={sum(r['_contrib'] for r in all_ex):+.6f} "
      f"(note: three non-contiguous segs, nav_delta_sum is sum of three seg deltas, "
      f"not a contiguous-period NAV change)")
audit("COMBINED", all_ex)

# ---- P2对照量: 成本三档 / 两段 / 周t / 样本(同5117口径) ----
print("\n== cost sensitivity (P2): slot terminal, 2026 peak/trough, three-seg ret at each cost ==")
for tc in (0.0025, 0.005, 0.01):
    ser, term = slot_series(tc); S = weekly(tc)
    s = seg_peak_trough(ser, "2026-01-01", "2027-01-01")
    seg_rets = " ".join(f"{lab}_ret={nav_at(ser, d1)[1]/nav_at(ser, d0)[1]-1:+.6f}"
                         for lab, d0, d1, *_ in SEGS)
    seg_means = " ".join(f"{lab}_exit_net_mean={st.mean([r['_gross']-tc for r in seg_exits[lab]]):+.6f}"
                          for lab, *_ in [(s_[0],) for s_ in SEGS])
    print(f"COST tc={tc:.4f} slot_terminal_incl_open_mark={term:.6f} "
          f"week_equal_final={S[-1]['nav']:.6f} B_final={S[-1]['navB']:.6f} "
          f"Y2026 slot_cum={s['cum']:+.6f} slot_maxDD={s['mdd']:+.6f} peak={s['peak'][0]} "
          f"trough={s['trough'][0]} pt_days={s['pt_days']} end_vs_peak={s['end_vs_peak']:+.6f} "
          f"{seg_rets} {seg_means}")

print("\n== segments 2021-23 / 2024-26 and full-period slot @0.5% (P2) ==")
for lab, a, b in (("SEG2021-23", "2021-01-01", "2024-01-01"), ("SEG2024-26", "2024-01-01", None),
                  ("FULL", "2021-01-01", None)):
    s = seg_peak_trough(series05, a, b)
    print(f"{lab} slot: base={s['base'][0]}({s['base'][1]:.6f}) end={s['end'][0]}({s['end'][1]:.6f}) "
          f"cum={s['cum']:+.6f} maxDD={s['mdd']:+.6f} peak={s['peak'][0]} trough={s['trough'][0]} "
          f"pt_days={s['pt_days']} end_vs_peak={s['end_vs_peak']:+.6f}")
rs26 = [r for r in closed if r["_year"] == "2026"]
sw26 = [x for x in S05 if x["wk"][0] == 2026]
print(f"SAMPLE 2026: entry_closed={len(rs26)} entry_iso_weeks={len(set(r['_wk'] for r in rs26))} "
      f"week_equal_t={tstat([x['ret'] for x in sw26]):+.4f} week_neg={sum(x['ret']<0 for x in sw26)}/{len(sw26)}")
allw = [x["ret"] for x in S05]
print(f"WEEKALL week_equal: weeks={len(allw)} ret_mean={st.mean(allw):+.6f} t={tstat(allw):+.4f} "
      f"neg={sum(x<0 for x in allw)}/{len(allw)}")
print(f"PEAKTROUGH2026 peak={s26['peak'][0]}({s26['peak'][1]:.6f}) trough={s26['trough'][0]}"
      f"({s26['trough'][1]:.6f}) maxDD={s26['mdd']:+.6f} pt_days={s26['pt_days']} "
      f"pt_events={s26['pt_events']} end={s26['end'][0]}({s26['end'][1]:.6f}) "
      f"recover_to_end={s26['recover_to_end']:+.6f} end_vs_peak={s26['end_vs_peak']:+.6f} "
      f"recover_frac={s26['recover_frac']:+.6f}")

print("\nNOTE tail share A=unweighted net_r ranking, share_of_neg=worst-k net sum / sum of negative nets; "
      "B=capital-weighted contrib=cap_ent*net ranking, sum(contrib)=seg NAV delta (asserted); "
      "residual removes worst-k then recomputes sum/mean/win-rate, descriptive only, no rule implied")
print("NOTE slot NAV=event-time true 8-slot chains(cap_ent matched); no daily MTM, intra-holding "
      "drawdown understated; three segs are month-end anchored segs from 5117, exits by exit_date in (d0,d1]")
print("NOTE 2026 ends 2026-11-30, Dec not verified; open 3 marked gross, none exits in three segs; "
      "single seed0; 30-seed distribution, control group rerun and rolling OOS not verified in this item")
print("formal_pass=0")
