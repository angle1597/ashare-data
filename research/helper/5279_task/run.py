#!/usr/bin/env python3
"""5279 行业集中度:主线持仓行业分布与行业中性后终值(三主线62/548/632).
口径(不改冻结定义、不调参、不新增试次):
 62: 沿5200/5194冻结引擎(T信号T+1收盘买,8槽,持10日,候选>20爆发日不进槽,30种子0-29,
     成本0.25/0.5/1%),基线断言终值中位2.7307@0.5%.
 548/632: 沿冻结脚本 build(5) 事件+basket(30种子,单票序贯非重叠,cap*=1+f*(r-cost)),
     事件数断言153/35,终值断言1.9259/1.5274@0.5%.
行业字段: 2892/5201本地申万一级F004V静态映射(多源并集,每股VARYDATE最大行).
  VARYDATE语义未核实、非严格PIT(当前/最新快照回填历史),行业变更股按最新行业计,
  此为本项核心局限;未映射单列UNMAPPED不算行业.
分布: 62=30种子成交池化+成交个股去重+日NAV行业权重(0.5%列);548/632=事件+种子选中池化.
  HHI=份额平方和(含UNMAPPED为一类,另报已映射内重归一HHI),有效行业数=1/HHI.
行业中性构造(明示,事后审计非规则): 同种子同选股同进出时点逐笔替换收益——
  行业同期收益=该行业主板股(有成交、非|单日|>25%)日等权收益在持仓窗连乘-1
  (62:入场收盘->离场收盘,与个股r同窗;548/632:入场日收盘->离场收盘,个股r为
   入场开盘->离场收盘,差入场日日内段,明示局限);UNMAPPED以主板等权同期收益代.
  中性(超额)终值:逐笔净收益=(r-行业同期收益)-cost后同引擎/同basket复利;
  行业-only对照:逐笔净收益=行业同期收益-cost,看终值里行业beta占多少.
formal_pass=0(集中度审计,不报过线;中性档未做五线+奇偶分半)."""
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

def dist(tag, labels):
    ctr = Counter(labels); tot = len(labels)
    hhi = sum((v/tot)**2 for v in ctr.values())
    mapped = [(k, v) for k, v in ctr.most_common() if k != "UNMAPPED"]
    mt = sum(v for _, v in mapped)
    hhi_m = sum((v/mt)**2 for _, v in mapped) if mt else float('nan')
    print(f"DIST {tag} n={tot} n_ind={len(mapped)} unmapped={ctr.get('UNMAPPED',0)/tot:.4f}({ctr.get('UNMAPPED',0)}) "
          f"HHI={hhi:.4f} effN={1/hhi:.2f} HHI_mapped_only={hhi_m:.4f} effN_mapped={1/hhi_m:.2f} "
          f"top1={mapped[0][0]}={mapped[0][1]/tot:.4f}({mapped[0][1]}) "
          f"top3_share={sum(v for _, v in mapped[:3])/tot:.4f} " +
          " ".join(f"{k}={v/tot:.4f}({v})" for k, v in mapped[:5]))
    return ctr

dist("UNIVERSE mainboard panel stocks", [ind[i] for i in range(N) if main[i]])

# ================= 62 =================
def run62(start="2021-01-04", end="2026-11-30", mode="base", log=False, weights=False):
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
                    elif mode == "indonly": r = ind_window_ret(i, ent[j], t)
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

def show62(tag, o):
    print(f"[62 {tag}] burst={o['burst']}/{o['sigdays']} trades_med={np.median(o['ntr']):.0f} " +
          " ".join(f"cost{c*100:g}% med={np.median(o['fin'][:,i]):.4f} p10={np.percentile(o['fin'][:,i],10):.4f} "
                   f"p90={np.percentile(o['fin'][:,i],90):.4f} mdd_med={np.median(o['mdd'][:,i]):.4f}"
                   for i, c in enumerate(COSTS)))

base = run62(log=True, weights=True); show62("BASE FULL", base)
bmed = float(np.median(base['fin'][:, 1]))
print(f"REPLICA 62 base@0.5% med={bmed:.4f} target5200=2.7307 diff={bmed-2.7307:+.6f}")
assert abs(bmed-2.7307) < 5e-4, "62 replica fail, stop"
tr = base['trades']
print(f"62 FUNNEL seed_trades={len(tr)} uniq_stocks={len(set(i for _, i, *_ in tr))}")
dist("62 seed-trades pooled", [ind[i] for _, i, *_ in tr])
dist("62 uniq traded stocks", [ind[i] for i in set(i for _, i, *_ in tr)])
for name, yr in [("2021-23", (2021, 2023)), ("2024-26", (2024, 2026))]:
    dist(f"62 seed-trades {name}", [ind[i] for _, i, en, *_ in tr if yr[0] <= int(days[en][:4]) <= yr[1]])
