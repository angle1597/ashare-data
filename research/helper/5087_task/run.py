#!/usr/bin/env python3
"""5087: 62的2026段次大回撤-59.93%未修复构成审计(续5082),只审计。
口径沿5082: 台账 helper-20261216-1317/5062_task/ledger_62_seed0.csv 已平仓笔;
周等权净值: 按entry_date的ISO周分组,周收益=该周入场笔(gross_r-cost)等权均值,
净值自1按有入场周连乘(无入场周不计)。主口径cost=0.5%,对照0.25%/1%。
次大回撤段=2026W06峰值周(不含)至2026W47谷底周(含)的入场笔/周(5082定位,
本脚本用episodes复核其为第二大)。逐月: 笔数/净均按入场月(entry_date的YYYY-MM);
周收益连乘贡献按周一所在月归组(月因子=该月各周(1+周收益)连乘,log贡献=
sum log(1+周收益),占比=月log/段log;月因子连乘=谷/峰,脚本断言)。
警告: 周指数是"每笔10日持有收益的周均连乘",非8槽真实组合周收益(持仓重叠、
未按槽位缩放),深度/修复涨幅均为描述性指数口径,不可与5017真实组合回撤直接比。
formal_pass=0。
"""
import csv, math, os, statistics as st
from collections import defaultdict, Counter
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.normpath(os.path.join(
    HERE, "..", "..", "helper-20261216-1317", "5062_task", "ledger_62_seed0.csv"))
rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed"]
assert max(abs(float(r["net_r_05"]) - (float(r["gross_r"]) - 0.005)) for r in closed) < 1e-9
print(f"ledger={LEDGER}")
print(f"ledger rows={len(rows)} closed={len(closed)} open_excluded={len(rows)-len(closed)}")
for r in closed:
    r["_gross"] = float(r["gross_r"]); r["_net"] = float(r["net_r_05"])
    iso = date.fromisoformat(r["entry_date"]).isocalendar(); r["_wk"] = (iso[0], iso[1])
    iso2 = date.fromisoformat(r["exit_date"]).isocalendar(); r["_xwk"] = (iso2[0], iso2[1])
    r["_month"] = r["entry_date"][:7]

def weekly(key="_wk", cost=0.005):
    wk = defaultdict(list)
    for r in closed: wk[r[key]].append(r["_gross"] - cost)
    out, nav = [], 1.0
    for w in sorted(wk):
        wr = st.mean(wk[w]); nav *= 1 + wr
        out.append(dict(wk=w, ret=wr, nav=nav, n=len(wk[w])))
    return out

def episodes(series):
    eps, peak, pk, trough, tnav = [], 1.0, None, None, None
    for i, s in enumerate(series):
        if s["nav"] >= peak:
            if pk is not None and trough is not None and trough > pk:
                eps.append((tnav/peak-1, pk, trough, i))
            peak, pk, trough, tnav = s["nav"], i, i, s["nav"]
        elif s["nav"] < tnav:
            trough, tnav = i, s["nav"]
    if pk is not None and trough is not None and trough > pk:
        eps.append((tnav/peak-1, pk, trough, None))
    return sorted(eps)

def wk_mon(w): return date.fromisocalendar(w[0], w[1], 1)
def wk_sun(w): return date.fromisocalendar(w[0], w[1], 7)

S = weekly()
eps = episodes(S)
print(f"\n== weekly NAV entry-week net0.5%: weeks={len(S)} final={S[-1]['nav']:.6f} "
      f"last_wk={S[-1]['wk']} ({wk_mon(S[-1]['wk'])}..{wk_sun(S[-1]['wk'])}) "
      f"last_entry={max(r['entry_date'] for r in closed)}")
print("top5 episodes (depth, peak_wk, trough_wk, recovery_wk, entry_wks):")
for e in eps[:5]:
    print(f"  {e[0]:+.6f} {S[e[1]]['wk']} -> {S[e[2]]['wk']} "
          f"rec={S[e[3]]['wk'] if e[3] is not None else 'none'} dur={e[2]-e[1]}")
# 次大回撤 = 第二大 episode, 应为 2026W06->W47 未修复
depth, pki, tri, rec = eps[1]
peak_wk, trough_wk = S[pki]["wk"], S[tri]["wk"]
assert peak_wk == (2026, 6) and trough_wk == (2026, 47) and rec is None, (peak_wk, trough_wk, rec)
peak_nav, trough_nav = S[pki]["nav"], S[tri]["nav"]
end_nav, end_wk = S[-1]["nav"], S[-1]["wk"]
print(f"\n== 2026 segment (0.5%): peak_wk={peak_wk} ({wk_mon(peak_wk)}..{wk_sun(peak_wk)}) peak_nav={peak_nav:.6f} "
      f"peak_wk_n={S[pki]['n']} peak_wk_ret={S[pki]['ret']:+.6f}")
