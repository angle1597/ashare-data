#!/usr/bin/env python3
"""499/500 冷门池干净口径拆账 (ITEM=499 ST边缘 / 500 行业集中度上限30%).

基准=478干净口径: 信号s=t-1, elig[s]内 r20分位>0.6 & amt20分位<=0.2 &
off60分位<=0.2, 门above[s], t收盘买(跳封涨停/停牌), 持10交易日收盘卖
(封跌停/停牌顺延), 8槽等权候选不足留现金, 种子0..29, 往返成本逐笔扣.
BASE须复现478的0.5%终值中位1.9264; 旧锚2.535禁用不算.
499: 边缘票=入场后252交易日内任一日isST, 或meta outDate在入场后365自然
  日内(退市). 事后归因/剔除臂用未来信息, 仅诊断不可交易, 明标. meta字段
  code,name,ipoDate,outDate,type,status, 无行业列.
500: 行业=新浪48行业2026-12-11当前快照(helper-45 csv, 剔次新股), 静态
  非PIT, 前视/幸存者偏差未核实; meta无行业列, 申万一级本地无成分映射未
  核实. 上限30%: 8槽下单行业并发<=2槽(2/8=25%, 3/8=37.5%>30%).
  CAP30=已映射行业封顶2, 未映射非行业豁免; CAP30_STRICT=未映射作一桶
  同封顶2(敏感性). 选股: 候选随机序贪心填槽(同种子).
对照=472 PIT主板等权同脚本复算(毛1.3380/0.5%1.2434应复现).
两段/逐年独立重置=伪OOS, 无真滚动OOS. 纸面, 不下单.
"""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
ITEM = 499
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
META = f"{W}/data/meta.csv"
IND_CSV = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv")
files = [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", META] + ([IND_CSV] if ITEM == 500 else [])
for f in files:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)
print(f"ITEM {ITEM} TRIALS arms=4or3+1sens x costs(0.25/0.5/1%+gross diag) + segments/yearly/weekly, no param search; "
      f"rule itself from full-sample history (~15000 sets, cf 478)")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
meta = pd.read_csv(META, dtype=str)
print(f"META cols={list(meta.columns)} rows={len(meta)} has_industry_col={any('indust' in c.lower() or '行业' in c for c in meta.columns)} "
      f"outDate_nonnull={int(meta['outDate'].notna().sum())} status_counts={meta['status'].value_counts(dropna=False).to_dict()}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
G = [elig & (pr > 0.6), elig & (pa <= 0.2), elig & (po <= 0.2)]
mask = G[0] & G[1] & G[2]
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
di = {x: i for i, x in enumerate(days)}
S, E = di["2021-01-04"], di["2026-11-30"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())}")
base_n = int(elig[S-1:E-1].sum())
print(f"FUNNEL elig_signal_stockdays={base_n} per_day={base_n/(E-S-1):.1f}")
for i, nm in enumerate(["G1_r20>0.6", "G2_amt20<=0.2", "G3_off60<=0.2"]):
    pas = int(G[i][S-1:E-1].sum()); print(f"FUNNEL {nm} pass={pas} share={pas/base_n:.4f}")
print(f"FUNNEL mask={int(mask[S-1:E-1].sum())} per_day={mask[S-1:E-1].sum()/(E-S-1):.2f} zero_cand_signal_days={int((mask[S-1:E-1].sum(1)==0).sum())}/{E-S-1}")
last_tr = np.where(traded.any(0), T-1-np.argmax(traded[::-1], 0), -1)
gone = main & (last_tr < E-20)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())} (delisted vs long-suspension not distinguished, unverified)")

# clean candidates (478)
cand = [None]*T; gate = np.zeros(T, bool); gate[S:E] = above[S-1:E-1]
skip = denom = 0
for t in range(S, E):
    if above[t-1]:
        b = mask[t-1] & traded[t]; denom += int(b.sum())
        idx = np.where(b & ~luS[t])[0]; skip += int(b.sum()-len(idx))
        if len(idx): cand[t] = idx
tot = sum(len(c) for c in cand if c is not None)
print(f"FUNNEL CLEAN cand_total={tot} denom={denom} skip={skip} skip_rate={skip/max(denom,1):.4f} cand_days={sum(c is not None for c in cand)}")

# ---- 499 edge flags per (entry t, sym): future info, diagnostic only ----
sym_i = {s[-6:]: j for j, s in enumerate(syms)}
out_ord = np.full(N, 10**9)
for r in meta.itertuples():
    j = sym_i.get(str(r.code)[-6:])
    if j is not None and isinstance(r.outDate, str) and len(r.outDate) >= 10:
        out_ord[j] = dt.date.fromisoformat(r.outDate[:10]).toordinal()
