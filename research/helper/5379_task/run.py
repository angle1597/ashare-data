#!/usr/bin/env python3
"""5379 62余17周双尾月份构成审计(续5374):2026-04正尾与2026-06/03负尾的
代码/入场日构成,只审计. 基线余17周1595笔净均-0.0070 Σ-11.1612.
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


# ---------- 5374基线: 余17周(剔最差3周)1595笔 月份/代码/行业构成 (续5369) ----------
assert round(tot_sum, 4) == -39.9522, tot_sum
def iso_week(x):
    d = dt.date.fromisoformat(days[x['ent']]); iso = d.isocalendar()
    monday = d - dt.timedelta(days=d.weekday())
    return f"{iso[0]}-W{iso[1]:02d}({monday.isoformat()})"
week_groups = defaultdict(list)
for x in neg: week_groups[iso_week(x)].append(x)
wk_rows = sorted(((k, agg(v)) for k, v in week_groups.items()), key=lambda kv: kv[1]['ssum'])
worst3_keys = [k for k, _ in wk_rows[:3]]
assert [k[:8] for k in worst3_keys] == ["2026-W11", "2026-W20", "2026-W22"], worst3_keys
rest_keys = [k for k in week_groups if k not in worst3_keys]
rest = [x for k in rest_keys for x in week_groups[k]]
assert len(week_groups) == 20 and len(rest_keys) == 17 and len(rest) == 1595, (len(week_groups), len(rest))
ra = agg(rest); rest_sum = ra['ssum']
assert ra['distinct'] == 75 and round(ra['mean'], 4) == -0.0070 and round(ra['win'], 4) == 0.3824
assert round(rest_sum, 4) == -11.1612, rest_sum
print(f"[REPRO_5369] neg_n={len(neg)} sum_net={tot_sum:+.4f} worst3={','.join(worst3_keys)} "
      f"rest17_n={len(rest)} rest17_distinct={ra['distinct']} rest17_sum={rest_sum:+.4f} "
      f"rest17_share_of_neg_sum={rest_sum/tot_sum:+.4f} formal_pass=0")
print(f"[REST17_OVERVIEW] n={ra['n']} share_n_neg={ra['n']/len(neg):.4f} distinct={ra['distinct']} "
      f"entry_dates={len(set(x['ent'] for x in rest))} entry_range={days[min(x['ent'] for x in rest)]}..{days[max(x['ent'] for x in rest)]} "
      f"net_mean={ra['mean']:+.4f} net_med={ra['med']:+.4f} win={ra['win']:.4f} sum_net={rest_sum:+.4f} "
      f"slot_pnl_pooled={ra['pnl']:+.4f} slot_pnl_seed_med={ra['pnl_seed_med']:+.4f} "
      f"per_seed_n_med={med([sum(1 for x in rest if x['seed']==k) for k in range(30)]):.1f} "
      f"per_seed_n_range={min(sum(1 for x in rest if x['seed']==k) for k in range(30))}..{max(sum(1 for x in rest if x['seed']==k) for k in range(30))} "
      f"per_seed_sum_med={med([sum(net(x) for x in rest if x['seed']==k) for k in range(30)]):+.4f}")

def conc(sel, keyfn):
    cnt = Counter(keyfn(x) for x in sel)
    hhi = sum((v/len(sel))**2 for v in cnt.values())
    top = sorted(cnt.values(), reverse=True)
    return hhi, top
for tag, keyfn in [("code", lambda x: x['i']), ("industry_incl_unmapped", lambda x: str(ind[x['i']])),
                   ("entry_month", lambda x: days[x['ent']][:7]), ("entry_week", iso_week),
                   ("entry_date", lambda x: days[x['ent']])]:
    hhi, top = conc(rest, keyfn)
    print(f"[REST17_CONC {tag}] groups={len(top)} HHI_n={hhi:.4f} effN={1/hhi:.2f} "
          f"top1_share={top[0]/len(rest):.4f} top3_share={sum(top[:3])/len(rest):.4f} "
          f"top5_share={sum(top[:5])/len(rest):.4f} top10_share={sum(top[:10])/len(rest):.4f}")

def group_rows(sel, keyfn):
    g = defaultdict(list)
    for x in sel: g[keyfn(x)].append(x)
    return g, sorted(((k, agg(v)) for k, v in g.items()), key=lambda kv: kv[1]['ssum'])

# ---- 月份构成(入场月) ----
mg, mrows = group_rows(rest, lambda x: days[x['ent']][:7])
assert abs(sum(a['ssum'] for _, a in mrows) - rest_sum) < 1e-9
print("[REST17_BY_ENTRY_MONTH chrono] month n share_n_rest distinct entry_dates weeks net_mean net_med win sum_net share_rest_sum share_neg_sum slot_pnl_pooled slot_pnl_seed_med code_HHI effN top1_code_share industries_incl_unmapped unmapped_n per_seed_n_med")
for m in sorted(mg):
    v = mg[m]; a = agg(v); hhi, top = conc(v, lambda x: x['i'])
    inds = Counter(str(ind[x['i']]) for x in v)
    print(f"  {m} n={a['n']} share_n_rest={a['n']/len(rest):.4f} distinct={a['distinct']} "
          f"entry_dates={len(set(x['ent'] for x in v))} weeks={len(set(iso_week(x) for x in v))} "
          f"net_mean={a['mean']:+.4f} net_med={a['med']:+.4f} win={a['win']:.4f} sum_net={a['ssum']:+.4f} "
          f"share_rest_sum={a['ssum']/rest_sum:+.4f} share_neg_sum={a['ssum']/tot_sum:+.4f} "
          f"slot_pnl_pooled={a['pnl']:+.4f} slot_pnl_seed_med={a['pnl_seed_med']:+.4f} "
          f"code_HHI={hhi:.4f} effN={1/hhi:.2f} top1_code_share={top[0]/len(v):.4f} "
          f"industries_incl_unmapped={len(inds)} unmapped_n={inds.get('UNMAPPED',0)} "
          f"per_seed_n_med={med([sum(1 for x in v if x['seed']==k) for k in range(30)]):.1f} "
          f"entry_range={days[min(x['ent'] for x in v)]}..{days[max(x['ent'] for x in v)]}")
# 每月最负/最正代码与行业(构成头部)
for m in sorted(mg):
    v = mg[m]
    _, crows = group_rows(v, lambda x: x['i'])
    _, irows = group_rows(v, lambda x: str(ind[x['i']]))
    print(f"[REST17_MONTH_HEADS {m}] worst_code={syms[crows[0][0]]}({ind[crows[0][0]]},n={crows[0][1]['n']},sum={crows[0][1]['ssum']:+.4f}) "
          f"best_code={syms[crows[-1][0]]}({ind[crows[-1][0]]},n={crows[-1][1]['n']},sum={crows[-1][1]['ssum']:+.4f}) "
          f"worst_industry={irows[0][0]}(n={irows[0][1]['n']},distinct={irows[0][1]['distinct']},sum={irows[0][1]['ssum']:+.4f}) "
          f"best_industry={irows[-1][0]}(n={irows[-1][1]['n']},distinct={irows[-1][1]['distinct']},sum={irows[-1][1]['ssum']:+.4f}) "
          f"neg_codes={sum(1 for _,a in crows if a['ssum']<0)}/{len(crows)} pos_codes={sum(1 for _,a in crows if a['ssum']>0)}/{len(crows)}")

# ---- 代码构成(75只全列,按Σ升序) ----
cg, crows = group_rows(rest, lambda x: x['i'])
assert abs(sum(a['ssum'] for _, a in crows) - rest_sum) < 1e-9 and len(crows) == 75
neg_codes = [r for r in crows if r[1]['ssum'] < 0]; pos_codes = [r for r in crows if r[1]['ssum'] > 0]
print(f"[REST17_CODE_SUMMARY] codes={len(crows)} neg_sum_codes={len(neg_codes)} pos_sum_codes={len(pos_codes)} "
      f"neg_codes_sum={sum(a['ssum'] for _,a in neg_codes):+.4f} pos_codes_sum={sum(a['ssum'] for _,a in pos_codes):+.4f} "
      f"win0_codes={sum(1 for _,a in crows if a['win']==0)} win1_codes={sum(1 for _,a in crows if a['win']==1)} "
      f"n_per_code_med={med([a['n'] for _,a in crows]):.1f} n_per_code_range={min(a['n'] for _,a in crows)}..{max(a['n'] for _,a in crows)} "
      f"codes_n_ge30={sum(1 for _,a in crows if a['n']>=30)} codes_n_le5={sum(1 for _,a in crows if a['n']<=5)}")
for kk in (3, 5, 10, 20):
    w = crows[:kk]; b = crows[-kk:]
    print(f"[REST17_CODE_CUM k={kk}] worst{kk}_n={sum(a['n'] for _,a in w)} worst{kk}_share_n={sum(a['n'] for _,a in w)/len(rest):.4f} "
          f"worst{kk}_sum={sum(a['ssum'] for _,a in w):+.4f} worst{kk}_share_rest_sum={sum(a['ssum'] for _,a in w)/rest_sum:+.4f} "
          f"best{kk}_n={sum(a['n'] for _,a in b)} best{kk}_share_n={sum(a['n'] for _,a in b)/len(rest):.4f} "
          f"best{kk}_sum={sum(a['ssum'] for _,a in b):+.4f} best{kk}_share_rest_sum={sum(a['ssum'] for _,a in b)/rest_sum:+.4f}")
print("[REST17_CODES_ALL by sum asc] code industry n share_n_rest net_mean net_med win sum_net share_rest_sum share_neg_sum slot_pnl_pooled seeds months weeks entry_dates entry_range")
for i, a in crows:
    v = cg[i]
    print(f"  {syms[i]} {ind[i]} n={a['n']} share_n_rest={a['n']/len(rest):.4f} net_mean={a['mean']:+.4f} "
          f"net_med={a['med']:+.4f} win={a['win']:.4f} sum_net={a['ssum']:+.4f} "
          f"share_rest_sum={a['ssum']/rest_sum:+.4f} share_neg_sum={a['ssum']/tot_sum:+.4f} "
          f"slot_pnl_pooled={a['pnl']:+.4f} seeds={len(set(x['seed'] for x in v))} "
          f"months={','.join(sorted(set(days[x['ent']][:7] for x in v)))} weeks={len(set(iso_week(x) for x in v))} "
          f"entry_dates={len(set(x['ent'] for x in v))} entry_range={days[min(x['ent'] for x in v)]}..{days[max(x['ent'] for x in v)]}")

# ---- 行业构成(静态非PIT未核实,全列按Σ升序,UNMAPPED单列) ----
ig, irows = group_rows(rest, lambda x: str(ind[x['i']]))
assert abs(sum(a['ssum'] for _, a in irows) - rest_sum) < 1e-9
neg_ind = [r for r in irows if r[1]['ssum'] < 0]; pos_ind = [r for r in irows if r[1]['ssum'] > 0]
print(f"[REST17_INDUSTRY_SUMMARY] groups_incl_unmapped={len(irows)} industries_excl_unmapped={len([k for k in ig if k!='UNMAPPED'])} "
      f"unmapped_n={ig.get('UNMAPPED') and len(ig['UNMAPPED']) or 0} neg_sum_groups={len(neg_ind)} pos_sum_groups={len(pos_ind)} "
      f"neg_groups_sum={sum(a['ssum'] for _,a in neg_ind):+.4f} pos_groups_sum={sum(a['ssum'] for _,a in pos_ind):+.4f} "
      f"single_code_groups={sum(1 for _,a in irows if a['distinct']==1)} (static SW L1, not PIT UNVERIFIED)")
for kk in (3, 5, 10):
    w = irows[:kk]; b = irows[-kk:]
    print(f"[REST17_INDUSTRY_CUM k={kk}] worst{kk}_n={sum(a['n'] for _,a in w)} worst{kk}_share_n={sum(a['n'] for _,a in w)/len(rest):.4f} "
          f"worst{kk}_sum={sum(a['ssum'] for _,a in w):+.4f} worst{kk}_share_rest_sum={sum(a['ssum'] for _,a in w)/rest_sum:+.4f} "
          f"best{kk}_n={sum(a['n'] for _,a in b)} best{kk}_share_n={sum(a['n'] for _,a in b)/len(rest):.4f} "
          f"best{kk}_sum={sum(a['ssum'] for _,a in b):+.4f} best{kk}_share_rest_sum={sum(a['ssum'] for _,a in b)/rest_sum:+.4f}")
print("[REST17_INDUSTRIES_ALL by sum asc] industry n share_n_rest distinct net_mean net_med win sum_net share_rest_sum share_neg_sum slot_pnl_pooled slot_pnl_seed_med codes")
for name, a in irows:
    v = ig[name]
    print(f"  {name} n={a['n']} share_n_rest={a['n']/len(rest):.4f} distinct={a['distinct']} "
          f"net_mean={a['mean']:+.4f} net_med={a['med']:+.4f} win={a['win']:.4f} sum_net={a['ssum']:+.4f} "
          f"share_rest_sum={a['ssum']/rest_sum:+.4f} share_neg_sum={a['ssum']/tot_sum:+.4f} "
          f"slot_pnl_pooled={a['pnl']:+.4f} slot_pnl_seed_med={a['pnl_seed_med']:+.4f} "
          f"codes={','.join(sorted(set(syms[x['i']] for x in v)))}")

# ---- 月份×正负 / 逐周背景(只作构成背景) ----
pos_tr = [x for x in rest if net(x) > 0]; neg_tr = [x for x in rest if net(x) <= 0]
print(f"[REST17_TRADE_SIGN] pos_trades={len(pos_tr)} share={len(pos_tr)/len(rest):.4f} pos_sum={sum(net(x) for x in pos_tr):+.4f} "
      f"nonpos_trades={len(neg_tr)} share={len(neg_tr)/len(rest):.4f} nonpos_sum={sum(net(x) for x in neg_tr):+.4f}")
print("[REST17_WEEKS_CHRONO] week n distinct net_mean win sum_net share_rest_sum")
for k in sorted(rest_keys):
    a = agg(week_groups[k])
    print(f"  {k} n={a['n']} distinct={a['distinct']} net_mean={a['mean']:+.4f} win={a['win']:.4f} "
          f"sum_net={a['ssum']:+.4f} share_rest_sum={a['ssum']/rest_sum:+.4f}")
print(f"[REST17_WEEKS_SIGN] neg_weeks={sum(1 for k in rest_keys if agg(week_groups[k])['ssum']<0)}/17 "
      f"pos_weeks={sum(1 for k in rest_keys if agg(week_groups[k])['ssum']>0)}/17 "
      f"neg_months={sum(1 for _,a in mrows if a['ssum']<0)}/{len(mrows)} pos_months={sum(1 for _,a in mrows if a['ssum']>0)}/{len(mrows)}")


# ---------- 5379: 双尾三月份逐入场日/逐代码构成 ----------
# 份额口径: share_month_sum=格Σ/该月Σ(04分母正、06/03分母负,异号格份额为负,可>1);
# gross_pos/gross_neg=该月内正/负Σ格合计(代码级/日级/周级/逐笔级分别算),头部集中另报占同号gross份额.
TARGETS = [("2026-04", 480, 13.0976), ("2026-06", 443, -13.2440), ("2026-03", 343, -8.7033)]
month_sel = {}
for m, exp_n, exp_sum in TARGETS:
    sel = mg[m]; month_sel[m] = sel; a = agg(sel)
    assert a['n'] == exp_n and round(a['ssum'], 4) == exp_sum, (m, a)
    print(f"[5379_MONTH {m}] n={a['n']} distinct={a['distinct']} entry_dates={len(set(x['ent'] for x in sel))} "
          f"weeks={len(set(iso_week(x) for x in sel))} net_mean={a['mean']:+.4f} net_med={a['med']:+.4f} win={a['win']:.4f} "
          f"sum_net={a['ssum']:+.4f} share_rest_sum={a['ssum']/rest_sum:+.4f} slot_pnl_pooled={a['pnl']:+.4f} "
          f"slot_pnl_seed_med={a['pnl_seed_med']:+.4f} entry_range={days[min(x['ent'] for x in sel)]}..{days[max(x['ent'] for x in sel)]} formal_pass=0")

def tail_block(m, sel, label, keyfn, keyname):
    """label=CODE/DATE/WEEK; 打印逐格全列(Σ升序,DATE/WEEK另在调用处打时序)与头部集中."""
    g, rows = group_rows(sel, keyfn)
    msum = agg(sel)['ssum']
    assert abs(sum(a['ssum'] for _, a in rows) - msum) < 1e-9
    pos = [r for r in rows if r[1]['ssum'] > 0]; negc = [r for r in rows if r[1]['ssum'] < 0]
    gross_pos = sum(a['ssum'] for _, a in pos); gross_neg = sum(a['ssum'] for _, a in negc)
    hhi, topn = conc(sel, keyfn)
    print(f"[5379_{m}_{label}_SUMMARY] groups={len(rows)} pos_groups={len(pos)} neg_groups={len(negc)} "
          f"gross_pos_sum={gross_pos:+.4f} gross_neg_sum={gross_neg:+.4f} net_sum={msum:+.4f} "
          f"HHI_n={hhi:.4f} effN={1/hhi:.2f} top1_n_share={topn[0]/len(sel):.4f} "
          f"top3_n_share={sum(topn[:3])/len(sel):.4f}")
    # 头部:同号方向 top1/3/5(组数不足则截断并标注实际k)
    for direction, pool, gross in [("best", list(reversed(pos)), gross_pos), ("worst", negc, gross_neg)]:
        for kk in sorted(set(min(k, len(pool)) for k in (1, 3, 5))):
            part = pool[:kk]
            if not part: continue
            ps = sum(a['ssum'] for _, a in part); pn = sum(a['n'] for _, a in part)
            print(f"[5379_{m}_{label}_HEAD {direction} k={len(part)}] n={pn} share_n_month={pn/len(sel):.4f} "
                  f"sum={ps:+.4f} share_month_sum={ps/msum:+.4f} share_same_sign_gross={(ps/gross if gross else 0):+.4f} "
                  f"residual_ex_head_sum={msum-ps:+.4f} keys={','.join(str(syms[k]) if label=='CODE' else str(k) for k,_ in part)}")
    return g, rows

for m, _, _ in TARGETS:
    sel = month_sel[m]; msum = agg(sel)['ssum']
    # 逐笔正负
    pt = [x for x in sel if net(x) > 0]; nt = [x for x in sel if net(x) <= 0]
    print(f"[5379_{m}_TRADE_SIGN] pos_trades={len(pt)} share={len(pt)/len(sel):.4f} pos_sum={sum(net(x) for x in pt):+.4f} "
          f"nonpos_trades={len(nt)} share={len(nt)/len(sel):.4f} nonpos_sum={sum(net(x) for x in nt):+.4f}")
    # 代码
    cg_m, crows_m = tail_block(m, sel, "CODE", lambda x: x['i'], "code")
    print(f"[5379_{m}_CODES_ALL by sum asc] code industry n share_n_month net_mean net_med win sum_net share_month_sum slot_pnl_pooled seeds entry_dates weeks entry_range other_rest_months")
    for i, a in crows_m:
        v = cg_m[i]
        others = sorted(set(days[x['ent']][:7] for x in rest if x['i'] == i) - {m})
        print(f"  {syms[i]} {ind[i]} n={a['n']} share_n_month={a['n']/len(sel):.4f} net_mean={a['mean']:+.4f} "
              f"net_med={a['med']:+.4f} win={a['win']:.4f} sum_net={a['ssum']:+.4f} share_month_sum={a['ssum']/msum:+.4f} "
              f"slot_pnl_pooled={a['pnl']:+.4f} seeds={len(set(x['seed'] for x in v))} "
              f"entry_dates={len(set(x['ent'] for x in v))} weeks={len(set(iso_week(x) for x in v))} "
              f"entry_range={days[min(x['ent'] for x in v)]}..{days[max(x['ent'] for x in v)]} "
              f"other_rest_months={','.join(others) if others else '-'}")
    # 入场日(时序全列)
    dg_m, drows_m = tail_block(m, sel, "DATE", lambda x: days[x['ent']], "date")
    print(f"[5379_{m}_DATES_CHRONO] date week n share_n_month distinct net_mean net_med win sum_net share_month_sum slot_pnl_pooled worst_code best_code")
    for d in sorted(dg_m):
        v = dg_m[d]; a = agg(v); _, cr = group_rows(v, lambda x: x['i'])
        print(f"  {d} {iso_week(v[0])} n={a['n']} share_n_month={a['n']/len(sel):.4f} distinct={a['distinct']} "
              f"net_mean={a['mean']:+.4f} net_med={a['med']:+.4f} win={a['win']:.4f} sum_net={a['ssum']:+.4f} "
              f"share_month_sum={a['ssum']/msum:+.4f} slot_pnl_pooled={a['pnl']:+.4f} "
              f"worst_code={syms[cr[0][0]]}({cr[0][1]['ssum']:+.4f},n={cr[0][1]['n']}) "
              f"best_code={syms[cr[-1][0]]}({cr[-1][1]['ssum']:+.4f},n={cr[-1][1]['n']}) "
              f"codes={','.join(sorted(set(syms[x['i']] for x in v)))}")
    # 周构成(时序全列;周可跨月,此处只含该月入场笔)
    wg_m, wrows_m = tail_block(m, sel, "WEEK", iso_week, "week")
    print(f"[5379_{m}_WEEKS_CHRONO month-entry trades only] week n share_n_month distinct entry_dates net_mean win sum_net share_month_sum slot_pnl_pooled")
    for wk_ in sorted(wg_m):
        v = wg_m[wk_]; a = agg(v)
        print(f"  {wk_} n={a['n']} share_n_month={a['n']/len(sel):.4f} distinct={a['distinct']} "
              f"entry_dates={len(set(x['ent'] for x in v))} net_mean={a['mean']:+.4f} win={a['win']:.4f} "
              f"sum_net={a['ssum']:+.4f} share_month_sum={a['ssum']/msum:+.4f} slot_pnl_pooled={a['pnl']:+.4f}")

# ---- 重复代码跨月(三目标月之间 + 与余17周其他月) ----
codes_by_month = {m: set(x['i'] for x in month_sel[m]) for m, _, _ in TARGETS}
all_target_codes = set().union(*codes_by_month.values())
print(f"[5379_CROSS_MONTH] target_distinct_union={len(all_target_codes)} "
      + " ".join(f"{m}_distinct={len(codes_by_month[m])}" for m,_,_ in TARGETS))
for m1, m2 in [("2026-04","2026-06"),("2026-04","2026-03"),("2026-06","2026-03")]:
    inter = codes_by_month[m1] & codes_by_month[m2]
    print(f"[5379_OVERLAP {m1}&{m2}] n_codes={len(inter)} codes={','.join(sorted(syms[i] for i in inter)) if inter else '-'}")
triple = codes_by_month["2026-04"] & codes_by_month["2026-06"] & codes_by_month["2026-03"]
print(f"[5379_OVERLAP triple] n_codes={len(triple)} codes={','.join(sorted(syms[i] for i in triple)) if triple else '-'}")
repeat = sorted([i for i in all_target_codes
                 if sum(i in codes_by_month[m] for m,_,_ in TARGETS) >= 2],
                key=lambda i: syms[i])
print(f"[5379_REPEAT_CODES >=2 target months] n_codes={len(repeat)}")
for i in repeat:
    parts = []
    for m, _, _ in TARGETS:
        v = [x for x in month_sel[m] if x['i'] == i]
        if v:
            a = agg(v); parts.append(f"{m}:n={a['n']},sum={a['ssum']:+.4f},mean={a['mean']:+.4f},win={a['win']:.4f},dates={len(set(x['ent'] for x in v))}")
    others = sorted(set(days[x['ent']][:7] for x in rest if x['i'] == i) - set(codes_by_month))
    print(f"  {syms[i]} {ind[i]} " + " | ".join(parts) + f" other_rest_months={','.join(others) if others else '-'}")
for m, _, _ in TARGETS:
    only = codes_by_month[m] - set().union(*[codes_by_month[o] for o,_,_ in TARGETS if o != m])
    sel_only = [x for x in month_sel[m] if x['i'] in only]
    print(f"[5379_{m}_ONLY_CODES] n_codes={len(only)}/{len(codes_by_month[m])} n_trades={len(sel_only)}/{len(month_sel[m])} "
          f"sum={sum(net(x) for x in sel_only):+.4f} share_month_sum={sum(net(x) for x in sel_only)/agg(month_sel[m])['ssum']:+.4f}")

# ---------- P2 支撑读数(同5369口径) ----------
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
print("NOTE industry=static latest-VARYDATE SW L1 F004V, not PIT (UNVERIFIED); UNMAPPED is not an industry; pooled sums double-count 30 seeds, not portfolio return; share_rest_sum denominator is negative, so negative cells have positive share")
print("rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper HOLD 0/30)")
print("formal_pass=0 (5379 two-tail month composition audit only; no filter, no pass claim, frozen unchanged, paper HOLD 0/30)")
print("DONE 5379")
