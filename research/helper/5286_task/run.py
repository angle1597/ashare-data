#!/usr/bin/env python3
"""5286 行业beta构成审计(续5279):62/548 industry-only终值的行业与年份构成.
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


# ================= audit helpers =================
def attrib(tag, rows, denom, loio):
    """rows: (group, l_contrib_per_seed, ir, n_weight) already per-seed scaled contrib.
    loio: dict group->terminal median with group zeroed. denom: total log approx/mean."""
    g = defaultdict(lambda: [0.0, 0.0, 0])
    for grp, l, ir in rows:
        g[grp][0] += l; g[grp][1] += ir; g[grp][2] += 1
    pos = sum(v[0] for v in g.values() if v[0] > 0)
    items = sorted(g.items(), key=lambda kv: -kv[1][0])
    print(f"[{tag}] groups={len(items)} denom_log={denom:.4f} pos_sum={pos:.4f} "
          f"top1_pos_share={items[0][1][0]/pos:.4f} top3_pos_share={sum(v[0] for _,v in items[:3])/pos:.4f} "
          f"top5_pos_share={sum(v[0] for _,v in items[:5])/pos:.4f} "
          f"HHI_pos={sum((v[0]/pos)**2 for _,v in items if v[0]>0):.4f} "
          f"neg_groups={sum(1 for _,v in items if v[0]<0)}")
    for grp, (l, irs, n) in items:
        lt = loio.get(grp)
        print(f"  {tag} {grp} n_pooled={n} mean_ir={irs/n:+.4f} log_contrib={l:+.4f} "
              f"share_of_denom={l/denom:+.4f}" +
              (f" LOIO_term_med={lt:.4f} LOIO_dlog_vs_fullmed={np.log(lt)-np.log(loio['_full']):+.4f}" if lt else ""))
    return items

# ================= 62 =================
base = run62(log=True)
bmed = float(np.median(base['fin'][:, 1]))
print(f"REPLICA 62 base@0.5% med={bmed:.4f} target=2.7307")
assert abs(bmed - 2.7307) < 5e-4
indo = run62(mode="indonly")
imed = [float(np.median(indo['fin'][:, i])) for i in range(3)]
print(f"REPLICA 62 INDONLY med 0.25/0.5/1% = {imed[0]:.4f}/{imed[1]:.4f}/{imed[2]:.4f} "
      f"target5279=1.7486/1.3181/0.7452 p10@0.5={np.percentile(indo['fin'][:,1],10):.4f} "
      f"p90@0.5={np.percentile(indo['fin'][:,1],90):.4f} mdd_med@0.5={np.median(indo['mdd'][:,1]):.4f}")
assert abs(imed[1] - 1.3181) < 5e-4
tr = base['trades']
rows62 = []
for k, i, en, ex, r in tr:
    ir = ind_window_ret(i, en, ex)
    rows62.append((ind[i], int(days[en][:4]), ir, np.log(1 + ir - 0.005) / 30 / 8,
                   np.log(1 + ir) / 30 / 8))
A = sum(x[3] for x in rows62); Agross = sum(x[4] for x in rows62)
print(f"62 FUNNEL seed_trades={len(tr)} uniq={len(set(i for _,i,*_ in tr))} "
      f"A_slotmean_log_net={A:.4f} A_gross={Agross:.4f} cost_drag_log={Agross-A:.4f} "
      f"median_log_term={np.log(imed[1]):.4f} mean_log_term={np.mean(np.log(indo['fin'][:,1])):.4f} "
      f"Jensen_gap_A_minus_meanlog={A-np.mean(np.log(indo['fin'][:,1])):+.4f}")
inds62 = sorted(set(x[0] for x in rows62))
loio_ind = {'_full': imed[1]}
for gname in inds62:
    loio_ind[gname] = float(np.median(run62(mode="indonly", zero_ind={gname})['fin'][:, 1]))
attrib("62 BY_INDUSTRY", [(x[0], x[3], x[2]) for x in rows62], A, loio_ind)
loio_yr = {'_full': imed[1]}
for y in range(2021, 2027):
    loio_yr[y] = float(np.median(run62(mode="indonly", zero_year={y})['fin'][:, 1]))
attrib("62 BY_YEAR(entry)", [(x[1], x[3], x[2]) for x in rows62], A, loio_yr)
# industry x period cells
cells = defaultdict(float); celln = defaultdict(int)
for gname, y, ir, l, lg in rows62:
    key = (gname, "2021-23" if y <= 2023 else "2024-26")
    cells[key] += l; celln[key] += 1
print("62 INDxPERIOD top10 cells: " + " ".join(
    f"{k[0]}/{k[1]}:{v:+.4f}(n={celln[k]},share={v/A:+.3f})"
    for k, v in sorted(cells.items(), key=lambda kv: -kv[1])[:10]))
for per in ["2021-23", "2024-26"]:
    sub = [(x[0], x[3], x[2]) for x in rows62 if ("2021-23" if x[1] <= 2023 else "2024-26") == per]
    attrib(f"62 BY_INDUSTRY {per}", sub, sum(x[1] for x in sub), {})

# ================= 548 =================
path = f'{W}/548_qturn_lowcold.py'
src = open(path).read(); cut = src.index('out=dict(funnel=funnel')
gg = {}; exec(src[:cut], gg)
assert gg['syms'] == syms and gg['days'] == days
by, sk = gg['build'](5)
ev = [x for v in by.values() for x in v]
assert len(ev) == 153, len(ev)
basket = gg['basket']
runs = [basket(by, sd) for sd in range(30)]
base_med = float(np.median([r['terminal'] for r in runs]))
print(f"REPLICA 548 base@0.5% med={base_med:.4f} target=1.9259 events=153 taken_med="
      f"{np.median([len(r['trades']) for r in runs]):.0f}")
assert abs(base_med - 1.9259) < 5e-4

def prod_terms(cost, zero_ind=None, zero_year=None):
    vals = []
    for r in runs:
        v = 1.0
        for x in r['trades']:
            ir = ind_window_ret(x['i'], x['en'], x['ex'])
            if zero_ind is not None and ind[x['i']] in zero_ind: ir = 0.0
            if zero_year is not None and x['yr'] in zero_year: ir = 0.0
            v *= 1 + x['f'] * (ir - cost)
        vals.append(v)
    return np.array(vals)

t548 = {c: prod_terms(c) for c in COSTS}
imed548 = [float(np.median(t548[c])) for c in COSTS]
print(f"REPLICA 548 INDONLY med 0.25/0.5/1% = {imed548[0]:.4f}/{imed548[1]:.4f}/{imed548[2]:.4f} "
      f"target5279=1.3962/1.3047/1.1390 p10@0.5={np.percentile(t548[0.005],10):.4f} "
      f"p90@0.5={np.percentile(t548[0.005],90):.4f}")
assert abs(imed548[1] - 1.3047) < 5e-4
rows548 = []
for r in runs:
    for x in r['trades']:
        ir = ind_window_ret(x['i'], x['en'], x['ex'])
        rows548.append((ind[x['i']], x['yr'], ir,
                        np.log(1 + x['f'] * (ir - 0.005)) / 30,
                        np.log(1 + x['f'] * ir) / 30))
B = sum(x[3] for x in rows548); Bgross = sum(x[4] for x in rows548)
print(f"548 FUNNEL taken_pooled={len(rows548)} mean_log_term={np.mean(np.log(t548[0.005])):.4f} "
      f"B_sum_contrib={B:.4f} (exact, diff={B-np.mean(np.log(t548[0.005])):+.6f}) "
      f"B_gross={Bgross:.4f} cost_drag_log={Bgross-B:.4f} median_log_term={np.log(imed548[1]):.4f}")
loio548 = {'_full': imed548[1]}
for gname in sorted(set(x[0] for x in rows548)):
    loio548[gname] = float(np.median(prod_terms(0.005, zero_ind={gname})))
attrib("548 BY_INDUSTRY", [(x[0], x[3], x[2]) for x in rows548], B, loio548)
loio548y = {'_full': imed548[1]}
for y in range(2021, 2027):
    loio548y[y] = float(np.median(prod_terms(0.005, zero_year={y})))
attrib("548 BY_YEAR(entry)", [(x[1], x[3], x[2]) for x in rows548], B, loio548y)
cells = defaultdict(float); celln = defaultdict(int)
for gname, y, ir, l, lg in rows548:
    key = (gname, "2021-23" if y <= 2023 else "2024-26")
    cells[key] += l; celln[key] += 1
print("548 INDxPERIOD top10 cells: " + " ".join(
    f"{k[0]}/{k[1]}:{v:+.4f}(n={celln[k]},share={v/B:+.3f})"
    for k, v in sorted(cells.items(), key=lambda kv: -kv[1])[:10]))
for per in ["2021-23", "2024-26"]:
    sub = [(x[0], x[3], x[2]) for x in rows548 if ("2021-23" if x[1] <= 2023 else "2024-26") == per]
    attrib(f"548 BY_INDUSTRY {per}", sub, sum(x[1] for x in sub), {})
# event-level (unselected) industry ir context
ev_ir = [(ind[x['i']], ind_window_ret(x['i'], x['en'], x['ex'])) for x in ev]
print(f"548 EVENTS n=153 mean_ir={np.mean([v for _,v in ev_ir]):+.4f} "
      f"taken_mean_ir={np.mean([x[2] for x in rows548]):+.4f}")

# unique taken events per industry (548: pooled n inflates by seed repetition)
uniq548 = defaultdict(set)
for r in runs:
    for x in r['trades']: uniq548[ind[x['i']]].add((x['i'], x['en']))
print("548 UNIQ_TAKEN_EVENTS " + " ".join(f"{k}={len(v)}" for k, v in
      sorted(uniq548.items(), key=lambda kv: -len(kv[1]))))
uniq62 = defaultdict(set)
for k, i, en, ex, r in tr: uniq62[ind[i]].add(i)
print("62 UNIQ_STOCKS_BY_IND top8 " + " ".join(f"{k}={len(v)}" for k, v in
      sorted(uniq62.items(), key=lambda kv: -len(kv[1]))[:8]))

print("NOTE static SW L1 not PIT (UNVERIFIED); UNMAPPED=mainboard EQW proxy, not an industry;")
print("62 attribution is slot-mean approximation (Jensen gap printed); 548 exact log-additive;")
print("LOIO zeroes group ir, cost still charged; LOIO deltas are not additive across groups;")
print("no industry filter proposed/tested; formal_pass=0; rolling_OOS=UNVERIFIED(not run; paper 0/30)")