wr = base['wrows']
mx = np.array([x[3] for x in wr]); hh = np.array([x[4] for x in wr]); cash = np.array([x[5] for x in wr])
worst = max(wr, key=lambda x: x[3])
topctr = Counter(x[2] for x in wr if x[2] != "UNMAPPED")
print(f"62 NAV_WEIGHT seed_days={len(wr)} daily_max_ind_weight med={np.median(mx):.4f} p90={np.percentile(mx,90):.4f} "
      f"max={mx.max():.4f} max_at={days[worst[0]]}/seed{worst[1]}/{worst[2]} HHI_med={np.median(hh):.4f} "
      f"cash_med={np.median(cash):.4f} most_often_top={topctr.most_common(1)[0][0]}({topctr.most_common(1)[0][1]/len(wr):.4f})")
# per-industry trade gross mean (context)
by_ind = defaultdict(list)
for _, i, en, ex, r in tr: by_ind[ind[i]].append(r)
print("62 IND_TRADE_R " + " ".join(f"{k}:n={len(v)},mean={np.mean(v):+.4f}"
      for k, v in sorted(by_ind.items(), key=lambda kv: -len(kv[1]))[:6]))
exc = run62(mode="excess"); show62("NEUTRAL-excess FULL", exc)
indo = run62(mode="indonly"); show62("INDONLY FULL", indo)
print(f"62 NEUTRAL ratio excess/base@0.5%={np.median(exc['fin'][:,1])/bmed:.4f} "
      f"indonly/base@0.5%={np.median(indo['fin'][:,1])/bmed:.4f}")
