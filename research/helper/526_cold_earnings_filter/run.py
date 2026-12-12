"""526 冷门池最近财报不亏过滤的实际影响 (518干净口径引擎原样 + 财报过滤臂).

基线 = 518 FULL_CTX CLEAN (2021-01-04..2026-11-30, 0.5%终值中位须复现1.9264):
 elig[s]=主板含退市 & traded & 上市>=120日 & Cf>=3(复权价,518原样) & PIT非ST &
 近60日无|R|>25% & r20/off60有限 & amt20>0; mask=elig内 r20分位>0.6 &
 amt20分位<=0.2 & off60分位<=0.2; 门 above[s]=主板等权水平>20日均线;
 入场 t=s+1 收盘买(跳t日封涨停/停牌, 不复核elig[t]), 持10交易日收盘卖
 (封跌停/停牌顺延), 8槽等权, 候选不足留现金, 种子0..29, 往返成本逐笔扣.
财报: data/fin_bs.parquet (baostock profit类字段 code/pubDate/statDate/netProfit/
 epsTTM/...; 本地无抓取脚本存档, 来源链未核实). netProfit为年内累计净利润.
 PIT网格: 信号日s取 pubDate<=days[s] 的最新披露记录(同日多条取statDate最新者);
 最新记录netProfit为空串=>缺失(不沿用旧值, 与479的丢空行前填略异, 已注明).
 严格版 pubDate<days[s] (公告日盘前/盘后时点未知, 覆盖同日披露不可见情形);
 入场复核版 pubDate<=days[t]; statDate版/最新财报版为错位前视诊断, 不作决策.
试验数: 9臂 (1基线复现 + 8过滤变体, 含2错位诊断); 成本三列/两段/逐年不另计;
 62/518规则本身来自约15,000组前史筛选, 本轮最优臂为事后比较, 不作采纳依据.
纸面研究, 不动真钱、不下单.
"""
import os, hashlib, datetime as dt, time, math
import numpy as np, pandas as pd
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/data/fin_bs.parquet"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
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
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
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
mask = (elig & (pr > 0.6)) & (elig & (pa <= 0.2)) & (elig & (po <= 0.2))
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
di = {x: i for i, x in enumerate(days)}
S, E = di["2021-01-04"], di["2026-11-30"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_open_signal_days={int(above[S-1:E-1].sum())}/{E-S-1}")

# ---------- fin_bs PIT grids ----------
print(f"ENV numpy={np.__version__} pandas={pd.__version__} (518基线1.9264为系统python numpy1.26的argsort并列序; venv numpy2.5同脚本基线1.8913, 差在分位并列排序, 过滤对比须同引擎内读)")
# 系统python无pyarrow: 优先读venv一次性转出的csv.gz(与parquet逐值一致), 否则读parquet
if os.path.exists(f"{W}/data/fin_bs.csv.gz"):
    fin = pd.read_csv(f"{W}/data/fin_bs.csv.gz", dtype=str, keep_default_na=False)
    print("FIN_SOURCE fin_bs.csv.gz (converted from fin_bs.parquet via venv pandas to_csv)")
else:
    fin = pd.read_parquet(f"{W}/data/fin_bs.parquet")
    print("FIN_SOURCE fin_bs.parquet")
fin["code6"] = fin["code"].str.replace(".", "", regex=False).str[-6:]
codes = {s[-6:]: i for i, s in enumerate(syms)}
fin["si"] = fin["code6"].map(codes)
n_unmapped = int(fin["si"].isna().sum()); fin = fin[fin["si"].notna()].copy()
for c in ["netProfit", "epsTTM"]:
    fin[c] = pd.to_numeric(fin[c], errors="coerce")
day_ord = np.array([pd.Timestamp(x).toordinal() for x in days])
pub_ord_all = np.array([pd.Timestamp(x).toordinal() for x in fin["pubDate"]])
stat_ord_all = np.array([pd.Timestamp(x).toordinal() for x in fin["statDate"]])
lag = pub_ord_all - stat_ord_all
print(f"FIN rows={len(fin)} unmapped_rows={n_unmapped} codes_in_fin={fin['code6'].nunique()} panel_main={int(main.sum())} "
      f"pub {fin.pubDate.min()}..{fin.pubDate.max()} stat {fin.statDate.min()}..{fin.statDate.max()} "
      f"dup_code_stat={int((fin.groupby(['code6','statDate']).size()>1).sum())} "
      f"netProfit_empty={int(fin.netProfit.isna().sum())} epsTTM_empty={int(fin.epsTTM.isna().sum())} "
      f"netProfit_neg_share={float((fin.netProfit<0).mean()):.4f} lag_pub_minus_stat_days med={np.median(lag):.0f} p10={np.percentile(lag,10):.0f} p90={np.percentile(lag,90):.0f} min={lag.min()} max={lag.max()}")
panel_codes = set(s[-6:] for s, mm in zip(syms, main) if mm)
print(f"FIN panel_main_codes_absent_from_fin={len(panel_codes - set(fin['code6']))} fin_codes_not_in_panel_main={len(set(fin['code6']) - panel_codes)}")

def grid(field, date_col="pubDate", strict=False, subset=None):
    """Latest record with date_col<=days[t] (strict: <days[t]); value may be NaN (empty)."""
    f = fin if subset is None else fin[subset]
    dord = np.array([pd.Timestamp(x).toordinal() for x in f[date_col]])
    sord = np.array([pd.Timestamp(x).toordinal() for x in f["statDate"]])
    eff = np.searchsorted(day_ord, dord, side="right" if strict else "left")
    si = f["si"].to_numpy(dtype=int); val = f[field].to_numpy(dtype=float)
    ok = eff < T
    eff, si, val, sord, dord = eff[ok], si[ok], val[ok], sord[ok], dord[ok]
    order = np.lexsort((sord, eff))  # same eff day: latest statDate applied last (wins)
    g = np.full((T, N), np.nan); has = np.zeros((T, N), bool)
    gpub = np.full((T, N), np.nan); gstat = np.full((T, N), np.nan)
    g[eff[order], si[order]] = val[order]; has[eff[order], si[order]] = True
    gpub[eff[order], si[order]] = dord[order]; gstat[eff[order], si[order]] = sord[order]
    for t in range(1, T):
        miss = ~has[t]
        g[t, miss] = g[t-1, miss]; gpub[t, miss] = gpub[t-1, miss]; gstat[t, miss] = gstat[t-1, miss]
        has[t, miss] = has[t-1, miss]
    return g, has, gpub, gstat

NP, NP_has, NP_pub, NP_stat = grid("netProfit")
NP_STRICT, _, _, _ = grid("netProfit", strict=True)
EPS, _, _, _ = grid("epsTTM")
NP_ANN, _, _, _ = grid("netProfit", subset=(fin["statDate"].str[5:7] == "12").to_numpy())
NP_STATD, _, _, _ = grid("netProfit", date_col="statDate")          # misaligned lookahead
NP_EVER = np.tile(NP[-1], (T, 1))                                    # misaligned future
def nonloss(g, missing_pass=True):
    return (g >= 0) | (~np.isfinite(g) if missing_pass else False)

# ---------- candidate lists + slot engine (518 verbatim) ----------
def cand_of(mask_sig, entry_filter=None):
    cand = [None]*T; gate = np.zeros(T, bool)
    for t in range(S, E+1):
        gate[t] = above[t-1]
        if above[t-1]:
            b = mask_sig[t-1] & traded[t] & ~luS[t]
            if entry_filter is not None: b = b & entry_filter[t]
            idx = np.where(b)[0]
            if len(idx): cand[t] = idx
    return cand, gate
cand_rand = [None]*T
for t in range(S, E+1):
    if above[t-1]:
        ridx = np.where(elig[t-1] & traded[t] & ~luS[t])[0]
        if len(ridx): cand_rand[t] = ridx

def run_port(cand_, gate_, seeds, start, end, K=8, Hd=10, costs=(0.0, 0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin_ = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1))
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] *= (P[t, i]/P[ent[j], i] - costs); tl += 1; hold[j] = -1
            if t < end and gate_[t] and cand_[t] is not None and len(cand_[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin_[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0)
        curves.append(eq); ntr[si] = tl
    return dict(fin=fin_, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ)
COSTS = ["0%", "0.25%", "0.5%", "1%"]
def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))} occ={o['occ'].mean():.2f}")

