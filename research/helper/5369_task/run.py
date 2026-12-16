#!/usr/bin/env python3
"""5369 62负队列周集中构成审计(续5364):最差3周(2026-W11/W20/W22,Σ份额+0.7206)
周内代码/行业/入场日构成+余17周对照,只审计.
口径复用5359/5200冻结:62 T信号T+1收盘买,8槽,持10日,候选>20爆发日不进槽,30种子0-29,
@0.5%主读数(逐笔净=r-0.005);中位曲线最大回撤段峰2026-02-25->谷2026-07-22;
明细复刻同5200 run()逻辑多记槽位资本,断言终值/曲线/逐笔数与原引擎一致,
且负队列1913笔/净均-0.0209/胜率0.3304与5359一致.
行业:5354同口径本地申万一级F004V静态映射(19源并集,每股VARYDATE最大行);
  VARYDATE语义未核实、非严格PIT,最新快照回填历史;未映射单列UNMAPPED不算行业.
Σ净=池化逐笔净之和(30种子重复计数,非组合收益);槽位盈亏=cap_exit-cap_entry
(初始权益=1单位,池化与逐种子中位并报,各格中位不可相加).
formal_pass=0(只审计,不立过滤、不改冻结、不报过线)."""
import os, csv, glob, json, datetime as dt
import numpy as np
from collections import Counter, defaultdict

COSTS = [0.0025, 0.005, 0.01]
COST = 0.005
WS = os.path.expanduser("~/workspace")

def episodes(curve):
    curve = np.asarray(curve, float); eps = []
    peak_i, peak_v = 0, curve[0]; trough_i, trough_v = 0, curve[0]
    for i in range(1, len(curve)):
        if curve[i] >= peak_v:
            if trough_v < peak_v:
                eps.append(dict(peak=peak_i, peak_v=peak_v, trough=trough_i, trough_v=trough_v,
                                rec=i, depth=trough_v / peak_v - 1))
            peak_i, peak_v = i, curve[i]; trough_i, trough_v = i, curve[i]
        elif curve[i] < trough_v:
            trough_i, trough_v = i, curve[i]
    if trough_v < peak_v:
        eps.append(dict(peak=peak_i, peak_v=peak_v, trough=trough_i, trough_v=trough_v,
                        rec=None, depth=trough_v / peak_v - 1))
    return eps

def weekly_t(x):
    x = np.asarray(x, float); return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))
def q(a, p): return float(np.percentile(np.asarray(a, float), p))
def med(a): return float(np.median(np.asarray(a, float)))

# ---------- 冻结引擎(5200,同5359截取方式) ----------
src = open('/home/hatch/workspace/5200_task/run.py').read()
cut = src.index('o=run(curve=True')
g = {}; exec(src[:cut], g)
run, days, syms, mret = g['run'], g['days'], g['syms'], g['mret']
mask, traded, luS, dnS, elig, P = g['mask'], g['traded'], g['luS'], g['dnS'], g['elig'], g['P']
o = run(curve=True, collect=True)
assert abs(med(o['fin'][:, 1]) - 2.7307) < 5e-4, "62 replica fail"
s, e = o['s'], o['e']; ddates = days[s:e + 1]
curves = o['curves'][:, :, 1]
medcurve = np.median(curves, axis=0)
eps = episodes(medcurve); worst = min(eps, key=lambda x: x['depth'])
peak_r, trough_r = worst['peak'], worst['trough']
peak_g, trough_g = s + peak_r, s + trough_r
assert ddates[peak_r] == '2026-02-25' and ddates[trough_r] == '2026-07-22' and worst['rec'] is None
print(f"[62 FULL] terminal_med@0.25/0.5/1%=" + "/".join(f"{med(o['fin'][:,ci]):.4f}" for ci in range(3)) +
      f" p10@0.5%={q(o['fin'][:,1],10):.4f} p90@0.5%={q(o['fin'][:,1],90):.4f} trades_med={med(o['ntr']):.0f} days={len(ddates)} {ddates[0]}..{ddates[-1]}")
print(f"[MEDCURVE MAXDD] depth={worst['depth']:.4f} peak={ddates[peak_r]}({worst['peak_v']:.4f}) "
      f"trough={ddates[trough_r]}({worst['trough_v']:.4f}) recovery=UNRECOVERED(asof {ddates[-1]}) "
      f"peak2trough_td={trough_r-peak_r} underwater_td={len(ddates)-1-peak_r} "
      f"current_dd={medcurve[-1]/worst['peak_v']-1:.4f} end_val={medcurve[-1]:.4f}")