print(f"trough_wk={trough_wk} ({wk_mon(trough_wk)}..{wk_sun(trough_wk)}) trough_nav={trough_nav:.6f} "
      f"trough_wk_n={S[tri]['n']} trough_wk_ret={S[tri]['ret']:+.6f}")
print(f"depth={depth:+.6f} duration_entry_weeks={tri-pki} "
      f"calendar_weeks={(wk_mon(trough_wk)-wk_mon(peak_wk)).days//7} recovery=none")
print(f"end_wk={end_wk} end_nav={end_nav:.6f} end_is_trough={end_wk==trough_wk} "
      f"end_gap_vs_peak={end_nav/peak_nav-1:+.6f} end_vs_trough={end_nav/trough_nav-1:+.6f}")
print(f"repair_needed_from_trough={peak_nav/trough_nav-1:+.6f} "
      f"repair_needed_from_end={peak_nav/end_nav-1:+.6f}")
for k in (10, 20, 34, 52):
    print(f"  repair arithmetic: over {k} entry-weeks need weekly mean "
          f"{(peak_nav/trough_nav)**(1/k)-1:+.6f} (not a forecast)")

seg_weeks = S[pki+1:tri+1]
seg = [r for r in closed if peak_wk < r["_wk"] <= trough_wk]
peak_tr = [r for r in closed if r["_wk"] == peak_wk]
rest = [r for r in closed if r not in seg]
print(f"segment trades n={len(seg)} entry {min(r['entry_date'] for r in seg)}..{max(r['entry_date'] for r in seg)} "
      f"exit {min(r['exit_date'] for r in seg)}..{max(r['exit_date'] for r in seg)} "
      f"weeks={len(seg_weeks)} uniq_codes={len({r['code'] for r in seg})}")
print(f"peak_week trades n={len(peak_tr)} entry {min(r['entry_date'] for r in peak_tr)}..{max(r['entry_date'] for r in peak_tr)} "
      f"net_mean={st.mean([r['_net'] for r in peak_tr]):+.6f}")
print(f"post_trough trades n={sum(1 for r in closed if r['_wk']>trough_wk)} "
      f"post_trough_weeks={len(S)-1-tri}")

def stats(rs, label):
    net = [r["_net"] for r in rs]; hits = [x for x in net if x > 0]; losses = [x for x in net if x < 0]
    wk = defaultdict(list)
    for r in rs: wk[r["_wk"]].append(r["_net"])
    wm = [st.mean(v) for v in wk.values()]
    t = st.mean(wm)/(st.stdev(wm)/math.sqrt(len(wm))) if len(wm) > 1 else float("nan")
    pf = sum(hits)/abs(sum(losses)) if losses else float("nan")
    g = st.mean([r["_gross"] for r in rs])
    print(f"{label}: n={len(rs)} weeks={len(wk)} net_mean={st.mean(net):+.6f} net_med={st.median(net):+.6f} "
          f"gross_mean={g:+.6f} cost0.25%={g-0.0025:+.6f} cost0.5%={g-0.005:+.6f} cost1%={g-0.01:+.6f} "
          f"winrate={len(hits)/len(rs):.4f} hit={len(hits)} loss={len(losses)} "
          f"avg_hit={st.mean(hits):+.6f} avg_loss={st.mean(losses):+.6f} PF={pf:.4f} "
          f"ge10={sum(x>=0.10 for x in net)} le-10={sum(x<=-0.10 for x in net)} "
          f"week_t={t:+.4f} neg_weeks={sum(x<0 for x in wm)}/{len(wm)} net_sum={sum(net):+.4f}")
    return t

print("\n== segments ==")
stats(closed, "ALL"); stats(seg, "SEG2026(peak excl..trough incl)"); stats(rest, "REST")
# 全期周t
allret = [s["ret"] for s in S]
print(f"ALL week_t={st.mean(allret)/(st.stdev(allret)/math.sqrt(len(allret))):+.4f} neg_weeks={sum(x<0 for x in allret)}/{len(allret)}")

print("\n== monthly decomposition of segment ==")
print("trade-month = entry_date YYYY-MM; week-month = Monday of entry ISO week")
seg_log = math.log(trough_nav/peak_nav)
months_trade = sorted({r["_month"] for r in seg})
week_month = defaultdict(list)
for s in seg_weeks:
    week_month[wk_mon(s["wk"]).isoformat()[:7]].append(s)
