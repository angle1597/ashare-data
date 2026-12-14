#!/usr/bin/env python3
"""2547 行业集中度: 两袖(det冷门+W4)持仓行业分布与剔除最大行业后的终值.
行业数据盘点(本地实查): 引擎面板 cache_full5_v2 只有 OCHLV/days/syms, bs_aligned_v2
只有 isST/amt/close_bs, meta.csv 无行业列, 申万一级成分映射本地不存在(444号已核:
index_first_info_sw 仅31指数名单无股票代码列; cninfo 行业变更仅1只样本).
唯一可得映射 = 新浪行业成员快照 sina_industry_members.csv(helper-45, 2026-12-11前后
当前快照): 2986行/2981唯一代码/49类(含次新股154行, 非行业), 重复5代码取首行.
该映射非PIT: 现分类回填2021-2026历史, 退市/更名股多缺失(幸存者偏差), 行业归属
历史真实性=未核实. 次新股与未映射统一记 UNMAPPED 桶, 单独报覆盖率, HHI报界.
口径事前写定: 逐袖(det冷门8槽单路径 / W4 30种子)逐奇偶半, 持仓按笔数与入场金额
权重(冷门=入场时槽资本@0.5%成本路径; W4=入场时组合资本x整手占比f, 逐种子归一后
跨种子取均值份额)算行业份额/HHI(已映射内重归一 + 全样本界)/最大行业占比.
最大行业=已映射中入场金额权重最大者(笔数最大者另报, 不同则敏感性同跑).
剔除诊断=信号层剔除重跑(事后诊断, 非过滤规则): 冷门候选池/W4信号中剔该行业股票
(UNMAPPED保留), 其余规则/槽位/持仓期/成本原样, 替补由原规则自然填入; 合并层
两袖各剔各的最大行业50/50日再平衡逐种子中位. 三档成本0.25/0.5/1%.
另报候选池行业分布(冷门可交易候选股票日/W4信号笔数)与主板宇宙分布作对照,
判集中来自池本身还是选票(2546: det选票无增量, 收益来自候选池).
assert复现基线: det冷门奇1.8854/偶2.2684@0.5%, 合并中位奇2.1381/偶2.0583,
等权奇1.3569/偶1.3691. 只诊断不立行业过滤, 不做五线判定, 正式过线=0.
执行口径/真实滑点/滚动样本外未核实; 纸面不动真钱.
"""
import csv, hashlib, json, os, warnings
from collections import Counter, defaultdict
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
IND_F = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv")
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf")):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
    assert h.hexdigest() == exp, "SHA mismatch STOP"
h = hashlib.sha256(open(IND_F, "rb").read())
log(f"INPUT {IND_F} sha256={h.hexdigest()} bytes={os.path.getsize(IND_F)}")

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
codes = [s[-6:] for s in syms]
main = np.array([c[:3] in ("600", "601", "603", "605", "000", "001", "002", "003")
                 for c in codes])
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01); CI = 1
UNIV = [("odd", 1), ("even", 0)]; ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")

# ---- industry inventory / mapping (Sina snapshot, non-PIT, 未核实) ----
rows = list(csv.DictReader(open(IND_F, encoding="utf-8")))
ind_of_code = {}
for r in rows:  # first occurrence wins for 5 duplicated codes
    ind_of_code.setdefault(r["code"], r["sector_name"])
n_dup = len(rows) - len(ind_of_code)
cat_cnt = Counter(r["sector_name"] for r in rows)
UNMAP = "UNMAPPED"
ind = []
for c in codes:
    v = ind_of_code.get(c, UNMAP)
    ind.append(UNMAP if v == "次新股" else v)  # 次新股非行业
ind = np.array(ind)
mapped = ind != UNMAP
log(f"INDUSTRY_INVENTORY source=sina_snapshot_nonPIT_未核实 rows={len(rows)} "
    f"unique_codes={len(ind_of_code)} dup_codes={n_dup}(取首行) categories={len(cat_cnt)}"
    f"(含次新股{cat_cnt['次新股']}行->UNMAPPED) industries_excl_次新股={len(cat_cnt)-1} "
    f"panel_mapped={int(mapped.sum())}/{N}={mapped.mean():.4f} "
    f"main_mapped={int((mapped&main).sum())}/{int(main.sum())}="
    f"{(mapped&main).sum()/main.sum():.4f} "
    f"odd_mapped={int((mapped&main&(parity==1)).sum())}/{int((main&(parity==1)).sum())} "
    f"even_mapped={int((mapped&main&(parity==0)).sum())}/{int((main&(parity==0)).sum())}")
