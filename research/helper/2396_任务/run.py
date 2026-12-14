#!/usr/bin/env python3
"""2396 冷门池2026衰减分解：逐月终值贡献与候选枯竭天数。

复用2374/2384/2391 canonical冷门引擎（勿改口径）：cache_full5_v2+
bs_aligned_v2；主板前缀600/601/603/605/000/001/002/003，含退市（面板内），
逐日真实isST剔除。信号日s elig：traded、nhist>=120、bad60==0、r20/off60
有限、raw close_bs>=3、amt_raw>0。候选：elig内 r20分位>0.6 且 amt_raw
分位<=0.2 且 off60分位<=0.2（elig<300跳过）。大盘门 above[s]（主板等权
水平>20日均线）才开新仓；t=s+1开盘入场，可成交=traded[t]&O有限>0&
开盘涨幅<9.5%，候选先过滤可成交再rng((seed,t))抽；每日先开盘入场后
收盘退出；8槽固定分区各1/8、不重复持有；持10日t+10收盘卖，跌停封死/
停牌顺延，期末盯市（exd>期末未平仓不计已完成笔）。收益截尾累乘价P，
成本往返0.25/0.5/1%三档卖出时cap*=(1+r-cost)扣。随机对照mask:=elig
同门同可成交同引擎30种子。净值2021-01-04..2026-11-30，入场窗
t in [2021-01-04,2026-11-30)，信号s=t-1。

本项新增（只分解、不调参）：按入场月t归属逐月统计信号/入场日数、门开
天数、候选/可成交股·日、枯竭日（门开但候选0 / 门开但可成交0）、入选
笔数（30种子中位）、单笔净收益（30种子已完成笔pooled，种子间重叠、
仅描述；0.5%成本，另报毛收益）、月净值贡献（0.5%各种子月末/上月末
中位及其log）、等权月比值、空槽未填（门开日入场前空槽-当日入选，
30种子均值）。对照2021-25月均（60个月月均；2021年初nhist爬坡含在内，
另报2021-23/2024-25月均作背景）。三腿判别：门腿=门开天数/月；
候选腿=每门开日候选/可成交数与枯竭日占比、空槽未填；单笔腿=
已完成笔净收益均值/中位与mean log(1+r-0.005)。cohort近似月log贡献=
入选笔数(种子均值)*mean_log_net/8（固定分区近似，非恒等式，与月净值
log并列看时滞：持10日使入场月cohort收益部分落在次月净值）。
无参数搜索、不扫阈值。正式过线=0，不称过线。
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
    s = " ".join(str(x) for x in a); LINES.append(s); print(s)

for f in (F1, F2):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1} entry_window={days[s0]}..{days[e0-1]} "
    f"signal_window={days[s0-1]}..{days[e0-2]}")
log("TRIALS masks=2(strategy+random) seeds=30 costs=3_parallel seed_runs=60 "
    "monthly_decomp=2026x11m+2021-25_monthly_avg param_search=0 threshold_scan=0")
log("NOTE 正式过线=0; 冷门62为观察/纸面候选; 本项只做2026逐月衰减分解, 未分半, 不称过线")

# ---------- features (2374写法) ----------
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
        & main & (~ISST) & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0))
def pct_within(x, elig_):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig_[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
       & (pct_within(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)

m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
eqw = np.cumprod(1+mret[s0:e0+1])

with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)

def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

# ---------- 引擎（2374 canonical + 逐月仪器） ----------
def run(cands_, K=8, Hd=10, nsim=30, instrument=False):
    nc = len(COSTS); curves = []; stats_l = []
    all_trades = []          # (seed, entry_t, exit_t, gross_r)
    entry_counts = []        # per seed dict month->n
    slot_stats = []          # per seed dict month->[gate_days, free_sum, unfilled, dry_unfilled_days, scarce_unfilled_days, gate_no_entry_days]
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K
        ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0; entries = []
        ec = {}; ss = {}
        for t in range(s0, e0+1):
            mo = days[t][:7]
            if t < e0 and instrument and above[t-1]:
                free_n = sum(1 for j in range(K) if hold[j] < 0)
                held = set(h for h in hold if h >= 0)
                avail = 0 if cands_[t] is None else sum(1 for i in cands_[t] if int(i) not in held)
                entered = min(free_n, avail)
                a = ss.setdefault(mo, [0,0,0,0,0,0])
                a[0] += 1; a[1] += free_n; a[2] += free_n - entered
                if free_n > entered and avail == 0: a[3] += 1
                if free_n > entered and 0 < avail < free_n: a[4] += 1
                if entered == 0: a[5] += 1
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; entries.append(t)
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
                        ec[mo] = ec.get(mo, 0) + 1
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS)); ntr += 1
                    if instrument: all_trades.append((k, ent[j], t, float(r)))
                    hold[j] = -1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        curves.append(eq); stats_l.append(dict(ntr=ntr, entries=len(entries), entry_days=entries))
        entry_counts.append(ec); slot_stats.append(ss)
    return np.array(curves), stats_l, all_trades, entry_counts, slot_stats

sig = list(range(s0-1, e0-1))
def funnel(name, mask_):
    elig_n = int(sum(elig[s].sum() for s in sig))
    cand_n = int(sum(mask_[s].sum() for s in sig))
    gate_days = int(sum(1 for s in sig if above[s]))
    gate_n = int(sum(mask_[s].sum() for s in sig if above[s]))
    trad_n = int(sum((mask_[s] & tradable_entry[s+1]).sum() for s in sig if above[s]))
    log(f"FUNNEL {name} signal_days={len(sig)} elig_stockdays={elig_n} "
        f"cand_stockdays={cand_n} gate_open_days={gate_days}/{len(sig)} "
        f"gate_cand_stockdays={gate_n} tradable_stockdays={trad_n}")
    return dict(elig=elig_n, cand=cand_n, gate_days=gate_days, gate_cand=gate_n, tradable=trad_n)

f_strat = funnel("62cold", mask)
f_rand = funnel("62rand", elig)
sc, ss_, trades, entry_counts, slot_stats = run(cands_by_entry(mask), instrument=True)
rc, rs, _, _, _ = run(cands_by_entry(elig))
log(f"SELECTED 62cold entries_med={np.median([x['entries'] for x in ss_]):.0f} "
    f"trades_med={np.median([x['ntr'] for x in ss_]):.0f} "
    f"trades_range={min(x['ntr'] for x in ss_)}..{max(x['ntr'] for x in ss_)} "
    f"pooled_completed_trades_30seeds={len(trades)} "
    f"incomplete_at_end_per_seed_med={np.median([x['entries']-x['ntr'] for x in ss_]):.0f}")
log(f"SELECTED 62rand entries_med={np.median([x['entries'] for x in rs]):.0f} "
    f"trades_med={np.median([x['ntr'] for x in rs]):.0f}")

# ---------- P2 全期统计（同2374/2384口径） ----------
def wk_groups(dts):
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
def weekly_from(curves, dts):
    groups = wk_groups(dts); out = []
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    for k in range(len(curves)):
        out.append([ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups])
    return np.array(out), len(groups)
def seg_medians(cur):
    dts = days[s0:e0+1]; segs = []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    yrs = []
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs.append(float(np.median(cur[:, idx[-1]]/base)))
    return segs, yrs

dts = days[s0:e0+1]
we, nwk = weekly_from(eqw[None, :], dts); we = we[0]
summary = {}
for ci, cost in enumerate(COSTS):
    cur = sc[:, :, ci]; fin = cur[:, -1]
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    segs, yrs = seg_medians(cur)
    w, _ = weekly_from(cur, dts)
    wr, _ = weekly_from(rc[:, :, ci], dts)
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(len(cur))]
    tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))]
    rand_fin = rc[:, -1, ci]
    summary[str(cost)] = dict(med=float(np.median(fin)), p10=float(np.percentile(fin,10)),
        p90=float(np.percentile(fin,90)), mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
        segs=segs, yrs=yrs, wk_t0=float(np.median(t0)), wk_te=float(np.median(te)),
        wk_te_p10=float(np.percentile(te,10)), wk_te_p90=float(np.percentile(te,90)),
        wk_tr=float(np.median(tr)), rand_med=float(np.median(rand_fin)),
        rand_p10=float(np.percentile(rand_fin,10)), rand_p90=float(np.percentile(rand_fin,90)))
    log(f"COLD62 cost={cost} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
        f"p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} "
        f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
        f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs)) +
        f" wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} "
        f"wk_t_vsEQW_p10={np.percentile(te,10):.3f} wk_t_vsEQW_p90={np.percentile(te,90):.3f} "
        f"rand_med={np.median(rand_fin):.4f} rand_p10={np.percentile(rand_fin,10):.4f} "
        f"rand_p90={np.percentile(rand_fin,90):.4f} wk_t_vsRAND_med={np.median(tr):.3f} nweeks={nwk}")
eqw_ext = np.concatenate([[1.0], eqw])
eqw_mdd = float((eqw_ext/np.maximum.accumulate(eqw_ext)-1).min())
eqw_yrs = []
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
    base = eqw[idx[0]-1] if idx[0] > 0 else 1.0
    eqw_yrs.append(float(eqw[idx[-1]]/base))
log(f"EQW terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f} yrs=" +
    ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(eqw_yrs)) + f" nweeks={nwk}")
log("CHECK med_0.5pct_vs_2374_2384_2391 expected=2.8759")

# ---------- 逐日信号统计（按入场月t归属） ----------
daily = []  # month, gate, cand, tradable_gate, elig
for t in range(s0, e0):
    s = t-1
    daily.append(dict(month=days[t][:7], gate=int(bool(above[s])),
                      cand=int(mask[s].sum()),
                      trad=int((mask[s] & tradable_entry[t]).sum()),
                      elig=int(elig[s].sum())))
ddf = pd.DataFrame(daily)

# 月净值比值（0.5%）：各种子月末/上月末（首月以1为基）
cur05 = sc[:, :, 1]
months_all = sorted(set(x[:7] for x in dts))
nav_ratio = {}; eqw_ratio = {}
for mo in months_all:
    idx = [i for i, x in enumerate(dts) if x[:7] == mo]
    base = cur05[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur05))
    nav_ratio[mo] = cur05[:, idx[-1]]/base
    eb = eqw[idx[0]-1] if idx[0] > 0 else 1.0
    eqw_ratio[mo] = float(eqw[idx[-1]]/eb)

tr_df = pd.DataFrame(trades, columns=["seed", "entry_t", "exit_t", "gross"])
tr_df["month"] = [days[t][:7] for t in tr_df.entry_t]
tr_df["net005"] = tr_df.gross - 0.005
tr_df["lognet005"] = np.log1p(tr_df.net005)

def month_row(mo):
    g = ddf[ddf.month == mo]; gg = g[g.gate == 1]
    ent = np.array([ec.get(mo, 0) for ec in entry_counts], dtype=float)
    sl = np.array([s_.get(mo, [0]*6) for s_ in slot_stats], dtype=float)  # 30x6
    tr = tr_df[tr_df.month == mo]
    nr = nav_ratio[mo]
    return dict(month=mo, entry_days=len(g), gate_days=int(g.gate.sum()),
        gate_share=float(g.gate.mean()) if len(g) else np.nan,
        cand=int(g.cand.sum()), cand_per_day=float(g.cand.mean()) if len(g) else np.nan,
        cand_gate=int(gg.cand.sum()),
        cand_per_gate_day=float(gg.cand.mean()) if len(gg) else np.nan,
        trad_gate=int(gg.trad.sum()),
        trad_per_gate_day=float(gg.trad.mean()) if len(gg) else np.nan,
        dry_cand0=int((gg.cand == 0).sum()), dry_trad0=int((gg.trad == 0).sum()),
        entries_med=float(np.median(ent)), entries_mean=float(ent.mean()),
        entries_per_gate_day=float(ent.mean()/len(gg)) if len(gg) else np.nan,
        free_slot_days_mean=float(sl[:,1].mean()), unfilled_mean=float(sl[:,2].mean()),
        dry_unfilled_days_mean=float(sl[:,3].mean()),
        scarce_unfilled_days_mean=float(sl[:,4].mean()),
        gate_no_entry_days_mean=float(sl[:,5].mean()),
        pooled_trades=len(tr),
        gross_mean=float(tr.gross.mean()) if len(tr) else np.nan,
        net_mean=float(tr.net005.mean()) if len(tr) else np.nan,
        net_med=float(tr.net005.median()) if len(tr) else np.nan,
        win_net=float((tr.net005 > 0).mean()) if len(tr) else np.nan,
        mean_lognet=float(tr.lognet005.mean()) if len(tr) else np.nan,
        cohort_log_approx=float(ent.mean()*tr.lognet005.mean()/8) if len(tr) else 0.0,
        nav_ratio_med=float(np.median(nr)), nav_log_med=float(np.log(np.median(nr))),
        eqw_ratio=eqw_ratio[mo])

rows26 = [month_row(f"2026-{mm:02d}") for mm in range(1, 12)]
def fmt_row(r, tag="MONTH"):
    def f(x, nd=4):
        return "nan" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{nd}f}"
    log(f"{tag} {r['month']} entry_days={r['entry_days']} gate_days={r['gate_days']} "
        f"gate_share={f(r['gate_share'])} cand={r['cand']} cand_per_day={f(r['cand_per_day'],2)} "
        f"cand_gate={r['cand_gate']} cand_per_gate_day={f(r['cand_per_gate_day'],2)} "
        f"trad_gate={r['trad_gate']} trad_per_gate_day={f(r['trad_per_gate_day'],2)} "
        f"dry_cand0={r['dry_cand0']} dry_trad0={r['dry_trad0']} "
        f"entries_med={f(r['entries_med'],1)} entries_mean={f(r['entries_mean'],2)} "
        f"entries_per_gate_day={f(r['entries_per_gate_day'],3)} "
        f"free_slot_days_mean={f(r['free_slot_days_mean'],2)} unfilled_mean={f(r['unfilled_mean'],2)} "
        f"dry_unfilled_days_mean={f(r['dry_unfilled_days_mean'],2)} "
        f"scarce_unfilled_days_mean={f(r['scarce_unfilled_days_mean'],2)} "
        f"gate_no_entry_days_mean={f(r['gate_no_entry_days_mean'],2)} "
        f"pooled_trades={r['pooled_trades']} gross_mean={f(r['gross_mean'])} "
        f"net005_mean={f(r['net_mean'])} net005_med={f(r['net_med'])} win_net={f(r['win_net'])} "
        f"mean_lognet={f(r['mean_lognet'],5)} cohort_log_approx={f(r['cohort_log_approx'],5)} "
        f"nav_ratio_med005={f(r['nav_ratio_med'])} nav_log_med={f(r['nav_log_med'],5)} "
        f"eqw_ratio={f(r['eqw_ratio'])}")
for r in rows26: fmt_row(r)

# ---------- 对照期月均（2021-25 / 2021-23 / 2024-25 / 2026 Jan-Nov） ----------
def period_avg(label, mos):
    rs = [month_row(mo) for mo in mos]
    g = ddf[ddf.month.isin(mos)]; gg = g[g.gate == 1]
    tr = tr_df[tr_df.month.isin(mos)]
    ent_mean_mo = np.mean([r["entries_mean"] for r in rs])
    out = dict(label=label, n_months=len(mos),
        entry_days_mo=float(np.mean([r["entry_days"] for r in rs])),
        gate_days_mo=float(np.mean([r["gate_days"] for r in rs])),
        gate_share=float(g.gate.mean()),
        cand_mo=float(np.mean([r["cand"] for r in rs])),
        cand_per_day=float(g.cand.mean()),
        cand_per_gate_day=float(gg.cand.mean()) if len(gg) else np.nan,
        trad_per_gate_day=float(gg.trad.mean()) if len(gg) else np.nan,
        dry_cand0_mo=float(np.mean([r["dry_cand0"] for r in rs])),
        dry_trad0_mo=float(np.mean([r["dry_trad0"] for r in rs])),
        dry_trad0_share_gate=float((gg.trad == 0).mean()) if len(gg) else np.nan,
        entries_med_mo=float(np.mean([r["entries_med"] for r in rs])),
        entries_mean_mo=float(ent_mean_mo),
        entries_per_gate_day=float(np.sum([r["entries_mean"] for r in rs])/max(len(gg),1)),
        unfilled_mo=float(np.mean([r["unfilled_mean"] for r in rs])),
        dry_unfilled_days_mo=float(np.mean([r["dry_unfilled_days_mean"] for r in rs])),
        scarce_unfilled_days_mo=float(np.mean([r["scarce_unfilled_days_mean"] for r in rs])),
        gate_no_entry_days_mo=float(np.mean([r["gate_no_entry_days_mean"] for r in rs])),
        pooled_trades=int(len(tr)), pooled_trades_mo=float(len(tr)/len(mos)),
        gross_mean=float(tr.gross.mean()), net_mean=float(tr.net005.mean()),
        net_med=float(tr.net005.median()), win_net=float((tr.net005 > 0).mean()),
        mean_lognet=float(tr.lognet005.mean()),
        cohort_log_approx_mo=float(ent_mean_mo*tr.lognet005.mean()/8),
        nav_log_med_mo=float(np.mean([r["nav_log_med"] for r in rs])),
        nav_geo_mo=float(np.exp(np.mean([r["nav_log_med"] for r in rs]))),
        eqw_geo_mo=float(np.exp(np.mean([np.log(r["eqw_ratio"]) for r in rs]))))
    log(f"PERIOD {label} n_months={out['n_months']} entry_days_mo={out['entry_days_mo']:.2f} "
        f"gate_days_mo={out['gate_days_mo']:.2f} gate_share={out['gate_share']:.4f} "
        f"cand_mo={out['cand_mo']:.1f} cand_per_day={out['cand_per_day']:.2f} "
        f"cand_per_gate_day={out['cand_per_gate_day']:.2f} trad_per_gate_day={out['trad_per_gate_day']:.2f} "
        f"dry_cand0_mo={out['dry_cand0_mo']:.2f} dry_trad0_mo={out['dry_trad0_mo']:.2f} "
        f"dry_trad0_share_gate={out['dry_trad0_share_gate']:.4f} "
        f"entries_med_mo={out['entries_med_mo']:.2f} entries_mean_mo={out['entries_mean_mo']:.2f} "
        f"entries_per_gate_day={out['entries_per_gate_day']:.3f} "
        f"unfilled_mo={out['unfilled_mo']:.2f} dry_unfilled_days_mo={out['dry_unfilled_days_mo']:.2f} "
        f"scarce_unfilled_days_mo={out['scarce_unfilled_days_mo']:.2f} "
        f"gate_no_entry_days_mo={out['gate_no_entry_days_mo']:.2f} "
        f"pooled_trades={out['pooled_trades']} pooled_trades_mo={out['pooled_trades_mo']:.1f} "
        f"gross_mean={out['gross_mean']:.4f} net005_mean={out['net_mean']:.4f} "
        f"net005_med={out['net_med']:.4f} win_net={out['win_net']:.4f} "
        f"mean_lognet={out['mean_lognet']:.5f} cohort_log_approx_mo={out['cohort_log_approx_mo']:.5f} "
        f"nav_log_med_mo={out['nav_log_med_mo']:.5f} nav_geo_mo={out['nav_geo_mo']:.4f} "
        f"eqw_geo_mo={out['eqw_geo_mo']:.4f}")
    return out

mos2125 = [f"{y}-{mm:02d}" for y in range(2021, 2026) for mm in range(1, 13)]
p2125 = period_avg("2021-25", mos2125)
p2123 = period_avg("2021-23", [m for m in mos2125 if m < "2024"])
p2425 = period_avg("2024-25", [m for m in mos2125 if m >= "2024"])
p26 = period_avg("2026Jan-Nov", [f"2026-{mm:02d}" for mm in range(1, 12)])
# 2026分段背景：上半年(1-5有入场月含3/5月弱) / 6-7门关 / 8-9 / 10-11门关
for lab, mos in [("2026Jan-May", [f"2026-{mm:02d}" for mm in range(1, 6)]),
                 ("2026Jun-Jul", ["2026-06", "2026-07"]),
                 ("2026Aug-Sep", ["2026-08", "2026-09"]),
                 ("2026Oct-Nov", ["2026-10", "2026-11"])]:
    try: period_avg(lab, mos)
    except Exception as e: log(f"PERIOD {lab} ERROR {e}")

# ---------- 三腿分解：2026月均 vs 2021-25月均 ----------
def ratio(a, b): return a/b if b not in (0, np.nan) and np.isfinite(b) and b != 0 else np.nan
log(f"DECOMP gate_days_mo 2026={p26['gate_days_mo']:.2f} base2125={p2125['gate_days_mo']:.2f} "
    f"ratio={ratio(p26['gate_days_mo'], p2125['gate_days_mo']):.4f} "
    f"gate_share 2026={p26['gate_share']:.4f} base={p2125['gate_share']:.4f}")
log(f"DECOMP cand_per_gate_day 2026={p26['cand_per_gate_day']:.2f} base={p2125['cand_per_gate_day']:.2f} "
    f"ratio={ratio(p26['cand_per_gate_day'], p2125['cand_per_gate_day']):.4f} "
    f"trad_per_gate_day 2026={p26['trad_per_gate_day']:.2f} base={p2125['trad_per_gate_day']:.2f} "
    f"ratio={ratio(p26['trad_per_gate_day'], p2125['trad_per_gate_day']):.4f} "
    f"dry_trad0_share_gate 2026={p26['dry_trad0_share_gate']:.4f} base={p2125['dry_trad0_share_gate']:.4f} "
    f"dry_trad0_mo 2026={p26['dry_trad0_mo']:.2f} base={p2125['dry_trad0_mo']:.2f}")
log(f"DECOMP entries_mean_mo 2026={p26['entries_mean_mo']:.2f} base={p2125['entries_mean_mo']:.2f} "
    f"ratio={ratio(p26['entries_mean_mo'], p2125['entries_mean_mo']):.4f} "
    f"entries_per_gate_day 2026={p26['entries_per_gate_day']:.3f} base={p2125['entries_per_gate_day']:.3f} "
    f"ratio={ratio(p26['entries_per_gate_day'], p2125['entries_per_gate_day']):.4f} "
    f"check_gate_x_pergate_ratio={ratio(p26['gate_days_mo'],p2125['gate_days_mo'])*ratio(p26['entries_per_gate_day'],p2125['entries_per_gate_day']):.4f}")
log(f"DECOMP per_trade net005_mean 2026={p26['net_mean']:.4f} base={p2125['net_mean']:.4f} "
    f"net005_med 2026={p26['net_med']:.4f} base={p2125['net_med']:.4f} "
    f"gross_mean 2026={p26['gross_mean']:.4f} base={p2125['gross_mean']:.4f} "
    f"mean_lognet 2026={p26['mean_lognet']:.5f} base={p2125['mean_lognet']:.5f} "
    f"win_net 2026={p26['win_net']:.4f} base={p2125['win_net']:.4f}")
# cohort log 差分解：Δ(E*L/8) = ΔE*L_base/8 + E_2026*ΔL/8
dE = p26['entries_mean_mo'] - p2125['entries_mean_mo']
dL = p26['mean_lognet'] - p2125['mean_lognet']
eff_entries = dE * p2125['mean_lognet'] / 8
eff_pertrade = p26['entries_mean_mo'] * dL / 8
log(f"DECOMP cohort_log_approx_mo 2026={p26['cohort_log_approx_mo']:.5f} base={p2125['cohort_log_approx_mo']:.5f} "
    f"diff={p26['cohort_log_approx_mo']-p2125['cohort_log_approx_mo']:+.5f} "
    f"effect_entries_count={eff_entries:+.5f} effect_per_trade={eff_pertrade:+.5f} "
    f"sum_check={eff_entries+eff_pertrade:+.5f}")
log(f"DECOMP nav_log_med_mo 2026={p26['nav_log_med_mo']:.5f} base={p2125['nav_log_med_mo']:.5f} "
    f"nav_geo_mo 2026={p26['nav_geo_mo']:.4f} base={p2125['nav_geo_mo']:.4f} "
    f"eqw_geo_mo 2026={p26['eqw_geo_mo']:.4f} base={p2125['eqw_geo_mo']:.4f}")
# 2026逐月终值贡献合计核对：月比中位连乘 vs 逐年口径2026比值（中位不可连乘，仅核对量级）
prod26 = float(np.prod([r['nav_ratio_med'] for r in rows26]))
log(f"CHECK 2026 monthly_nav_ratio_med_product={prod26:.4f} "
    f"year2026_ratio_med005={summary['0.005']['yrs'][5]:.4f} "
    f"note=月比为各种子中位,连乘不等于年中位,仅量级核对")
log(f"CHECK 2026Jan-Nov totals entry_days={sum(r['entry_days'] for r in rows26)} "
    f"gate_days={sum(r['gate_days'] for r in rows26)} cand={sum(r['cand'] for r in rows26)} "
    f"dry_trad0={sum(r['dry_trad0'] for r in rows26)} "
    f"zero_entry_months={sum(1 for r in rows26 if r['entries_mean']==0)}")
log("ROLLING_OOS 未核实（本项未做滚动选参）")
log("NOTE 月归属: 门/候选/入选/单笔按入场月t, 月净值按日历月月末比(持10日时滞); "
    "2026-11入场窗截于2026-11-27(t<2026-11-30), 2026-12不在净值区间未核实; "
    "pooled单笔为30种子重叠样本仅描述; cohort_log为固定分区近似非恒等式")

results = dict(panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0]),
               trials="2 masks x 30 seeds, 3 costs parallel, monthly decomp, no param search",
               funnel_strat=f_strat, funnel_rand=f_rand, summary=summary,
               eqw=dict(terminal=float(eqw[-1]), mdd=eqw_mdd, yrs=eqw_yrs),
               months2026=rows26,
               periods=dict(p2125=p2125, p2123=p2123, p2425=p2425, p26=p26),
               decomp=dict(effect_entries_count=float(eff_entries),
                           effect_per_trade=float(eff_pertrade)),
               rolling_oos="未核实（本项未做滚动选参）")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
