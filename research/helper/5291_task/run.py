#!/usr/bin/env python3
"""5291 行业beta事件级清单(续5286):548电子3事件与62的2025贡献事件逐笔清单,只审计.
只审计,不立行业过滤、不扫阈值、不选优。口径/数据全沿5279(见其run.py):
 62冻结引擎(T信号T+1收盘买,8槽,持10日,爆发日不进槽,30种子),548冻结build(5)+basket.
 industry-only:逐笔净收益=行业同期等权收益-cost(62同窗收盘->收盘;548入场日收盘->离场收盘,
  差入场日日内段);UNMAPPED以主板等权代,非行业.行业=静态最新VARYDATE申万一级F004V,非PIT未核实.
归因(@0.5%主列):
 548 basket单票序贯,log终值逐笔精确加性:l=log(1+f*(ir-cost)),按行业/入场年分组,
  30种子均值;份额=组贡献/均值log终值.
 62 8槽并行,log终值非逐笔加性:用槽均值近似 A=(1/8)*sum_trades log(1+ir-cost) 逐种子均值,
  分组份额以A为分母,并报A与中位log终值的Jensen差;另做leave-one-out反事实
  (该行业/年份逐笔ir置0、成本照扣)终值中位,548同法. LOIO各组不可加总.
formal_pass=0."""
import os, csv, glob, json, datetime as dt
from collections import Counter, defaultdict
import numpy as np

W = os.path.expanduser("~/workspace/18w-work"); WS = os.path.expanduser("~/workspace")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
COSTS = [0.0025, 0.005, 0.01]
print(f"FUNNEL panel={N} mainboard={int(main.sum())} elig_stockdays={int(elig.sum())} "
      f"mask_stockdays={int(mask.sum())}")

# ---- industry map: 2892/5201 recipe verbatim ----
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
code6 = [s[-6:] for s in syms]
ind = np.array([ind_of_code.get(c, "UNMAPPED") for c in code6])
print(f"SW sources={len(sw_sources)} union_codes={len(_seen)} industries={len(set(ind_of_code.values()))} "
      f"multi_F004V_codes={multi} panel_mapped={int((ind!='UNMAPPED').sum())}/{N} "
      f"rate={(ind!='UNMAPPED').mean():.4f} mainboard_mapped={int(((ind!='UNMAPPED')&main).sum())}/{int(main.sum())} "
      f"rate={((ind!='UNMAPPED')&main).sum()/main.sum():.4f} "
      f"(static latest-VARYDATE SW L1 F004V, VARYDATE semantics UNVERIFIED, not PIT)")

# ---- industry daily EW return (mainboard, traded, non-bad), cumprod ----
inds_sorted = sorted(set(ind[main]) - {"UNMAPPED"})
col = {k: j for j, k in enumerate(inds_sorted)}
ind_col = np.array([col.get(k, -1) for k in ind])
K = len(inds_sorted)
indret = np.zeros((T, K))
valid = main[None, :] & traded & ~bad & (ind_col[None, :] >= 0)
for t in range(1, T):
    v = valid[t]
    cnt = np.bincount(ind_col[v], minlength=K).astype(float)
    ssum = np.bincount(ind_col[v], weights=Rc[t, v], minlength=K)
    indret[t] = np.where(cnt > 0, ssum/np.maximum(cnt, 1), 0.0)
indcum = np.cumprod(1+indret, axis=0)
mktcum = np.cumprod(1+mret)
def ind_window_ret(i, t0, t1):
    """industry EW return close t0 -> close t1; UNMAPPED -> mainboard EW."""
    j = ind_col[i]
    if j < 0: return float(mktcum[t1]/mktcum[t0]-1)
    return float(indcum[t1, j]/indcum[t0, j]-1)