months = sorted(set(months_trade) | set(week_month))
prod_check = 1.0
for m in months:
    tr = [r for r in seg if r["_month"] == m]
    ws = week_month.get(m, [])
    factor = math.prod(1+s["ret"] for s in ws) if ws else float("nan")
    if ws: prod_check *= factor
    lg = math.log(factor) if ws else float("nan")
    g = st.mean([r["_gross"] for r in tr]) if tr else float("nan")
    print(f"{m}: trades={len(tr)} trade_net_mean={st.mean([r['_net'] for r in tr]) if tr else float('nan'):+.6f} "
          f"trade_net_med={st.median([r['_net'] for r in tr]) if tr else float('nan'):+.6f} "
          f"cost0.25%_mean={g-0.0025:+.6f} cost1%_mean={g-0.01:+.6f} "
          f"winrate={(sum(r['_net']>0 for r in tr)/len(tr)) if tr else float('nan'):.4f} "
          f"weeks={len(ws)} week_range={ws[0]['wk'] if ws else '-'}..{ws[-1]['wk'] if ws else '-'} "
          f"neg_weeks={sum(s['ret']<0 for s in ws)}/{len(ws)} "
          f"week_factor={factor:.6f} week_cum={factor-1:+.6f} log={lg:+.6f} log_share={lg/seg_log:.4f} "
          f"nav_month_end={ws[-1]['nav'] if ws else float('nan'):.6f} "
          f"dd_vs_peak_month_end={(ws[-1]['nav']/peak_nav-1) if ws else float('nan'):+.6f}")
print(f"check product of month factors={prod_check:.6f} trough/peak={trough_nav/peak_nav:.6f} "
      f"seg_log={seg_log:+.6f}")
assert abs(prod_check - trough_nav/peak_nav) < 1e-9
# 边界周说明: 跨月周
print("boundary weeks (Monday month != Sunday month) in segment:")
for s in seg_weeks:
    if wk_mon(s["wk"]).month != wk_sun(s["wk"]).month:
        tr = [r for r in seg if r["_wk"] == s["wk"]]
        print(f"  {s['wk']} {wk_mon(s['wk'])}..{wk_sun(s['wk'])} ret={s['ret']:+.6f} n={s['n']} "
              f"entry_months={dict(Counter(r['_month'] for r in tr))}")

print("\n== worst/best weeks in segment ==")
for s in sorted(seg_weeks, key=lambda x: x["ret"])[:10]:
    print(f"  worst {s['wk']} ({wk_mon(s['wk'])}) ret={s['ret']:+.6f} n={s['n']} nav={s['nav']:.6f}")
for s in sorted(seg_weeks, key=lambda x: -x["ret"])[:5]:
    print(f"  best {s['wk']} ({wk_mon(s['wk'])}) ret={s['ret']:+.6f} n={s['n']} nav={s['nav']:.6f}")
streak = mx = 0
for s in seg_weeks:
    streak = streak+1 if s["ret"] < 0 else 0; mx = max(mx, streak)
print(f"segment longest neg-week streak={mx} neg_weeks={sum(s['ret']<0 for s in seg_weeks)}/{len(seg_weeks)}")
net_sorted = sorted(r["_net"] for r in seg); tot_loss = sum(x for x in net_sorted if x < 0)
for k in (5, 10, 20):
    print(f"segment worst{k} sum={sum(net_sorted[:k]):+.4f} share_of_gross_loss={sum(net_sorted[:k])/tot_loss:.4f}")

print("\n== cost tiers, fixed peak/trough weeks 2026W06->W47 ==")
for cost in (0.0025, 0.005, 0.01, 0.0):
    s2 = weekly(cost=cost)
    idx = {s["wk"]: i for i, s in enumerate(s2)}
    pk, tr, en = s2[idx[peak_wk]], s2[idx[trough_wk]], s2[-1]
    e2 = episodes(s2)
    print(f"cost={cost:.4f}: peak_nav={pk['nav']:.6f} trough_nav={tr['nav']:.6f} end_nav={en['nav']:.6f} "
          f"end_wk={en['wk']} depth_fixed={tr['nav']/pk['nav']-1:+.6f} "
          f"end_gap_vs_peak={en['nav']/pk['nav']-1:+.6f} repair_from_trough={pk['nav']/tr['nav']-1:+.6f} "
          f"repair_from_end={pk['nav']/en['nav']-1:+.6f} "
          f"own_maxdd={e2[0][0]:+.6f} {s2[e2[0][1]]['wk']}->{s2[e2[0][2]]['wk']} "
          f"rec={s2[e2[0][3]]['wk'] if e2[0][3] is not None else 'none'}")
# 出场周敏感性(固定段概念不适用, 报其自身最大/2026段)
sx = weekly(key="_xwk", cost=0.005); ex = episodes(sx)
print(f"exit-week net0.5%: final={sx[-1]['nav']:.6f} top episodes:")
for e in ex[:3]:
    print(f"  {e[0]:+.6f} {sx[e[1]]['wk']} -> {sx[e[2]]['wk']} rec={sx[e[3]]['wk'] if e[3] is not None else 'none'} dur={e[2]-e[1]}")

print("\n== yearly (entry year, all) ==")
for y in sorted({r["entry_date"][:4] for r in closed}):
    stats([r for r in closed if r["entry_date"].startswith(y)], f"Y{y}")
print("\nformal_pass=0")
