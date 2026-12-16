#!/usr/bin/env python3
"""5354 行业集中度审计:候选(入选前)行业分布与单一行业驱动检查(三主线62/548/632).
区别于5279(成交/持仓分布+行业中性)与5286(industry-only构成):本项看入选前候选池.
 62候选:信号日mask[t-1];入场可进候选=mask[t-1]&traded[t]&~luS[t]&elig[t],
   分爆发日(mask数>20,不进槽)与非爆发日(实际可进池);沿5200引擎断言终值2.7307@0.5%.
 548/632候选=冻结脚本build(5)事件(153/35),对照种子选中池化;终值断言1.9259/1.5274.
行业:5279/5286同口径本地申万一级F004V静态映射(每股VARYDATE最大行);
  VARYDATE语义未核实、非严格PIT,最新快照回填历史,变更股按最新行业计;未映射单列UNMAPPED.
驱动检查(只记录事实):候选前向收益按行业 n/份额/均值/收益和/净和份额/正和份额,
  剔除最大计数行业与最大收益和行业后候选均值;62前向收益=入场收盘->t+10收盘假设收益
  (不含出场顺延/槽位/成本,非策略收益);548/632用事件r(开盘->5日收盘,未扣成本).
formal_pass=0(只审计,不立行业过滤、不改冻结、不报过线)."""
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

def dist(tag, labels):
    ctr = Counter(labels); tot = len(labels)
    hhi = sum((v/tot)**2 for v in ctr.values())
    mapped = [(k, v) for k, v in ctr.most_common() if k != "UNMAPPED"]
    mt = sum(v for _, v in mapped)
    hhi_m = sum((v/mt)**2 for _, v in mapped) if mt else float('nan')
    top1 = f"{mapped[0][0]}={mapped[0][1]/tot:.4f}({mapped[0][1]})" if mapped else "none_mapped"
    print(f"DIST {tag} n={tot} n_ind={len(mapped)} unmapped={ctr.get('UNMAPPED',0)/tot:.4f}({ctr.get('UNMAPPED',0)}) "
          f"HHI={hhi:.4f} effN={1/hhi:.2f} HHI_mapped_only={hhi_m:.4f} effN_mapped={1/hhi_m if mt else float('nan'):.2f} "
          f"top1={top1} "
          f"top3_share={sum(v for _, v in mapped[:3])/tot:.4f} " +
          " ".join(f"{k}={v/tot:.4f}({v})" for k, v in mapped[:5]))
    return ctr

dist("UNIVERSE mainboard panel stocks", [ind[i] for i in range(N) if main[i]])

# ================= 62 candidates (pre-selection) =================
_s = days.index(next(x for x in days if x >= "2021-01-04"))
_e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
sig_cand=[]; entry_cand=[]; burst_cand=[]; daily=[]
for t in range(_s, _e):
    m_idx=np.where(mask[t-1])[0]
    e_idx=np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    burst = len(m_idx) > 20
    sig_cand += [(t,int(i)) for i in m_idx]
    (burst_cand if burst else entry_cand).extend((t,int(i)) for i in e_idx)
    if not burst and len(e_idx):
        ctr=Counter(ind[i] for i in e_idx); tot=len(e_idx)
        top=max(((k,v) for k,v in ctr.items() if k!="UNMAPPED"), key=lambda kv:kv[1], default=("UNMAPPED",0))
        daily.append((t,tot,top[0],top[1]/tot,sum((v/tot)**2 for v in ctr.values())))
print(f"62 CAND_FUNNEL signal_days={_e-_s} signal_cand_stockdays={len(sig_cand)} "
      f"entry_eligible_nonburst={len(entry_cand)} entry_eligible_burst_excluded={len(burst_cand)} "
      f"nonburst_days_with_cand={len(daily)}")
def driver(tag, pairs):
    """pairs=[(industry, forward_r)]; print count/return-sum concentration, LOIO means."""
    by=defaultdict(list)
    for k,r in pairs: by[k].append(r)
    tot=len(pairs); net=sum(r for _,r in pairs); pos=sum(v for rs in by.values() for v in rs if v>0)
    rows=sorted(by.items(), key=lambda kv:-len(kv[1]))
    print(f"DRIVER {tag} n={tot} mean_r={net/tot:+.4f} net_sum={net:+.4f} pos_sum={pos:.4f} "
          + " ".join(f"{k}:n={len(v)}({len(v)/tot:.4f}),mean={np.mean(v):+.4f},sum={sum(v):+.4f},"
                     f"net_share={sum(v)/net if net else float('nan'):+.4f},"
                     f"pos_share={sum(x for x in v if x>0)/pos if pos else float('nan'):.4f}"
                     for k,v in rows[:5]))
    bysum=sorted(((k,v) for k,v in by.items() if k!="UNMAPPED"), key=lambda kv:-sum(kv[1]))  # UNMAPPED is not an industry
    print(f"DRIVER_TOPSUM {tag} " + " ".join(f"{k}:n={len(v)},sum={sum(v):+.4f},net_share={sum(v)/net if net else float('nan'):+.4f}" for k,v in bysum[:3])
          + f" top3sum_net_share={sum(sum(v) for _,v in bysum[:3])/net if net else float('nan'):+.4f}")
    top_count=[kv for kv in rows if kv[0]!="UNMAPPED"][0][0]
    for label,k in [("ex_top_count",top_count),("ex_top_sum",bysum[0][0])]:
        rest=[r for kk,r in pairs if kk!=k]
        print(f"DRIVER_LOIO {tag} {label}={k} n_rest={len(rest)} mean_r_rest={np.mean(rest):+.4f} vs_all={net/tot:+.4f}")
    return by
