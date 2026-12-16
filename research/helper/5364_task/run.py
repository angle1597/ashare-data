#!/usr/bin/env python3
"""5364 62峰->谷负队列构成审计(续5359):1913笔新入场(2026-02-25峰<入场<=2026-07-22谷)
的月份/周/行业/代码构成,只审计.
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

def show(tag, keyfn, order=None, share_base=None):
    groups = defaultdict(list)
    for x in neg: groups[keyfn(x)].append(x)
    keys = order if order is not None else sorted(groups)
    print(f"[{tag}] key n share_n distinct net_mean net_med win sum_net share_sum_net slot_pnl_pooled slot_pnl_per_seed_med")
    for k in keys:
        a = agg(groups[k])
        print(f"  {k} n={a['n']} share_n={a['n']/len(neg):.4f} distinct={a['distinct']} net_mean={a['mean']:+.4f} "
              f"net_med={a['med']:+.4f} win={a['win']:.4f} sum_net={a['ssum']:+.4f} "
              f"share_sum_net={a['ssum']/tot_sum:+.4f} slot_pnl_pooled={a['pnl']:+.4f} slot_pnl_seed_med={a['pnl_seed_med']:+.4f}")
    return groups

# 入场月(5359已有,本项补Σ净/份额/月内代码集中度) + 月内周(ISO周)
month_groups = show("ENTRY_MONTH", lambda x: days[x['ent']][:7])
print("[ENTRY_MONTH_CODE_CONC] month distinct top_code top_code_n top_code_share HHI_n effN top3_share neg_sum_top_code")
for ym in sorted(month_groups):
    sel = month_groups[ym]; cnt = Counter(x['i'] for x in sel)
    top_i, top_n = sorted(cnt.items(), key=lambda kv: (-kv[1], syms[kv[0]]))[0]
    hhi = sum((v / len(sel)) ** 2 for v in cnt.values())
    top3 = sum(v for _, v in sorted(cnt.items(), key=lambda kv: -kv[1])[:3])
    by_code_sum = defaultdict(float)
    for x in sel: by_code_sum[x['i']] += net(x)
    worst_i = min(by_code_sum, key=lambda i: (by_code_sum[i], syms[i]))
    print(f"  {ym} distinct={len(cnt)} top_code={syms[top_i]} top_n={top_n} top_share={top_n/len(sel):.4f} "
          f"HHI={hhi:.4f} effN={1/hhi:.2f} top3_share={top3/len(sel):.4f} "
          f"worst_sum_code={syms[worst_i]} worst_sum={by_code_sum[worst_i]:+.4f} "
          f"worst_sum_share_of_month={by_code_sum[worst_i]/agg(sel)['ssum'] if agg(sel)['ssum'] else float('nan'):+.4f}")
def iso_week(x):
    d = dt.date.fromisoformat(days[x['ent']]); iso = d.isocalendar()
    monday = d - dt.timedelta(days=d.weekday())
    return f"{iso[0]}-W{iso[1]:02d}({monday.isoformat()})"
week_groups = show("ENTRY_ISO_WEEK", iso_week)
wk_rows = [(k, agg(v)) for k, v in week_groups.items()]
print("[ENTRY_WEEK_EXTREMES] worst3_by_sum_net: " +
      " ".join(f"{k}:n={a['n']},mean={a['mean']:+.4f},win={a['win']:.4f},sum={a['ssum']:+.4f}"
               for k, a in sorted(wk_rows, key=lambda kv: kv[1]['ssum'])[:3]) +
      " | best3_by_sum_net: " +
      " ".join(f"{k}:n={a['n']},mean={a['mean']:+.4f},win={a['win']:.4f},sum={a['ssum']:+.4f}"
               for k, a in sorted(wk_rows, key=lambda kv: -kv[1]['ssum'])[:3]) +
      f" | neg_weeks={sum(1 for _,a in wk_rows if a['ssum']<0)}/{len(wk_rows)} "
      f"worst3_week_share_of_sum={sum(a['ssum'] for _,a in sorted(wk_rows, key=lambda kv: kv[1]['ssum'])[:3])/tot_sum:+.4f}")

# 行业构成(按n降序;UNMAPPED单列不算行业)
ind_groups = defaultdict(list)
for x in neg: ind_groups[str(ind[x['i']])].append(x)
ind_order = [k for k, _ in sorted(ind_groups.items(), key=lambda kv: (-len(kv[1]), kv[0]))]
show("INDUSTRY by_n_desc", lambda x: str(ind[x['i']]), order=ind_order)
ind_rows = [(k, agg(v)) for k, v in ind_groups.items() if k != "UNMAPPED"]
unm = agg(ind_groups["UNMAPPED"]) if "UNMAPPED" in ind_groups else None
hhi_ind = sum((len(v) / len(neg)) ** 2 for v in ind_groups.values())
mapped_n = sum(len(v) for k, v in ind_groups.items() if k != "UNMAPPED")
hhi_ind_m = sum((len(v) / mapped_n) ** 2 for k, v in ind_groups.items() if k != "UNMAPPED") if mapped_n else float('nan')
print(f"[INDUSTRY_CONC] n_industries={len(ind_rows)} mapped_n={mapped_n} mapped_share={mapped_n/len(neg):.4f} "
      f"unmapped_n={unm['n'] if unm else 0} HHI_n_incl_unmapped={hhi_ind:.4f} effN={1/hhi_ind:.2f} "
      f"HHI_mapped_only={hhi_ind_m:.4f} effN_mapped={1/hhi_ind_m:.2f} "
      f"top1_share={max(a['n'] for _,a in ind_rows)/len(neg):.4f} "
      f"top3_share={sum(a['n'] for _,a in sorted(ind_rows, key=lambda kv:-kv[1]['n'])[:3])/len(neg):.4f} "
      f"neg_industries_by_sum={sum(1 for _,a in ind_rows if a['ssum']<0)}/{len(ind_rows)}")
for label, pick in [("max_n", max(ind_rows, key=lambda kv: kv[1]['n'])),
                    ("min_sum_net_most_negative", min(ind_rows, key=lambda kv: kv[1]['ssum'])),
                    ("max_sum_net", max(ind_rows, key=lambda kv: kv[1]['ssum']))]:
    k, a = pick
    rest = [x for x in neg if str(ind[x['i']]) != k]; ra = agg(rest)
    print(f"[INDUSTRY_LOIO {label}] industry={k} n={a['n']} share_n={a['n']/len(neg):.4f} net_mean={a['mean']:+.4f} "
          f"sum_net={a['ssum']:+.4f} share_sum_net={a['ssum']/tot_sum:+.4f} | ex_it n={ra['n']} net_mean={ra['mean']:+.4f} "
          f"win={ra['win']:.4f} sum_net={ra['ssum']:+.4f} slot_pnl_pooled={ra['pnl']:+.4f} (vs all net_mean={nets_all.mean():+.4f})")
print("[INDUSTRY_WORST5_BY_SUM] " + " ".join(
    f"{k}:n={a['n']},mean={a['mean']:+.4f},win={a['win']:.4f},sum={a['ssum']:+.4f},share_sum={a['ssum']/tot_sum:+.4f}"
    for k, a in sorted(ind_rows, key=lambda kv: kv[1]['ssum'])[:5]))
print("[INDUSTRY_BEST5_BY_SUM] " + " ".join(
    f"{k}:n={a['n']},mean={a['mean']:+.4f},win={a['win']:.4f},sum={a['ssum']:+.4f},share_sum={a['ssum']/tot_sum:+.4f}"
    for k, a in sorted(ind_rows, key=lambda kv: -kv[1]['ssum'])[:5]))
# 剔除头部负行业累计(只记录构成,不立过滤)
neg_inds_sorted = [k for k, a in sorted(ind_rows, key=lambda kv: kv[1]['ssum']) if a['ssum'] < 0]
for m in (1, 3, 5):
    drop = set(neg_inds_sorted[:m])
    rest = [x for x in neg if str(ind[x['i']]) not in drop]; ra = agg(rest)
    print(f"[INDUSTRY_EX_WORST{m}] drop={','.join(neg_inds_sorted[:m])} n_rest={ra['n']} net_mean_rest={ra['mean']:+.4f} "
          f"win_rest={ra['win']:.4f} sum_net_rest={ra['ssum']:+.4f}")

# 月份 x 行业交叉头部负贡献格
cell_groups = defaultdict(list)
for x in neg: cell_groups[(days[x['ent']][:7], str(ind[x['i']]))].append(x)
cells = [(k, agg(v)) for k, v in cell_groups.items()]
print(f"[MONTH_X_INDUSTRY] cells={len(cells)} cells_n>=10={sum(1 for _,a in cells if a['n']>=10)} "
      f"neg_cells={sum(1 for _,a in cells if a['ssum']<0)}/{len(cells)}")
print("[MONTH_X_INDUSTRY_WORST15_BY_SUM] month|industry n distinct net_mean win sum_net share_sum_net slot_pnl_pooled")
for (ym, k), a in sorted(cells, key=lambda kv: kv[1]['ssum'])[:15]:
    print(f"  {ym}|{k} n={a['n']} distinct={a['distinct']} net_mean={a['mean']:+.4f} win={a['win']:.4f} "
          f"sum_net={a['ssum']:+.4f} share_sum_net={a['ssum']/tot_sum:+.4f} slot_pnl_pooled={a['pnl']:+.4f}")
print("[MONTH_X_INDUSTRY_BEST5_BY_SUM] " + " ".join(
    f"{ym}|{k}:n={a['n']},mean={a['mean']:+.4f},sum={a['ssum']:+.4f}"
    for (ym, k), a in sorted(cells, key=lambda kv: -kv[1]['ssum'])[:5]))
worst_cells = sorted(cells, key=lambda kv: kv[1]['ssum'])
for m in (3, 5, 10):
    print(f"[MONTH_X_INDUSTRY_TOP{m}_NEG_SHARE] sum_top{m}={sum(a['ssum'] for _,a in worst_cells[:m]):+.4f} "
          f"share_of_total_sum={sum(a['ssum'] for _,a in worst_cells[:m])/tot_sum:+.4f} "
          f"n_top{m}={sum(a['n'] for _,a in worst_cells[:m])} share_n={sum(a['n'] for _,a in worst_cells[:m])/len(neg):.4f}")

# distinct代码集中度
code_groups = defaultdict(list)
for x in neg: code_groups[x['i']].append(x)
code_rows = [(i, agg(v)) for i, v in code_groups.items()]
cnt_vals = np.array([a['n'] for _, a in code_rows], float)
hhi_code = float(((cnt_vals / len(neg)) ** 2).sum())
print(f"[CODE_CONC] distinct={len(code_rows)} n={len(neg)} entries_per_code mean={cnt_vals.mean():.4f} med={med(cnt_vals):.1f} "
      f"max={cnt_vals.max():.0f} codes_n>=10={int((cnt_vals>=10).sum())} codes_n>=30={int((cnt_vals>=30).sum())} "
      f"codes_n==1={int((cnt_vals==1).sum())} HHI_n={hhi_code:.4f} effN={1/hhi_code:.2f} "
      f"per_seed_distinct_med={med([len(set(x['i'] for x in neg if x['seed']==k)) for k in range(30)]):.1f} "
      f"per_seed_n_med={med([sum(1 for x in neg if x['seed']==k) for k in range(30)]):.1f}")
for m in (1, 3, 5, 10, 20):
    top = sorted(code_rows, key=lambda kv: (-kv[1]['n'], syms[kv[0]]))[:m]
    print(f"[CODE_TOP{m}_BY_N] share_n={sum(a['n'] for _,a in top)/len(neg):.4f} "
          f"sum_net={sum(a['ssum'] for _,a in top):+.4f} share_sum_net={sum(a['ssum'] for _,a in top)/tot_sum:+.4f} "
          f"codes=" + ",".join(f"{syms[i]}({ind[i]},n={a['n']},mean={a['mean']:+.4f},win={a['win']:.4f},sum={a['ssum']:+.4f})" for i, a in top))
worst_codes = sorted(code_rows, key=lambda kv: kv[1]['ssum'])
print("[CODE_WORST10_BY_SUM] " + " ".join(
    f"{syms[i]}({ind[i]},n={a['n']},mean={a['mean']:+.4f},win={a['win']:.4f},sum={a['ssum']:+.4f},share_sum={a['ssum']/tot_sum:+.4f},"
    f"seeds={len(set(x['seed'] for x in code_groups[i]))},entry_dates={len(set(x['ent'] for x in code_groups[i]))})"
    for i, a in worst_codes[:10]))
print("[CODE_BEST5_BY_SUM] " + " ".join(
    f"{syms[i]}({ind[i]},n={a['n']},mean={a['mean']:+.4f},win={a['win']:.4f},sum={a['ssum']:+.4f})"
    for i, a in sorted(code_rows, key=lambda kv: -kv[1]['ssum'])[:5]))
for m in (1, 3, 5, 10):
    drop = set(i for i, _ in worst_codes[:m])
    rest = [x for x in neg if x['i'] not in drop]; ra = agg(rest)
    print(f"[CODE_EX_WORST{m}_BY_SUM] drop={','.join(syms[i] for i,_ in worst_codes[:m])} n_rest={ra['n']} "
          f"net_mean_rest={ra['mean']:+.4f} win_rest={ra['win']:.4f} sum_net_rest={ra['ssum']:+.4f}")
# 代码x月份:单代码负贡献是否集中在单月
for i, a in worst_codes[:5]:
    bym = defaultdict(list)
    for x in code_groups[i]: bym[days[x['ent']][:7]].append(x)
    print(f"[CODE_MONTHS {syms[i]}] " + " ".join(
        f"{ym}:n={len(v)},mean={np.mean([net(x) for x in v]):+.4f},sum={sum(net(x) for x in v):+.4f}"
        for ym, v in sorted(bym.items())))

# ---------- P2 支撑读数(同5359口径) ----------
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
print("formal_pass=0 (peak-to-trough negative-queue composition audit only; no filter, no pass claim, frozen unchanged, paper HOLD 0/30)")
print("DONE 5364")
