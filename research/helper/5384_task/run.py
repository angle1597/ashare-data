#!/usr/bin/env python3
"""5384 62双尾最好/最负3日逐笔构成审计(续5379):04月最好3日与06/03月最负3日
代码/种子重复构成,只审计. 基线余17周1595笔净均-0.0070 Σ-11.1612.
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

# ---------- 5384: 双尾最好/最负3日逐日逐笔构成 ----------
# 定义: 代码-日格=(入场日,代码); 种子覆盖=该格distinct seed数/30; 重复倍数=n/1个代码-日事件
# (池化笔数对独立代码-日事件的放大); 每种子笔数=n/distinct seed(验同一格内是否同种子多槽);
# 单股单日占比=格Σ/当日Σ、格Σ/该月Σ、格Σ/同号gross(当日同号代码格Σ合计/该月同号日Σ合计).
# 独立事件另报distinct(exit,r)组合数: 同格同入场但离场递延可致r不同.
EXPECT = {
 "2026-04": ("best", [("2026-04-24",60,7.5981),("2026-04-27",84,4.8104),("2026-04-23",30,1.9216)], 174, 14.3301, 0.9313),
 "2026-06": ("worst", [("2026-06-15",60,-5.5632),("2026-06-05",30,-5.0629),("2026-06-12",60,-4.8380)], 150, -15.4641, 0.7715),
 "2026-03": ("worst", [("2026-03-27",90,-5.0224),("2026-03-30",60,-2.2073),("2026-03-05",53,-1.2884)], 203, -8.5181, 0.9101),
}
for m, (direction, exp_days, exp_n, exp_sum, exp_gross_share) in EXPECT.items():
    sel = month_sel[m]; msum = agg(sel)['ssum']
    dg, drows = group_rows(sel, lambda x: days[x['ent']])
    assert abs(sum(a['ssum'] for _, a in drows) - msum) < 1e-9
    # 同号日gross(5379口径)
    if direction == "best":
        gross_days = sum(a['ssum'] for _, a in drows if a['ssum'] > 0)
        chosen = sorted(drows, key=lambda kv: -kv[1]['ssum'])[:3]
    else:
        gross_days = sum(a['ssum'] for _, a in drows if a['ssum'] < 0)
        chosen = sorted(drows, key=lambda kv: kv[1]['ssum'])[:3]
    got = [(d, a['n'], round(a['ssum'],4)) for d, a in chosen]
    assert got == exp_days, (m, got, exp_days)
    cn = sum(a['n'] for _, a in chosen); csum = sum(a['ssum'] for _, a in chosen)
    assert cn == exp_n and round(csum,4) == exp_sum and round(csum/gross_days,4) == exp_gross_share, (m,cn,csum,csum/gross_days)
    chosen_trades = [x for d,_ in chosen for x in dg[d]]
    cells = defaultdict(list)
    for x in chosen_trades: cells[(days[x['ent']], x['i'])].append(x)
    print(f"[5384_{m}_{direction}3_SUMMARY] days={','.join(d for d,_ in chosen)} n={cn} share_n_month={cn/len(sel):.4f} "
          f"sum={csum:+.4f} share_month_sum={csum/msum:+.4f} share_same_sign_day_gross={csum/gross_days:+.4f} "
          f"gross_days={gross_days:+.4f} residual_ex3_sum={msum-csum:+.4f} distinct_codes={len(set(x['i'] for x in chosen_trades))} "
          f"code_day_cells={len(cells)} pooled_per_cell={cn/len(cells):.4f} distinct_seeds_union={len(set(x['seed'] for x in chosen_trades))} "
          f"per_seed_n_range={min(sum(1 for x in chosen_trades if x['seed']==k) for k in range(30))}..{max(sum(1 for x in chosen_trades if x['seed']==k) for k in range(30))} "
          f"per_seed_sum_med={med([sum(net(x) for x in chosen_trades if x['seed']==k) for k in range(30)]):+.4f} "
          f"per_seed_sum_range={min(sum(net(x) for x in chosen_trades if x['seed']==k) for k in range(30)):+.4f}..{max(sum(net(x) for x in chosen_trades if x['seed']==k) for k in range(30)):+.4f} formal_pass=0")
    # 逐日逐代码
    for rank, (d, da) in enumerate(chosen, 1):
        v = dg[d]
        cg, crows = group_rows(v, lambda x: x['i'])
        assert abs(sum(a['ssum'] for _, a in crows) - da['ssum']) < 1e-9
        if direction == "best":
            gross_cell = sum(a['ssum'] for _, a in crows if a['ssum'] > 0)
            ordered = sorted(crows, key=lambda kv: -kv[1]['ssum'])
        else:
            gross_cell = sum(a['ssum'] for _, a in crows if a['ssum'] < 0)
            ordered = sorted(crows, key=lambda kv: kv[1]['ssum'])
        hhi_n = sum((a['n']/len(v))**2 for _, a in crows)
        abs_tot = sum(abs(a['ssum']) for _, a in crows)
        hhi_abs = sum((abs(a['ssum'])/abs_tot)**2 for _, a in crows) if abs_tot else 0
        top = ordered[0]
        print(f"[5384_{m}_DAY rank={rank} {d} {iso_week(v[0])}] n={da['n']} share_n_month={da['n']/len(sel):.4f} distinct_codes={da['distinct']} "
              f"net_mean={da['mean']:+.4f} net_med={da['med']:+.4f} win={da['win']:.4f} sum={da['ssum']:+.4f} "
              f"share_month_sum={da['ssum']/msum:+.4f} share_same_sign_day_gross={da['ssum']/gross_days:+.4f} "
              f"slot_pnl_pooled={da['pnl']:+.4f} code_HHI_n={hhi_n:.4f} effN_n={1/hhi_n:.2f} code_HHI_absSum={hhi_abs:.4f} effN_absSum={1/hhi_abs:.2f} "
              f"top_cell={syms[top[0]]} top_share_day_sum={top[1]['ssum']/da['ssum']:+.4f} top_share_same_sign_cell_gross={top[1]['ssum']/gross_cell:+.4f} "
              f"pos_cells={sum(1 for _,a in crows if a['ssum']>0)}/{len(crows)} neg_cells={sum(1 for _,a in crows if a['ssum']<0)}/{len(crows)} "
              f"gross_pos_cells={sum(a['ssum'] for _,a in crows if a['ssum']>0):+.4f} gross_neg_cells={sum(a['ssum'] for _,a in crows if a['ssum']<0):+.4f}")
        print(f"[5384_{m}_{d}_CELLS by {direction} sum] code industry n share_n_day seeds seed_coverage repeat_multiple trades_per_seed max_trades_one_seed net_mean net_med net_min net_max win sum share_day_sum share_month_sum share_same_sign_cell_gross share_same_sign_day_gross distinct_exit_r exit_dates slot_pnl_pooled seed_ids")
        for i, a in ordered:
            cv = cg[i]; seeds = sorted(set(x['seed'] for x in cv))
            per_seed = Counter(x['seed'] for x in cv)
            nets = [net(x) for x in cv]
            exit_r = set((x['ex'], round(x['r'],12)) for x in cv)
            print(f"  {syms[i]} {ind[i]} n={a['n']} share_n_day={a['n']/len(v):.4f} seeds={len(seeds)} seed_coverage={len(seeds)/30:.4f} "
                  f"repeat_multiple={a['n']:.1f} trades_per_seed={a['n']/len(seeds):.4f} max_trades_one_seed={max(per_seed.values())} "
                  f"net_mean={a['mean']:+.4f} net_med={a['med']:+.4f} net_min={min(nets):+.4f} net_max={max(nets):+.4f} win={a['win']:.4f} "
                  f"sum={a['ssum']:+.4f} share_day_sum={a['ssum']/da['ssum']:+.4f} share_month_sum={a['ssum']/msum:+.4f} "
                  f"share_same_sign_cell_gross={(a['ssum']/gross_cell if (a['ssum']>0)==(direction=='best') and gross_cell else 0):+.4f} "
                  f"share_same_sign_day_gross={(a['ssum']/gross_days if (a['ssum']>0)==(direction=='best') else 0):+.4f} "
                  f"distinct_exit_r={len(exit_r)} exit_dates={','.join(sorted(set(days[x['ex']] for x in cv)))} "
                  f"slot_pnl_pooled={a['pnl']:+.4f} seed_ids={','.join(map(str,seeds))}")
    # 3日内代码汇总(跨日重复/种子重叠)
    cg3, crows3 = group_rows(chosen_trades, lambda x: x['i'])
    ordered3 = sorted(crows3, key=lambda kv: -kv[1]['ssum'] if direction=="best" else kv[1]['ssum'])
    print(f"[5384_{m}_{direction}3_CODES by {direction} sum] code industry days_present n share_n_3day seeds_union seed_day_cells repeat_multiple_per_cell net_mean win sum share_3day_sum share_month_sum share_same_sign_day_gross")
    for i, a in ordered3:
        cv = cg3[i]; cell_n = len(set(days[x['ent']] for x in cv))
        print(f"  {syms[i]} {ind[i]} days_present={cell_n}({','.join(sorted(set(days[x['ent']] for x in cv)))}) n={a['n']} share_n_3day={a['n']/cn:.4f} "
              f"seeds_union={len(set(x['seed'] for x in cv))} seed_day_cells={len(set((x['seed'],days[x['ent']]) for x in cv))} "
              f"repeat_multiple_per_cell={a['n']/cell_n:.4f} net_mean={a['mean']:+.4f} win={a['win']:.4f} sum={a['ssum']:+.4f} "
              f"share_3day_sum={a['ssum']/csum:+.4f} share_month_sum={a['ssum']/msum:+.4f} "
              f"share_same_sign_day_gross={(a['ssum']/gross_days if (a['ssum']>0)==(direction=='best') else 0):+.4f}")
    # 种子跨日重叠(同一批种子是否在3日重复出现/持有同代码)
    day_seed = {d: set(x['seed'] for x in dg[d]) for d,_ in chosen}
    day_code_seed = {d: set((x['i'],x['seed']) for x in dg[d]) for d,_ in chosen}
    ds = [d for d,_ in chosen]
    for a_idx in range(3):
        for b_idx in range(a_idx+1,3):
            da_, db_ = ds[a_idx], ds[b_idx]
            inter_s = day_seed[da_] & day_seed[db_]
            inter_cs = day_code_seed[da_] & day_code_seed[db_]
            print(f"[5384_{m}_SEED_OVERLAP {da_}&{db_}] seeds_both_days={len(inter_s)}/30 codes_both_days={len(set(x['i'] for x in dg[da_]) & set(x['i'] for x in dg[db_]))} "
                  f"same_code_same_seed_pairs={len(inter_cs)} same_code_pairs={','.join(sorted(syms[i]+':'+str(s_) for i,s_ in inter_cs)) if inter_cs else '-'}")
    # 全格种子重复分布
    cell_ns = sorted((len(v) for v in cells.values()), reverse=True)
    multi_seed = sum(1 for v in cells.values() if max(Counter(x['seed'] for x in v).values())>1)
    print(f"[5384_{m}_CELL_REPEAT_DIST] cells={len(cells)} cell_n_sorted={','.join(map(str,cell_ns))} "
          f"cells_n_ge20={sum(1 for n_ in cell_ns if n_>=20)} cells_n_10_19={sum(1 for n_ in cell_ns if 10<=n_<20)} cells_n_lt10={sum(1 for n_ in cell_ns if n_<10)} "
          f"cells_with_same_seed_multi_trade={multi_seed} max_cell_n={cell_ns[0]} trades_in_cells_n_ge20={sum(n_ for n_ in cell_ns if n_>=20)} share={sum(n_ for n_ in cell_ns if n_>=20)/cn:.4f}")

# ---------- P2 支撑读数(同5379口径) ----------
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
print("NOTE industry=static latest-VARYDATE SW L1 F004V, not PIT (UNVERIFIED); UNMAPPED is not an industry; pooled sums double-count 30 seeds, not portfolio return; repeat_multiple=n per 1 code-day event")
print("rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper HOLD 0/30)")
print("formal_pass=0 (5384 two-tail best/worst-3-day per-trade composition audit only; no filter, no pass claim, frozen unchanged, paper HOLD 0/30)")
print("DONE 5384")