dist("62 signal candidates pooled", [ind[i] for _,i in sig_cand])
dist("62 entry-eligible nonburst candidates pooled", [ind[i] for _,i in entry_cand])
dist("62 entry-eligible burst-day candidates (excluded)", [ind[i] for _,i in burst_cand])
dist("62 entry-eligible nonburst uniq stocks", [ind[i] for i in set(i for _,i in entry_cand)])
for name,yr in [("2021-23",(2021,2023)),("2024-26",(2024,2026))]:
    dist(f"62 entry-eligible nonburst {name}", [ind[i] for t,i in entry_cand if yr[0]<=int(days[t][:4])<=yr[1]])
for y in range(2021,2027):
    sel=[ind[i] for t,i in entry_cand if int(days[t][:4])==y]
    if sel: dist(f"62 entry-eligible nonburst {y}", sel)
dc=np.array([x[1] for x in daily],float); dm=np.array([x[3] for x in daily]); dh=np.array([x[4] for x in daily])
topctr=Counter(x[2] for x in daily)
print(f"62 CAND_DAILY nonburst_days={len(daily)} cand_per_day med={np.median(dc):.1f} p90={np.percentile(dc,90):.1f} max={dc.max():.0f} "
      f"daily_top_ind_share med={np.median(dm):.4f} p90={np.percentile(dm,90):.4f} max={dm.max():.4f} "
      f"daily_HHI med={np.median(dh):.4f} most_often_top={topctr.most_common(1)[0][0]}({topctr.most_common(1)[0][1]/len(daily):.4f} of days)")
big=[x for x in daily if x[1]>=5]
if big:
    bm=np.array([x[3] for x in big]); bh=np.array([x[4] for x in big])
    print(f"62 CAND_DAILY_GE5 days={len(big)} daily_top_ind_share med={np.median(bm):.4f} p90={np.percentile(bm,90):.4f} max={bm.max():.4f} daily_HHI med={np.median(bh):.4f}")
fwd=[(ind[i], float(P[t+10,i]/P[t,i]-1)) for t,i in entry_cand if t+10<=_e]
print(f"62 CAND_FWD entry_close_to_t+10_close n={len(fwd)} excluded_truncated={len(entry_cand)-len(fwd)} (hypothetical, no cost/deferral/slots)")
driver("62 entry-eligible nonburst candidates fwd10", fwd)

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
for tag, kw in [("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))]:
    show62(f"BASE {tag}", run62(**kw))
EXPECT62 = {2021: 1.1985, 2022: 1.1476, 2023: 1.0513, 2024: 1.1425, 2025: 1.5663, 2026: 0.8494}
for y in range(2021, 2027):
    kw = dict(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    ob = run62(**kw)
    assert abs(float(np.median(ob['fin'][:, 1])) - EXPECT62[y]) < 5e-4, f"62 year {y} replica fail"
    print(f"[62 YEAR {y}] base@0.5% med={np.median(ob['fin'][:,1]):.4f} trades_med={np.median(ob['ntr']):.0f}")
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
    driver(f"{name} candidate events r", [(ind[x['i']], float(x['r'])) for x in ev])
    for y in range(2021,2027):
        sel=[ind[x['i']] for x in ev if x['yr']==y]
        if sel: dist(f"{name} events {y}", sel)

    def prod_med(trades_list, cost):
        vals = []
        for trs in trades_list:
            v = 1.0
            for x in trs: v *= 1 + x['f']*(x['r']-cost)
            vals.append(v)
        return float(np.median(vals)), float(np.percentile(vals, 10)), float(np.percentile(vals, 90))
    meds = [prod_med([r['trades'] for r in runs], c) for c in COSTS]
    assert abs(meds[1][0] - expect_med) < 5e-4, f'{name} terminal replica {meds[1][0]} vs {expect_med}'
    print(f"[{name} BASE FULL] " +
          " ".join(f"cost{c*100:g}% med={md:.4f} p10={p10:.4f} p90={p90:.4f}"
                   for c, (md, p10, p90) in zip(COSTS, meds)))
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
          f"")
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
        print(f"[{name} SEG {tag}] base@0.5% med={prod_med(sel, 0.005)[0]:.4f}")
    for y in range(2021, 2027):
        sel = [[x for x in r['trades'] if x['yr'] == y] for r in runs]
        nev = sum(1 for x in ev if x['yr'] == y)
        print(f"[{name} YEAR {y}] events={nev} base@0.5% med={prod_med(sel, 0.005)[0]:.4f}")

print("NOTE industry=static latest-VARYDATE SW L1 F004V, not PIT (UNVERIFIED); UNMAPPED is not an industry")
print("NOTE 62 candidate fwd10 is hypothetical close-to-close, no cost/deferral/slot constraint; not strategy return")
print("formal_pass=0 (candidate industry concentration audit only; no industry filter, no pass claim)")
print("rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper 0/30)")
