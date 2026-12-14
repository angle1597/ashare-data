#!/usr/bin/env python3
"""2457 W4袖奇偶衰减对照: 两半逐年事件净均值/信号数, 判偶半稀释(2453)是衰减更快还是噪声。

事前写定(复用helper2397 W4原格引擎+helper2453奇偶两半口径, 不换分半/不扫阈值/不调参):
- W4原格: t涨停首板(R>=9.5%且t-1未涨停)+rp60[t]<=0.5+main/valid/非ST/Cf[t]>=3,
  en=t+1开盘落带[0.96,0.97]入场, en+1收盘卖(缺失/跌停顺延), en>s0(2021-01-04)。
  分半=代码末位奇(1761)/偶(1685), 信号限半宇宙(同2453)。全宇宙仅作基线参照。
- 事件层(同2397): 全部信号(不重叠约束外) en开盘->en+1收盘顺延毛收益 r;
  净均值=gross_mean-cost(0.25/0.5/1%, 不含整手f, 同2397事件口径)。逐年按入场年en。
  报每半逐年: 信号数/入场日数/毛均值/毛中位/胜率/sd/SE/三档净均值/净(0.5%)t。
- 衰减判别(事前): 主统计=DiD=(偶2024-26净均值-偶2021-23净均值)
  -(奇2024-26-奇2021-23)(0.5%成本, 成本平移不影响DiD); 噪声检验=同年内奇偶标签
  置换10000次(seed=2457)双侧p。辅: 逐事件OLS斜率(净~入场年-2021)两半及斜率差
  (Welch式SE), 2026单年 vs 2021-25两半净均值差, 信号数逐年。
  判定: 衰减更快=DiD<0且置换p<0.05且斜率差<0; 噪声不可区分=p>=0.10;
  其余=弱证据/不确定。信号数只描述不作判定(两半宇宙大小不同)。
- 袖基线assert(同2453): W4单袖0.5%终值中位奇2.1283/偶1.6787/全3.7996,
  30种子单票不重叠1万整手; 另报三档终值/回撤/两段/逐年净值/周t/等权/随机30种子
  供P2固定表。W4已降级观察/纸面跟踪, 本项不升级、不称过线, 正式过线=0, 不动真钱。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats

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
ISST = bs["isST"].astype(bool); T, N = C.shape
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
COSTS = (0.0025, 0.005, 0.01)
UNIV = [("full", None), ("odd", 1), ("even", 0)]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS full/odd/even W4(sig+rand30)x30seedsx3costs + event_yearly + DiD + "
    "perm10000_within_year + OLS_slope; param_search=0 threshold_scan=0 split=code_last_digit_only")
log("VERDICT_RULE DiD=(even24-26-even21-23)-(odd24-26-odd21-23) net0.5%; "
    "faster_decay=DiD<0 & perm_p<0.05 & slope_diff<0; noise=perm_p>=0.10; else=weak")
log("NOTE W4降级观察/纸面跟踪; 不升级不称过线; 正式过线=0; 纸面回测不动真钱")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

# 等权(全/半, 同2453)
def eqw_curve(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    mr = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    ec = np.cumprod(1+mr[s0:e0+1]); ext = np.concatenate([[1.0], ec])
    return ec, float((ext/np.maximum.accumulate(ext)-1).min())

# ---------- W4 (同2453/2397) ----------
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
    return {en: v for en, v in sig.items() if en > s0}  # 复现2453 en>=s0+1

def run_w4(sig, cost=0.005, seeds=range(30)):
    a, b = s0, e0; ens = sorted(sig); runs = []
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
        runs.append(dict(seed=sd, terminal=float(eq[-1]), trades=taken, curve=eq))
    return runs

def events(sig):
    """全部信号事件层: (入场年, 毛收益, en)"""
    yr, r, en_l = [], [], []
    for en in sorted(sig):
        for i in sig[en]:
            i = int(i)
            if not np.isfinite(O[en, i]): continue
            x = exit_defer(en, i, en+1)
            if x is None or x <= en: continue
            yr.append(int(yrs[en])); r.append(C[x, i]/O[en, i]-1); en_l.append(en)
    return np.array(yr), np.array(r), np.array(en_l)

# ---------- 统计工具(同2453) ----------
dts = days[s0:e0+1]
iso = pd.Series(pd.to_datetime(dts)).dt.isocalendar()
wk = iso.year.astype(str) + "-" + iso.week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk, sort=False).indices.values())
def weekly_curves(curves):
    curves = np.atleast_2d(curves)
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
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

def ev_stats(r):
    n = len(r); sd = float(r.std(ddof=1)) if n > 1 else float("nan")
    se = sd/np.sqrt(n) if n > 1 else float("nan")
    return dict(n=int(n), gross_mean=float(r.mean()) if n else float("nan"),
                gross_med=float(np.median(r)) if n else float("nan"),
                win=float((r > 0).mean()) if n else float("nan"), sd=sd, se=float(se),
                net={str(c): float(r.mean()-c) if n else float("nan") for c in COSTS},
                net05_t=float((r.mean()-0.005)/se) if n > 1 else float("nan"))

results = dict(task="2457 W4袖奇偶衰减对照 两半逐年事件净均值/信号数 判偶半稀释衰减更快还是噪声",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          main_odd=int((main&(parity==1)).sum()),
                          main_even=int((main&(parity==0)).sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=e0-s0+1),
               costs=list(COSTS), nweeks=len(GROUPS),
               trials="full/odd/even W4(sig+rand30)x30seedsx3costs + event yearly/seg + DiD + perm10000 within-year + OLS slope diff; param/threshold search=0",
               universes={})
EV = {}
for uname, par in UNIV:
    pm = pmask(par); sig = w4_signals(par=par)
    pool = {en: np.where(main & valid[en-1] & ~ISST[en-1] & (Cf[en-1] >= 3) & pm)[0] for en in sig}
    yr, r, en_l = events(sig); EV[uname] = (yr, r, en_l)
    ec, emdd = eqw_curve(par)
    log(f"FUNNEL W4 {uname} univ_main={int((main&pm).sum())} signals={sum(len(v) for v in sig.values())} "
        f"signal_entry_days={len(sig)} events={len(r)} band=[0.96,0.97] rp60<=0.5 eqw={ec[-1]:.4f} eqw_mdd={emdd:.4f}")
    urec = dict(univ_main=int((main&pm).sum()), signals=int(sum(len(v) for v in sig.values())),
                signal_days=len(sig), eqw_terminal=float(ec[-1]), eqw_mdd=emdd,
                event_all=ev_stats(r), event_by_year={}, event_seg={}, sleeve={})
    for y in range(2021, 2027):
        m = yr == y; st = ev_stats(r[m]); st["entry_days"] = int(len(np.unique(en_l[m])))
        urec["event_by_year"][str(y)] = st
        log(f"EVENT_YEAR {uname} {y} n={st['n']} entry_days={st['entry_days']} "
            f"gross_mean={st['gross_mean']:+.4f} gross_med={st['gross_med']:+.4f} win={st['win']:.4f} "
            f"sd={st['sd']:.4f} se={st['se']:.4f} net025={st['net']['0.0025']:+.4f} "
            f"net05={st['net']['0.005']:+.4f} net10={st['net']['0.01']:+.4f} net05_t={st['net05_t']:.3f}")
    for lab, m in [("2021-23", yr <= 2023), ("2024-26", yr >= 2024),
                   ("2021-25", yr <= 2025), ("2026", yr == 2026)]:
        st = ev_stats(r[m]); st["entry_days"] = int(len(np.unique(en_l[m])))
        urec["event_seg"][lab] = st
        log(f"EVENT_SEG {uname} {lab} n={st['n']} entry_days={st['entry_days']} "
            f"gross_mean={st['gross_mean']:+.4f} gross_med={st['gross_med']:+.4f} win={st['win']:.4f} "
            f"sd={st['sd']:.4f} se={st['se']:.4f} net05={st['net']['0.005']:+.4f} net05_t={st['net05_t']:.3f}")
    st = urec["event_all"]
    log(f"EVENT_ALL {uname} n={st['n']} gross_mean={st['gross_mean']:+.4f} gross_med={st['gross_med']:+.4f} "
        f"win={st['win']:.4f} sd={st['sd']:.4f} se={st['se']:.4f} net05={st['net']['0.005']:+.4f} net05_t={st['net05_t']:.3f}")
    # 袖(30种子, 三档+随机)供P2与基线assert
    for c in COSTS:
        runs = run_w4(sig, cost=c, seeds=range(30))
        rruns = run_w4(pool, cost=c, seeds=range(1000, 1030))
        cur = np.array([x["curve"] for x in runs]); rcur = np.array([x["curve"] for x in rruns])
        fin = cur[:, -1]; ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly_curves(cur); w_eqw = weekly_curves(ec)[0]; wr = weekly_curves(rcur)
        t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
        te = [stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(cur))]
        tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))]
        segs, yrs_out = seg_year_curve(cur)
        rec = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                   p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                   mdd_worst=float(mdd.min()), segs=segs, yrs=yrs_out,
                   trades_med=float(np.median([len(x["trades"]) for x in runs])),
                   rand_trades_med=float(np.median([len(x["trades"]) for x in rruns])),
                   wk_t_vs0_med=float(np.median(t0)), wk_t_vsEQW_med=float(np.median(te)),
                   wk_t_vsRAND_med=float(np.median(tr)),
                   eqw_terminal=float(ec[-1]), diff_vs_eqw=float(np.median(fin)-ec[-1]),
                   ratio_vs_eqw=float(np.median(fin)/ec[-1]),
                   rand_med=float(np.median(rcur[:, -1])),
                   rand_inc=float(np.median(fin)-np.median(rcur[:, -1])))
        urec["sleeve"][str(c)] = rec
        log(f"SLEEVE W4 cost={c} {uname} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} trades_med={rec['trades_med']:.0f} "
            f"rand_trades_med={rec['rand_trades_med']:.0f} seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f} eqw={ec[-1]:.4f} "
            f"diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} "
            f"rand_med={rec['rand_med']:.4f} rand_inc={rec['rand_inc']:+.4f}")
    results["universes"][uname] = urec

# 基线assert(2453两半+全)
for uname, tw in [("full", 3.7996), ("odd", 2.1283), ("even", 1.6787)]:
    wm = results["universes"][uname]["sleeve"]["0.005"]["med"]
    log(f"BASELINE {uname} w4_med_0.5%={wm:.4f} target2453={tw}")
    assert round(wm, 4) == tw, f"W4 baseline mismatch {uname} STOP"
assert (results["universes"]["odd"]["signals"] + results["universes"]["even"]["signals"]
        == results["universes"]["full"]["signals"]), "odd+even != full signals STOP"

# ---------- 衰减判别 ----------
oy, orr, _ = EV["odd"]; ey, er, _ = EV["even"]
def seg_mean(yr, r, lo, hi):
    m = (yr >= lo) & (yr <= hi); return float(r[m].mean()), int(m.sum()), float(r[m].std(ddof=1)/np.sqrt(m.sum()))
o_early = seg_mean(oy, orr, 2021, 2023); o_late = seg_mean(oy, orr, 2024, 2026)
e_early = seg_mean(ey, er, 2021, 2023); e_late = seg_mean(ey, er, 2024, 2026)
o_chg = o_late[0]-o_early[0]; e_chg = e_late[0]-e_early[0]; did = e_chg-o_chg
did_se = float(np.sqrt(o_early[2]**2+o_late[2]**2+e_early[2]**2+e_late[2]**2))
# 同年内置换奇偶标签(保持每年两半n与年份构成), 双侧p
all_yr = np.concatenate([oy, ey]); all_r = np.concatenate([orr, er])
lab = np.concatenate([np.ones(len(oy), int), np.zeros(len(ey), int)])  # 1=odd
def did_of(lab_):
    om, em = lab_ == 1, lab_ == 0
    oe = all_r[om & (all_yr <= 2023)].mean(); ol = all_r[om & (all_yr >= 2024)].mean()
    ee = all_r[em & (all_yr <= 2023)].mean(); el = all_r[em & (all_yr >= 2024)].mean()
    return (el-ee)-(ol-oe)
assert abs(did_of(lab)-did) < 1e-12
rng = np.random.default_rng(2457); perm = np.empty(10000)
for k in range(10000):
    l2 = lab.copy()
    for y in range(2021, 2027):
        idx = np.where(all_yr == y)[0]; l2[idx] = rng.permutation(l2[idx])
    perm[k] = did_of(l2)
perm_p = float((np.abs(perm) >= abs(did)).mean())
perm_sd = float(perm.std(ddof=1))
# OLS斜率(净0.5% ~ 入场年-2021), 两半及差
def slope(yr, r):
    x = (yr-2021).astype(float); y = r-0.005
    xm, ym = x.mean(), y.mean(); sxx = float(((x-xm)**2).sum())
    b = float(((x-xm)*(y-ym)).sum()/sxx); resid = y-(ym+b*(x-xm))
    se = float(np.sqrt((resid**2).sum()/(len(x)-2)/sxx))
    return b, se
o_sl, o_sl_se = slope(oy, orr); e_sl, e_sl_se = slope(ey, er)
sl_diff = e_sl-o_sl; sl_diff_se = float(np.sqrt(o_sl_se**2+e_sl_se**2))
sl_diff_t = sl_diff/sl_diff_se
sl_diff_p = float(2*stats.norm.sf(abs(sl_diff_t)))
# 2026 vs 2021-25
o26 = seg_mean(oy, orr, 2026, 2026); o_pre = seg_mean(oy, orr, 2021, 2025)
e26 = seg_mean(ey, er, 2026, 2026); e_pre = seg_mean(ey, er, 2021, 2025)
# 逐年偶-奇净均值差
yr_diff = {}
for y in range(2021, 2027):
    om, em = oy == y, ey == y
    d_ = float(er[em].mean()-orr[om].mean())
    se_ = float(np.sqrt(er[em].std(ddof=1)**2/em.sum()+orr[om].std(ddof=1)**2/om.sum()))
    yr_diff[str(y)] = dict(diff_even_minus_odd=d_, se=se_, t=d_/se_,
                           n_odd=int(om.sum()), n_even=int(em.sum()))
    log(f"YEAR_DIFF {y} even-odd_net={d_:+.4f} se={se_:.4f} t={d_/se_:.3f} n_odd={int(om.sum())} n_even={int(em.sum())}")
log(f"DECAY odd_early21-23_net05={o_early[0]-0.005:+.4f} n={o_early[1]} se={o_early[2]:.4f} "
    f"odd_late24-26_net05={o_late[0]-0.005:+.4f} n={o_late[1]} se={o_late[2]:.4f} odd_change={o_chg:+.4f}")
log(f"DECAY even_early21-23_net05={e_early[0]-0.005:+.4f} n={e_early[1]} se={e_early[2]:.4f} "
    f"even_late24-26_net05={e_late[0]-0.005:+.4f} n={e_late[1]} se={e_late[2]:.4f} even_change={e_chg:+.4f}")
log(f"DID did={did:+.4f} did_se_welch={did_se:.4f} did_t={did/did_se:.3f} "
    f"perm10000_within_year_p={perm_p:.4f} perm_sd={perm_sd:.4f}")
log(f"SLOPE odd_slope_per_year={o_sl:+.4f} se={o_sl_se:.4f} even_slope_per_year={e_sl:+.4f} "
    f"se={e_sl_se:.4f} slope_diff_even-odd={sl_diff:+.4f} se={sl_diff_se:.4f} t={sl_diff_t:.3f} p_norm={sl_diff_p:.4f}")
log(f"Y2026 odd_2026_net05={o26[0]-0.005:+.4f} n={o26[1]} se={o26[2]:.4f} odd_2021-25_net05={o_pre[0]-0.005:+.4f} n={o_pre[1]} "
    f"even_2026_net05={e26[0]-0.005:+.4f} n={e26[1]} se={e26[2]:.4f} even_2021-25_net05={e_pre[0]-0.005:+.4f} n={e_pre[1]}")
if did < 0 and perm_p < 0.05 and sl_diff < 0:
    verdict = "偶半衰减更快(DiD<0且置换p<0.05且斜率差<0)"
elif perm_p >= 0.10:
    verdict = "噪声不可区分(置换p>=0.10, 两半衰减差与同年随机分半无异)"
else:
    verdict = "弱证据/不确定(未达事前衰减更快门槛)"
log(f"VERDICT {verdict} did={did:+.4f} perm_p={perm_p:.4f} slope_diff={sl_diff:+.4f}")
results["decay"] = dict(
    odd_early=dict(net05=o_early[0]-0.005, n=o_early[1], se=o_early[2]),
    odd_late=dict(net05=o_late[0]-0.005, n=o_late[1], se=o_late[2]), odd_change=o_chg,
    even_early=dict(net05=e_early[0]-0.005, n=e_early[1], se=e_early[2]),
    even_late=dict(net05=e_late[0]-0.005, n=e_late[1], se=e_late[2]), even_change=e_chg,
    did=did, did_se_welch=did_se, did_t=did/did_se, perm_p=perm_p, perm_sd=perm_sd,
    perm_n=10000, perm_seed=2457,
    odd_slope=o_sl, odd_slope_se=o_sl_se, even_slope=e_sl, even_slope_se=e_sl_se,
    slope_diff=sl_diff, slope_diff_se=sl_diff_se, slope_diff_t=sl_diff_t, slope_diff_p=sl_diff_p,
    odd_2026=dict(net05=o26[0]-0.005, n=o26[1], se=o26[2]),
    odd_2021_25=dict(net05=o_pre[0]-0.005, n=o_pre[1], se=o_pre[2]),
    even_2026=dict(net05=e26[0]-0.005, n=e26[1], se=e26[2]),
    even_2021_25=dict(net05=e_pre[0]-0.005, n=e_pre[1], se=e_pre[2]),
    year_diff=yr_diff)
results["verdict"] = verdict
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