def run62(start="2021-01-04", end="2026-11-30", mode="base", log=False, weights=False, zero_ind=None, zero_year=None):
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T; burst = 0; sigdays = 0
    for t in range(s, e):
        sigdays += 1
        if int(mask[t-1].sum()) > 20: burst += 1; continue
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); fin = np.zeros((30, nc)); mdd = np.zeros((30, nc))
    ntr = np.zeros(30); curves = []; trades = []; wrows = []
    for k in range(30):
        rng = np.random.default_rng(k); cap = np.full((8, nc), 1/8)
        hold = [-1]*8; ent = [0]*8; exd = [0]*8
        eq = np.zeros((e-s+1, nc)); ntl = 0
        for t in range(s, e+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1
                    if mode == "excess": r = r - ind_window_ret(i, ent[j], t)
                    elif mode == "indonly":
                        r = ind_window_ret(i, ent[j], t)
                        if zero_ind is not None and ind[i] in zero_ind: r = 0.0
                        if zero_year is not None and int(days[ent[j]][:4]) in zero_year: r = 0.0
                    cap[j] *= (1+r-np.array(COSTS))
                    if log: trades.append((k, i, ent[j], t, float(P[t, i]/P[ent[j], i]-1)))
                    hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10
            v = cap.copy()
            for j in range(8):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-s] = v.sum(0)
            if weights:
                tot = v[:, 1].sum(); agg = defaultdict(float); cash = 0.0
                for j in range(8):
                    if hold[j] >= 0: agg[ind[hold[j]]] += v[j, 1]/tot
                    else: cash += v[j, 1]/tot
                if agg:
                    top = max(agg.items(), key=lambda kv: kv[1])
                    wrows.append((t, k, top[0], top[1], sum(x*x for x in agg.values()), cash))
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0)
        mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl; curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, burst=burst, sigdays=sigdays, s=s, e=e,
                curves=np.array(curves), trades=trades, wrows=wrows)


# ================= 5291 event-level audit =================
# 62: slot-mean approx contrib per pooled trade = log(1+ir-0.005)/30/8 (5286 caliber).
# Unique event = (stock idx, entry day); same event may repeat across 30 seeds and is
# aggregated, NOT listed seed-by-seed. 548: exact log contrib per taken trade
# = log(1+f*(ir-0.005))/30; unique event = (stock idx, entry day) among taken.
from collections import defaultdict as dd

base = run62(log=True)
bmed = float(np.median(base['fin'][:, 1]))
indo = run62(mode="indonly")
imed = [float(np.median(indo['fin'][:, i])) for i in range(3)]
print(f"REPLICA 62 base@0.5% med={bmed:.4f} target=2.7307 INDONLY 0.25/0.5/1%="
      f"{imed[0]:.4f}/{imed[1]:.4f}/{imed[2]:.4f} target5279/5286=1.7486/1.3181/0.7452 "
      f"p10@0.5={np.percentile(indo['fin'][:,1],10):.4f} p90@0.5={np.percentile(indo['fin'][:,1],90):.4f} "
      f"mdd_med@0.5={np.median(indo['mdd'][:,1]):.4f}")
assert abs(bmed - 2.7307) < 5e-4 and abs(imed[1] - 1.3181) < 5e-4
tr = base['trades']  # (seed, idx, entry_t, exit_t, own_r)
rows62 = []
for k, i, en, ex, r in tr:
    ir = ind_window_ret(i, en, ex)
    rows62.append(dict(seed=k, i=i, en=en, ex=ex, ind=ind[i], yr=int(days[en][:4]),
                       mon=days[en][:7], ir=ir, own=r,
                       l=np.log(1 + ir - 0.005) / 30 / 8,
                       lg=np.log(1 + ir) / 30 / 8))
A = sum(x['l'] for x in rows62); Agross = sum(x['lg'] for x in rows62)
print(f"62 FUNNEL pooled_trades={len(rows62)} per_seed_med={np.median(base['ntr']):.0f} "
      f"uniq_stocks={len(set(x['i'] for x in rows62))} "
      f"uniq_events_i_en={len(set((x['i'],x['en']) for x in rows62))} "
      f"A_net={A:.4f} A_gross={Agross:.4f} cost_drag={Agross-A:.4f} "
      f"mean_log_term={np.mean(np.log(indo['fin'][:,1])):.4f} "
      f"Jensen_gap={A-np.mean(np.log(indo['fin'][:,1])):+.4f}")