day_ord = np.array([dt.date.fromisoformat(x).toordinal() for x in days])
st_cs = np.vstack([np.zeros((1, N)), np.cumsum(ISST, 0)])
def st_next(t):  # isST any in t+1..t+252 (truncated at panel end)
    hi = min(t+253, T); return (st_cs[hi]-st_cs[t+1]) > 0
edge_st = np.zeros((T, N), bool); edge_dl = np.zeros((T, N), bool)
for t in range(S, E):
    edge_st[t] = st_next(t)
    edge_dl[t] = (out_ord > day_ord[t]) & (out_ord <= day_ord[t]+365)
edge = edge_st | edge_dl
edge_lt = np.zeros((T, N), bool)  # stops trading within 252d and not near panel end (delist/long-susp proxy)
for t in range(S, E):
    edge_lt[t] = (last_tr > t) & (last_tr <= t+252) & (last_tr < T-20)
edge2 = edge | edge_lt
trunc = sum(1 for t in range(S, E) if t+252 >= T)
if ITEM == 499:
    cc = [(t, c) for t, c in enumerate(cand) if c is not None]
    n_c = sum(len(c) for _, c in cc)
    for nm, fl in (("ST_next252", edge_st), ("DELIST_outDate365", edge_dl), ("EDGE_union", edge),
                   ("ST_only", edge_st & ~edge_dl), ("DELIST_only", edge_dl & ~edge_st), ("BOTH", edge_st & edge_dl)):
        k = sum(int(fl[t, c].sum()) for t, c in cc)
        print(f"EDGE_CAND {nm} cells={k}/{n_c} share={k/n_c:.4f}")
    for nm, fl in (("LASTTRADE_stop252", edge_lt), ("EDGE2_ST_or_stop252", edge2)):
        k = sum(int(fl[t, c].sum()) for t, c in cc)
        print(f"EDGE_CAND {nm} cells={k}/{n_c} share={k/n_c:.4f}")
    gone_cells = sum(int(gone[c].sum()) for _, c in cc)
    known = [(out_ord[c]-day_ord[t]) for t, c in cc]
    mind = min(int(x.min()) for x in known if len(x))
    print(f"EDGE_AUDIT cand_cells_from_gone_syms={gone_cells} min_days_entry_to_outDate_among_cand={mind} meta_rows={len(meta)} panel_syms={N} syms_without_meta_outDate={int((out_ord>=10**9).sum())}")
    print(f"EDGE_TRUNC entry_days_with_<252d_followup_in_panel={trunc} (entries after {days[T-253]}; ST flag right-truncated, unverified beyond panel)")

# ---- 500 industry map (current snapshot, non-PIT, lookahead unverified) ----
ind = np.full(N, -1); sectors = []
if ITEM == 500:
    mem = pd.read_csv(IND_CSV, dtype=str); mem_all = len(mem)
    mem = mem[mem.sector_name != "次新股"].copy()
    sectors = sorted(mem.sector_name.unique()); sec_i = {s: k for k, s in enumerate(sectors)}
    dup = not_in = 0
    for r in mem.itertuples():
        j = sym_i.get(r.code)
        if j is None: not_in += 1; continue
        if ind[j] >= 0: dup += 1; continue
        ind[j] = sec_i[r.sector_name]
    cc = [c for c in cand if c is not None]
    n_c = sum(len(c) for c in cc); n_map = sum(int((ind[c] >= 0).sum()) for c in cc)
    print(f"INDUSTRY proxy=Sina48_snapshot_2026-12-11_nonPIT_lookahead_UNVERIFIED shenwan_L1=UNVERIFIED(no local constituent map) "
          f"rows={mem_all} excl_xingu={len(mem)} sectors={len(sectors)} panel_mapped={int((ind>=0).sum())}/{N} ({(ind>=0).mean():.4f}) "
          f"dup_ignored={dup} csv_codes_not_in_panel={not_in}")
    print(f"INDUSTRY_CAND mapped_cells={n_map}/{n_c} share={n_map/n_c:.4f} unmapped_share={1-n_map/n_c:.4f}")

def filt_cand(fl):
    out = [None]*T
    for t, c in enumerate(cand):
        if c is not None:
            k = c[~fl[t, c]]
            if len(k): out[t] = k
    return out