log("INDUSTRY_NOTE 申万一级成分映射本地不存在(444核查); 新浪快照现分类回填历史=非PIT未核实, "
    "退市股缺失=幸存者偏差; 本项只作结构诊断不立行业过滤; 正式过线=0")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

def eqw_mret(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    return np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
mret_g_mask = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mr_g = np.array([Rc[t, mret_g_mask[t]].mean() if mret_g_mask[t].any() else 0
                 for t in range(T)])
lvl = np.cumprod(1+mr_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
EQW = {}
for uname, par in UNIV:
    mr = eqw_mret(par); ec = np.cumprod(1+mr[s0:e0+1])
    ext = np.concatenate([[1.0], ec])
    EQW[uname] = dict(curve=ec, terminal=float(ec[-1]),
                      mdd=float((ext/np.maximum.accumulate(ext)-1).min()))
    log(f"EQW {uname} terminal={ec[-1]:.4f} mdd={EQW[uname]['mdd']:.4f}")

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy()
    out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
def make_elig_base(price):
    return (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20)
            & np.isfinite(off60) & main & (~ISST) & np.isfinite(RAW)
            & (RAW >= price) & (amt_raw > 0))
def pct_within(x, elig_):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig_[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) \
    & (open_gap < 0.095)

def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(1, T):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_cold_det(cands_, a, b, K=8, Hd=10):
    """det cold sleeve; also record entries (entry capital @0.5% path)."""
    nc = len(COSTS)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K
    ent_adj = [0.0]*K; exd = [0]*K; ent_rec = [None]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; entries = []
    for t in range(a, b+1):
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
                        ent_rec[j] = dict(en=t, i=i, cap05=float(cap[j, CI]))
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                r = P[t, i]/ent_adj[j]-1
                rec = ent_rec[j]; rec.update(ex=t, gross_r=float(r))
                entries.append(rec)
                cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
        eq[t-a] = v.sum(0)
    return eq, dict(ntr=ntr, nent=len(entries), entries=entries)

H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_f(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000 // (p*100))*100
    return sh*p/10000 if sh > 0 else 0.0

def w4_signals(par=None, band=(0.96, 0.97)):
    sig = {}; pm = pmask(par)
    for en in range(s0, e0):
        t = en-1
        cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                        & np.isfinite(rp60[t]) & (rp60[t] <= 0.5) & pm)[0]
        if len(cand) == 0: continue
        op = O[en, cand]/Cf[t, cand]
        keep = cand[(op >= band[0]) & (op <= band[1])]
        if len(keep): sig[en] = keep
    return sig

def run_w4_segment(sig, a, b, cost=0.005, seeds=range(30)):
    ens = sorted(en for en in sig if a <= en < b); runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl, free = [], a
        for en in ens:
            if en < free: continue
            idx = sig[en][np.isfinite(O[en, sig[en]])]
            if len(idx) == 0: continue
            i = int(idx[rng.integers(len(idx))]); x = exit_defer(en, i, en+1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        taken, free2 = [], a
        for en, x, i in tl:
            if en < free2: continue
            f = lot_f(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, f=f,
                              r=(C[x, i]/O[en, i]-1) if x <= b else (Cf[b, i]/O[en, i]-1),
                              realized=bool(x <= b), cost=cost, yr=int(yrs[en])))
            free2 = x+1
        eq = np.ones(b-a+1); cap = 1.0; ti = 0
        tr = sorted(taken, key=lambda z: z["en"]); cur = None
        for tt in range(a, b+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if tt < min(z["ex"], b+1) and tt < b or (tt == b and not z["realized"]):
                    eq[tt-a] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]])
                elif tt == z["ex"] and z["realized"]:
                    cap = base*(1+z["f"]*(z["r"]-z["cost"])); eq[tt-a] = cap; cur = None
                else:
                    eq[tt-a] = cap
            else:
                eq[tt-a] = cap
        # entry capital per trade @this cost path (for amount weights @0.5%)
        cap2 = 1.0
        for z in tr:
            z["cap_entry"] = cap2; z["amt_w"] = cap2*z["f"]
            if z["realized"]:
                cap2 = cap2*(1+z["f"]*(z["r"]-z["cost"]))
        runs.append(dict(seed=sd, terminal=float(eq[-1]), trades=taken, curve=eq))
    return runs