r25 = [x for x in rows62 if x['yr'] == 2025]
c25 = sum(x['l'] for x in r25)
print(f"62 2025 RECONCILE contrib={c25:+.4f} target5286=+0.2521 share_of_A={c25/A:+.4f} "
      f"target=1.1662 pooled={len(r25)} per_seed_mean={len(r25)/30:.1f} "
      f"uniq_events={len(set((x['i'],x['en']) for x in r25))} "
      f"uniq_stocks={len(set(x['i'] for x in r25))} "
      f"entry_days={len(set(x['en'] for x in r25))} "
      f"mean_ir={np.mean([x['ir'] for x in r25]):+.4f} "
      f"pos_pooled={sum(1 for x in r25 if x['l']>0)} neg_pooled={sum(1 for x in r25 if x['l']<0)}")
assert abs(c25 - 0.2521) < 5e-4 and abs(c25 / A - 1.1662) < 5e-4

def group_table(tag, rows, key, denom_total, denom_sub):
    g = dd(lambda: [0.0, 0.0, 0, set(), set()])
    for x in rows:
        v = g[x[key]]; v[0] += x['l']; v[1] += x['ir']; v[2] += 1
        v[3].add((x['i'], x['en'])); v[4].add(x['i'])
    pos = sum(v[0] for v in g.values() if v[0] > 0)
    items = sorted(g.items(), key=lambda kv: -kv[1][0])
    print(f"[{tag}] groups={len(items)} pos_sum={pos:+.4f} neg_sum={sum(v[0] for v in g.values() if v[0]<0):+.4f} "
          f"top3_pos_share={sum(v[0] for _,v in items[:3])/pos:.4f} "
          f"top5_pos_share={sum(v[0] for _,v in items[:5])/pos:.4f} "
          f"HHI_pos={sum((v[0]/pos)**2 for _,v in items if v[0]>0):.4f} "
          f"neg_groups={sum(1 for _,v in items if v[0]<0)}")
    for name, (l, irs, n, ue, us) in items:
        print(f"  {tag} {name} pooled={n} uniq_events={len(ue)} uniq_stocks={len(us)} "
              f"mean_ir={irs/n:+.4f} log_contrib={l:+.4f} share_2025={l/denom_sub:+.4f} "
              f"share_A={l/denom_total:+.4f}")
    return items

group_table("62-2025 BY_INDUSTRY", r25, 'ind', A, c25)
group_table("62-2025 BY_MONTH(entry)", r25, 'mon', A, c25)

# unique-event aggregation for 2025 (seed repeats folded; exit checked consistent)
ev62 = {}
for x in r25:
    key = (x['i'], x['en'])
    e = ev62.setdefault(key, dict(i=x['i'], en=x['en'], ex=x['ex'], ind=x['ind'],
                                  ir=x['ir'], own=x['own'], nseed=0, l=0.0, seeds=set()))
    assert e['ex'] == x['ex'] and abs(e['ir'] - x['ir']) < 1e-12
    e['nseed'] += 1; e['l'] += x['l']; e['seeds'].add(x['seed'])
evs = sorted(ev62.values(), key=lambda e: -e['l'])
pos_ev = sum(e['l'] for e in evs if e['l'] > 0)
print(f"62-2025 UNIQ_EVENTS n={len(evs)} pos={sum(1 for e in evs if e['l']>0)} "
      f"neg={sum(1 for e in evs if e['l']<0)} pos_sum={pos_ev:+.4f} "
      f"seed_repeat_max={max(e['nseed'] for e in evs)} "
      f"seed_repeat_mean={np.mean([e['nseed'] for e in evs]):.2f} "
      f"events_in_1seed_only={sum(1 for e in evs if e['nseed']==1)}")
for kk in (5, 10, 20, 50):
    s = sum(e['l'] for e in evs[:kk])
    print(f"62-2025 TOP{kk}_UNIQ_EVENTS contrib={s:+.4f} share_2025net={s/c25:+.4f} "
          f"share_pos={s/pos_ev:+.4f}")
