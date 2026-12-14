#!/usr/bin/env python3
"""2473 W4单票容量参与率: 入场日成交额下5万/20万单票参与率分布与>1%/>5%占比两段对照, 只诊断容量。

事前写定(复用helper2457/2435 W4原格引擎, 不调参/不扫阈值/不改规则):
- W4原格: t涨停首板(R>=9.5%且t-1未涨停)+rp60[t]<=0.5+main/valid/非ST/Cf[t]>=3,
  en=t+1开盘落带[0.96,0.97]入场, en+1收盘卖(缺失/跌停顺延), en>s0(2021-01-04)。
  事件层=全部信号(不重叠约束外), assert事件数=247(同2457全宇宙)。
- 容量口径: 参与率 = 单票金额 / 入场日en全日成交额 amt[en,i](bs_aligned_v2, 元);
  单票金额两档=50000元/200000元(名义金额, 不做整手取整, 整手误差<1手价/金额, 只诊断)。
  分布报 mean/p10/p25/中位/p75/p90/p95/max; 占比报 >1% 与 >5% 的个数/占比。
  两段=2021-23 vs 2024-26(按入场年en), 另报全期与逐年入场日成交额中位作参照。
  amt缺失/<=0事件单独计数, 不进分母。
- 边界: 入场在en开盘集合竞价, 竞价成交量本地无数据未核实; 全日成交额为分母使
  参与率系统性偏低(乐观), 不等于竞价可成交占比; 本项只诊断容量, 不据此改规则/
  不升级。W4已降级观察/纸面跟踪, 正式过线=0, 不动真钱。
- 袖基线assert(同2457全宇宙): W4单袖0.5%终值中位3.7996, 30种子单票不重叠1万整手;
  另报三档终值/回撤/两段/逐年/周t/等权/随机30种子供P2固定表。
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
ISST = bs["isST"].astype(bool); AMT = bs["amt"].astype(float); T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01); TICKETS = (50000.0, 200000.0)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS W4_full(sig+rand30)x30seedsx3costs + capacity 2tickets(5w/20w)x2thr(1%/5%)x"
    "(full+2segs+yearly_amt); param_search=0 threshold_scan=0 rule_change=0")
log("NOTE W4降级观察/纸面跟踪; 只诊断容量不升级不称过线; 正式过线=0; 纸面回测不动真钱; "
    "竞价量未核实, 全日额分母参与率偏乐观")

def eqw_curve():
    m = main[None, :] & traded & ~bad
    mr = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    ec = np.cumprod(1+mr[s0:e0+1]); ext = np.concatenate([[1.0], ec])
    return ec, float((ext/np.maximum.accumulate(ext)-1).min())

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

def w4_signals(band=(0.96, 0.97)):
    sig = {}
    for en in range(s0, e0):
        t = en-1
        cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                        & np.isfinite(rp60[t]) & (rp60[t] <= 0.5))[0]
        if len(cand) == 0: continue
        op = O[en, cand]/Cf[t, cand]
        keep = cand[(op >= band[0]) & (op <= band[1])]
        if len(keep): sig[en] = keep
    return {en: v for en, v in sig.items() if en > s0}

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

sig = w4_signals()
pool = {en: np.where(main & valid[en-1] & ~ISST[en-1] & (Cf[en-1] >= 3))[0] for en in sig}
# 事件层: 全部信号 + 入场日成交额
ev_yr, ev_r, ev_en, ev_amt, ev_sym = [], [], [], [], []
for en in sorted(sig):
    for i in sig[en]:
        i = int(i)
        if not np.isfinite(O[en, i]): continue
        x = exit_defer(en, i, en+1)
        if x is None or x <= en: continue
        ev_yr.append(int(yrs[en])); ev_r.append(C[x, i]/O[en, i]-1)
        ev_en.append(en); ev_amt.append(AMT[en, i]); ev_sym.append(syms[i])
ev_yr = np.array(ev_yr); ev_r = np.array(ev_r); ev_amt = np.array(ev_amt, float)
nsig = int(sum(len(v) for v in sig.values()))
log(f"FUNNEL W4 univ_main={int(main.sum())} signals={nsig} signal_entry_days={len(sig)} "
    f"events={len(ev_r)} band=[0.96,0.97] rp60<=0.5")
assert nsig == 247 and len(ev_r) == 247, f"event count mismatch sig={nsig} ev={len(ev_r)} STOP"
amt_ok = np.isfinite(ev_amt) & (ev_amt > 0)
log(f"AMT entry_day_amt valid={int(amt_ok.sum())} missing_or_nonpos={int((~amt_ok).sum())} "
    f"of events={len(ev_r)}")
if (~amt_ok).any():
    for k in np.where(~amt_ok)[0]:
        log(f"AMT_MISSING yr={ev_yr[k]} en={days[ev_en[k]]} sym={ev_sym[k]} amt={ev_amt[k]}")

def pct_stats(x):
    q = [10, 25, 50, 75, 90, 95]
    v = np.percentile(x, q)
    return dict(n=int(len(x)), mean=float(x.mean()), p10=float(v[0]), p25=float(v[1]),
                med=float(v[2]), p75=float(v[3]), p90=float(v[4]), p95=float(v[5]),
                max=float(x.max()), min=float(x.min()))

def cap_block(mask, lab):
    a = ev_amt[mask & amt_ok]; rec = dict(n_events=int(mask.sum()), n_amt_valid=int(len(a)),
                                          amt_yuan=pct_stats(a) if len(a) else None, tickets={})
    if len(a):
        s = rec["amt_yuan"]
        log(f"AMT_DIST {lab} n={s['n']} amt_wan mean={s['mean']/1e4:.1f} p10={s['p10']/1e4:.1f} "
            f"p25={s['p25']/1e4:.1f} med={s['med']/1e4:.1f} p75={s['p75']/1e4:.1f} "
            f"p90={s['p90']/1e4:.1f} p95={s['p95']/1e4:.1f} min={s['min']/1e4:.1f} max={s['max']/1e4:.1f}")
    for tk in TICKETS:
        part = tk / a if len(a) else np.array([])
        ps = pct_stats(part) if len(part) else None
        gt1 = int((part > 0.01).sum()); gt5 = int((part > 0.05).sum())
        rec["tickets"][str(int(tk))] = dict(participation=ps, gt1_n=gt1,
            gt1_share=float(gt1/len(a)) if len(a) else float("nan"),
            gt5_n=gt5, gt5_share=float(gt5/len(a)) if len(a) else float("nan"))
        log(f"CAP {lab} ticket={int(tk)} n={len(a)} part_pct mean={ps['mean']*100:.4f} "
            f"p10={ps['p10']*100:.4f} p25={ps['p25']*100:.4f} med={ps['med']*100:.4f} "
            f"p75={ps['p75']*100:.4f} p90={ps['p90']*100:.4f} p95={ps['p95']*100:.4f} "
            f"max={ps['max']*100:.4f} gt1pct={gt1}/{len(a)}={gt1/len(a):.4f} "
            f"gt5pct={gt5}/{len(a)}={gt5/len(a):.4f}")
    return rec

results = dict(task="2473 W4单票容量参与率 入场日成交额下5万/20万参与率分布与>1%/>5%占比两段对照 只诊断容量",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=e0-s0+1),
               costs=list(COSTS), tickets=list(TICKETS),
               trials="W4_full(sig+rand30)x30seedsx3costs + capacity 2tickets x 2thr x (full+2segs); param/threshold search=0",
               signals=nsig, signal_days=len(sig), events=int(len(ev_r)),
               amt_valid=int(amt_ok.sum()), amt_missing=int((~amt_ok).sum()),
               capacity={}, sleeve={})
results["capacity"]["full"] = cap_block(np.ones(len(ev_r), bool), "full")
results["capacity"]["2021-23"] = cap_block(ev_yr <= 2023, "2021-23")
results["capacity"]["2024-26"] = cap_block(ev_yr >= 2024, "2024-26")
for y in range(2021, 2027):
    m = (ev_yr == y) & amt_ok; a = ev_amt[m]
    if len(a):
        log(f"AMT_YEAR {y} n={len(a)} amt_wan_med={np.median(a)/1e4:.1f} "
            f"amt_wan_p10={np.percentile(a,10)/1e4:.1f} amt_wan_min={a.min()/1e4:.1f} "
            f"part20w_med_pct={np.median(200000.0/a)*100:.4f} "
            f"gt1pct_20w={int((200000.0/a>0.01).sum())}/{len(a)}")
    results["capacity"][str(y)] = cap_block(ev_yr == y, str(y)) if False else dict(
        n_amt_valid=int(len(a)),
        amt_wan_med=float(np.median(a)/1e4) if len(a) else None)
# 最薄事件(参与率最高)清单, 只诊断
order = np.argsort(-(200000.0/np.where(amt_ok, ev_amt, np.inf)))[:5]
for k in order:
    log(f"THINNEST en={days[ev_en[k]]} sym={ev_sym[k]} amt_wan={ev_amt[k]/1e4:.1f} "
        f"part5w_pct={50000.0/ev_amt[k]*100:.4f} part20w_pct={200000.0/ev_amt[k]*100:.4f}")
results["thinnest"] = [dict(en=days[ev_en[k]], sym=ev_sym[k], amt_wan=float(ev_amt[k]/1e4),
                            part5w=float(50000.0/ev_amt[k]), part20w=float(200000.0/ev_amt[k]))
                       for k in order]
# 事件收益参照(同2457)
for lab, m in [("full", np.ones(len(ev_r), bool)), ("2021-23", ev_yr <= 2023),
               ("2024-26", ev_yr >= 2024)]:
    r = ev_r[m]
    log(f"EVENT {lab} n={len(r)} gross_mean={r.mean():+.4f} gross_med={np.median(r):+.4f} "
        f"win={(r>0).mean():.4f} net05_mean={r.mean()-0.005:+.4f}")

# ---------- 袖 P2 (同2457全宇宙) ----------
dts = days[s0:e0+1]
iso = pd.Series(pd.to_datetime(dts)).dt.isocalendar()
wk = iso.year.astype(str) + "-" + iso.week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk, sort=False).indices.values())
results["nweeks"] = len(GROUPS)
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

ec, emdd = eqw_curve()
log(f"EQW terminal={ec[-1]:.4f} mdd={emdd:.4f} nweeks={len(GROUPS)}")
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
               eqw_terminal=float(ec[-1]), eqw_mdd=emdd,
               diff_vs_eqw=float(np.median(fin)-ec[-1]),
               ratio_vs_eqw=float(np.median(fin)/ec[-1]),
               rand_med=float(np.median(rcur[:, -1])),
               rand_inc=float(np.median(fin)-np.median(rcur[:, -1])))
    results["sleeve"][str(c)] = rec
    log(f"SLEEVE W4 cost={c} full med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
        f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} trades_med={rec['trades_med']:.0f} "
        f"rand_trades_med={rec['rand_trades_med']:.0f} seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
        f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
        f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
        f"wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f} eqw={ec[-1]:.4f} "
        f"diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} "
        f"rand_med={rec['rand_med']:.4f} rand_inc={rec['rand_inc']:+.4f}")
wm = results["sleeve"]["0.005"]["med"]
log(f"BASELINE full w4_med_0.5%={wm:.4f} target2457=3.7996 events={len(ev_r)}")
assert round(wm, 4) == 3.7996, "W4 baseline mismatch STOP"
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
