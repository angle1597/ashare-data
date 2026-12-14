#!/usr/bin/env python3
"""2520 确定性合并月收益与水下奇偶: 合并袖月分布+水下持续期与单袖对照, 只描述.
复用2516月口径(中位曲线日历月71月/分位/最差6月/月胜率/跑赢等权/逐种子合并敏感性),
2517两袖/确定性合并构造(冷门det amt_raw升序8槽持10日单路径 x W4 seed0..29, 50/50日再平衡,
代码末位奇偶), 2515水下持续期口径(ext=[1]+曲线, 峰后首<峰至首>=峰恢复日不算水下,
期末未恢复censored, 时长交易日). 三档成本0.25/0.5/1%两袖同档, 0.5%主; 单袖对照=冷门det单路径/
W4中位曲线/同半等权(未扣成本). 规则/成本/奇偶原样, 不改规则/不扫阈值/不换分半/不选权重,
合并50/50原口径. assert合并中位@0.5%奇2.1381/偶2.0583(2462/2517), det奇1.8854/偶2.2684,
等权奇1.3569/偶1.3691. 只描述, 正式过线=0, 执行/真实滑点/滚动样本外未核实, 纸面不动真钱.
试验数: 2半x冷门det1路径+W4 30种子x3档+合并30x3档; 参数搜索=0.
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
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

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01); CI = 1  # 2520三档, 0.5%主
DELTAS = tuple(c-0.005 for c in COSTS)  # vs原0.5%假设, pp为负=成本假设下调
TIER_LABEL = {0.005:'base_0.5000pct_orig_assumption',0.00102:'explicit_lo_0.1020pct_wan2.5',0.00127:'MAIN_explicit_median_0.1270pct_wan3.75',0.00152:'explicit_hi_0.1520pct_wan5',0.00202:'scenario_median_0.2020pct_incl_slip_scenario',0.00352:'scenario_max_0.3520pct_wan5_slipRT0.20'}
DELTA_OF = dict(zip(COSTS, DELTAS))
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND}")
log("TRIALS odd/even cold_det_1path + W4_30seeds + merged_30seeds x3costs(0.25/0.5/1%); monthly71+underwater descriptive; param_search=0 weight_search=0 threshold_scan=0 split_method=code_last_digit_only")
log("NOTE 只诊断不立规则不升级; 正式过线=0; 执行口径/真实滑点未核实; 滚动样本外未核实")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

def eqw_mret(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    return np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
mret_g_mask = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mr_g = np.array([Rc[t, mret_g_mask[t]].mean() if mret_g_mask[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mr_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
EQW = {}
for uname, par in UNIV:
    mr = eqw_mret(par); ec = np.cumprod(1+mr[s0:e0+1])
    ext = np.concatenate([[1.0], ec])
    EQW[uname] = dict(mret=mr, curve=ec, terminal=float(ec[-1]),
                      mdd=float((ext/np.maximum.accumulate(ext)-1).min()))
    log(f"EQW {uname} terminal={ec[-1]:.4f} mdd={EQW[uname]['mdd']:.4f}")

# ---------- 冷门(2462引擎 + 持仓记录) ----------
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig_base = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
             & main & (~ISST) & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0))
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
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)

def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(1, T):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_cold_det(cands_, a, b, K=8, Hd=10):
    """2462确定性引擎逐字 + 每日收盘持仓权重记录(0.5%成本列, 股票dict+现金权重)。"""
    nc = len(COSTS); ci = COSTS.index(0.005)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; holds = []
    for t in range(a, b+1):
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; nent += 1
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                r = P[t, i]/ent_adj[j]-1
                cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
        eq[t-a] = v.sum(0)
        nav = v[:, ci].sum(); hw = {}; cash = 0.0
        for j in range(K):
            if hold[j] >= 0: hw[hold[j]] = hw.get(hold[j], 0.0) + v[j, ci]/nav
            else: cash += v[j, ci]/nav
        holds.append((hw, cash))
    return eq, dict(ntr=ntr, nent=nent), holds

# ---------- W4(2462引擎 + 持仓记录) ----------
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
        holds = []
        for tt in range(a, b+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            hw = {}; cash = 1.0
            if cur is not None:
                z, base = cur
                if tt < min(z["ex"], b+1) and tt < b or (tt == b and not z["realized"]):
                    pos = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]])
                    eq[tt-a] = pos
                    wstock = base*z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]]/pos
                    hw = {z["i"]: float(wstock)}; cash = 1.0-float(wstock)
                elif tt == z["ex"] and z["realized"]:
                    cap = base*(1+z["f"]*(z["r"]-z["cost"])); eq[tt-a] = cap; cur = None
                else:
                    eq[tt-a] = cap
            else:
                eq[tt-a] = cap
            holds.append((hw, cash))
        runs.append(dict(seed=sd, terminal=float(eq[-1]), trades=taken, curve=eq,
                         holds=holds,
                         n_open_end=int(sum(1 for z in taken if not z["realized"]))))
    return runs

# ---------- 统计工具 ----------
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
def dist(x):
    x = np.asarray(x, float)
    return dict(mean=float(x.mean()), med=float(np.median(x)),
                p10=float(np.percentile(x, 10)), p90=float(np.percentile(x, 90)),
                p99=float(np.percentile(x, 99)), max=float(x.max()),
                frac_pos=float((x > 1e-12).mean()))

# 2479各半/共同平衡点(%/日, 原样引用, 本项assert合并中位复现后使用)


# ---------- 2516月口径 + 2515水下口径 (原样) ----------
def monthly(curve, a=s0, b=e0):
    labs=[x[:7] for x in days[a:b+1]]; groups={}
    for i,l in enumerate(labs): groups.setdefault(l,[]).append(i)
    keys=list(groups.keys()); ext=np.concatenate([[1.0],curve])
    mr=np.array([ext[groups[k][-1]+1]/ext[groups[k][0]]-1 for k in keys])
    assert abs(np.prod(1+mr)-curve[-1])<1e-9, "monthly product != terminal"
    return mr, keys
def tail_stats(wr):
    qs={f"p{q}":float(np.percentile(wr,q)) for q in (5,10,25,50,75,90,95)}
    return dict(n=int(len(wr)),mean=float(wr.mean()),std=float(wr.std(ddof=1)),
        min=float(wr.min()),max=float(wr.max()),win_share=float((wr>0).mean()),
        neg_share=float((wr<0).mean()),zero_share=float((wr==0).mean()),**qs,
        worst6_mean=float(np.sort(wr)[:6].mean()),best6_mean=float(np.sort(wr)[-6:].mean()))
nav_days=days[s0:e0+1]
def dist(vals):
    v=np.array([x for x in vals if x is not None],dtype=float)
    if len(v)==0: return dict(n=0,med=None,p90=None,max=None,mean=None)
    return dict(n=int(len(v)),med=float(np.median(v)),p90=float(np.percentile(v,90)),max=float(v.max()),mean=float(v.mean()))
def underwater(curve):
    ext=np.concatenate([[1.0],np.asarray(curve,dtype=float)]); ext_days=[days[s0-1]]+nav_days
    peak_i,peak_v=0,ext[0]; ep=None; eps=[]
    for i in range(1,len(ext)):
        if ep is None:
            if ext[i]>=peak_v: peak_i,peak_v=i,ext[i]
            else: ep=dict(peak_i=peak_i,peak_v=float(peak_v),start_i=i,trough_i=i,trough_v=float(ext[i]))
        else:
            if ext[i]<ep["trough_v"]: ep["trough_i"],ep["trough_v"]=i,float(ext[i])
            if ext[i]>=ep["peak_v"]:
                ep["recovery_i"]=i; ep["censored"]=False; eps.append(ep); ep=None; peak_i,peak_v=i,ext[i]
    if ep is not None: ep["recovery_i"]=None; ep["censored"]=True; eps.append(ep)
    out=[]
    for e in eps:
        rec=e["recovery_i"]; last_below=(rec-1) if rec is not None else len(ext)-1
        out.append(dict(peak_date=ext_days[e["peak_i"]],peak_val=e["peak_v"],start_date=ext_days[e["start_i"]],
            trough_date=ext_days[e["trough_i"]],trough_val=e["trough_v"],
            recovery_date=(ext_days[rec] if rec is not None else None),censored=bool(e["censored"]),
            below_days=int(last_below-e["peak_i"]),peak_to_trough=int(e["trough_i"]-e["peak_i"]),
            trough_to_recovery=(int(rec-e["trough_i"]) if rec is not None else None),
            peak_to_recovery=(int(rec-e["peak_i"]) if rec is not None else None),
            depth=float(e["trough_v"]/e["peak_v"]-1)))
    run_peak=np.maximum.accumulate(ext); below_total=int((ext[1:]<run_peak[1:]).sum())
    assert sum(e["below_days"] for e in out)==below_total
    mdd=float((ext/run_peak-1).min())
    if out: assert abs(min(e["depth"] for e in out)-mdd)<1e-12
    rec_eps=[e for e in out if not e["censored"]]
    summ=dict(terminal=float(curve[-1]),mdd=mdd,n_episodes=len(out),n_recovered=len(rec_eps),
        n_censored=len(out)-len(rec_eps),below_days_total=below_total,ndays=len(curve),
        underwater_share=below_total/len(curve),
        dist_below_recovered=dist([e["below_days"] for e in rec_eps]),
        dist_below_all=dist([e["below_days"] for e in out]),
        dist_peak_to_trough_recovered=dist([e["peak_to_trough"] for e in rec_eps]),
        dist_trough_to_recovery=dist([e["trough_to_recovery"] for e in rec_eps]),
        dist_peak_to_recovery=dist([e["peak_to_recovery"] for e in rec_eps]),
        dist_depth_recovered=dist([e["depth"] for e in rec_eps]),
        dist_depth_all=dist([e["depth"] for e in out]),
        deepest=min(out,key=lambda e:e["depth"]) if out else None,
        longest_recovered=(max(rec_eps,key=lambda e:e["below_days"]) if rec_eps else None),
        longest_all=(max(out,key=lambda e:e["below_days"]) if out else None),episodes=out)
    below_mask=ext[1:]<run_peak[1:]
    summ["yearly_underwater"]={str(y):dict(below_days=int(below_mask[[i for i,dd in enumerate(nav_days) if int(dd[:4])==y]].sum()),
        ndays=int(sum(1 for dd in nav_days if int(dd[:4])==y))) for y in range(2021,2027)}
    for y,v in summ["yearly_underwater"].items(): v["share"]=v["below_days"]/v["ndays"]
    return summ
def fmt_dist(dd,dec=1):
    if dd["n"]==0: return "n=0"
    return f"n={dd['n']} med={dd['med']:.{dec}f} p90={dd['p90']:.{dec}f} max={dd['max']:.{dec}f} mean={dd['mean']:.{dec}f}"
def fmt_ep(e):
    if e is None: return "none"
    return (f"peak={e['peak_date']}({e['peak_val']:.4f}) start={e['start_date']} trough={e['trough_date']}({e['trough_val']:.4f}) "
            f"depth={e['depth']:.4f} recovery={e['recovery_date']} censored={e['censored']} below_days={e['below_days']} "
            f"peak_to_trough={e['peak_to_trough']} trough_to_recovery={e['trough_to_recovery']} peak_to_recovery={e['peak_to_recovery']}")
def log_uw(tag,u):
    log(f"UW {tag} terminal={u['terminal']:.4f} mdd={u['mdd']:.4f} episodes={u['n_episodes']} recovered={u['n_recovered']} censored={u['n_censored']} below_days_total={u['below_days_total']}/{u['ndays']} underwater_share={u['underwater_share']:.4f}")
    log(f"UW_DIST {tag} below_days_recovered {fmt_dist(u['dist_below_recovered'])} | below_days_all_incl_censored {fmt_dist(u['dist_below_all'])}")
    log(f"UW_DIST {tag} peak_to_trough_recovered {fmt_dist(u['dist_peak_to_trough_recovered'])} | trough_to_recovery {fmt_dist(u['dist_trough_to_recovery'])} | peak_to_recovery {fmt_dist(u['dist_peak_to_recovery'])}")
    log(f"UW_DIST {tag} depth_recovered {fmt_dist(u['dist_depth_recovered'],4)} | depth_all {fmt_dist(u['dist_depth_all'],4)}")
    log(f"UW_DEEPEST {tag} {fmt_ep(u['deepest'])}")
    log(f"UW_LONGEST_RECOVERED {tag} {fmt_ep(u['longest_recovered'])}")
    log(f"UW_LONGEST_ALL {tag} {fmt_ep(u['longest_all'])}")
    log(f"UW_YEARLY {tag} "+" ".join(f"{y}:{v['below_days']}/{v['ndays']}={v['share']:.3f}" for y,v in u["yearly_underwater"].items()))
    for k,e in enumerate(u["episodes"]): log(f"UW_EP {tag} #{k+1} {fmt_ep(e)}")
def log_month(tag,mr,labels,me=None):
    ms=tail_stats(mr)
    beat=f" beat_eqw_share={float((mr>me).mean()):.4f}" if me is not None else ""
    log(f"MONTH {tag} nmonths={ms['n']} mean={ms['mean']:.5f} std={ms['std']:.5f} p5={ms['p5']:.4f} p10={ms['p10']:.4f} p25={ms['p25']:.4f} p50={ms['p50']:.4f} p75={ms['p75']:.4f} p90={ms['p90']:.4f} p95={ms['p95']:.4f} min={ms['min']:.4f} max={ms['max']:.4f} win_share={ms['win_share']:.4f} neg_share={ms['neg_share']:.4f} zero_share={ms['zero_share']:.4f}{beat} worst6_mean={ms['worst6_mean']:.4f} best6_mean={ms['best6_mean']:.4f}")
    return ms

EXP_MERGE_MED={"odd":2.1381,"even":2.0583}; EXP_DET_COLD05={"odd":1.8854,"even":2.2684}; EXP_EQW={"odd":1.3569,"even":1.3691}
results=dict(task="2520 deterministic merged monthly returns and underwater duration odd/even: merged sleeve monthly distribution + underwater vs single sleeves, descriptive only, formal_pass=0",
 panel=dict(T=T,N=N,first=days[0],last=days[-1],main=int(main.sum()),main_odd=int((main&(parity==1)).sum()),main_even=int((main&(parity==0)).sum()),nav_start=days[s0],nav_end=days[e0],ndays=ND,init_peak_date=days[s0-1]),
 costs=list(COSTS),definition="monthly: median-curve calendar-month 71 (2021-01 partial base1..2026-11), quantiles/win/worst6/beat-eqw, pooled seed-month sensitivity correlated; underwater: 2515 caliber; merged=cold det single path x W4 seed0..29 50/50 daily rebalance, both sleeves same cost tier",
 trials="2halves x cold_det1 + W4 30seeds x3costs + merged 30x3costs; param/weight/threshold search=0; split=code_last_digit_only",
 execution="未核实(同2517)",rolling_oos="未核实（本项未做滚动样本外）",formal_pass=0,universes={})
sig_days=list(range(s0-1,e0-1)); gate_open=int(sum(1 for s_ in sig_days if above[s_]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)}")
log("MONTH_DEF primary=median-curve calendar-month nmonths=71 first=2021-01(partial base1) last=2026-11; single sleeves cold_det(single)/W4(median curve)/eqw; pooled merged seed-months 30x71 correlated sensitivity")
log("UW_DEF ext=[1.0]+curve init peak day before nav; episode first below peak to first >=peak (recovery not underwater); censored at end; durations trading days")

for uname,par in UNIV:
    pm=pmask(par); elig=elig_base&pm[None,:]
    mask=elig&(pct_within(r20,elig)>0.6)&(pct_within(amt_raw,elig)<=0.2)&(pct_within(off60,elig)<=0.2)
    cands=cands_by_entry(mask)
    elig_sd=int(sum(elig[s_].sum() for s_ in sig_days)); cand_sd=int(sum(mask[s_].sum() for s_ in sig_days))
    trad_sd=int(sum((mask[s_]&tradable_entry[s_+1]).sum() for s_ in sig_days if above[s_]))
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} elig_stockdays={elig_sd} cand_stockdays={cand_sd} gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={trad_sd}")
    det_eq,det_st,cold_holds=run_cold_det(cands,s0,e0)  # (ndays,3costs)
    sig_all=w4_signals(par=par); sig={en:v for en,v in sig_all.items() if en>s0}
    log(f"FUNNEL W4 {uname} signals={sum(len(v) for v in sig.values())} signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5")
    eqw_curve=EQW[uname]["curve"]; me,labels=monthly(eqw_curve)
    assert len(labels)==71 and labels[0]=="2021-01" and labels[-1]=="2026-11"
    eqw_m=log_month(f"{uname}_eqw",me,labels)
    uw_eqw=underwater(eqw_curve); log_uw(f"{uname}_eqw",uw_eqw)
    urec=dict(univ_main=int((main&pm).sum()),elig_stockdays=elig_sd,cand_stockdays=cand_sd,tradable_stockdays=trad_sd,
        cold_det_trades=int(det_st["ntr"]),cold_det_entries=int(det_st["nent"]),
        w4_signals=int(sum(len(v) for v in sig.values())),w4_signal_days=len(sig),
        eqw_terminal=EQW[uname]["terminal"],eqw_mdd=EQW[uname]["mdd"],
        month_eqw=dict(**eqw_m,worst6=[dict(month=labels[i],ret=float(me[i])) for i in np.argsort(me)[:6]]),
        underwater_eqw=uw_eqw,by_cost={})
    assert round(EQW[uname]["terminal"],4)==EXP_EQW[uname]
    for c,cost in enumerate(COSTS):
        cold_cur=det_eq[:,c]
        w4_runs=run_w4_segment(sig,s0,e0,cost=cost,seeds=range(30))
        w4_cur=np.array([r["curve"] for r in w4_runs])
        r_cold=daily_ret(cold_cur[None,:])[0]; r_w4=daily_ret(w4_cur)
        merged=np.cumprod(1+0.5*r_cold[None,:]+0.5*r_w4,axis=1)
        fin=merged[:,-1]; ext=np.hstack([np.ones((len(merged),1)),merged])
        mdd_seeds=(ext/np.maximum.accumulate(ext,1)-1).min(1)
        w4_fin=w4_cur[:,-1]
        segs_m,yrs_m=seg_year_curve(merged); segs_w,yrs_w=seg_year_curve(w4_cur)
        # cold segs/yrs single
        def seg_year_single(cur):
            cc=cur[None,:]; return seg_year_curve(cc)
        segs_c,yrs_c=seg_year_single(cold_cur)
        log(f"BASELINE {uname} cost={cost} merge_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} mdd_seed_med={np.median(mdd_seeds):.4f} mdd_worst={mdd_seeds.min():.4f} seg21-23={segs_m[0]:.4f} seg24-26={segs_m[1]:.4f} yrs="+",".join(f"{y}:{v:.4f}" for y,v in zip(range(2021,2027),yrs_m))+f" det_cold={cold_cur[-1]:.4f} cold_seg={segs_c[0]:.4f}/{segs_c[1]:.4f} w4_term_med={np.median(w4_fin):.4f} w4_p10={np.percentile(w4_fin,10):.4f} w4_p90={np.percentile(w4_fin,90):.4f} w4_seg={segs_w[0]:.4f}/{segs_w[1]:.4f} eqw={eqw_curve[-1]:.4f} diff_vs_eqw={np.median(fin)-eqw_curve[-1]:+.4f} ratio_vs_eqw={np.median(fin)/eqw_curve[-1]:.4f} cold_trades={det_st['ntr']} w4_trades_med={np.median([len(r['trades']) for r in w4_runs]):.0f}")
        if c==CI:
            assert round(float(np.median(fin)),4)==EXP_MERGE_MED[uname],f"merge med mismatch {uname} STOP"
            assert round(float(cold_cur[-1]),4)==EXP_DET_COLD05[uname],"det cold mismatch STOP"
            log(f"REPRO_ASSERT {uname} merge_med05={np.median(fin):.4f} expect={EXP_MERGE_MED[uname]} det05={cold_cur[-1]:.4f} expect={EXP_DET_COLD05[uname]} eqw={eqw_curve[-1]:.4f} OK")
        # monthly: merged median curve, cold single, w4 median curve
        med_merged=np.median(merged,axis=0); med_w4=np.median(w4_cur,axis=0)
        mr_m,_=monthly(med_merged); mr_c,_=monthly(cold_cur); mr_w,_=monthly(med_w4)
        ms_m=log_month(f"{uname}_merged_medcurve_cost{cost}",mr_m,labels,me)
        ms_c=log_month(f"{uname}_cold_det_cost{cost}",mr_c,labels,me)
        ms_w=log_month(f"{uname}_w4_medcurve_cost{cost}",mr_w,labels,me)
        worst6_m=[dict(month=labels[i],ret=float(mr_m[i]),eqw_ret=float(me[i]),cold_ret=float(mr_c[i]),w4_ret=float(mr_w[i]),diff_vs_eqw=float(mr_m[i]-me[i])) for i in np.argsort(mr_m)[:6]]
        best6_m=[dict(month=labels[i],ret=float(mr_m[i]),eqw_ret=float(me[i]),cold_ret=float(mr_c[i]),w4_ret=float(mr_w[i])) for i in np.argsort(mr_m)[-6:][::-1]]
        if c==CI:
            for rank,w_ in enumerate(worst6_m,1): log(f"WORST6 {uname} rank={rank} month={w_['month']} merged={w_['ret']:.4f} eqw={w_['eqw_ret']:.4f} cold={w_['cold_ret']:.4f} w4={w_['w4_ret']:.4f} diff_vs_eqw={w_['diff_vs_eqw']:+.4f}")
            for rank,w_ in enumerate(best6_m,1): log(f"BEST6 {uname} rank={rank} month={w_['month']} merged={w_['ret']:.4f} eqw={w_['eqw_ret']:.4f} cold={w_['cold_ret']:.4f} w4={w_['w4_ret']:.4f}")
            # segments/years merged vs eqw
            for seg_name,sel in (("2021-2023",[i for i,l in enumerate(labels) if int(l[:4])<=2023]),("2024-2026",[i for i,l in enumerate(labels) if int(l[:4])>=2024])):
                a_=tail_stats(mr_m[sel]); b_=tail_stats(me[sel])
                log(f"MONTH_SEG {uname} {seg_name} nmonths={a_['n']} merged mean={a_['mean']:.5f} p5={a_['p5']:.4f} p50={a_['p50']:.4f} p95={a_['p95']:.4f} min={a_['min']:.4f} win={a_['win_share']:.4f} beat_eqw={float((mr_m[sel]>me[sel]).mean()):.4f} | eqw mean={b_['mean']:.5f} p5={b_['p5']:.4f} p50={b_['p50']:.4f} win={b_['win_share']:.4f}")
            # pooled seed-month sensitivity
            seed_mr=np.array([monthly(merged[k])[0] for k in range(30)])
            pooled=tail_stats(seed_mr.ravel()); per=[tail_stats(seed_mr[k]) for k in range(30)]
            beat_seed=np.array([float((seed_mr[k]>me).mean()) for k in range(30)])
            def aggk(key):
                v=np.array([d[key] for d in per]); return dict(med=float(np.median(v)),p10=float(np.percentile(v,10)),p90=float(np.percentile(v,90)))
            pooled_rec=dict(n_seed_months=int(seed_mr.size),**pooled,per_seed_win_share=aggk("win_share"),per_seed_min=aggk("min"),per_seed_p50=aggk("p50"),per_seed_p5=aggk("p5"),
                per_seed_beat_eqw=dict(med=float(np.median(beat_seed)),p10=float(np.percentile(beat_seed,10)),p90=float(np.percentile(beat_seed,90))),
                note="30 seeds x71 correlated, sensitivity only")
            log(f"MONTH_POOLED_SEEDMONTH {uname} cost=0.005 n={seed_mr.size} mean={pooled['mean']:.5f} std={pooled['std']:.5f} p5={pooled['p5']:.4f} p10={pooled['p10']:.4f} p25={pooled['p25']:.4f} p50={pooled['p50']:.4f} p75={pooled['p75']:.4f} p90={pooled['p90']:.4f} p95={pooled['p95']:.4f} min={pooled['min']:.4f} max={pooled['max']:.4f} win_share={pooled['win_share']:.4f} neg_share={pooled['neg_share']:.4f} zero_share={pooled['zero_share']:.4f} (correlated)")
            log(f"MONTH_PERSEED {uname} win med={pooled_rec['per_seed_win_share']['med']:.4f} p10={pooled_rec['per_seed_win_share']['p10']:.4f} p90={pooled_rec['per_seed_win_share']['p90']:.4f} beat_eqw med={pooled_rec['per_seed_beat_eqw']['med']:.4f} worst_month med={pooled_rec['per_seed_min']['med']:.4f} p50 med={pooled_rec['per_seed_p50']['med']:.4f}")
        else:
            pooled_rec=None
        # underwater
        uw_m=underwater(med_merged); uw_c=underwater(cold_cur); uw_w=underwater(med_w4)
        if c==CI:
            log_uw(f"{uname}_merged_medcurve_0.5pct",uw_m); log_uw(f"{uname}_cold_det_0.5pct",uw_c); log_uw(f"{uname}_w4_medcurve_0.5pct",uw_w)
            for nm,base in (("cold_det",uw_c),("w4_medcurve",uw_w),("eqw",uw_eqw)):
                log(f"UW_DIFF {uname} merged_minus_{nm} episodes={uw_m['n_episodes']-base['n_episodes']:+d} below_share={uw_m['underwater_share']-base['underwater_share']:+.4f} below_rec_med={uw_m['dist_below_recovered']['med']-base['dist_below_recovered']['med']:+.1f} below_rec_p90={uw_m['dist_below_recovered']['p90']-base['dist_below_recovered']['p90']:+.1f} below_rec_max={uw_m['dist_below_recovered']['max']-base['dist_below_recovered']['max']:+.1f} trough_to_rec_med={uw_m['dist_trough_to_recovery']['med']-base['dist_trough_to_recovery']['med']:+.1f} mdd={uw_m['mdd']-base['mdd']:+.4f} (descriptive)")
            # per-seed underwater ref
            sl,sm,ss,sn=[],[],[],[]
            for k in range(30):
                u=underwater(merged[k]); sl.append(u["longest_all"]["below_days"] if u["longest_all"] else 0); sm.append(u["mdd"]); ss.append(u["underwater_share"]); sn.append(u["n_episodes"])
            perseed_uw=dict(longest_below_days_med=float(np.median(sl)),longest_below_days_p10=float(np.percentile(sl,10)),longest_below_days_p90=float(np.percentile(sl,90)),mdd_med=float(np.median(sm)),underwater_share_med=float(np.median(ss)),episodes_med=float(np.median(sn)))
            log(f"UW_PERSEED {uname} merged 0.5pct longest_below med={np.median(sl):.1f} p10={np.percentile(sl,10):.1f} p90={np.percentile(sl,90):.1f} mdd med={np.median(sm):.4f} share med={np.median(ss):.4f} episodes med={np.median(sn):.1f} (vs medcurve episodes={uw_m['n_episodes']} longest_all={uw_m['longest_all']['below_days']} mdd={uw_m['mdd']:.4f} share={uw_m['underwater_share']:.4f})")
        else:
            perseed_uw=None
            for tag,u in ((f"{uname}_merged_medcurve",uw_m),(f"{uname}_cold_det",uw_c),(f"{uname}_w4_medcurve",uw_w)):
                log(f"UW_COST {tag} cost={cost} terminal={u['terminal']:.4f} mdd={u['mdd']:.4f} episodes={u['n_episodes']} recovered={u['n_recovered']} censored={u['n_censored']} below_share={u['underwater_share']:.4f} below_rec_med={u['dist_below_recovered']['med']} below_rec_p90={u['dist_below_recovered']['p90']} below_rec_max={u['dist_below_recovered']['max']} deepest_depth={u['deepest']['depth']:.4f} deepest_peak={u['deepest']['peak_date']} deepest_trough={u['deepest']['trough_date']} deepest_recovery={u['deepest']['recovery_date']}")
        urec["by_cost"][str(cost)]=dict(cost=cost,
            merged=dict(med=float(np.median(fin)),p10=float(np.percentile(fin,10)),p90=float(np.percentile(fin,90)),mdd_seed_med=float(np.median(mdd_seeds)),mdd_worst=float(mdd_seeds.min()),segs=segs_m,yearly=yrs_m,medcurve_terminal=float(med_merged[-1])),
            cold_det=dict(terminal=float(cold_cur[-1]),segs=segs_c,yearly=yrs_c),
            w4=dict(med=float(np.median(w4_fin)),p10=float(np.percentile(w4_fin,10)),p90=float(np.percentile(w4_fin,90)),segs=segs_w,yearly=yrs_w,medcurve_terminal=float(med_w4[-1]),trades_med=float(np.median([len(r['trades']) for r in w4_runs]))),
            month_merged=dict(**ms_m,worst6=worst6_m,best6=best6_m,beat_eqw_share=float((mr_m>me).mean())),
            month_cold=dict(**ms_c,beat_eqw_share=float((mr_c>me).mean())),
            month_w4=dict(**ms_w,beat_eqw_share=float((mr_w>me).mean())),
            month_pooled_seedmonth=pooled_rec,
            underwater_merged=uw_m,underwater_cold=uw_c,underwater_w4=uw_w,underwater_perseed=perseed_uw)
    results["universes"][uname]=urec

log("NOTE descriptive only; no rule/threshold/split/weight change; formal_pass=0; execution/real slippage/rolling OOS 未核实")
log("DONE")
with open(f"{HERE}/results.json","w") as fh: json.dump(results,fh,ensure_ascii=False,indent=2)
with open(f"{HERE}/output.txt","w") as fh: fh.write("\n".join(LINES)+"\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
