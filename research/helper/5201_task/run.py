#!/usr/bin/env python3
"""5201 62池行业集中度: 各期行业权重上限 + 剔除最大行业后终值.

引擎逐字复用5194/5193冻结口径(3071/5017爆发日版): 主板含退市 PIT逐日isST剔除
上市>=120日 价>=3 近60日无|单日|>25%; 候选=r20分位>0.6+amt20分位<=0.2+off60分位<=0.2;
T信号 T+1收盘买 8槽等权 持10日收盘卖 封跌停/停牌顺延 信号日候选>20爆发日不进槽
无大盘门 30种子0-29 成本0.25/0.5/1%. 基线对账2.7307@0.5%.
行业: 2892本地申万一级F004V静态映射(19源并集, 每股VARYDATE最大行; VARYDATE语义未核实
非严格PIT, 未映射单列UNMAPPED不算行业).
权重: 0.5%成本列日NAV口径, 槽市值/总NAV按行业聚合(空槽=现金), 30种子x逐日;
各期报日最大行业权重的中位/p90/最大值及最大行业交易份额. 期=全期/两段/逐年(入场年).
剔除最大行业(全期种子交易份额最大已映射行业)两口径诊断, 非规则不立过滤:
 A冻结池: elig/mask/爆发日冻结, 仅候选删该行业后同种子重跑(替补进槽);
 B面板重构: 该行业面板股整体剔除后重算elig分位/mask/爆发日再重跑(含池重构扰动).
71项行业中性化已测不采纳(承任务说明), 本项只审计集中度.
依赖本地 ~/workspace/18w-work 两面板 + 本地申万行源(同2892配方).
"""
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
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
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
elig0 = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
        & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def make_mask(elig):
    def pct(x):
        P = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
        return P
    return elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
mask0 = make_mask(elig0)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
COSTS = [0.0025, 0.005, 0.01]

# ---- industry map: 2892 recipe verbatim ----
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
    _codes = set(r["code"] for r in _rows); _seen |= _codes
    for r in _rows:
        if r["F004V"]: sw_rows_by_code[r["code"]].append(r)
ind_of_code = {c: sorted(rs, key=lambda r: r["VARYDATE"])[-1]["F004V"]
               for c, rs in sw_rows_by_code.items()}
multi = sum(1 for rs in sw_rows_by_code.values() if len(set(r["F004V"] for r in rs)) > 1)
code6 = [s[-6:] for s in syms]
ind = np.array([ind_of_code.get(c, "UNMAPPED") for c in code6])
print(f"SW sources={len(sw_sources)} union_codes={len(_seen)} industries={len(set(ind_of_code.values()))} "
      f"multi_F004V_codes={multi} panel_mapped={int((ind!='UNMAPPED').sum())}/{N} "
      f"rate={(ind!='UNMAPPED').mean():.4f} (static latest-VARYDATE, VARYDATE semantics unverified, not PIT)")

def run(mask, elig, start="2021-01-04", end="2026-11-30", nsim=30,
        excl_ind=None, log=False, weights=False):
    """5194 engine; excl_ind: drop that industry from candidates only (frozen pool)."""
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T; burst = 0; sigdays = 0
    for t in range(s, e):
        sigdays += 1
        if int(mask[t-1].sum()) > 20: burst += 1; continue
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if excl_ind is not None: idx = np.array([i for i in idx if ind[i] != excl_ind])
        if len(idx): cands[t] = idx
    nc = len(COSTS); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc))
    ntr = np.zeros(nsim); curves = []; trades = []; wrows = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, nc), 1/8)
        hold = [-1]*8; ent = [0]*8; exd = [0]*8
        eq = np.zeros((e-s+1, nc)); ntl = 0
        for t in range(s, e+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS))
                    if log: trades.append((k, i, ent[j], t, r))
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
            if weights:  # 0.5% column NAV weights by industry
                tot = v[:, 1].sum(); agg = defaultdict(float); cash = 0.0
                for j in range(8):
                    if hold[j] >= 0: agg[ind[hold[j]]] += v[j, 1]/tot
                    else: cash += v[j, 1]/tot
                if agg:
                    top = max(agg.items(), key=lambda kv: kv[1])
                    hhi = sum(x*x for x in agg.values())
                    wrows.append((t, k, top[0], top[1], hhi, cash, len(agg)))
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0)
        mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl; curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, burst=burst, sigdays=sigdays, s=s, e=e,
                curves=np.array(curves), trades=trades, wrows=wrows)

def show(tag, o):
    print(f"[{tag}] burst={o['burst']}/{o['sigdays']} trades_med={np.median(o['ntr']):.0f} " +
          " ".join(f"cost{c*100:g}% med={np.median(o['fin'][:,i]):.4f} "
                   f"p10={np.percentile(o['fin'][:,i],10):.4f} p90={np.percentile(o['fin'][:,i],90):.4f} "
                   f"mdd_med={np.median(o['mdd'][:,i]):.4f}" for i, c in enumerate(COSTS)))