# ---------- 明细复刻(同5359) ----------
cands = [None] * len(days); burst = 0; sigdays = 0
for t in range(s, e):
    sigdays += 1
    if int(mask[t - 1].sum()) > 20: burst += 1; continue
    idx = np.where(mask[t - 1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cands[t] = idx
trades = []
fin2 = np.zeros((30, 3)); curves2 = []
for k in range(30):
    rng = np.random.default_rng(k); cap = np.full((8, 3), 1 / 8)
    hold = [-1] * 8; ent = [0] * 8; exd = [0] * 8; cap_in = [0.0] * 8
    eq = np.zeros((e - s + 1, 3))
    for t in range(s, e + 1):
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                r = P[t, i] / P[ent[j], i] - 1
                cap_out = cap[j, 1] * (1 + r - COST)
                trades.append(dict(seed=k, slot=j, ent=ent[j], ex=t, i=int(i), r=float(r),
                                   cap_in=float(cap_in[j]), cap_out=float(cap_out)))
                cap[j] *= (1 + r - np.array(COSTS)); hold[j] = -1
        if t < e and cands[t] is not None:
            free = [j for j in range(8) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; cap_in[j] = cap[j, 1]
        v = cap.copy()
        for j in range(8):
            i = hold[j]
            if i >= 0: v[j] = cap[j] * P[t, i] / P[ent[j], i]
        eq[t - s] = v.sum(0)
    fin2[k] = eq[-1]; curves2.append(eq[:, 1])
assert np.allclose(fin2, o['fin'], atol=1e-12) and np.allclose(np.array(curves2), curves, atol=1e-12)
assert len(trades) == len(o['trades']) == int(o['ntr'].sum())
print(f"[REPLICA_DETAIL] fin/curves/trades identical to 5200 engine: trades_pooled={len(trades)} burst_days={burst}/{sigdays}")

# ---------- 行业映射(5354 recipe verbatim) ----------
def load_sw(path, f004="F004V"):
    return [{"code": r["code"], "VARYDATE": r["VARYDATE"], "F004V": r[f004]}
            for r in csv.DictReader(open(path, encoding="utf-8"))]
sw_sources = []
_cache = json.load(open(f"{WS}/goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json"))
sw_sources.append(("pilot2565_cache", [{"code": c, "VARYDATE": r.get("VARYDATE", ""),
                                        "F004V": r.get("F004V", "")}
                                       for c, v in sorted(_cache.items())
                                       for r in v.get("sw_rows") or []]))
sw_sources.append(("batch2_2582", load_sw(
    f"{WS}/goals/goal-4/hidden_files/helper-1337/2582_topic/sw_rows_2582.csv")))
_local = sorted(glob.glob(f"{WS}/helper*/sw_rows_*.csv") +
                glob.glob(f"{WS}/helper*/out/sw_rows_*.csv"))
for _f in _local: sw_sources.append((os.path.basename(_f), load_sw(_f)))
for _n, _rel in [(1560, "goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv"),
                 (1565, "goals/goal-4/hidden_files/helper-1217-1213/1565_task/sw_rows_1565.csv")]:
    sw_sources.append((f"done600_{_n}", load_sw(f"{WS}/{_rel}", "F004V_menlei")))
sw_rows_by_code = defaultdict(list); _seen = set()
for _label, _rows in sw_sources:
    _seen |= set(r["code"] for r in _rows)
    for r in _rows:
        if r["F004V"]: sw_rows_by_code[r["code"]].append(r)
ind_of_code = {c: sorted(rs, key=lambda r: r["VARYDATE"])[-1]["F004V"]
               for c, rs in sw_rows_by_code.items()}
multi = sum(1 for rs in sw_rows_by_code.values() if len(set(r["F004V"] for r in rs)) > 1)
code6 = [str(x)[-6:] for x in syms]
ind = np.array([ind_of_code.get(c, "UNMAPPED") for c in code6])
print(f"[SW_MAP] sources={len(sw_sources)} union_codes={len(_seen)} industries={len(set(ind_of_code.values()))} "
      f"multi_F004V_codes={multi} panel_mapped={int((ind!='UNMAPPED').sum())}/{len(syms)} "
      f"rate={(ind!='UNMAPPED').mean():.4f} (static latest-VARYDATE SW L1 F004V, VARYDATE semantics UNVERIFIED, not PIT)")

# ---------- 负队列 ----------
def net(x): return x['r'] - COST
def pnl(x): return x['cap_out'] - x['cap_in']
neg = [x for x in trades if peak_g < x['ent'] <= trough_g]
nets_all = np.array([net(x) for x in neg])
assert len(neg) == 1913, len(neg)
assert round(float(nets_all.mean()), 4) == -0.0209 and round(float((nets_all > 0).mean()), 4) == 0.3304
tot_sum = float(nets_all.sum()); tot_pnl = float(sum(pnl(x) for x in neg))
per_seed_pnl_all = [sum(pnl(x) for x in neg if x['seed'] == k) for k in range(30)]
print(f"[NEG_QUEUE peak<ent<=trough] n_pooled={len(neg)} per_seed_n_med={med([sum(1 for x in neg if x['seed']==k) for k in range(30)]):.1f} "
      f"distinct_syms={len(set(x['i'] for x in neg))} net_mean={nets_all.mean():+.4f} net_med={med(nets_all):+.4f} "
      f"win={(nets_all>0).mean():.4f} sum_net={tot_sum:+.4f} slot_pnl_pooled={tot_pnl:+.4f} "
      f"slot_pnl_per_seed_med={med(per_seed_pnl_all):+.4f} entry_dates={days[min(x['ent'] for x in neg)]}..{days[max(x['ent'] for x in neg)]} "
      f"distinct_entry_dates={len(set(x['ent'] for x in neg))}")

def agg(sel):
    ns = np.array([net(x) for x in sel])
    return dict(n=len(sel), mean=float(ns.mean()), med=med(ns), win=float((ns > 0).mean()),
                ssum=float(ns.sum()), pnl=float(sum(pnl(x) for x in sel)),
                pnl_seed_med=med([sum(pnl(x) for x in sel if x['seed'] == k) for k in range(30)]),
                distinct=len(set(x['i'] for x in sel)))


# ---------- 5369: 最差3周构成 (续5364) ----------
assert round(tot_sum, 4) == -39.9522, tot_sum
def iso_week(x):
    d = dt.date.fromisoformat(days[x['ent']]); iso = d.isocalendar()
    monday = d - dt.timedelta(days=d.weekday())
    return f"{iso[0]}-W{iso[1]:02d}({monday.isoformat()})"
week_groups = defaultdict(list)
for x in neg: week_groups[iso_week(x)].append(x)
wk_rows = sorted(((k, agg(v)) for k, v in week_groups.items()), key=lambda kv: kv[1]['ssum'])
worst3 = wk_rows[:3]; worst3_keys = [k for k, _ in worst3]
assert [k[:8] for k in worst3_keys] == ["2026-W11", "2026-W20", "2026-W22"], worst3_keys
w3_sel = [x for k in worst3_keys for x in week_groups[k]]
rest_keys = [k for k in week_groups if k not in worst3_keys]
rest_sel = [x for k in rest_keys for x in week_groups[k]]
w3, rest, alla = agg(w3_sel), agg(rest_sel), agg(neg)
share_w3 = w3['ssum'] / tot_sum
assert round(share_w3, 4) == 0.7206, share_w3
assert len(week_groups) == 20 and len(rest_keys) == 17
print(f"[REPRO_5364] neg_n={len(neg)} sum_net={tot_sum:+.4f} worst3={','.join(worst3_keys)} "
      f"worst3_sum={w3['ssum']:+.4f} worst3_share_of_sum={share_w3:+.4f} formal_pass=0")

def fmt(tag, a, base_n=None):
    print(f"[{tag}] n={a['n']} share_n_neg={a['n']/len(neg):.4f} distinct={a['distinct']} "
          f"net_mean={a['mean']:+.4f} net_med={a['med']:+.4f} win={a['win']:.4f} sum_net={a['ssum']:+.4f} "
          f"share_sum_net={a['ssum']/tot_sum:+.4f} slot_pnl_pooled={a['pnl']:+.4f} slot_pnl_seed_med={a['pnl_seed_med']:+.4f}")
fmt("ALL_NEG", alla); fmt("WORST3_COMBINED", w3); fmt("REST17_EX_WORST3", rest)
print("[ALL20_WEEKS_CHRONO] week n share_n distinct net_mean net_med win sum_net share_sum slot_pnl_pooled slot_pnl_seed_med entry_dates")
for k in sorted(week_groups):
    a = agg(week_groups[k])
    print(f"  {k} n={a['n']} share_n={a['n']/len(neg):.4f} distinct={a['distinct']} net_mean={a['mean']:+.4f} "
          f"net_med={a['med']:+.4f} win={a['win']:.4f} sum_net={a['ssum']:+.4f} share_sum={a['ssum']/tot_sum:+.4f} "
          f"slot_pnl_pooled={a['pnl']:+.4f} slot_pnl_seed_med={a['pnl_seed_med']:+.4f} "
          f"entry_dates={','.join(sorted(set(days[x['ent']] for x in week_groups[k])))}")

def conc(sel):
    cnt = Counter(x['i'] for x in sel); hhi = sum((v/len(sel))**2 for v in cnt.values())
    top = sorted(cnt.items(), key=lambda kv: (-kv[1], syms[kv[0]]))
    return hhi, top

for k in worst3_keys + ["REST17", "ALL"]:
    sel = week_groups[k] if k in week_groups else (rest_sel if k == "REST17" else neg)
    a = agg(sel); hhi, top = conc(sel)
    inds = Counter(str(ind[x['i']]) for x in sel)
    print(f"[CONC {k}] n={a['n']} distinct={a['distinct']} entry_dates={len(set(x['ent'] for x in sel))} "
          f"industries_incl_unmapped={len(inds)} unmapped_n={inds.get('UNMAPPED',0)} "
          f"code_HHI_n={hhi:.4f} effN={1/hhi:.2f} top1_code_share={top[0][1]/len(sel):.4f} "
          f"top3_code_share={sum(v for _,v in top[:3])/len(sel):.4f} "
          f"per_seed_n_med={med([sum(1 for x in sel if x['seed']==kk) for kk in range(30)]):.1f} "
          f"per_seed_distinct_med={med([len(set(x['i'] for x in sel if x['seed']==kk)) for kk in range(30)]):.1f}")

# 逐周代码 / 行业 / 入场日构成 (最差3周全列; 余17周只列头部对照)
for k in worst3_keys:
    sel = week_groups[k]; a = agg(sel)
    cg = defaultdict(list)
    for x in sel: cg[x['i']].append(x)
    print(f"[WEEK_CODES {k}] week_n={a['n']} distinct={a['distinct']} week_sum={a['ssum']:+.4f} "
          f"(sorted by sum_net asc) code industry n share_n_week net_mean net_med win sum_net share_week_sum share_total_sum slot_pnl seeds entry_dates")
    for i, v in sorted(cg.items(), key=lambda kv: agg(kv[1])['ssum']):
        ca = agg(v)
        print(f"  {syms[i]} {ind[i]} n={ca['n']} share_n_week={ca['n']/len(sel):.4f} net_mean={ca['mean']:+.4f} "
              f"net_med={ca['med']:+.4f} win={ca['win']:.4f} sum_net={ca['ssum']:+.4f} "
              f"share_week_sum={ca['ssum']/a['ssum']:+.4f} share_total_sum={ca['ssum']/tot_sum:+.4f} "
              f"slot_pnl_pooled={ca['pnl']:+.4f} seeds={len(set(x['seed'] for x in v))} "
              f"entry_dates={','.join(sorted(set(days[x['ent']] for x in v)))}")
    ig = defaultdict(list)
    for x in sel: ig[str(ind[x['i']])].append(x)
    print(f"[WEEK_INDUSTRY {k}] (static SW L1, not PIT UNVERIFIED; by sum_net asc) industry n share_n_week distinct net_mean win sum_net share_week_sum share_total_sum slot_pnl")
    for name, v in sorted(ig.items(), key=lambda kv: agg(kv[1])['ssum']):
        ia = agg(v)
        print(f"  {name} n={ia['n']} share_n_week={ia['n']/len(sel):.4f} distinct={ia['distinct']} net_mean={ia['mean']:+.4f} "
              f"win={ia['win']:.4f} sum_net={ia['ssum']:+.4f} share_week_sum={ia['ssum']/a['ssum']:+.4f} "
              f"share_total_sum={ia['ssum']/tot_sum:+.4f} slot_pnl_pooled={ia['pnl']:+.4f} "
              f"codes={','.join(sorted(set(syms[x['i']] for x in v)))}")
    dg = defaultdict(list)
    for x in sel: dg[days[x['ent']]].append(x)
    print(f"[WEEK_ENTRY_DAYS {k}] date n share_n_week distinct net_mean win sum_net share_week_sum slot_pnl codes")
    for d in sorted(dg):
        da = agg(dg[d])
        print(f"  {d} n={da['n']} share_n_week={da['n']/len(sel):.4f} distinct={da['distinct']} net_mean={da['mean']:+.4f} "
              f"win={da['win']:.4f} sum_net={da['ssum']:+.4f} share_week_sum={da['ssum']/a['ssum']:+.4f} "
              f"slot_pnl_pooled={da['pnl']:+.4f} codes={','.join(sorted(set(syms[x['i']] for x in dg[d])))}")

# 对照: 余17周头部代码/行业 + 重叠
for tag, sel in [("WORST3", w3_sel), ("REST17", rest_sel)]:
    cg = defaultdict(list)
    for x in sel: cg[x['i']].append(x)
    rows = sorted(((i, agg(v)) for i, v in cg.items()), key=lambda kv: kv[1]['ssum'])
    print(f"[{tag}_CODE_WORST10] " + " ".join(
        f"{syms[i]}({ind[i]},n={a['n']},mean={a['mean']:+.4f},win={a['win']:.4f},sum={a['ssum']:+.4f},share_total={a['ssum']/tot_sum:+.4f})"
        for i, a in rows[:10]))
    print(f"[{tag}_CODE_BEST5] " + " ".join(
        f"{syms[i]}({ind[i]},n={a['n']},mean={a['mean']:+.4f},win={a['win']:.4f},sum={a['ssum']:+.4f})"
        for i, a in rows[-5:][::-1]))
    ig = defaultdict(list)
    for x in sel: ig[str(ind[x['i']])].append(x)
    irows = sorted(((n, agg(v)) for n, v in ig.items()), key=lambda kv: kv[1]['ssum'])
    print(f"[{tag}_INDUSTRY_ALL_BY_SUM] " + " ".join(
        f"{n}(n={a['n']},distinct={a['distinct']},mean={a['mean']:+.4f},win={a['win']:.4f},sum={a['ssum']:+.4f},share_total={a['ssum']/tot_sum:+.4f})"
        for n, a in irows))
w3_codes = set(x['i'] for x in w3_sel); rest_codes = set(x['i'] for x in rest_sel)
print(f"[OVERLAP] worst3_distinct={len(w3_codes)} rest17_distinct={len(rest_codes)} overlap={len(w3_codes & rest_codes)} "
      f"union={len(w3_codes | rest_codes)} worst3_only={len(w3_codes-rest_codes)} rest_only={len(rest_codes-w3_codes)} "
      f"overlap_codes={','.join(sorted(syms[i] for i in w3_codes & rest_codes))}")
neg_wk_rest = sum(1 for k in rest_keys if agg(week_groups[k])['ssum'] < 0)
print(f"[REST17_WEEKS] neg_weeks={neg_wk_rest}/17 pos_weeks={17-neg_wk_rest}/17 "
      f"worst_rest_week={min(rest_keys, key=lambda k: agg(week_groups[k])['ssum'])}:"
      f"sum={min(agg(week_groups[k])['ssum'] for k in rest_keys):+.4f} "
      f"best_rest_week={max(rest_keys, key=lambda k: agg(week_groups[k])['ssum'])}:"
      f"sum={max(agg(week_groups[k])['ssum'] for k in rest_keys):+.4f}")
# 剔最差3周后 (=REST17) 逐种子读数
for tag, sel in [("WORST3", w3_sel), ("EX_WORST3_REST17", rest_sel)]:
    ps_n = [sum(1 for x in sel if x['seed'] == kk) for kk in range(30)]
    ps_sum = [sum(net(x) for x in sel if x['seed'] == kk) for kk in range(30)]
    ps_pnl = [sum(pnl(x) for x in sel if x['seed'] == kk) for kk in range(30)]
    print(f"[PER_SEED {tag}] n_med={med(ps_n):.1f} n_range={min(ps_n)}..{max(ps_n)} "
          f"sum_net_med={med(ps_sum):+.4f} slot_pnl_med={med(ps_pnl):+.4f} slot_pnl_range={min(ps_pnl):+.4f}..{max(ps_pnl):+.4f}")

# ---------- P2 支撑读数(同5364口径) ----------
lr = np.diff(np.log(medcurve)); br = mret[s + 1:e + 1]; wk = {}
for i, x in enumerate(ddates[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]
    wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
ex = np.array([wk[k][0] - wk[k][1] for k in sorted(wk)])
print(f"[62 WEEKLY] weeks={len(ex)} excess_t_vs_EQW={weekly_t(ex):+.4f}")
for tag, kw in [("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))]:
    oo = run(**kw); print(f"[62 SEG {tag}] med@0.5%={med(oo['fin'][:,1]):.4f} trades_med={med(oo['ntr']):.0f}")
for y in range(2021, 2027):
    oo = run(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    print(f"[62 YEAR {y} restart] med@0.5%={med(oo['fin'][:,1]):.4f} trades_med={med(oo['ntr']):.0f}")
print("NOTE industry=static latest-VARYDATE SW L1 F004V, not PIT (UNVERIFIED); UNMAPPED is not an industry; pooled sums double-count 30 seeds, not portfolio return")
print("rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper HOLD 0/30)")
print("formal_pass=0 (worst-3-week composition audit only; no filter, no pass claim, frozen unchanged, paper HOLD 0/30)")
print("DONE 5369")