def run_port(cand_, seeds, start=S, end=E, K=8, Hd=10, costs=(0.0, 0.0025, 0.005, 0.01),
             cap2=None, record=False):
    """cap2: None=478 baseline selection; 'mapped'=industry cap2 unmapped exempt;
    'strict'=unmapped single bucket cap2. record: collect trades + daily conc."""
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1)); trades = []; conc = []
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    g = P[t, i]/P[ent[j], i]
                    cap[j] *= (g - costs); tl += 1; hold[j] = -1
                    if record: trades.append((seed, i, ent[j], t, g))
            if t < end and gate[t] and cand_[t] is not None and len(cand_[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand_[t] if i not in held]
                    if cl:
                        if cap2 is None:
                            pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                            for j, i in zip(free, pick):
                                hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                        else:
                            strict = "strict" in cap2; capped = ("mapped" in cap2) or strict
                            cnt = {}
                            for h in held:
                                b = ind[h] if ind[h] >= 0 else (999 if strict else -2)
                                if capped and b != -2: cnt[b] = cnt.get(b, 0)+1
                            if "crn" in cap2:  # common random numbers: full-N keys/day, filter/cap-invariant
                                keys = rng.random(N); order = sorted(cl, key=lambda i: keys[i])
                            else:
                                order = [cl[k] for k in rng.permutation(len(cl))]
                            fi = 0
                            for i in order:
                                if fi >= len(free): break
                                b = ind[i] if ind[i] >= 0 else (999 if strict else -2)
                                if capped and b != -2 and cnt.get(b, 0) >= 2: continue
                                j = free[fi]; fi += 1
                                hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                                if capped and b != -2: cnt[b] = cnt.get(b, 0)+1
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            if record:
                hs = [h for h in hold if h >= 0]
                if ITEM == 500:
                    mi = [ind[h] for h in hs if ind[h] >= 0]
                    mx = max([mi.count(x) for x in set(mi)], default=0)
                    hhi = sum((mi.count(x)/len(mi))**2 for x in set(mi)) if mi else np.nan
                    conc.append((seed, t, len(hs), len(hs)-len(mi), mx, hhi))
                else:
                    ne = sum(1 for j, h in enumerate(hold) if h >= 0 and edge[ent[j], h])
                    conc.append((seed, t, len(hs), ne))
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0)
        curves.append(eq); ntr[si] = tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ, trades=trades, conc=conc)

COSTS = ["0%", "0.25%", "0.5%", "1%"]
def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")

if ITEM == 499:
    ARMS = [("BASE", cand, None), ("EXCL_EDGE", filt_cand(edge), None),
            ("EXCL_STonly", filt_cand(edge_st), None), ("EXCL_DELISTonly", filt_cand(edge_dl), None),
            ("EXCL_EDGE2", filt_cand(edge2), None),
            ("BASE_CRN", cand, "crn"), ("EXCL_EDGE_CRN", filt_cand(edge), "crn")]
    MAIN = "EXCL_EDGE"
else:
    ARMS = [("BASE", cand, None), ("CAP30", cand, "mapped"), ("CAP30_STRICT", cand, "strict"),
            ("BASE_CRN", cand, "crn"), ("CAP30_CRN", cand, "crn+mapped")]
    MAIN = "CAP30"
full = {}
for nm, cd, cap2 in ARMS:
    o = run_port(cd, range(30), cap2=cap2, record=(nm in ("BASE", MAIN)))
    full[nm] = o
    for ci, c in enumerate(COSTS):
        print(f"FULL {nm} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}", flush=True)
    if nm != "BASE":
        r = o["fin"][:, 2]/full["BASE"]["fin"][:, 2]
        print(f"PAIRED {nm}/BASE @0.5% med_ratio={np.median(r):.4f} p10={np.percentile(r,10):.4f} p90={np.percentile(r,90):.4f} share_seeds_above={np.mean(r>1):.4f}")

for a, b in (("EXCL_EDGE_CRN", "BASE_CRN"), ("CAP30_CRN", "BASE_CRN")):
    if a in full and b in full:
        r = full[a]["fin"][:, 2]/full[b]["fin"][:, 2]
        print(f"PAIRED_CRN {a}/{b} @0.5% med_ratio={np.median(r):.4f} p10={np.percentile(r,10):.4f} p90={np.percentile(r,90):.4f} share_seeds_above={np.mean(r>1):.4f} (common random numbers isolate filter/cap from reselection noise)")