base = run(mask0, elig0, log=True, weights=True); show("BASE FULL", base)
bmed = float(np.median(base['fin'][:, 1]))
print(f"REPLICA base@0.5% med={bmed:.4f} target5194/3071=2.7307 diff={bmed-2.7307:+.6f}")
assert abs(bmed-2.7307) < 5e-4, "replica fail, stop"

# ---- trade-share by industry, full + periods (entry year) ----
tr = base['trades']
def period_of(t):
    y = int(days[t][:4]); return y
periods = [("FULL", None), ("2021-23", (2021, 2023)), ("2024-26", (2024, 2026))] + \
          [(str(y), (y, y)) for y in range(2021, 2027)]
print(f"TRADES total_seed_trades={len(tr)} uniq={len(set(i for _, i, *_ in tr))}")
top_full = None
for name, yr in periods:
    sel = [x for x in tr if yr is None or yr[0] <= period_of(x[2]) <= yr[1]]
    ctr = Counter(ind[i] for _, i, *_ in sel); tot = len(sel)
    mapped = [(k, v) for k, v in ctr.most_common() if k != "UNMAPPED"]
    hhi = sum((v/tot)**2 for v in ctr.values())
    print(f"TRADE_SHARE {name} n={tot} unmapped={ctr.get('UNMAPPED',0)/tot:.4f} HHI_incl_unmapped={hhi:.4f} " +
          " ".join(f"{k}={v/tot:.4f}({v})" for k, v in mapped[:3]))
    if name == "FULL": top_full = mapped[0][0]

# ---- daily NAV industry weight cap per period ----
wr = base['wrows']
for name, yr in periods:
    sel = [x for x in wr if yr is None or yr[0] <= period_of(x[0]) <= yr[1]]
    mx = np.array([x[3] for x in sel]); hh = np.array([x[4] for x in sel])
    cash = np.array([x[5] for x in sel])
    worst = max(sel, key=lambda x: x[3])
    topctr = Counter(x[2] for x in sel if x[2] != "UNMAPPED")
    print(f"WEIGHT_CAP {name} seed_days={len(sel)} daily_max_ind_weight med={np.median(mx):.4f} "
          f"p90={np.percentile(mx,90):.4f} max={mx.max():.4f} max_at={days[worst[0]]}/seed{worst[1]}/{worst[2]} "
          f"HHI_med={np.median(hh):.4f} cash_med={np.median(cash):.4f} "
          f"most_often_top={topctr.most_common(1)[0][0]}({topctr.most_common(1)[0][1]/len(sel):.4f} of seed-days)")

print(f"TOP_INDUSTRY full_trade_share_max={top_full} panel_n={int((ind==top_full).sum())}")
# A frozen-pool candidate exclusion
exA = run(mask0, elig0, excl_ind=top_full, log=True); show(f"EXCL_A frozen-pool minus {top_full} FULL", exA)
left = sum(1 for _, i, *_ in exA['trades'] if ind[i] == top_full)
print(f"EXCL_A remaining_top_industry_trades={left} ratio_vs_base@0.5%={np.median(exA['fin'][:,1])/bmed:.4f}")
# B panel reconstruction
eligB = elig0 & (ind != top_full)[None, :]
maskB = make_mask(eligB)
exB = run(maskB, eligB, log=True); show(f"EXCL_B panel-rebuild minus {top_full} FULL", exB)
print(f"EXCL_B ratio_vs_base@0.5%={np.median(exB['fin'][:,1])/bmed:.4f}")
for tag, kw in [("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))]:
    show(f"BASE {tag}", run(mask0, elig0, **kw))
    show(f"EXCL_A {tag}", run(mask0, elig0, excl_ind=top_full, **kw))
    show(f"EXCL_B {tag}", run(maskB, eligB, **kw))
for y in range(2021, 2027):
    kw = dict(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    ob = run(mask0, elig0, **kw); oa = run(mask0, elig0, excl_ind=top_full, **kw)
    print(f"[YEAR {y}] base@0.5% med={np.median(ob['fin'][:,1]):.4f} "
          f"exclA@0.5% med={np.median(oa['fin'][:,1]):.4f} trades_med={np.median(ob['ntr']):.0f}/{np.median(oa['ntr']):.0f}")
# weekly t base vs mainboard EQW (5194口径, median curve)
cur = np.median(base['curves'][:, :, 1], axis=0); dd = days[base['s']:base['e']+1]
lr = np.diff(np.log(cur)); br = mret[base['s']+1:base['e']+1]; wk = {}
for i, x in enumerate(dd[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key, [0.0, 0.0])
    wk[key][0] += lr[i]; wk[key][1] += br[i]
a = np.array([wk[k][0] for k in sorted(wk)]); b = np.array([wk[k][1] for k in sorted(wk)])
ex = a-b; tstat = ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex)))
print(f"WEEKLY base@0.5% n={len(ex)} excess_mean={ex.mean():.6f} t={tstat:.4f} (vs mainboard EQW, median curve)")
print("NOTE industry=static latest-VARYDATE SW L1, not PIT (unverified); UNMAPPED not an industry; "
      "exclusion is ex-post diagnostic, no cap/filter rule proposed (71 neutralisation already tested, not adopted)")
print("formal_pass=0 (集中度审计;未对剔除档做五线+奇偶分半,不报过线)")