# ---------- 472 equal-weight baseline (518 verbatim, ctx months) ----------
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
elig_b = np.zeros_like(valid); elig_b[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_b.sum(1)
r_b = np.where(cnt > 0, np.where(elig_b, R, 0).sum(1)/np.maximum(cnt, 1), 0.0)
months_ctx = {}
for t in range(S, E):
    idx = np.where(elig_b[t])[0]; nxt = np.where(elig_b[t+1])[0]
    if not len(idx) or not len(nxt): continue
    w = np.zeros(N); w[idx] = (1.0/len(idx))*(1+R[t, idx])/(1+r_b[t])
    tgt = np.zeros(N); tgt[nxt] = 1.0/len(nxt)
    months_ctx[days[t][:7]] = months_ctx.get(days[t][:7], 0.0) + 0.5*np.abs(w-tgt).sum()
def base_curve(rate, start, end):
    eq = np.ones(end-start+1); v = 1.0
    for i, t in enumerate(range(start, end+1)):
        v *= (1+r_b[t])
        if t == end or days[t+1][:7] != days[t][:7]: v *= (1-rate*months_ctx.get(days[t][:7], 0.0))
        eq[i] = v
    return eq
for rate, lab in ((0.0, "gross"), (0.0025, "0.25%"), (0.005, "0.5%"), (0.01, "1%")):
    eq = base_curve(rate, S, E); pk = np.maximum.accumulate(eq)
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={eq[di['2023-12-29']-S]:.4f} seg24-26={eq[-1]/eq[di['2023-12-29']-S]:.4f}")

def weekly_map(dates, lr):
    out = {}
    for x, v in zip(dates, lr):
        kk = dt.date.fromisoformat(x).isocalendar()[:2]; out[kk] = out.get(kk, 0.0)+v
    return out
def wk_seedmean(curves_ci, start, end):
    lr = np.diff(np.log(np.maximum(curves_ci, 1e-12)), axis=1)
    dd = days[start+1:end+1]
    wk = np.array([list(weekly_map(dd, lr[i]).values()) for i in range(lr.shape[0])])
    return wk.mean(0)
def wk_base(rate, start, end):
    lr = np.diff(np.log(base_curve(rate, start, end)))
    return np.array(list(weekly_map(days[start+1:end+1], lr).values()))
def tstat(ex):
    tt = ex.mean()/(ex.std(ddof=1)/math.sqrt(len(ex)))
    pp = 2*(1-0.5*(1+math.erf(abs(tt)/math.sqrt(2))))  # normal approx
    return tt, pp
def tline(label, ex):
    tt, pp = tstat(ex)
    print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")

# ---------- arms ----------
elig_np = elig & nonloss(NP)
mask_recomp = (elig_np & (pct(r20, elig_np) > 0.6)) & (elig_np & (pct(amt20, elig_np) <= 0.2)) & (elig_np & (pct(off60, elig_np) <= 0.2))
ARMS = [
    ("NOFILT", "基线518复现", mask, None),
    ("NP_PUB_S", "主口径 netProfit>=0 pubDate<=s 缺失放行", mask & nonloss(NP), None),
    ("NP_PUB_S_MISSEXCL", "同主口径 缺失剔除", mask & nonloss(NP, False), None),
    ("NP_STRICT", "netProfit>=0 pubDate<s严格滞后", mask & nonloss(NP_STRICT), None),
    ("NP_ENTRY", "netProfit>=0 pubDate<=t入场复核", mask, nonloss(NP)),
    ("EPS_PUB_S", "epsTTM>=0 pubDate<=s", mask & nonloss(EPS), None),
    ("NP_ANNUAL", "年报netProfit>=0 pubDate<=s", mask & nonloss(NP_ANN), None),
    ("NP_ELIG_RECOMP", "资格层剔亏损后重算分位", mask_recomp, None),
    ("NP_STATDATE", "错位-statDate前视诊断", mask & nonloss(NP_STATD), None),
]
print(f"TRIALS arms={len(ARMS)} (1 baseline replication + {len(ARMS)-1} filter variants incl 1 misaligned; costs/segments/years not new trials; prior ~15000 sets behind 62/518)")
results = {}
for name, cal, msig, efilt in ARMS:
    cand, gate = cand_of(msig, efilt)
    o = run_port(cand, gate, range(30), S, E)
    ncand = sum(len(cand[t]) for t in range(S, E) if cand[t] is not None)
    results[name] = (cand, gate, o)
    for ci, c in enumerate(COSTS):
        print(f"ARM {name} [{cal}] cost={c}: {summ(o,ci)} cand_total={ncand}", flush=True)
rand = run_port(cand_rand, np.array([above[t-1] if t > 0 else False for t in range(T)]), range(1000, 1030), S, E)
for ci, c in enumerate(COSTS):
    print(f"RANDOM_ELIG cost={c}: {summ(rand,ci)}", flush=True)
wk_rand = wk_seedmean(rand["curves"][:, :, 2], S, E)
wk_nofilt = wk_seedmean(results["NOFILT"][2]["curves"][:, :, 2], S, E)
for name, cal, msig, efilt in ARMS:
    wk = wk_seedmean(results[name][2]["curves"][:, :, 2], S, E)
    print(f"WEEKLY {name}@0.5% strat_wk_mean={wk.mean()*100:.4f}%")
    tline(f"WEEKLY {name}@0.5% vs BASE_gross", wk - wk_base(0.0, S, E))
    tline(f"WEEKLY {name}@0.5% vs BASE_0.5%", wk - wk_base(0.005, S, E))
    tline(f"WEEKLY {name}@0.5% vs RANDOM_0.5%", wk - wk_rand)
    if name != "NOFILT":
        tline(f"WEEKLY {name}@0.5% vs NOFILT_paired", wk - wk_nofilt)

# segments + years for NOFILT vs main arm
def seg_bounds(a, b):
    return di[next(x for x in days if x >= a)], max(i for i, x in enumerate(days) if x <= b)
for name in ("NOFILT", "NP_PUB_S"):
    cand, gate, _ = results[name]
    for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
        s0, e0 = seg_bounds(a, b); o = run_port(cand, gate, range(30), s0, e0)
        print(f"SEGMENT {name} {seg} {days[s0]}..{days[e0]} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)))
    for y in range(2021, 2027):
        s0, e0 = seg_bounds(f"{y}-01-01", f"{y}-12-31"); s0 = max(s0, S); e0 = min(e0, E)
        o = run_port(cand, gate, range(30), s0, e0)
        print(f"YEAR {name} {y} {days[s0]}..{days[e0]} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)), flush=True)

# ---------- missing rate + staleness by year ----------
yrs = np.array([int(x[:4]) for x in days])
sig = np.arange(S, E)  # signal days s, entry s+1<=E
for y in range(2021, 2027):
    ss = sig[yrs[sig] == y]
    el = elig[ss]; mk = mask[ss]
    el_miss = float((~np.isfinite(NP[ss])[el]).mean()) if el.sum() else float("nan")
    mk_miss = float((~np.isfinite(NP[ss])[mk]).mean()) if mk.sum() else float("nan")
    mk_neg = float((NP[ss][mk] < 0).mean()) if mk.sum() else float("nan")
    age_pub = (day_ord[ss][:, None] - NP_pub[ss])[mk]
    age_stat = (day_ord[ss][:, None] - NP_stat[ss])[mk]
    print(f"MISSING {y} sig_days={len(ss)} elig_stockdays={int(el.sum())} elig_NP_missing={el_miss:.4f} "
          f"mask_cells={int(mk.sum())} mask_NP_missing={mk_miss:.4f} mask_NP_neg_share={mk_neg:.4f} "
          f"mask_age_since_pub_days med={np.nanmedian(age_pub):.0f} p90={np.nanpercentile(age_pub,90):.0f} "
          f"age_since_stat med={np.nanmedian(age_stat):.0f} p90={np.nanpercentile(age_stat,90):.0f}")
el_all = elig[sig]; mk_all = mask[sig]
print(f"MISSING ALL elig_NP_missing={float((~np.isfinite(NP[sig])[el_all]).mean()):.4f} "
      f"mask_NP_missing={float((~np.isfinite(NP[sig])[mk_all]).mean()):.4f} mask_NP_neg_share={float((NP[sig][mk_all]<0).mean()):.4f} "
      f"elig_NP_neg_share={float((NP[sig][el_all]<0).mean()):.4f}")

# ---------- candidate basket: kept vs removed (main arm classification at s) ----------
rows = []  # (year, cls, gross or nan if pending)
for s in sig:
    if not above[s]: continue
    t = s+1
    idx = np.where(mask[s] & traded[t] & ~luS[t])[0]
    for i in idx:
        v = NP[s, i]
        cls = "missing" if not np.isfinite(v) else ("removed_neg" if v < 0 else "kept_nonneg")
        ex = t+10
        while ex <= E and not (traded[ex, i] and not dnS[ex, i]): ex += 1
        g = float(P[ex, i]/P[t, i]) if ex <= E else np.nan
        rows.append((yrs[s], cls, g))
def basket(label, sel):
    g = np.array([r[2] for r in sel], dtype=float); mat = g[np.isfinite(g)]
    if len(mat) == 0:
        print(f"BASKET {label} n={len(g)} matured=0 pending={len(g)}"); return
    print(f"BASKET {label} n={len(g)} matured={len(mat)} pending={len(g)-len(mat)} "
          f"gross_mean={mat.mean():.4f} net_mean@0.25%={(mat.mean()-0.0025-1)*100:.4f}% net_mean@0.5%={(mat.mean()-0.005-1)*100:.4f}% "
          f"net_mean@1%={(mat.mean()-0.01-1)*100:.4f}% net_med@0.5%={(np.median(mat)-0.005-1)*100:.4f}% "
          f"win@0.5%={float(np.mean(mat-0.005>1)):.4f} gross_p10={np.percentile(mat,10):.4f} gross_p90={np.percentile(mat,90):.4f}")
basket("ALL_clean_cand", rows)
for cls in ("kept_nonneg", "removed_neg", "missing"):
    basket(cls, [r for r in rows if r[1] == cls])
for y in range(2021, 2027):
    yr_rows = [r for r in rows if r[0] == y]
    basket(f"{y}_ALL", yr_rows)
    basket(f"{y}_removed_neg", [r for r in yr_rows if r[1] == "removed_neg"])
    basket(f"{y}_kept_nonneg", [r for r in yr_rows if r[1] == "kept_nonneg"])
n_rem = sum(1 for r in rows if r[1] == "removed_neg")
print(f"FUNNEL clean_cand={len(rows)} removed_neg={n_rem} removed_share={n_rem/max(len(rows),1):.4f} "
      f"kept={sum(1 for r in rows if r[1]=='kept_nonneg')} missing={sum(1 for r in rows if r[1]=='missing')}")
print("NOTE netProfit=YTD cumulative (not single-quarter, no deducted-nonrecurring field in fin_bs, unverified); "
      "pubDate intraday timing unknown (strict arm covers same-day invisibility); restated/revised values in fin_bs cannot be "
      "detected locally (no vintage archive) => PIT by pubDate only, revision lookahead unverified; Cf split-adjusted only, "
      "dividend unverified; slippage beyond cost unverified; basket overlapping holds not independent. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