# ---- trade-level attribution (BASE, all 30 seeds; unweighted event layer) ----
tr = full["BASE"]["trades"]
print(f"TRADES BASE total_all_seeds={len(tr)} per_seed_med={int(np.median(full['BASE']['ntr']))}")
if ITEM == 499:
    groups = [("EDGE_union", lambda t, i: edge[t, i]), ("ST_only", lambda t, i: edge_st[t, i] and not edge_dl[t, i]),
              ("DELIST_only", lambda t, i: edge_dl[t, i] and not edge_st[t, i]),
              ("BOTH", lambda t, i: edge_st[t, i] and edge_dl[t, i]),
              ("NONEDGE", lambda t, i: not edge[t, i])]
    tot_net = sum(g-1-0.005 for _, _, _, _, g in tr); tot_gross = sum(g-1 for _, _, _, _, g in tr)
    print(f"ATTR total gross_sum={tot_gross:.4f} net05_sum={tot_net:.4f} (unweighted sum over 30 seeds, not compounded)")
    for nm, fn in groups:
        sub = [(t, i, g) for _, i, t, _, g in tr if fn(t, i)]
        if not sub: print(f"ATTR {nm} n=0"); continue
        gs = np.array([g for _, _, g in sub])-1
        print(f"ATTR {nm} n={len(sub)} share_n={len(sub)/len(tr):.4f} uniq_syms={len(set(i for _,i,_ in sub))} "
              f"gross_mean={gs.mean():.4f} gross_med={np.median(gs):.4f} win={np.mean(gs>0.005):.4f} "
              f"net05_sum={(gs-0.005).sum():.4f} share_net05_sum={(gs-0.005).sum()/tot_net:.4f} share_gross_sum={gs.sum()/tot_gross:.4f}")
    conc = full["BASE"]["conc"]
    hold_days = sum(c[2] for c in conc); edge_days = sum(c[3] for c in conc)
    print(f"ATTR holding_slot_days={hold_days} edge_slot_days={edge_days} share={edge_days/max(hold_days,1):.4f}")
    # worst/best edge trades (diagnostic)
    sub = sorted([(g, syms[i], days[t], days[x]) for _, i, t, x, g in tr if edge[t, i]])
    print("ATTR edge_worst5 " + " | ".join(f"{s} {a}->{b} gross={g-1:.4f}" for g, s, a, b in sub[:5]))
    print("ATTR edge_best5 " + " | ".join(f"{s} {a}->{b} gross={g-1:.4f}" for g, s, a, b in sub[-5:]))
else:
    tot_net = sum(g-1-0.005 for _, _, _, _, g in tr)
    by = {}
    for _, i, t, x, g in tr:
        k = sectors[ind[i]] if ind[i] >= 0 else "UNMAPPED(not_industry)"
        by.setdefault(k, []).append(g-1)
    print(f"ATTR total net05_sum={tot_net:.4f} industries_present={len([k for k in by if not k.startswith('UNMAPPED')])}/{len(sectors)} (unweighted, 30 seeds)")
    for k, gs in sorted(by.items(), key=lambda kv: -sum(np.array(kv[1])-0.005)):
        gs = np.array(gs)
        print(f"IND {k} n={len(gs)} share_n={len(gs)/len(tr):.4f} gross_mean={gs.mean():.4f} gross_med={np.median(gs):.4f} "
              f"win={np.mean(gs>0.005):.4f} net05_sum={(gs-0.005).sum():.4f} share_net05_sum={(gs-0.005).sum()/tot_net:.4f}")
    conc = [c for c in full["BASE"]["conc"] if c[2] > 0]
    mx = np.array([c[4] for c in conc]); nh = np.array([c[2] for c in conc]); nu = np.array([c[3] for c in conc])
    hhi = np.array([c[5] for c in conc if np.isfinite(c[5])])
    print(f"CONC BASE seed_days_with_holdings={len(conc)} mean_holdings={nh.mean():.4f} unmapped_share_of_holdings={nu.sum()/nh.sum():.4f} "
          f"max_industry_count_mean={mx.mean():.4f} share_days_max>=3(>30%of8)={np.mean(mx>=3):.4f} share_days_max>=4={np.mean(mx>=4):.4f} "
          f"hhi_mapped_mean={hhi.mean():.4f} hhi_mapped_med={np.median(hhi):.4f}")
    for nm in (MAIN,):
        conc2 = [c for c in full[nm]["conc"] if c[2] > 0]
        mx2 = np.array([c[4] for c in conc2])
        print(f"CONC {nm} seed_days={len(conc2)} max_industry_count_max={mx2.max()} share_days_max>=3={np.mean(mx2>=3):.4f} "
              f"mean_holdings={np.mean([c[2] for c in conc2]):.4f} unmapped_share={sum(c[3] for c in conc2)/sum(c[2] for c in conc2):.4f}")