dts = days[s0:e0+1]
def wk_groups_for(a, b):
    dd = days[a:b+1]
    iso = pd.Series(pd.to_datetime(dd)).dt.isocalendar()
    wk = iso.year.astype(str) + "-" + iso.week.astype(str).str.zfill(2)
    return list(wk.groupby(wk, sort=False).indices.values())
GROUPS = wk_groups_for(s0, e0)
def weekly_curves(curves, groups=GROUPS):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups]
                     for k in range(len(curves))])
def daily_ret(curves):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return ext[:, 1:]/ext[:, :-1]-1
def seg_year_curve(cur):
    segs, yrs_out = [], []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs_out.append(float(np.median(cur[:, idx[-1]]/base)))
    return segs, yrs_out
def wk_t(x):
    x = np.asarray(x, float)
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if x.std(ddof=1) > 0 else float("nan")
def mdd_of(cur):
    ext = np.concatenate([[1.0], np.asarray(cur, float)])
    return float((ext/np.maximum.accumulate(ext)-1).min())

EXP_MERGE_MED = {"odd": 2.1381, "even": 2.0583}
EXP_DET_COLD05 = {"odd": 1.8854, "even": 2.2684}
EXP_EQW = {"odd": 1.3569, "even": 1.3691}

def dist_from_weights(pairs):
    """pairs: list of (industry, count_w, amt_w). Returns shares/HHI/max."""
    cnt = Counter(); amt = defaultdict(float)
    for name, cw, aw in pairs:
        cnt[name] += cw; amt[name] += aw
    tot_c = sum(cnt.values()); tot_a = sum(amt.values())
    names = sorted(set(cnt) | set(amt))
    share_c = {n: cnt[n]/tot_c if tot_c else 0.0 for n in names}
    share_a = {n: amt[n]/tot_a if tot_a else 0.0 for n in names}
    map_names = [n for n in names if n != UNMAP]
    mc = sum(share_c[n] for n in map_names); ma_ = sum(share_a[n] for n in map_names)
    def hhi(shares, denom):
        return float(sum((shares[n]/denom)**2 for n in map_names)) if denom > 0 else float("nan")
    out = dict(
        n_industries_mapped=len(map_names),
        coverage_count=float(mc), coverage_amt=float(ma_),
        unmapped_share_count=float(share_c.get(UNMAP, 0.0)),
        unmapped_share_amt=float(share_a.get(UNMAP, 0.0)),
        hhi_mapped_count=hhi(share_c, mc), hhi_mapped_amt=hhi(share_a, ma_),
        # full-sample HHI bounds: unmapped fully dispersed (lo) vs one bucket (hi)
        hhi_full_lo_count=float(sum(share_c[n]**2 for n in map_names)),
        hhi_full_hi_count=float(sum(share_c[n]**2 for n in map_names)
                                + share_c.get(UNMAP, 0.0)**2),
        hhi_full_lo_amt=float(sum(share_a[n]**2 for n in map_names)),
        hhi_full_hi_amt=float(sum(share_a[n]**2 for n in map_names)
                              + share_a.get(UNMAP, 0.0)**2),
        share_count={n: float(share_c[n]) for n in names},
        share_amt={n: float(share_a[n]) for n in names},
        count={n: float(cnt[n]) for n in names},
    )
    out["eff_n_mapped_amt"] = float(1.0/out["hhi_mapped_amt"]) \
        if out["hhi_mapped_amt"] > 0 else float("nan")
    out["eff_n_mapped_count"] = float(1.0/out["hhi_mapped_count"]) \
        if out["hhi_mapped_count"] > 0 else float("nan")
    if map_names:
        top_a = max(map_names, key=lambda n: share_a[n])
        top_c = max(map_names, key=lambda n: share_c[n])
        out["max_by_amt"] = dict(industry=top_a, share_amt=float(share_a[top_a]),
                                 share_count=float(share_c[top_a]),
                                 share_amt_mapped=float(share_a[top_a]/ma_) if ma_ else float("nan"))
        out["max_by_count"] = dict(industry=top_c, share_count=float(share_c[top_c]),
                                   share_amt=float(share_a[top_c]),
                                   share_count_mapped=float(share_c[top_c]/mc) if mc else float("nan"))
        ranked = sorted(map_names, key=lambda n: -share_a[n])
        out["top5_amt"] = [dict(industry=n, share_amt=float(share_a[n]),
                                share_count=float(share_c[n])) for n in ranked[:5]]
        out["top3_share_amt"] = float(sum(share_a[n] for n in ranked[:3]))
        out["top5_share_amt"] = float(sum(share_a[n] for n in ranked[:5]))
        out["top3_share_count"] = float(sum(share_c[n] for n in
                                            sorted(map_names, key=lambda n: -share_c[n])[:3]))
    return out

