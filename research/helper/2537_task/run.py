"""2537 合并年胜率来源拆解奇偶: 2532合并胜年按两袖贡献符号拆分, 只诊断.
复用2529季拆解逻辑原样改年 + 2532合并年口径原样: 冷门det单路径 x W4 seed0..29,
50/50日再平衡, 代码末位奇偶, 三档成本0.25/0.5/1%两袖同档0.5%主,
中位曲线日历年6年(2021残年自01-04以1为基, 2022-2025整年, 2026残年至11-30, 同2532).
主口径: 合并中位曲线年收益>0为胜年, 按冷门det年收益与W4中位曲线年收益符号
(>0/=0/<0精确零)分双正/仅冷门正/仅W4正/双非正; 另报3x3、全年条件胜率、
负年对照、胜年收益算术和占比、单正胜年正负袖幅比、残差(合并-0.5两袖年收益和,
中位曲线合成+日再平衡复利故非加性). 敏感性: 逐种子180种子-年同拆(相关非独立),
两段2021-2023/2024-2026各3年与整年-only 2022-2025 4年@0.5%.
assert合并中位@0.5%奇2.1381/偶2.0583, det奇1.8854/偶2.2684, 等权奇1.3569/偶1.3691,
年胜率@0.5%奇1.0000/偶0.8333(2532). 不改规则/不扫阈值/不换分半/不选权重/不立规则.
只诊断, 正式过线=0, 执行/真实滑点/滚动样本外未核实, 纸面不动真钱.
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
log("TRIALS odd/even cold_det_1path + W4_30seeds + merged_30seeds x3costs(0.25/0.5/1%); yearly6 win-source sign decomposition descriptive; param_search=0 weight_search=0 threshold_scan=0 split_method=code_last_digit_only")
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


# ---------- 2532年口径 (原样) + 2529拆解逻辑改年 ----------
def yearly(curve, a=s0, b=e0):
    labs=[x[:4] for x in days[a:b+1]]; groups={}
    for i,l in enumerate(labs): groups.setdefault(l,[]).append(i)
    keys=list(groups.keys()); ext=np.concatenate([[1.0],curve])
    mr=np.array([ext[groups[k][-1]+1]/ext[groups[k][0]]-1 for k in keys])
    assert abs(np.prod(1+mr)-curve[-1])<1e-9, "yearly product != terminal"
    return mr, keys
def tail_stats(wr):
    qs={f"p{q}":float(np.percentile(wr,q)) for q in (5,10,25,50,75,90,95)}
    return dict(n=int(len(wr)),mean=float(wr.mean()),std=float(wr.std(ddof=1)),
        min=float(wr.min()),max=float(wr.max()),win_share=float((wr>0).mean()),
        neg_share=float((wr<0).mean()),zero_share=float((wr==0).mean()),**qs,
        worst2_mean=float(np.sort(wr)[:2].mean()),best2_mean=float(np.sort(wr)[-2:].mean()))
nav_days=days[s0:e0+1]
EXP_MERGE_MED={"odd":2.1381,"even":2.0583}; EXP_DET_COLD05={"odd":1.8854,"even":2.2684}; EXP_EQW={"odd":1.3569,"even":1.3691}
EXP_WIN05={"odd":1.0000,"even":0.8333}
CATS=["both_pos","cold_only_pos","w4_only_pos","neither_pos"]
def sgn(x): return "pos" if x>0 else ("zero" if x==0 else "neg")
def cat_of(c,w):
    if c>0 and w>0: return "both_pos"
    if c>0: return "cold_only_pos"
    if w>0: return "w4_only_pos"
    return "neither_pos"
def decomp(mr_m,mr_c,mr_w,labels=None):
    cats=np.array([cat_of(c,w) for c,w in zip(mr_c,mr_w)])
    win=mr_m>0; loss=mr_m<0; zero=mr_m==0
    out=dict(n=int(len(mr_m)),n_win=int(win.sum()),n_loss=int(loss.sum()),n_zero=int(zero.sum()),
        win_share=float(win.mean()),sum_win_ret=float(mr_m[win].sum()),sum_loss_ret=float(mr_m[loss].sum()),
        resid_mean=float((mr_m-0.5*(mr_c+mr_w)).mean()),
        resid_med=float(np.median(mr_m-0.5*(mr_c+mr_w))),
        resid_abs_med=float(np.median(np.abs(mr_m-0.5*(mr_c+mr_w)))),
        resid_abs_max=float(np.abs(mr_m-0.5*(mr_c+mr_w)).max()),by_cat={},grid3x3={})
    for cat in CATS:
        m=cats==cat; mw=m&win; ml=m&loss
        rec=dict(n=int(m.sum()),share_all=float(m.mean()),n_win=int(mw.sum()),n_loss=int(ml.sum()),
            n_zero=int((m&zero).sum()),
            win_rate_in_cat=(float(mw.sum()/m.sum()) if m.sum() else None),
            share_of_wins=(float(mw.sum()/win.sum()) if win.sum() else None),
            share_of_losses=(float(ml.sum()/loss.sum()) if loss.sum() else None),
            mean_merged=(float(mr_m[m].mean()) if m.sum() else None),
            med_merged=(float(np.median(mr_m[m])) if m.sum() else None),
            mean_merged_win=(float(mr_m[mw].mean()) if mw.sum() else None),
            med_merged_win=(float(np.median(mr_m[mw])) if mw.sum() else None),
            sum_win_ret=float(mr_m[mw].sum()),
            share_sum_win_ret=(float(mr_m[mw].sum()/mr_m[win].sum()) if win.sum() and mr_m[win].sum()!=0 else None),
            mean_cold=(float(mr_c[m].mean()) if m.sum() else None),
            mean_w4=(float(mr_w[m].mean()) if m.sum() else None),
            mean_cold_win=(float(mr_c[mw].mean()) if mw.sum() else None),
            mean_w4_win=(float(mr_w[mw].mean()) if mw.sum() else None))
        if cat in ("cold_only_pos","w4_only_pos"):
            pos=mr_c if cat=="cold_only_pos" else mr_w
            oth=mr_w if cat=="cold_only_pos" else mr_c
            rec["win_other_zero"]=int((mw&(oth==0)).sum()); rec["win_other_neg"]=int((mw&(oth<0)).sum())
            sel=mw&(oth<0)
            rec["win_pos_over_absneg_med"]=(float(np.median(pos[sel]/np.abs(oth[sel]))) if sel.sum() else None)
            rec["win_pos_over_absneg_mean"]=(float((pos[sel]/np.abs(oth[sel])).mean()) if sel.sum() else None)
        if labels is not None:
            rec["win_years"]=[labels[i] for i in np.where(mw)[0]]
            rec["loss_years"]=[labels[i] for i in np.where(ml)[0]]
        out["by_cat"][cat]=rec
    for a in ("pos","zero","neg"):
        for b in ("pos","zero","neg"):
            m=np.array([(sgn(c)==a and sgn(w)==b) for c,w in zip(mr_c,mr_w)])
            out["grid3x3"][f"cold_{a}_w4_{b}"]=dict(n=int(m.sum()),n_win=int((m&win).sum()),
                n_loss=int((m&loss).sum()),n_zero=int((m&zero).sum()),
                win_rate=(float((m&win).sum()/m.sum()) if m.sum() else None),
                mean_merged=(float(mr_m[m].mean()) if m.sum() else None))
    single=out["by_cat"]["cold_only_pos"]["n_win"]+out["by_cat"]["w4_only_pos"]["n_win"]
    out["single_pos_win"]=int(single)
    out["single_pos_share_of_wins"]=float(single/win.sum()) if win.sum() else None
    out["both_pos_share_of_wins"]=out["by_cat"]["both_pos"]["share_of_wins"]
    return out
def log_decomp(tag,d):
    log(f"DECOMP {tag} n={d['n']} win={d['n_win']} loss={d['n_loss']} zero={d['n_zero']} win_share={d['win_share']:.4f} sum_win_ret={d['sum_win_ret']:.4f} sum_loss_ret={d['sum_loss_ret']:.4f} both_pos_share_wins={d['both_pos_share_of_wins']:.4f} single_pos_win={d['single_pos_win']} single_pos_share_wins={d['single_pos_share_of_wins']:.4f} resid_med={d['resid_med']:.5f} resid_abs_med={d['resid_abs_med']:.5f} resid_abs_max={d['resid_abs_max']:.5f}")
    for cat in CATS:
        r=d["by_cat"][cat]
        extra=""
        if "win_other_zero" in r: extra=f" win_other_zero={r['win_other_zero']} win_other_neg={r['win_other_neg']} win_pos_over_absneg_med={r['win_pos_over_absneg_med']}"
        log(f"CAT {tag} {cat} n={r['n']} share_all={r['share_all']:.4f} win={r['n_win']} loss={r['n_loss']} zero={r['n_zero']} win_rate_in_cat={r['win_rate_in_cat']} share_of_wins={r['share_of_wins']} share_of_losses={r['share_of_losses']} mean_merged={r['mean_merged']} med_merged={r['med_merged']} mean_win={r['mean_merged_win']} med_win={r['med_merged_win']} sum_win={r['sum_win_ret']:.4f} share_sum_win={r['share_sum_win_ret']} mean_cold={r['mean_cold']} mean_w4={r['mean_w4']} mean_cold_win={r['mean_cold_win']} mean_w4_win={r['mean_w4_win']}{extra}")
    for k,v in d["grid3x3"].items():
        log(f"GRID {tag} {k} n={v['n']} win={v['n_win']} loss={v['n_loss']} zero={v['n_zero']} win_rate={v['win_rate']} mean_merged={v['mean_merged']}")

results=dict(task="2537 merged yearly win-rate source decomposition odd/even: 2532 merged win years split by two-sleeve contribution sign, diagnostic only, formal_pass=0",
 panel=dict(T=T,N=N,first=days[0],last=days[-1],main=int(main.sum()),main_odd=int((main&(parity==1)).sum()),main_even=int((main&(parity==0)).sum()),nav_start=days[s0],nav_end=days[e0],ndays=ND,init_peak_date=days[s0-1]),
 costs=list(COSTS),definition="primary: merged median-curve calendar-year 6 win (mr_m>0; 2021 residual from 01-04, 2022-2025 full, 2026 residual to 11-30) split by cold_det year sign x W4 median-curve year sign (>0/=0/<0 exact), cats both_pos/cold_only_pos/w4_only_pos/neither_pos; merged=cold det x W4 seed0..29 50/50 daily rebalance same cost tier (2532); sensitivity pooled per-seed 30x6 seed-years correlated, segments 2021-2023/2024-2026 and full-year-only 2022-2025 @0.5%; resid=mr_m-0.5(mr_c+mr_w) non-additive (median curve + daily compounding)",
 trials="2halves x cold_det1 + W4 30seeds x3costs + merged 30x3costs; param/weight/threshold search=0; split=code_last_digit_only",
 execution="未核实(同2520)",rolling_oos="未核实（本项未做滚动样本外）",formal_pass=0,universes={})
sig_days=list(range(s0-1,e0-1)); gate_open=int(sum(1 for s_ in sig_days if above[s_]))
log(f"GATE gate_open_days={gate_open}/{len(sig_days)}")
log("DEF primary=median-curve year6 win mr_m>0 split by sign(mr_cold_det) x sign(mr_w4_medcurve) exact zero; cats both_pos/cold_only_pos/w4_only_pos/neither_pos; sensitivity per-seed 180 seed-years correlated; 2021/2026 residual years")

for uname,par in UNIV:
    pm=pmask(par); elig=elig_base&pm[None,:]
    mask=elig&(pct_within(r20,elig)>0.6)&(pct_within(amt_raw,elig)<=0.2)&(pct_within(off60,elig)<=0.2)
    cands=cands_by_entry(mask)
    elig_sd=int(sum(elig[s_].sum() for s_ in sig_days)); cand_sd=int(sum(mask[s_].sum() for s_ in sig_days))
    trad_sd=int(sum((mask[s_]&tradable_entry[s_+1]).sum() for s_ in sig_days if above[s_]))
    log(f"FUNNEL COLD {uname} univ_main={int((main&pm).sum())} elig_stockdays={elig_sd} cand_stockdays={cand_sd} gate_open_days={gate_open}/{len(sig_days)} tradable_stockdays={trad_sd}")
    det_eq,det_st,cold_holds=run_cold_det(cands,s0,e0)
    sig_all=w4_signals(par=par); sig={en:v for en,v in sig_all.items() if en>s0}
    log(f"FUNNEL W4 {uname} signals={sum(len(v) for v in sig.values())} signal_entry_days={len(sig)} band=[0.96,0.97] rp60<=0.5")
    eqw_curve=EQW[uname]["curve"]; me,labels=yearly(eqw_curve)
    assert len(labels)==6 and labels==["2021","2022","2023","2024","2025","2026"]
    assert round(EQW[uname]["terminal"],4)==EXP_EQW[uname]
    urec=dict(univ_main=int((main&pm).sum()),elig_stockdays=elig_sd,cand_stockdays=cand_sd,tradable_stockdays=trad_sd,
        cold_det_trades=int(det_st["ntr"]),cold_det_entries=int(det_st["nent"]),
        w4_signals=int(sum(len(v) for v in sig.values())),w4_signal_days=len(sig),
        eqw_terminal=EQW[uname]["terminal"],eqw_mdd=EQW[uname]["mdd"],
        year_eqw=tail_stats(me),by_cost={})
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
        segs_c,yrs_c=seg_year_curve(cold_cur[None,:])
        log(f"BASELINE {uname} cost={cost} merge_med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} mdd_seed_med={np.median(mdd_seeds):.4f} mdd_worst={mdd_seeds.min():.4f} seg21-23={segs_m[0]:.4f} seg24-26={segs_m[1]:.4f} yrs="+",".join(f"{y}:{v:.4f}" for y,v in zip(range(2021,2027),yrs_m))+f" det_cold={cold_cur[-1]:.4f} cold_seg={segs_c[0]:.4f}/{segs_c[1]:.4f} w4_term_med={np.median(w4_fin):.4f} w4_p10={np.percentile(w4_fin,10):.4f} w4_p90={np.percentile(w4_fin,90):.4f} w4_seg={segs_w[0]:.4f}/{segs_w[1]:.4f} eqw={eqw_curve[-1]:.4f} diff_vs_eqw={np.median(fin)-eqw_curve[-1]:+.4f} ratio_vs_eqw={np.median(fin)/eqw_curve[-1]:.4f} cold_trades={det_st['ntr']} w4_trades_med={np.median([len(r['trades']) for r in w4_runs]):.0f}")
        med_merged=np.median(merged,axis=0); med_w4=np.median(w4_cur,axis=0)
        mr_m,_=yearly(med_merged); mr_c,_=yearly(cold_cur); mr_w,_=yearly(med_w4)
        ms_m=tail_stats(mr_m); ms_c=tail_stats(mr_c); ms_w=tail_stats(mr_w)
        log(f"YEAR {uname} cost={cost} merged win_share={ms_m['win_share']:.4f} mean={ms_m['mean']:.5f} p50={ms_m['p50']:.4f} min={ms_m['min']:.4f} max={ms_m['max']:.4f} worst2={ms_m['worst2_mean']:.4f} best2={ms_m['best2_mean']:.4f} | cold win={ms_c['win_share']:.4f} zero={ms_c['zero_share']:.4f} | w4 win={ms_w['win_share']:.4f} zero={ms_w['zero_share']:.4f} neg={ms_w['neg_share']:.4f} | eqw win={tail_stats(me)['win_share']:.4f}")
        if c==CI:
            assert round(float(np.median(fin)),4)==EXP_MERGE_MED[uname],f"merge med mismatch {uname} STOP"
            assert round(float(cold_cur[-1]),4)==EXP_DET_COLD05[uname],"det cold mismatch STOP"
            assert round(float(ms_m['win_share']),4)==EXP_WIN05[uname],"win share mismatch STOP"
            log(f"REPRO_ASSERT {uname} merge_med05={np.median(fin):.4f} expect={EXP_MERGE_MED[uname]} det05={cold_cur[-1]:.4f} expect={EXP_DET_COLD05[uname]} eqw={eqw_curve[-1]:.4f} win05={ms_m['win_share']:.4f} expect={EXP_WIN05[uname]} OK")
        d=decomp(mr_m,mr_c,mr_w,labels)
        assert sum(d["by_cat"][k]["n_win"] for k in CATS)==d["n_win"]
        assert sum(d["by_cat"][k]["n"] for k in CATS)==6
        log_decomp(f"{uname}_medcurve_cost{cost}",d)
        if c==CI:
            for cat in CATS:
                log(f"WINYEARS {uname} {cat} {','.join(d['by_cat'][cat]['win_years']) or 'none'}")
                log(f"LOSSYEARS {uname} {cat} {','.join(d['by_cat'][cat]['loss_years']) or 'none'}")
            segs={}
            for seg_name,sel in (("2021-2023",np.array([int(l[:4])<=2023 for l in labels])),("2024-2026",np.array([int(l[:4])>=2024 for l in labels])),("2022-2025_full",np.array([2022<=int(l[:4])<=2025 for l in labels]))):
                ds=decomp(mr_m[sel],mr_c[sel],mr_w[sel],[l for l,s in zip(labels,sel) if s])
                segs[seg_name]=ds; log_decomp(f"{uname}_medcurve_cost{cost}_{seg_name}",ds)
        else:
            segs=None
        # per-seed sensitivity
        seed_mr=np.array([yearly(merged[k])[0] for k in range(30)])
        seed_wr=np.array([yearly(w4_cur[k])[0] for k in range(30)])
        pooled=decomp(seed_mr.ravel(),np.tile(mr_c,30),seed_wr.ravel())
        log_decomp(f"{uname}_perseed_pooled_cost{cost}",pooled)
        per=[]
        for k in range(30):
            dk=decomp(seed_mr[k],mr_c,seed_wr[k])
            per.append(dict(both_share=dk["both_pos_share_of_wins"],single_share=dk["single_pos_share_of_wins"],
                cold_only_share=dk["by_cat"]["cold_only_pos"]["share_of_wins"],
                w4_only_share=dk["by_cat"]["w4_only_pos"]["share_of_wins"],
                neither_share=dk["by_cat"]["neither_pos"]["share_of_wins"],win_share=dk["win_share"]))
        def agg(key):
            v=np.array([x[key] for x in per],float)
            return dict(med=float(np.median(v)),p10=float(np.percentile(v,10)),p90=float(np.percentile(v,90)))
        per_agg={k:agg(k) for k in per[0]}
        log(f"PERSEED {uname} cost={cost} win_share med={per_agg['win_share']['med']:.4f} both_share med={per_agg['both_share']['med']:.4f} p10={per_agg['both_share']['p10']:.4f} p90={per_agg['both_share']['p90']:.4f} single_share med={per_agg['single_share']['med']:.4f} cold_only med={per_agg['cold_only_share']['med']:.4f} w4_only med={per_agg['w4_only_share']['med']:.4f} neither med={per_agg['neither_share']['med']:.4f}")
        urec["by_cost"][str(cost)]=dict(cost=cost,
            merged=dict(med=float(np.median(fin)),p10=float(np.percentile(fin,10)),p90=float(np.percentile(fin,90)),mdd_seed_med=float(np.median(mdd_seeds)),mdd_worst=float(mdd_seeds.min()),segs=segs_m,yearly=yrs_m,medcurve_terminal=float(med_merged[-1])),
            cold_det=dict(terminal=float(cold_cur[-1]),segs=segs_c,yearly=yrs_c),
            w4=dict(med=float(np.median(w4_fin)),p10=float(np.percentile(w4_fin,10)),p90=float(np.percentile(w4_fin,90)),segs=segs_w,yearly=yrs_w,medcurve_terminal=float(med_w4[-1]),trades_med=float(np.median([len(r['trades']) for r in w4_runs]))),
            year_merged=ms_m,year_cold=ms_c,year_w4=ms_w,
            decomp_medcurve=d,decomp_segments=segs,
            decomp_perseed_pooled=pooled,perseed_agg=per_agg,
            years_detail=[dict(year=labels[i],merged=float(mr_m[i]),cold=float(mr_c[i]),w4=float(mr_w[i]),eqw=float(me[i]),cat=cat_of(mr_c[i],mr_w[i])) for i in range(6)] if c==CI else None)
    results["universes"][uname]=urec

log("NOTE diagnostic only; no rule/threshold/split/weight change; formal_pass=0; execution/real slippage/rolling OOS 未核实")
log("DONE")
with open(f"{HERE}/results.json","w") as fh: json.dump(results,fh,ensure_ascii=False,indent=2)
with open(f"{HERE}/output.txt","w") as fh: fh.write("\n".join(LINES)+"\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