# ---- segments / yearly standalone (pseudo-OOS) ----
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = di[next(x for x in days if x >= a)]; e0 = max(i for i, x in enumerate(days) if x <= b)
    for nm, cd, cap2 in ARMS:
        if nm not in ("BASE", MAIN): continue
        o = run_port(cd, range(30), start=s0, end=e0, cap2=cap2)
        print(f"SEGMENT {seg} {nm} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS[1:], 1)))
for y in range(2021, 2027):
    s0 = S if y == 2021 else di[next(x for x in days if x >= f"{y}-01-01")]
    e0 = E if y == 2026 else max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
    for nm, cd, cap2 in ARMS:
        if nm not in ("BASE", MAIN): continue
        o = run_port(cd, range(30), start=s0, end=e0, cap2=cap2)
        print(f"YEAR {y} {days[s0]}..{days[e0]} {nm} @0.5%: {summ(o,2)} occ={o['occ'].mean():.2f}", flush=True)

# ---- 472 baseline + weekly paired ----
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
elig_b = np.zeros_like(valid); elig_b[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_b.sum(1)
r_b = np.where(cnt > 0, np.where(elig_b, R, 0).sum(1)/np.maximum(cnt, 1), 0.0)
months = {}
for t in range(S, E):
    idx = np.where(elig_b[t])[0]; nxt = np.where(elig_b[t+1])[0]
    w = np.zeros(N); w[idx] = (1.0/len(idx))*(1+R[t, idx])/(1+r_b[t])
    tgt = np.zeros(N); tgt[nxt] = 1.0/len(nxt)
    months[days[t][:7]] = months.get(days[t][:7], 0.0) + 0.5*np.abs(w-tgt).sum()
def base_curve(rate):
    eq = np.ones(E-S+1); v = 1.0
    for i, t in enumerate(range(S, E+1)):
        v *= (1+r_b[t])
        if t == E or days[t+1][:7] != days[t][:7]: v *= (1-rate*months.get(days[t][:7], 0.0))
        eq[i] = v
    return eq
for rate, lab in ((0.0, "gross"), (0.0025, "0.25%"), (0.005, "0.5%"), (0.01, "1%")):
    eq = base_curve(rate); pk = np.maximum.accumulate(eq); s1 = eq[di["2023-12-29"]-S]
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f} term_excl_first_day={eq[-1]/eq[0]:.4f}")
def weekly(dates, lr):
    out = {}
    for x, v in zip(dates, lr):
        kk = dt.date.fromisoformat(x).isocalendar()[:2]; out[kk] = out.get(kk, 0.0)+v
    return out
dd = days[S+1:E+1]
wk_arm = {}
for nm in ("BASE", MAIN):
    curves = full[nm]["curves"][:, :, 2]
    lr_seed = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
    wk_arm[nm] = np.array([list(weekly(dd, lr_seed[i]).values()) for i in range(lr_seed.shape[0])]).mean(0)
for nm in ("BASE", MAIN):
    for rate, lab in ((0.0, "BASE472_gross"), (0.005, "BASE472_0.5%")):
        wb = np.array(list(weekly(dd, np.diff(np.log(base_curve(rate)))).values()))
        ex = wk_arm[nm]-wb; tt, pp = stats.ttest_1samp(ex, 0)
        print(f"WEEKLY {nm}@0.5% vs {lab}: n_weeks={len(wk_arm[nm])} excess_mean={ex.mean()*100:.4f}% t={tt:.2f} p={pp:.4f} win_weeks={int((ex>0).sum())}/{len(ex)}")
ex = wk_arm[MAIN]-wk_arm["BASE"]; tt, pp = stats.ttest_1samp(ex, 0)
print(f"WEEKLY_PAIRED {MAIN}-BASE @0.5%: n_weeks={len(ex)} diff_mean={ex.mean()*100:.4f}% t={tt:.2f} p={pp:.4f} win_weeks={int((ex>0).sum())}/{len(ex)} (seed-mean curves; paired t reflects within-sample determinism, not independent-sample significance)")
print(f"NOTE pseudo-OOS segments/yearly; no true rolling OOS. Slippage beyond cost unverified; Cf split-adjusted only (dividend unverified). "
      f"{'Edge exclusion uses future ST/delist info: diagnostic only, NOT tradable. ' if ITEM==499 else 'Industry snapshot non-PIT lookahead/survivorship UNVERIFIED; unmapped exempt in CAP30. '}"
      f"Elapsed {time.time()-t0:.0f}s. Paper only, no orders.")
print("DONE")