def log_dist(tag, uname, dd, n_trades):
    log(f"DIST {tag} {uname} trades={n_trades} industries_mapped={dd['n_industries_mapped']} "
        f"coverage_count={dd['coverage_count']:.4f} coverage_amt={dd['coverage_amt']:.4f} "
        f"unmapped_count={dd['unmapped_share_count']:.4f} unmapped_amt={dd['unmapped_share_amt']:.4f} "
        f"HHI_mapped_count={dd['hhi_mapped_count']:.4f} HHI_mapped_amt={dd['hhi_mapped_amt']:.4f} "
        f"effN_amt={dd['eff_n_mapped_amt']:.2f} "
        f"HHI_full_amt_bounds=[{dd['hhi_full_lo_amt']:.4f},{dd['hhi_full_hi_amt']:.4f}] "
        f"max_amt={dd['max_by_amt']['industry']} share_amt={dd['max_by_amt']['share_amt']:.4f} "
        f"share_amt_mapped={dd['max_by_amt']['share_amt_mapped']:.4f} "
        f"share_count={dd['max_by_amt']['share_count']:.4f} "
        f"max_count={dd['max_by_count']['industry']} share_count={dd['max_by_count']['share_count']:.4f} "
        f"share_amt={dd['max_by_count']['share_amt']:.4f} "
        f"top3_amt={dd['top3_share_amt']:.4f} top5_amt={dd['top5_share_amt']:.4f} "
        f"top3_count={dd['top3_share_count']:.4f}")
    log(f"DIST_TOP5 {tag} {uname} " + " ".join(
        f"{x['industry']}:amt{x['share_amt']:.4f}/cnt{x['share_count']:.4f}"
        for x in dd["top5_amt"]))

results = dict(
    task="2547 industry concentration: det-cold + W4 holdings industry distribution "
         "and ex-post signal-layer exclusion of largest industry, formal_pass=0",
    panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
               main_odd=int((main&(parity==1)).sum()),
               main_even=int((main&(parity==0)).sum()),
               nav_start=days[s0], nav_end=days[e0], ndays=ND),
    industry=dict(source="sina_industry_members.csv snapshot (helper-45), non-PIT, "
                         "current classification backfilled to history = 未核实; "
                         "申万一级成分映射本地不存在(444); 次新股->UNMAPPED; "
                         "重复5代码取首行",
                  rows=len(rows), unique_codes=len(ind_of_code), dup_codes=n_dup,
                  categories=len(cat_cnt), industries_excl_次新股=len(cat_cnt)-1,
                  panel_mapped=int(mapped.sum()), panel_coverage=float(mapped.mean()),
                  main_mapped=int((mapped&main).sum()),
                  main_coverage=float((mapped&main).sum()/main.sum())),
    costs=list(COSTS),
    amt_weight_rule="冷门=入场时槽资本(@0.5%成本路径); W4=入场时组合资本x整手占比f"
                    "(逐种子归一后跨30种子取均值份额, 笔数同理逐种子归一取均值)",
    exclusion_rule="事后诊断: 信号层剔除最大行业(已映射中入场金额权重最大; 笔数最大不同"
                   "则敏感性同跑), UNMAPPED保留, 其余规则原样替补自然填入; "
                   "合并层两袖各剔各的最大行业; 非行业过滤规则",
    trials="2halves x (cold det1 + W4 30seeds) baseline + exclusion reruns "
           "(cold1 + W4 30seeds per excluded industry) x 3 costs; split=code_last_digit_only",
    execution="未核实", rolling_oos="未核实（本项未做滚动样本外）",
    formal_pass=0, universes={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s_ in sig_days if above[s_]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)} nweeks={len(GROUPS)}")