def show_ev(tag, lst):
    for e in lst:
        print(f"  {tag} code={code6[e['i']]} ind={e['ind']} entry={days[e['en']]} exit={days[e['ex']]} "
              f"nseed={e['nseed']}/30 ir={e['ir']:+.4f} own_r={e['own']:+.4f} "
              f"log_contrib={e['l']:+.4f} share_2025={e['l']/c25:+.4f}")
print("62-2025 TOP20 unique events (seed repeats folded, not 911 pooled rows):")
show_ev("62-2025-TOP", evs[:20])
print("62-2025 BOTTOM10 unique events:")
show_ev("62-2025-BOT", evs[-10:][::-1])

# industry-window aggregation: same industry+entry+exit = same ir counted per slot/stock
iw = {}
for x in r25:
    key = (x['ind'], x['en'], x['ex'])
    e = iw.setdefault(key, dict(ind=x['ind'], en=x['en'], ex=x['ex'], ir=x['ir'],
                                pooled=0, stocks=set(), l=0.0))
    e['pooled'] += 1; e['stocks'].add(x['i']); e['l'] += x['l']
iws = sorted(iw.values(), key=lambda e: -e['l'])
print(f"62-2025 IND_WINDOWS n={len(iws)} (vs uniq_events={len(evs)}) "
      f"top5={sum(e['l'] for e in iws[:5]):+.4f} share2025={sum(e['l'] for e in iws[:5])/c25:+.4f} "
      f"top10={sum(e['l'] for e in iws[:10]):+.4f} share2025={sum(e['l'] for e in iws[:10])/c25:+.4f} "
      f"top20={sum(e['l'] for e in iws[:20]):+.4f} share2025={sum(e['l'] for e in iws[:20])/c25:+.4f}")
for e in iws[:10]:
    print(f"  62-2025-INDWIN ind={e['ind']} entry={days[e['en']]} exit={days[e['ex']]} "
          f"pooled_slots={e['pooled']} uniq_stocks={len(e['stocks'])} ir={e['ir']:+.4f} "
          f"log_contrib={e['l']:+.4f} share_2025={e['l']/c25:+.4f}")
print(f"62-2025 TOP20 nseed30_count={sum(1 for e in evs[:20] if e['nseed']==30)}/20 "
      f"all_uniq_nseed30={sum(1 for e in evs if e['nseed']==30)}/{len(evs)}")

# ================= 548 =================
path = f'{W}/548_qturn_lowcold.py'
src = open(path).read(); cut = src.index('out=dict(funnel=funnel')
gg = {}; exec(src[:cut], gg)
assert gg['syms'] == syms and gg['days'] == days
by, sk = gg['build'](5)
ev_all = [x for v in by.values() for x in v]
assert len(ev_all) == 153, len(ev_all)
basket = gg['basket']
runs = [basket(by, sd) for sd in range(30)]
base_med = float(np.median([r['terminal'] for r in runs]))
def prod_terms(cost):
    vals = []
    for r in runs:
        v = 1.0
        for x in r['trades']:
            v *= 1 + x['f'] * (ind_window_ret(x['i'], x['en'], x['ex']) - cost)
        vals.append(v)
    return np.array(vals)
t548 = {c: prod_terms(c) for c in COSTS}
imed548 = [float(np.median(t548[c])) for c in COSTS]
print(f"REPLICA 548 base@0.5% med={base_med:.4f} target=1.9259 events=153 "
      f"taken_med={np.median([len(r['trades']) for r in runs]):.0f} "
      f"INDONLY 0.25/0.5/1%={imed548[0]:.4f}/{imed548[1]:.4f}/{imed548[2]:.4f} "
      f"target5279/5286=1.3962/1.3047/1.1390 p10@0.5={np.percentile(t548[0.005],10):.4f} "
      f"p90@0.5={np.percentile(t548[0.005],90):.4f}")
