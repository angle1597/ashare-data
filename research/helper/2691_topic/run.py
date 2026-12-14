#!/usr/bin/env python3
"""2691 2689预注册C格正式执行: 涨停+rp60<=0.5含连板去首板五线判定, 试验数=1.

冻结定义逐字照2689 (helper2689/report.md+run.py), 不调参/不扫阈值/不换分半:
 宇宙 主板前缀600/601/603/605/000/001/002/003共3446只含退市; point-in-time
   isST逐日剔除; 面板cache_full5_v2+bs_aligned_v2(sha256断言)+daily_bs.parquet
   除息识别(2635口径, sha256断言).
 信号 t=en-1: LU[t]&main&valid[t]&~isST[t]&Cf[t]>=3&rp60[t]<=0.5 (含连板,
   无~LU[t-1]首板过滤, 与W4唯一差别). Cf=close前填, R=Cf/Cf.shift-1,
   bad=|R|>0.25, valid=isfinite(C)&~bad, LU=valid&(R>=0.095),
   rp60=(Cf-L60)/(H60-L60), H60/L60为[t-59,t]高低(nanmax/nanmin).
 入场(T+1可执行) en in [2021-01-05,2026-11-30): 开盘比O[en]/Cf[t] in
   [0.96,0.97]含端点才入场以O[en]买; 同日多信号均匀随机抽1只
   (rng=default_rng(seed), seed=0..29, en升序); 单票序贯不重叠
   (持仓中en<free跳过, free=离场日+1); 1万100股整手
   f=floor(10000/(O*100))*100*O/10000, f<=0跳过(2635两遍lot口径).
 离场 en+1收盘卖; 无有限收盘或跌停(valid&(R<=-0.095))逐日顺延至首个
   可卖日x; r=C[x]/O[en]-1 (x>2026-11-30以Cf[e0]盯市, realized=False);
   税后分红div_factor=0.8持仓期除息计入div_frac (2635引擎原样).
 成本 主判往返0.5%每笔一次性于离场扣除 cap*=1+f*(r-0.005+div_frac);
   0.25%/1%只敏感性并报不选档. 真实滑点/排队/冲击未核实.
 五线(@0.5%, 30种子): 1终值中位>1.44; 2两段2021-23与2024-26均>1
   (段=入场年在段内交易因子连乘, 各种子取中位); 3终值p10>1;
   4随机增量=策略终值中位-随机终值中位>0.2 (随机池=同信号日
   main&valid[t]&~isST[t]&Cf[t]>=3同半宇宙, 同入场/离场/成本/整手/序贯,
   seed=1000..1029); 5 bootstrap p10>1 (中位种子交易因子有放回重抽
   500次, rng20261211, 连乘终值p10).
 分半门槛(292教训): 代码末位奇/偶各重跑全格每半单独五线; 两半都5/5
   才报过线候选; 任一半不过降级观察只写文件; 不换分半/不扫阈值.
 全宇宙五线同跑只作参照, 不单独报过线. 试验数=1格. 纸面only.
 校验: 奇偶漏斗S4/S5/事件日须与2689逐格相等 (奇7190/146/123,
   偶6795/140/117); 除息校验同2635. 需pyarrow读daily_bs.parquet.
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"; F3 = f"{W}/data/daily_bs.parquet"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"),
               (F3, "4d6797284bb9cd15b0b4044c6f996a88a2e5af87bc4ee23774bc174cb2cc2fbc")):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
    assert h.hexdigest() == exp, "SHA mismatch STOP"

d = np.load(F1, allow_pickle=True)
O, C, H, L = [d[k].astype(float) for k in "OCHL"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for _t in range(60, T):
    H60[_t] = np.nanmax(H[_t-59:_t+1], axis=0); L60[_t] = np.nanmin(L[_t-59:_t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)
Rc = np.where(bad, 0.0, R); P = np.cumprod(1+Rc, axis=0)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} entry_en=[{days[s0+1]},{days[e0]})")
log("PREREG2691 cell=C涨停+rp60<=0.5含连板去首板 (2689冻结) trials=1 no_tuning no_threshold_scan split=code_last_digit")
log("NOTE 真实滑点/排队/冲击未核实; 滚动样本外未核实(未做); 纸面only不动真钱")

# ---- 除息识别: daily_bs preclose 参考价 (2635原样) ----
try:
    import pyarrow.parquet as pq
except ImportError:
    raise SystemExit("需要 pyarrow 读 daily_bs.parquet: python3 -m venv --system-site-packages /tmp/v2564 && "
                     "/tmp/v2564/bin/pip install -q pyarrow==16.1.0 && /tmp/v2564/bin/python run.py")
df = pq.read_table(F3, columns=["date", "code", "preclose", "close"]).to_pandas()
dayidx = {x: i for i, x in enumerate(days)}; symidx = {s: i for i, s in enumerate(syms)}
ti = df["date"].astype(str).str[:10].map(dayidx); ii = df["code"].str.replace(".", "", regex=False).map(symidx)
ok = ti.notna() & ii.notna()
PRE = np.full((T, N), np.nan); CL = np.full((T, N), np.nan)
PRE[ti[ok].astype(int), ii[ok].astype(int)] = df.loc[ok, "preclose"].astype(float)
CL[ti[ok].astype(int), ii[ok].astype(int)] = df.loc[ok, "close"].astype(float)
ratio = np.where(np.isfinite(C) & np.isfinite(RAW) & (RAW > 0), C/np.where(RAW > 0, RAW, np.nan), np.nan)
prev_raw = pd.DataFrame(CL).ffill().shift(1).values
prev_ratio = pd.DataFrame(ratio).ffill().shift(1).values
with np.errstate(invalid="ignore", divide="ignore"):
    Jm = np.where(np.isfinite(ratio) & np.isfinite(prev_ratio) & (prev_ratio > 0), ratio/prev_ratio, 1.0)
    DIV = prev_raw - PRE*Jm
    Yall = DIV/prev_raw
YDIV = np.where(np.isfinite(Yall) & (Yall > 0.0005), Yall, 0.0)
win = np.zeros(T, bool); win[s0:e0+1] = True
sel = win[:, None] & main[None, :] & np.isfinite(PRE/prev_raw)
ev = sel & (Yall > 0.0005); cash = ev & (Jm <= 1.001)
log(f"DIV_FUNNEL window_main_stockdays={int(sel.sum())} events_y_gt_0.0005={int(ev.sum())} "
    f"cash_only={int(cash.sum())} payer_stocks={int((ev.sum(0) > 0).sum())} of main={int(main.sum())}")
Rraw = np.full_like(C, np.nan); Rraw[1:] = Cf[1:]/Cf[:-1]-1
log(f"DIV_VALIDATE cash_exdiv_close_ret mean={np.nanmean(Rraw[cash]):.4f} mean_y={Yall[cash].mean():.4f} "
    f"ret_plus_y_mean={np.nanmean(Rraw[cash]+Yall[cash]):.4f}")
assert abs(np.nanmean(Rraw[cash]+Yall[cash])) < 0.002, "exdiv validation fail STOP"

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_f(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000 // (p*100))*100
    return sh*p/10000 if sh > 0 else 0.0

def signals(par):
    """C信号 + 漏斗计数 (2689口径: S3=Cf>=3, S4=+rp60<=0.5带前). 返回 sig, funnel."""
    pm = pmask(par); sig = {}
    c = dict(S1=0, S2=0, S3=0, S4=0, S5=0, event_days=0, entry_days=0)
    for en in range(s0+1, e0):
        t = en-1; c["entry_days"] += 1
        m1 = LU[t] & main & pm
        m2 = m1 & valid[t] & ~ISST[t]
        m3 = m2 & (Cf[t] >= 3)
        m4 = m3 & np.isfinite(rp60[t]) & (rp60[t] <= 0.5)
        op = O[en]/Cf[t]
        m5 = m4 & np.isfinite(op) & (op >= 0.96) & (op <= 0.97)
        for k, m in (("S1",m1),("S2",m2),("S3",m3),("S4",m4),("S5",m5)):
            c[k] += int(m.sum())
        idx = np.where(m5)[0]
        if len(idx):
            sig[en] = idx; c["event_days"] += 1
    return sig, c

def run_segment(sig, seeds, div_factor=0.8):
    """2635 run_w4_segment 原样 (a=s0,b=e0): 两遍lot, 逐日净值曲线."""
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
            ent_adj_w = P[en-1, i]*O[en, i]/Cf[en-1, i]
            div_cum = {}
            if div_factor:
                acc = 0.0
                for tt in range(en+1, min(x, b)+1):
                    if YDIV[tt, i] > 0:
                        acc += div_factor*YDIV[tt, i]*P[tt-1, i]/ent_adj_w
                    div_cum[tt] = acc
            taken.append(dict(en=int(en), ex=int(x), i=int(i), code=syms[i][-6:], f=float(f),
                              r=float((C[x, i]/O[en, i]-1) if x <= b else (Cf[b, i]/O[en, i]-1)),
                              realized=bool(x <= b), yr=int(yrs[en]),
                              div_frac=float(div_cum.get(min(x, b), 0.0) if div_factor else 0.0),
                              div_cum=div_cum))
            free2 = x+1
        runs.append(dict(seed=int(sd), trades=taken))
    return runs

def factor(tr, cost):
    return 1 + tr["f"]*(tr["r"] - cost + tr["div_frac"])

def curve_of(run, cost):
    a, b = s0, e0
    eq = np.ones(b-a+1); cap = 1.0; ti = 0
    tr = sorted(run["trades"], key=lambda z: z["en"]); cur = None
    for tt in range(a, b+1):
        while ti < len(tr) and tr[ti]["en"] == tt:
            cur = (tr[ti], cap); ti += 1
        if cur is not None:
            z, base = cur
            if tt < min(z["ex"], b+1) and tt < b or (tt == b and not z["realized"]):
                eq[tt-a] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]]
                                 + z["f"]*z["div_cum"].get(tt, 0.0))
            elif tt == z["ex"] and z["realized"]:
                cap = base*factor(z, cost); eq[tt-a] = cap; cur = None
            else:
                eq[tt-a] = cap
        else:
            eq[tt-a] = cap
    return eq

def mdd_of(curve):
    ext = np.concatenate([[1.0], curve])
    return float((ext/np.maximum.accumulate(ext)-1).min())

def seg_med(runs, cost, y0, y1):
    vals = []
    for r in runs:
        fac = [factor(z, cost) for z in r["trades"] if y0 <= z["yr"] <= y1]
        vals.append(float(np.prod(fac)) if fac else 1.0)
    return float(np.median(vals))

def summarize(runs, cost):
    terms = np.array([float(np.prod([factor(z, cost) for z in r["trades"]])) if r["trades"] else 1.0
                      for r in runs])
    curves = [curve_of(r, cost) for r in runs]
    mdds = np.array([mdd_of(c) for c in curves])
    return dict(terminal_median=float(np.median(terms)), terminal_p10=float(np.percentile(terms, 10)),
                terminal_p90=float(np.percentile(terms, 90)), terminals=[float(x) for x in terms],
                n_trades_median=int(np.median([len(r["trades"]) for r in runs])),
                n_trades_min=int(min(len(r["trades"]) for r in runs)),
                n_trades_max=int(max(len(r["trades"]) for r in runs)),
                mdd_median=float(np.median(mdds)), mdd_worst=float(mdds.min()),
                seg2021_23=seg_med(runs, cost, 2021, 2023), seg2024_26=seg_med(runs, cost, 2024, 2026),
                yearly={str(y): seg_med(runs, cost, y, y) for y in range(2021, 2027)}), curves

def weekly_t(curve):
    dd = days[s0:e0+1]
    iso = pd.Series(pd.to_datetime(dd)).dt.isocalendar()
    wk = iso.year.astype(str) + "-" + iso.week.astype(str).str.zfill(2)
    groups = list(wk.groupby(wk, sort=False).indices.values())
    ext = np.concatenate([[1.0], curve])
    rets = np.array([ext[idx[-1]+1]/ext[idx[0]]-1 for idx in groups])
    def tstat(x):
        x = np.asarray(x, float)
        return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x) > 1 and x.std(ddof=1) > 0 else float("nan")
    return rets, tstat

checks = []
def chk(name, cond):
    checks.append((name, bool(cond))); log(f"CHECK {name}={'OK' if cond else 'FAIL'}")
    assert cond, f"check fail {name} STOP"

EXP_FUNNEL = {"odd": (7190, 146, 123), "even": (6795, 140, 117)}
results = dict(task="2691 2689 prereg cell C limitup+rp60<=0.5 incl consecutive (no first-board filter) formal five-line run, trials=1",
               frozen="2689 definition verbatim; split=code_last_digit odd/even; both halves 5/5 required for candidate",
               trials=1, execution_slippage="未核实", rolling_oos="未核实（本项未做滚动样本外）",
               universes={})
for uname, par in (("full", None), ("odd", 1), ("even", 0)):
    sig, fun = signals(par)
    log(f"FUNNEL2691 {uname} entry_days={fun['entry_days']} S1={fun['S1']} S2={fun['S2']} S3={fun['S3']} "
        f"S4_preband={fun['S4']} S5_signal={fun['S5']} event_days={fun['event_days']}")
    chk(f"funnel_monotone_{uname}", fun["S1"] >= fun["S2"] >= fun["S3"] >= fun["S4"] >= fun["S5"])
    if uname in EXP_FUNNEL:
        chk(f"funnel_eq2689_{uname}", (fun["S4"], fun["S5"], fun["event_days"]) == EXP_FUNNEL[uname])
    # 随机池: 同信号日 main&valid[t]&~isST[t]&Cf[t]>=3 同半
    pm = pmask(par)
    pool = {en: np.where(main & pm & valid[en-1] & ~ISST[en-1] & (Cf[en-1] >= 3))[0] for en in sig}
    runs = run_segment(sig, range(30))
    rruns = run_segment(pool, range(1000, 1030))
    urec = dict(funnel=fun, signal_days=len(sig), signals=int(sum(len(v) for v in sig.values())),
                by_cost={}, random_by_cost={})
    for cost in COSTS:
        s, _ = summarize(runs, cost); rs, _ = summarize(rruns, cost)
        urec["by_cost"][str(cost)] = {k: v for k, v in s.items() if k != "terminals"}
        urec["random_by_cost"][str(cost)] = {k: v for k, v in rs.items() if k != "terminals"}
        log(f"RESULT2691 {uname} cost={cost} term_med={s['terminal_median']:.4f} p10={s['terminal_p10']:.4f} "
            f"p90={s['terminal_p90']:.4f} mdd_med={s['mdd_median']:.4f} mdd_worst={s['mdd_worst']:.4f} "
            f"seg21_23={s['seg2021_23']:.4f} seg24_26={s['seg2024_26']:.4f} "
            f"yearly=" + ",".join(f"{y}:{s['yearly'][str(y)]:.4f}" for y in range(2021, 2027)) +
            f" n_trades_med={s['n_trades_median']}({s['n_trades_min']}-{s['n_trades_max']}) "
            f"rand_med={rs['terminal_median']:.4f} rand_p10={rs['terminal_p10']:.4f} rand_n_med={rs['n_trades_median']}")
    s05, curves05 = summarize(runs, 0.005); rs05, rcurves05 = summarize(rruns, 0.005)
    # bootstrap: 中位种子交易因子 500次 rng20261211
    terms05 = np.array(s05["terminals"]); med = float(np.median(terms05))
    med_seed = int(np.argmin(np.abs(terms05 - med)))
    fac = np.array([factor(z, 0.005) for z in runs[med_seed]["trades"]])
    rng = np.random.default_rng(20261211)
    idx = rng.integers(0, len(fac), size=(500, len(fac)))
    boot_terms = np.prod(fac[idx], axis=1)
    boot = dict(median_seed=int(runs[med_seed]["seed"]), n_trades=int(len(fac)), n_boot=500,
                p10=float(np.percentile(boot_terms, 10)), median=float(np.median(boot_terms)),
                frac_lt_1=float(np.mean(boot_terms < 1)))
    inc = s05["terminal_median"] - rs05["terminal_median"]
    lines = dict(median_gt_1_44=bool(s05["terminal_median"] > 1.44),
                 segments_both_gt_1=bool(s05["seg2021_23"] > 1 and s05["seg2024_26"] > 1),
                 p10_gt_1=bool(s05["terminal_p10"] > 1),
                 random_increment_gt_0_2=bool(inc > 0.2),
                 bootstrap_p10_gt_1=bool(boot["p10"] > 1))
    pc = int(sum(lines.values()))
    # 周t: 中位种子曲线 (策略/随机/差值)
    rmed_seed = int(np.argmin(np.abs(np.array(rs05["terminals"]) - rs05["terminal_median"])))
    wk_s, tstat = weekly_t(curves05[med_seed]); wk_r, _ = weekly_t(rcurves05[rmed_seed])
    wk = dict(weeks=int(len(wk_s)), strategy_week_t=tstat(wk_s), random_week_t=tstat(wk_r),
              diff_week_t=tstat(wk_s - wk_r), strategy_week_mean=float(wk_s.mean()),
              random_week_mean=float(wk_r.mean()))
    # 事件层: 全部信号候选逐笔 (en开盘买 en+1收盘出顺延, 未序贯)
    ev_r = []
    for en in sorted(sig):
        for i in sig[en]:
            if not np.isfinite(O[en, i]): continue
            x = exit_defer(en, int(i), en+1)
            if x is None or x <= en: continue
            ev_r.append(float((C[x, i]/O[en, i]-1) if x <= e0 else (Cf[e0, i]/O[en, i]-1)))
    ev_r = np.array(ev_r); ev_net = ev_r - 0.005
    event = dict(n=int(len(ev_r)), mean_gross=float(ev_r.mean()), median_gross=float(np.median(ev_r)),
                 mean_net05=float(ev_net.mean()), median_net05=float(np.median(ev_net)),
                 win_net05=float(np.mean(ev_net > 0)),
                 t_net05=float(ev_net.mean()/(ev_net.std(ddof=1)/np.sqrt(len(ev_net)))))
    urec.update(bootstrap=boot, random_increment=float(inc), lines=lines, pass_count=pc,
                weekly_median_seed=wk, event_layer=event,
                median_seed_trades=[dict(date=days[z["en"]], exit=days[z["ex"]], code=z["code"],
                                         f=z["f"], r=z["r"], div_frac=z["div_frac"],
                                         realized=z["realized"]) for z in runs[med_seed]["trades"]])
    log(f"FIVELINE2691 {uname} pass={pc}/5 lines={lines} med={s05['terminal_median']:.4f} "
        f"seg21_23={s05['seg2021_23']:.4f} seg24_26={s05['seg2024_26']:.4f} p10={s05['terminal_p10']:.4f} "
        f"rand_inc={inc:+.4f} (rand_med={rs05['terminal_median']:.4f}) boot_p10={boot['p10']:.4f} "
        f"boot_med={boot['median']:.4f} median_seed={boot['median_seed']} n_trades={boot['n_trades']}")
    log(f"WEEKLY2691 {uname} weeks={wk['weeks']} strat_t={wk['strategy_week_t']:.4f} rand_t={wk['random_week_t']:.4f} "
        f"diff_t={wk['diff_week_t']:.4f} strat_week_mean={wk['strategy_week_mean']:.6f} rand_week_mean={wk['random_week_mean']:.6f}")
    log(f"EVENT2691 {uname} n={event['n']} mean_gross={event['mean_gross']:+.4f} median_gross={event['median_gross']:+.4f} "
        f"mean_net05={event['mean_net05']:+.4f} median_net05={event['median_net05']:+.4f} win_net05={event['win_net05']:.4f} t_net05={event['t_net05']:.4f}")
    results["universes"][uname] = urec

odd_pc = results["universes"]["odd"]["pass_count"]; even_pc = results["universes"]["even"]["pass_count"]
full_pc = results["universes"]["full"]["pass_count"]
candidate = bool(odd_pc == 5 and even_pc == 5)
results["formal_pass_candidate"] = int(candidate)
results["verdict"] = ("过线候选(两半均5/5)" if candidate else
                      f"降级观察只写文件: full={full_pc}/5 odd={odd_pc}/5 even={even_pc}/5, 两半未都5/5")
log(f"SUMMARY2691 C涨停+rp60<=0.5含连板去首板 trials=1 full={full_pc}/5 odd={odd_pc}/5 even={even_pc}/5 "
    f"formal_pass_candidate={int(candidate)} verdict={results['verdict']}")
chk("verdict_logic", candidate == (odd_pc == 5 and even_pc == 5))
log(f"CHECKS {sum(1 for _, c in checks if c)}/{len(checks)} OK")
log("NOTE 2691按2689冻结执行完毕; 不调参不扫阈值不换分半; 任一半不过降级观察只写文件不打扰; 纸面only")
with open(os.path.join(HERE, "results.json"), "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=1)
with open(os.path.join(HERE, "output.txt"), "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE results.json output.txt lines={len(LINES)}")