for uname, par in UNIV:
    pm = pmask(par)
    elig = make_elig_base(3.0) & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.20) \
        & (pct_within(off60, elig) <= 0.2)
    elig_sd = int(sum(elig[s_].sum() for s_ in sig_days))
    cand_sd = int(sum(mask[s_].sum() for s_ in sig_days))
    trad_sd = int(sum((mask[s_] & tradable_entry[s_+1]).sum()
                      for s_ in sig_days if above[s_]))
    cands = cands_by_entry(mask)
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} elig_stockdays={elig_sd} "
        f"cand_stockdays={cand_sd} gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={trad_sd}")
    sig_all = w4_signals(par=par); sig = {en: v for en, v in sig_all.items() if en > s0}
    log(f"FUNNEL W4 {uname} signals={sum(len(v) for v in sig.values())} "
        f"signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5 price>=3")

    # ---- baseline sleeves ----
    det_eq, det_st = run_cold_det(cands, s0, e0, Hd=10)
    w4_r, w4_fin, w4_curves, w4_runs05 = {}, {}, {}, None
    for cost in COSTS:
        runs = run_w4_segment(sig, s0, e0, cost=cost, seeds=range(30))
        cur = np.array([r["curve"] for r in runs])
        w4_r[cost] = daily_ret(cur); w4_fin[cost] = cur[:, -1]; w4_curves[cost] = cur
        if cost == 0.005: w4_runs05 = runs
    w4_trades_med = float(np.median([len(r["trades"]) for r in w4_runs05]))
    eqw_curve = EQW[uname]["curve"]
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname]
    baseline = {}
    for c, cost in enumerate(COSTS):
        r_cold = daily_ret(det_eq[:, c][None, :])[0]
        merged = np.cumprod(1 + 0.5*r_cold[None, :] + 0.5*w4_r[cost], axis=1)
        fin = merged[:, -1]
        ext = np.hstack([np.ones((len(merged), 1)), merged])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        segs_m, yrs_m = seg_year_curve(merged)
        med_curve = np.median(merged, axis=0)
        wk_m = weekly_curves(med_curve[None, :])[0]
        wk_e = weekly_curves(eqw_curve[None, :])[0]
        baseline[str(cost)] = dict(
            cost=cost, merge_med=float(np.median(fin)),
            p10=float(np.percentile(fin, 10)), p90=float(np.percentile(fin, 90)),
            mdd_seed_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
            segs=segs_m, yearly=yrs_m, det_cold=float(det_eq[-1, c]),
            det_cold_mdd=mdd_of(det_eq[:, c]),
            w4_med=float(np.median(w4_fin[cost])),
            w4_p10=float(np.percentile(w4_fin[cost], 10)),
            w4_p90=float(np.percentile(w4_fin[cost], 90)),
            wk_n=int(len(wk_m)), wk_t_vs0=wk_t(wk_m),
            wk_t_diff_vs_eqw=wk_t(wk_m-wk_e))
        log(f"BASELINE {uname} cost={cost} merge_med={np.median(fin):.4f} "
            f"p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
            f"mdd_seed_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} "
            f"seg21-23={segs_m[0]:.4f} seg24-26={segs_m[1]:.4f} yrs=" +
            ",".join(f"{y}:{v:.4f}" for y, v in zip(range(2021, 2027), yrs_m)) +
            f" det_cold={det_eq[-1,c]:.4f} det_mdd={mdd_of(det_eq[:,c]):.4f} "
            f"w4_med={np.median(w4_fin[cost]):.4f} eqw={eqw_curve[-1]:.4f} "
            f"cold_trades={det_st['ntr']} w4_trades_med={w4_trades_med:.0f} "
            f"wk_n={len(wk_m)} wk_t_vs0_medcurve={wk_t(wk_m):.3f} "
            f"wk_t_diff_vs_eqw={wk_t(wk_m-wk_e):.3f}")
    assert round(baseline["0.005"]["merge_med"], 4) == EXP_MERGE_MED[uname], \
        f"merge med mismatch {uname} STOP"
    assert round(baseline["0.005"]["det_cold"], 4) == EXP_DET_COLD05[uname], \
        "det cold mismatch STOP"
    log(f"REPRO_ASSERT {uname} merge_med05={baseline['0.005']['merge_med']:.4f} "
        f"expect={EXP_MERGE_MED[uname]} det05={baseline['0.005']['det_cold']:.4f} "
        f"expect={EXP_DET_COLD05[uname]} eqw={eqw_curve[-1]:.4f} OK")

    # ---- industry distributions ----
    # universe (main board, this half) by stock count
    univ_pairs = [(ind[i], 1.0, 1.0) for i in range(N) if main[i] and pm[i]]
    dist_univ = dist_from_weights(univ_pairs)
    log_dist("UNIVERSE", uname, dist_univ, len(univ_pairs))
    # cold candidate pool: tradable candidate stock-days on gate-open entry days
    pool_pairs = []
    for t in range(s0, e0):
        if cands[t] is not None:
            pool_pairs += [(ind[int(i)], 1.0, 1.0) for i in cands[t]]
    dist_pool = dist_from_weights(pool_pairs)
    log_dist("COLD_POOL", uname, dist_pool, len(pool_pairs))
    # cold holdings
    cold_pairs = [(ind[e["i"]], 1.0, e["cap05"]) for e in det_st["entries"]]
    dist_cold = dist_from_weights(cold_pairs)
    log_dist("COLD_HOLD", uname, dist_cold, len(cold_pairs))
    # cold holdings return contribution by industry (entry-cap weighted gross)
    contrib = defaultdict(float); contrib_net = defaultdict(float)
    for e in det_st["entries"]:
        contrib[ind[e["i"]]] += e["cap05"]*e["gross_r"]
        contrib_net[ind[e["i"]]] += e["cap05"]*(e["gross_r"]-0.005)
    tot_contrib = sum(contrib.values())
    top_contrib = sorted(((k, v) for k, v in contrib.items() if k != UNMAP),
                         key=lambda kv: -kv[1])[:5]
    log(f"CONTRIB COLD {uname} sum_cap_x_gross={tot_contrib:.4f} top5=" +
        " ".join(f"{k}:{v:.4f}({v/tot_contrib:.4f}of_sum)" if tot_contrib else f"{k}:{v:.4f}"
                 for k, v in top_contrib) +
        f" UNMAPPED:{contrib.get(UNMAP,0.0):.4f}")
    # W4 signals pool
    w4pool_pairs = [(ind[int(i)], 1.0, 1.0) for en in sig for i in sig[en]]
    dist_w4pool = dist_from_weights(w4pool_pairs)
    log_dist("W4_POOL", uname, dist_w4pool, len(w4pool_pairs))
    # W4 holdings: per-seed normalized shares, mean across seeds
    seed_share_c, seed_share_a, seed_hhi_a, seed_maxshare_a = [], [], [], []
    all_names = set()
    per_seed = []
    for r in w4_runs05:
        pairs = [(ind[z["i"]], 1.0, z["amt_w"]) for z in r["trades"]]
        dd = dist_from_weights(pairs); per_seed.append(dd)
        all_names |= set(dd["share_count"])
    mean_pairs = []
    for n in sorted(all_names):
        mc_ = float(np.mean([dd["share_count"].get(n, 0.0) for dd in per_seed]))
        ma__ = float(np.mean([dd["share_amt"].get(n, 0.0) for dd in per_seed]))
        mean_pairs.append((n, mc_, ma__))
    dist_w4 = dist_from_weights(mean_pairs)
    dist_w4["seed_hhi_mapped_amt_median"] = float(np.median(
        [dd["hhi_mapped_amt"] for dd in per_seed]))
    dist_w4["seed_max_share_amt_median"] = float(np.median(
        [dd["max_by_amt"]["share_amt"] for dd in per_seed]))
    dist_w4["seed_coverage_count_median"] = float(np.median(
        [dd["coverage_count"] for dd in per_seed]))
    dist_w4["trades_per_seed_median"] = w4_trades_med
    log_dist("W4_HOLD", uname, dist_w4, int(w4_trades_med))
    log(f"W4_HOLD_SEEDS {uname} hhi_mapped_amt_med={dist_w4['seed_hhi_mapped_amt_median']:.4f} "
        f"max_share_amt_med={dist_w4['seed_max_share_amt_median']:.4f} "
        f"coverage_count_med={dist_w4['seed_coverage_count_median']:.4f} "
        f"max_industry_by_seed=" +
        ",".join(f"{k}:{v}" for k, v in Counter(
            dd["max_by_amt"]["industry"] for dd in per_seed).most_common()))

    # ---- exclusion reruns (signal-layer, ex-post diagnostic) ----
    def excl_cold(excl_name):
        cands_x = [None]*T
        for t in range(T):
            if cands[t] is not None:
                keep = np.array([int(i) for i in cands[t] if ind[int(i)] != excl_name],
                                dtype=int)
                if len(keep): cands_x[t] = keep
        eq_x, st_x = run_cold_det(cands_x, s0, e0, Hd=10)
        return eq_x, st_x
    def excl_w4(excl_name):
        sig_x = {}
        for en, arr in sig.items():
            keep = np.array([int(i) for i in arr if ind[int(i)] != excl_name], dtype=int)
            if len(keep): sig_x[en] = keep
        out = {}
        for cost in COSTS:
            runs = run_w4_segment(sig_x, s0, e0, cost=cost, seeds=range(30))
            cur = np.array([r["curve"] for r in runs])
            out[cost] = dict(curves=cur, fin=cur[:, -1], r=daily_ret(cur),
                             trades_med=float(np.median([len(r["trades"]) for r in runs])),
                             signals=int(sum(len(v) for v in sig_x.values())))
        return out

    cold_max_amt = dist_cold["max_by_amt"]["industry"]
    cold_max_cnt = dist_cold["max_by_count"]["industry"]
    w4_max_amt = dist_w4["max_by_amt"]["industry"]
    w4_max_cnt = dist_w4["max_by_count"]["industry"]
    excl = {}
    # primary: each sleeve excludes its own amount-max industry
    eq_cx, st_cx = excl_cold(cold_max_amt)
    w4x = excl_w4(w4_max_amt)
    prim = {}
    for c, cost in enumerate(COSTS):
        r_cx = daily_ret(eq_cx[:, c][None, :])[0]
        r_c0 = daily_ret(det_eq[:, c][None, :])[0]
        merged_x = np.cumprod(1 + 0.5*r_cx[None, :] + 0.5*w4x[cost]["r"], axis=1)
        merged_cx_only = np.cumprod(1 + 0.5*r_cx[None, :] + 0.5*w4_r[cost], axis=1)
        merged_w4x_only = np.cumprod(1 + 0.5*r_c0[None, :] + 0.5*w4x[cost]["r"], axis=1)
        b = baseline[str(cost)]
        prim[str(cost)] = dict(
            cost=cost, cold_excl_industry=cold_max_amt, w4_excl_industry=w4_max_amt,
            cold_terminal=float(eq_cx[-1, c]), cold_base=b["det_cold"],
            cold_ratio=float(eq_cx[-1, c]/b["det_cold"]),
            cold_mdd=mdd_of(eq_cx[:, c]), cold_trades=int(st_cx["ntr"]),
            w4_med=float(np.median(w4x[cost]["fin"])), w4_base_med=b["w4_med"],
            w4_ratio=float(np.median(w4x[cost]["fin"])/b["w4_med"]),
            w4_p10=float(np.percentile(w4x[cost]["fin"], 10)),
            w4_p90=float(np.percentile(w4x[cost]["fin"], 90)),
            w4_trades_med=w4x[cost]["trades_med"],
            merge_med=float(np.median(merged_x[:, -1])), merge_base_med=b["merge_med"],
            merge_ratio=float(np.median(merged_x[:, -1])/b["merge_med"]),
            merge_p10=float(np.percentile(merged_x[:, -1], 10)),
            merge_p90=float(np.percentile(merged_x[:, -1], 90)),
            merge_cold_excl_only_med=float(np.median(merged_cx_only[:, -1])),
            merge_w4_excl_only_med=float(np.median(merged_w4x_only[:, -1])))
        log(f"EXCL_PRIMARY {uname} cost={cost} cold_excl={cold_max_amt} "
            f"cold_term={eq_cx[-1,c]:.4f} base={b['det_cold']:.4f} "
            f"ratio={eq_cx[-1,c]/b['det_cold']:.4f} cold_mdd={mdd_of(eq_cx[:,c]):.4f} "
            f"cold_trades={st_cx['ntr']} w4_excl={w4_max_amt} "
            f"w4_med={np.median(w4x[cost]['fin']):.4f} base={b['w4_med']:.4f} "
            f"ratio={np.median(w4x[cost]['fin'])/b['w4_med']:.4f} "
            f"w4_trades_med={w4x[cost]['trades_med']:.0f} "
            f"merge_med={np.median(merged_x[:,-1]):.4f} base={b['merge_med']:.4f} "
            f"ratio={np.median(merged_x[:,-1])/b['merge_med']:.4f} "
            f"merge_cold_only={np.median(merged_cx_only[:,-1]):.4f} "
            f"merge_w4_only={np.median(merged_w4x_only[:,-1]):.4f}")
    excl["primary_amt_max"] = prim
    # sensitivity: count-max if different from amount-max (per sleeve, @all costs, sleeve only)
    sens = {}
    if cold_max_cnt != cold_max_amt:
        eq_s, st_s = excl_cold(cold_max_cnt)
        sens["cold_count_max"] = dict(
            industry=cold_max_cnt,
            terminal_by_cost={str(cost): float(eq_s[-1, c])
                              for c, cost in enumerate(COSTS)},
            ratio05=float(eq_s[-1, CI]/baseline["0.005"]["det_cold"]),
            trades=int(st_s["ntr"]))
        log(f"EXCL_SENS {uname} cold_count_max={cold_max_cnt} "
            f"term05={eq_s[-1,CI]:.4f} ratio05={sens['cold_count_max']['ratio05']:.4f} "
            f"trades={st_s['ntr']}")
    if w4_max_cnt != w4_max_amt:
        w4s = excl_w4(w4_max_cnt)
        sens["w4_count_max"] = dict(
            industry=w4_max_cnt,
            med_by_cost={str(cost): float(np.median(w4s[cost]["fin"])) for cost in COSTS},
            ratio05=float(np.median(w4s[0.005]["fin"])/baseline["0.005"]["w4_med"]),
            trades_med=w4s[0.005]["trades_med"])
        log(f"EXCL_SENS {uname} w4_count_max={w4_max_cnt} "
            f"med05={np.median(w4s[0.005]['fin']):.4f} "
            f"ratio05={sens['w4_count_max']['ratio05']:.4f}")
    if not sens:
        log(f"EXCL_SENS {uname} count_max==amt_max both sleeves, no sensitivity rerun")
    excl["sensitivity_count_max"] = sens

    results["universes"][uname] = dict(
        univ_main=int((main&pm).sum()), elig_stockdays=elig_sd,
        cand_stockdays=cand_sd, tradable_stockdays=trad_sd,
        gate_open_days=gate_open, cold_trades=int(det_st["ntr"]),
        w4_signals=int(sum(len(v) for v in sig.values())),
        w4_signal_days=len(sig), w4_trades_med=w4_trades_med,
        eqw_terminal=EQW[uname]["terminal"], eqw_mdd=EQW[uname]["mdd"],
        baseline_by_cost=baseline,
        dist_universe=dist_univ, dist_cold_pool=dist_pool, dist_cold_hold=dist_cold,
        cold_contrib_top5=[dict(industry=k, cap_x_gross=float(v),
                                share_of_sum=float(v/tot_contrib) if tot_contrib else None)
                           for k, v in top_contrib],
        cold_contrib_unmapped=float(contrib.get(UNMAP, 0.0)),
        cold_contrib_sum=float(tot_contrib),
        dist_w4_pool=dist_w4pool, dist_w4_hold=dist_w4,
        exclusion=excl)

log("NOTE industry=sina snapshot non-PIT 未核实; exclusion is ex-post diagnostic, "
    "not a filter rule; no five-line judgement; formal_pass=0; "
    "execution/real slippage/rolling OOS 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