assert abs(base_med - 1.9259) < 5e-4 and abs(imed548[1] - 1.3047) < 5e-4
rows548 = []
for sd, r in enumerate(runs):
    for x in r['trades']:
        ir = ind_window_ret(x['i'], x['en'], x['ex'])
        rows548.append(dict(seed=sd, i=x['i'], en=x['en'], ex=x['ex'], yr=x['yr'],
                            f=x['f'], own=x['r'], ind=ind[x['i']], ir=ir,
                            l=np.log(1 + x['f'] * (ir - 0.005)) / 30,
                            lg=np.log(1 + x['f'] * ir) / 30))
B = sum(x['l'] for x in rows548); Bgross = sum(x['lg'] for x in rows548)
print(f"548 FUNNEL taken_pooled={len(rows548)} B_net={B:.4f} B_gross={Bgross:.4f} "
      f"cost_drag={Bgross-B:.4f} mean_log_term={np.mean(np.log(t548[0.005])):.4f} "
      f"exact_diff={B-np.mean(np.log(t548[0.005])):+.6f}")
elec = [x for x in rows548 if x['ind'] == '电子']
ce = sum(x['l'] for x in elec)
print(f"548 ELECTRONICS RECONCILE contrib={ce:+.4f} target5286=+0.1046 share_B={ce/B:+.4f} "
      f"target=0.3976 pooled_taken={len(elec)} mean_ir_pooled={np.mean([x['ir'] for x in elec]):+.4f}")
assert abs(ce - 0.1046) < 5e-4 and abs(ce / B - 0.3976) < 5e-4
# unique taken electronics events, seed repeats folded
ev_e = {}
for x in elec:
    key = (x['i'], x['en'])
    e = ev_e.setdefault(key, dict(i=x['i'], en=x['en'], ex=x['ex'], yr=x['yr'], f=x['f'],
                                  ir=x['ir'], own=x['own'], nseed=0, l=0.0))
    assert e['ex'] == x['ex'] and abs(e['ir'] - x['ir']) < 1e-12 and abs(e['f'] - x['f']) < 1e-12
    e['nseed'] += 1; e['l'] += x['l']
elec_uniq = sorted(ev_e.values(), key=lambda e: e['en'])
print(f"548 ELECTRONICS UNIQ_TAKEN_EVENTS n={len(elec_uniq)}")
assert len(elec_uniq) == 3
for e in elec_uniq:
    per = np.log(1 + e['f'] * (e['ir'] - 0.005))
    print(f"  548-ELEC code={code6[e['i']]} entry={days[e['en']]} exit={days[e['ex']]} yr={e['yr']} "
          f"f={e['f']:.4f} nseed_taken={e['nseed']}/30 ir_electronics={e['ir']:+.4f} "
          f"own_r={e['own']:+.4f} log_per_taken_seed={per:+.4f} "
          f"log_contrib_mean={e['l']:+.4f} share_B={e['l']/B:+.4f} share_elec={e['l']/ce:+.4f}")
print(f"548 ELECTRONICS sum_check={sum(e['l'] for e in elec_uniq):+.4f} vs pooled={ce:+.4f}")
# context: electronics events in the full 153 pool, taken or not
pool_e = [x for x in ev_all if ind[x['i']] == '电子']
taken_keys = set(ev_e)
print(f"548 ELECTRONICS POOL153 n={len(pool_e)} uniq_taken={len(taken_keys)} "
      f"pool_not_taken={sum(1 for x in pool_e if (x['i'],x['en']) not in taken_keys)}")
for x in sorted(pool_e, key=lambda x: x['en']):
    ir = ind_window_ret(x['i'], x['en'], x['ex'])
    print(f"  548-ELEC-POOL code={code6[x['i']]} entry={days[x['en']]} exit={days[x['ex']]} "
          f"taken={(x['i'],x['en']) in taken_keys} f={x['f']:.4f} ir={ir:+.4f} own_r={x['r']:+.4f}")

print("NOTE static SW L1 not PIT (UNVERIFIED); UNMAPPED=mainboard EQW proxy, not an industry;")
print("62 attribution slot-mean approx; unique event=(stock,entry) with seed repeats folded;")
print("548 exact log-additive; codes listed are research events, not holdings;")
print("no filter/threshold proposed or scanned; formal_pass=0; rolling_OOS=UNVERIFIED(not run; paper 0/30)")