for tag, kw in [("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))]:
    show62(f"BASE {tag}", run62(**kw)); show62(f"NEUTRAL-excess {tag}", run62(mode="excess", **kw))
EXPECT62 = {2021: 1.1985, 2022: 1.1476, 2023: 1.0513, 2024: 1.1425, 2025: 1.5663, 2026: 0.8494}
for y in range(2021, 2027):
    kw = dict(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    ob = run62(**kw); oe = run62(mode="excess", **kw)
    assert abs(float(np.median(ob['fin'][:, 1])) - EXPECT62[y]) < 5e-4, f"62 year {y} replica fail"
    print(f"[62 YEAR {y}] base@0.5% med={np.median(ob['fin'][:,1]):.4f} "
          f"neutral_excess@0.5% med={np.median(oe['fin'][:,1]):.4f} trades_med={np.median(ob['ntr']):.0f}")
cur = np.median(base['curves'][:, :, 1], axis=0); dd = days[base['s']:base['e']+1]
lr = np.diff(np.log(cur)); br = mret[base['s']+1:base['e']+1]; wk = {}
for i, x in enumerate(dd[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key, [0.0, 0.0])
    wk[key][0] += lr[i]; wk[key][1] += br[i]
a = np.array([wk[k][0] for k in sorted(wk)]); b = np.array([wk[k][1] for k in sorted(wk)])
ex = a-b
print(f"62 WEEKLY n={len(ex)} excess_mean={ex.mean():.6f} t={ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex))):+.4f} (vs mainboard EQW, median curve)")

# ================= 548 / 632 =================
def mdd_of(curve):
    curve = np.asarray(curve, float); pk = np.maximum.accumulate(curve)
    return float((curve/pk-1).min())

for name, path, expect_n, expect_med in [
        ('548 qturn-lowcold', f'{W}/548_qturn_lowcold.py', 153, 1.9259),
        ('632 bidincseq-lowcold', f'{W}/632_bidincseq_lowcold.py', 35, 1.5274)]:
    src = open(path).read(); cut = src.index('out=dict(funnel=funnel')
    gg = {}; exec(src[:cut], gg)
    assert gg['syms'] == syms and gg['days'] == days, f"{name} panel mismatch"
    by, sk = gg['build'](5)
    ev = [x for v in by.values() for x in v]
    assert len(ev) == expect_n, f'{name} events {len(ev)} != {expect_n}'
    basket, Cf2, O2 = gg['basket'], gg['Cf'], gg['O']
    s_idx, e_idx = gg['s'], gg['e']
    runs = [basket(by, sd) for sd in range(30)]
    print(f"[{name} FUNNEL] events={len(ev)} uniq_stocks={len(set(x['i'] for x in ev))} "
          f"taken_med={np.median([len(r['trades']) for r in runs]):.0f} skips={sk}")
    dist(f"{name} events", [ind[x['i']] for x in ev])
    dist(f"{name} uniq event stocks", [ind[i] for i in set(x['i'] for x in ev)])
    taken = [x for r in runs for x in r['trades']]
    dist(f"{name} seed-taken pooled", [ind[x['i']] for x in taken])
    for tag, yr in [("2021-23", (2021, 2023)), ("2024-26", (2024, 2026))]:
        sel = [x for x in ev if yr[0] <= x['yr'] <= yr[1]]
        if sel: dist(f"{name} events {tag}", [ind[x['i']] for x in sel])
    by_ind = defaultdict(list)
    for x in ev: by_ind[ind[x['i']]].append(x['r'])
    print(f"{name} IND_EVENT_R " + " ".join(f"{k}:n={len(v)},mean={np.mean(v):+.4f}"
          for k, v in sorted(by_ind.items(), key=lambda kv: -len(kv[1]))[:6]))

    def prod_med(trades_list, cost, mode="base"):
        vals = []
        for trs in trades_list:
            v = 1.0
            for x in trs:
                r = x['r']
                if mode != "base":
                    ir = ind_window_ret(x['i'], x['en'], x['ex'])
                    r = r - ir if mode == "excess" else ir
                v *= 1 + x['f']*(r-cost)
            vals.append(v)
        return float(np.median(vals)), float(np.percentile(vals, 10)), float(np.percentile(vals, 90))

    for mode in ["base", "excess", "indonly"]:
        meds = [prod_med([r['trades'] for r in runs], c, mode) for c in COSTS]
        if mode == "base":
            assert abs(meds[1][0] - expect_med) < 5e-4, f'{name} terminal replica {meds[1][0]} vs {expect_med}'
        print(f"[{name} {mode.upper()} FULL] " +
              " ".join(f"cost{c*100:g}% med={md:.4f} p10={p10:.4f} p90={p90:.4f}"
                       for c, (md, p10, p90) in zip(COSTS, meds)))
        if mode == "excess":
            print(f"[{name} NEUTRAL] ratio excess/base@0.5%={meds[1][0]/expect_med:.4f}")
    # daily-mark MDD base @0.5% (5273 method)
    curves = []
    for r in runs:
        eq = np.ones(e_idx-s_idx+1); cap = 1.0; pos = s_idx
        for x in r['trades']:
            en, exx, i = x['en'], x['ex'], x['i']
            eq[pos-s_idx:en-s_idx] = cap
            for t in range(en, exx):
                eq[t-s_idx] = cap*(1+x['f']*(Cf2[t, i]/O2[en, i]-1))
            cap *= 1+x['f']*(x['r']-0.005); eq[exx-s_idx] = cap; pos = exx+1
        eq[pos-s_idx:] = cap; curves.append(eq)
    curves = np.array(curves)
    assert np.allclose(curves[:, -1], [r['terminal'] for r in runs], atol=1e-9)
    fm = np.array([mdd_of(c) for c in curves])
    print(f"[{name} MDD] full_daily_mark@0.5% med={np.median(fm):.4f} worst_seed={fm.min():.4f} "
          f"neutral_mdd=UNVERIFIED(not computed)")
    ctrl_by = gg['control'](5)
    cruns = [basket(ctrl_by, 1000+sd) for sd in range(30)]
    cmed = float(np.median([r['terminal'] for r in cruns]))
    print(f"[{name} CONTROL] random_med@0.5%={cmed:.4f} increment={expect_med-cmed:+.4f} diff_t=UNVERIFIED(not computed)")
    wk2 = defaultdict(list)
    for x in ev: wk2[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x['r']-0.005)
    ws = np.array([np.mean(wk2[k]) for k in sorted(wk2)])
    print(f"[{name} WEEKLY] event_weeks={len(ws)} t={ws.mean()/(ws.std(ddof=1)/np.sqrt(len(ws))):+.4f}")
    for tag, mfn in [("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024)]:
        sel = [[x for x in r['trades'] if mfn(x['yr'])] for r in runs]
        print(f"[{name} SEG {tag}] base@0.5% med={prod_med(sel, 0.005)[0]:.4f} "
              f"neutral_excess@0.5% med={prod_med(sel, 0.005, 'excess')[0]:.4f}")
    for y in range(2021, 2027):
        sel = [[x for x in r['trades'] if x['yr'] == y] for r in runs]
        nev = sum(1 for x in ev if x['yr'] == y)
        print(f"[{name} YEAR {y}] events={nev} base@0.5% med={prod_med(sel, 0.005)[0]:.4f} "
              f"neutral_excess@0.5% med={prod_med(sel, 0.005, 'excess')[0]:.4f}")

print("NOTE industry=static latest-VARYDATE SW L1 F004V, not PIT (UNVERIFIED); UNMAPPED neutral uses mainboard EQW;")
print("548/632 industry window=close(entry day)->close(exit) vs stock open(entry)->close(exit), intraday entry-day gap remains")
print("formal_pass=0 (industry concentration/neutral audit only; no five-line/split-half on neutral, no pass claim)")
print("rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper 0/30)")
