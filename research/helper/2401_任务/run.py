#!/usr/bin/env python3
"""2401 冷门门腿反事实：2026门关月份若强行开仓的候选单笔收益。

只判别门是否在保护，不改门参数、不扫阈值、不称过线。复用2394/2396
canonical口径与sha断言：cache_full5_v2+bs_aligned_v2；主板前缀
600/601/603/605/000/001/002/003含退市，逐日真实isST剔除。信号日s
elig：traded、nhist>=120、bad60==0、r20/off60有限、raw close_bs>=3、
amt_raw>0。候选：elig内r20分位>0.6且amt_raw分位<=0.2且off60分位<=0.2
（elig<300跳过）。大盘门above[s]=主板等权水平>20日均线（原定义不改）。

候选单笔（本项主统计，非组合）：信号s全部候选（不抽样、不受8槽/
不重复持有约束），t=s+1开盘可成交才买（traded[t]、O有限>0、开盘涨幅
<9.5%），持10日t+10收盘卖（跌停封死/停牌顺延同引擎dnS口径，顺延至
2026-11-30期末强制者单独计数；t+10>期末者剔除并计数），截尾累乘价P
计收益r=P[exit]/（P[t-1]*O[t]/Cf[t-1])-1，净=r-cost，cost往返
0.25/0.5/1%三档并行。按信号月s分组（与2396按入场月t分组差一个月末
信号日的归属，先对账2396入场月门开天数再报信号月口径）。

分组：2026逐信号月门开日候选 vs 门关日候选；2026全年（1-11信号月，
信号窗截于2026-11-26）门开/门关；2026整月门关信号月子集；全期与
2021-25门开/门关对照。统计：候选数/信号日数/周数、均值/中位/胜率/
mean log(1+净)（三档成本），周t=先同信号日候选等权平均（压同日多
候选相关），再ISO周内日均值等权平均，跨周单样本t vs0；门开-门关差
另报同周配对t（同ISO周内两类日均值之差，跨周t）与日均值Welch t。
重叠警告：持10日使相邻信号日候选收益窗重叠、同日多候选同涨同跌，
周t只部分缓解，单笔统计不冒充8槽组合终值、不作独立样本精确推断。

P2固定表为canonical 8槽组合锚（同2396引擎，2 mask x30种子，仅对账
复现，不新增策略试验）。无参数搜索。正式过线口径本项不判定、不称过线。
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
log("TRIALS candidate_single=1_definition x2_gate_states x3_costs_parallel "
    "canonical_anchor=2masksx30seeds(对账复现) param_search=0 threshold_scan=0 gate_change=0")
log("NOTE 只判别门是否保护, 不改门/不扫阈值/不称过线; 单笔统计不冒充组合终值")

# ---------- features / mask / gate (2394/2396原样) ----------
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

sig = list(range(s0-1, e0-1))          # 信号日 s, 入场 t=s+1 in [s0,e0)
# ---------- 先对账2396门开天数口径 ----------
gate_open = int(sum(1 for s in sig if above[s]))
log(f"RECON gate_open_signal_days={gate_open}/{len(sig)} expected_2396=817/1430")
assert gate_open == 817 and len(sig) == 1430
# 2396按入场月t: 2026逐月 entry_days/gate_days
exp_entry = [20,14,22,21,18,21,23,21,21,17,20]
exp_gate  = [20,12,6,15,10,0,0,21,12,0,3]
got_entry, got_gate = [], []
for mm in range(1, 12):
    ts = [t for t in range(s0, e0) if days[t][:7] == f"2026-{mm:02d}"]
    got_entry.append(len(ts)); got_gate.append(int(sum(1 for t in ts if above[t-1])))
log(f"RECON 2026_by_entry_month entry_days={got_entry} gate_days={got_gate} "
    f"total_entry={sum(got_entry)} total_gate={sum(got_gate)} expected_2396_entry={exp_entry} gate={exp_gate} total=218/99")
assert got_entry == exp_entry and got_gate == exp_gate
# 本项按信号月s: 2026逐月信号日/门开日（月末信号归属不同, 仅此差异）
sig26 = {}
for mm in range(1, 12):
    ss = [s for s in sig if days[s][:7] == f"2026-{mm:02d}"]
    sig26[mm] = (len(ss), int(sum(1 for s in ss if above[s])))
log("RECON 2026_by_signal_month " + " ".join(
    f"2026-{mm:02d}:sig_days={v[0]},gate={v[1]}" for mm, v in sig26.items()) +
    f" total_sig={sum(v[0] for v in sig26.values())} total_gate={sum(v[1] for v in sig26.values())}")
log("RECON_NOTE 2396按入场月t分组, 本项按信号月s=t-1分组; 跨月末一个信号日归属不同, "
    "故2026门开总数与逐月数可差数日, 非口径冲突; 全期门开817/1430一致")

# ---------- 漏斗 ----------
elig_n = int(sum(elig[s].sum() for s in sig))
cand_n = int(sum(mask[s].sum() for s in sig))
gate_cand = int(sum(mask[s].sum() for s in sig if above[s]))
closed_cand = cand_n - gate_cand
trad_all = int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig))
trad_gate = int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig if above[s]))
trad_closed = trad_all - trad_gate
log(f"FUNNEL signal_days={len(sig)} elig_stockdays={elig_n} cand_stockdays={cand_n} "
    f"gate_open_days={gate_open} gate_closed_days={len(sig)-gate_open} "
    f"gate_cand={gate_cand} closed_cand={closed_cand} "
    f"tradable_all={trad_all} tradable_gate={trad_gate} tradable_closed={trad_closed}")
assert cand_n == 8289 and gate_cand == 5773 and trad_gate == 5744, "2396 funnel mismatch"

# ---------- 候选单笔 ----------
rows = []; n_incomplete = 0; n_deferred = 0; n_forced_end = 0
for s in sig:
    t = s+1
    idx = np.where(mask[s] & tradable_entry[t])[0]
    for i in idx:
        if t+10 > e0:
            n_incomplete += 1; continue
        x = t+10
        while x < e0 and not (traded[x, i] and not dnS[x, i]):
            x += 1
        if x > t+10: n_deferred += 1
        if x == e0 and not (traded[x, i] and not dnS[x, i]): n_forced_end += 1
        ent_adj = P[t-1, i]*O[t, i]/Cf[t-1, i]
        r = P[x, i]/ent_adj-1
        rows.append(dict(s=s, t=t, x=x, i=int(i), gate=int(bool(above[s])),
                         sig_month=days[s][:7], sig_date=days[s], gross=float(r),
                         hold_days=int(x-t)))
df = pd.DataFrame(rows)
df["iso_week"] = (pd.to_datetime(df.sig_date).dt.isocalendar().year.astype(str) + "-W" +
                  pd.to_datetime(df.sig_date).dt.isocalendar().week.astype(str).str.zfill(2))
log(f"FUNNEL candidate_single tradable={trad_all} completed_hold10={len(df)} "
    f"excluded_t10_beyond_end={n_incomplete} deferred_exit={n_deferred} forced_at_end={n_forced_end} "
    f"gate_completed={int((df.gate==1).sum())} closed_completed={int((df.gate==0).sum())}")
assert len(df) + n_incomplete == trad_all

def stat_block(sub, label):
    """候选级均值/中位/胜率/meanlog(三档) + 日均值->周均值周t(三档)。"""
    out = dict(label=label, n=len(sub), sig_days=int(sub.s.nunique()),
               weeks=int(sub.iso_week.nunique()))
    if len(sub) == 0:
        log(f"STAT {label} n=0 sig_days=0 weeks=0")
        return out
    parts = []
    for cost in COSTS:
        net = sub.gross.values - cost
        # 日均值 -> 周均值
        tmp = sub.assign(net=net)
        day = tmp.groupby(["s", "iso_week"], as_index=False).net.mean()
        wk = day.groupby("iso_week").net.mean().values
        wk_t = float(stats.ttest_1samp(wk, 0).statistic) if len(wk) > 1 and np.std(wk, ddof=1) > 0 else float("nan")
        rec = dict(cost=cost, mean=float(net.mean()), med=float(np.median(net)),
                   win=float((net > 0).mean()), mean_log=float(np.log1p(net).mean()),
                   day_mean=float(day.net.mean()), wk_mean=float(wk.mean()),
                   wk_t=wk_t, n_weeks=len(wk), p10=float(np.percentile(net, 10)),
                   p90=float(np.percentile(net, 90)))
        out[f"c{cost}"] = rec
        parts.append(f"cost={cost}:mean={rec['mean']:+.4f},med={rec['med']:+.4f},win={rec['win']:.4f},"
                     f"meanlog={rec['mean_log']:+.5f},p10={rec['p10']:+.4f},p90={rec['p90']:+.4f},"
                     f"day_mean={rec['day_mean']:+.4f},wk_mean={rec['wk_mean']:+.4f},wk_t={rec['wk_t']:+.3f},nwk={rec['n_weeks']}")
    log(f"STAT {label} n={out['n']} sig_days={out['sig_days']} weeks={out['weeks']} "
        f"gross_mean={sub.gross.mean():+.4f} gross_med={sub.gross.median():+.4f} " + " ".join(parts))
    return out

def diff_block(sub_open, sub_closed, label):
    """门开-门关: 候选均值差 + 日均值Welch t + 同周配对差周t (0.5%主报, 三档均值差)。"""
    if len(sub_open) == 0 or len(sub_closed) == 0:
        log(f"DIFF {label} insufficient open_n={len(sub_open)} closed_n={len(sub_closed)}")
        return dict(label=label)
    out = dict(label=label)
    parts = []
    for cost in COSTS:
        parts.append(f"cost={cost}:mean_diff_open_minus_closed="
                     f"{(sub_open.gross.mean()-cost)-(sub_closed.gross.mean()-cost):+.4f}")
    def day_means(sub):
        return sub.assign(net=sub.gross-0.005).groupby(["s","iso_week"], as_index=False).net.mean()
    do, dc = day_means(sub_open), day_means(sub_closed)
    welch = float(stats.ttest_ind(do.net, dc.net, equal_var=False).statistic) \
        if len(do) > 1 and len(dc) > 1 else float("nan")
    wo = do.groupby("iso_week").net.mean(); wc = dc.groupby("iso_week").net.mean()
    common = wo.index.intersection(wc.index)
    paired = (wo[common]-wc[common]).values
    paired_t = float(stats.ttest_1samp(paired, 0).statistic) \
        if len(paired) > 1 and np.std(paired, ddof=1) > 0 else float("nan")
    out.update(mean_diff=float(sub_open.gross.mean()-sub_closed.gross.mean()),
               day_welch_t=welch, paired_weeks=int(len(common)),
               paired_wk_diff_mean=float(paired.mean()) if len(paired) else float("nan"),
               paired_wk_t=paired_t)
    log(f"DIFF {label} " + " ".join(parts) +
        f" day_mean_open={do.net.mean():+.4f} day_mean_closed={dc.net.mean():+.4f} "
        f"day_welch_t={welch:+.3f} n_day_open={len(do)} n_day_closed={len(dc)} "
        f"paired_weeks={len(common)} paired_wk_diff_mean={out['paired_wk_diff_mean']:+.4f} "
        f"paired_wk_t={paired_t:+.3f} (0.5%成本; 均值差与成本档无关)")
    return out

results = dict(funnel=dict(elig=elig_n, cand=cand_n, gate_cand=gate_cand,
                           closed_cand=closed_cand, tradable_all=trad_all,
                           tradable_gate=trad_gate, tradable_closed=trad_closed,
                           completed=int(len(df)), excluded_incomplete=n_incomplete,
                           deferred=n_deferred, forced_end=n_forced_end),
               recon=dict(gate_open=gate_open, signal_days=len(sig),
                          entry_month_2026_gate=got_gate, entry_month_2026_days=got_entry,
                          signal_month_2026={f"2026-{k:02d}": v for k, v in sig26.items()}),
               stats={}, diffs={})

# 2026逐信号月
for mm in range(1, 12):
    mo = f"2026-{mm:02d}"; sub = df[df.sig_month == mo]
    log(f"MONTH2026 {mo} sig_days={sig26[mm][0]} gate_days={sig26[mm][1]} "
        f"closed_days={sig26[mm][0]-sig26[mm][1]} cand_completed={len(sub)} "
        f"gate_n={int((sub.gate==1).sum())} closed_n={int((sub.gate==0).sum())}")
    results["stats"][f"{mo}_gate"] = stat_block(sub[sub.gate == 1], f"{mo}_gate_open")
    results["stats"][f"{mo}_closed"] = stat_block(sub[sub.gate == 0], f"{mo}_gate_closed")

def period(label, sub):
    results["stats"][f"{label}_gate"] = stat_block(sub[sub.gate == 1], f"{label}_gate_open")
    results["stats"][f"{label}_closed"] = stat_block(sub[sub.gate == 0], f"{label}_gate_closed")
    results["stats"][f"{label}_all"] = stat_block(sub, f"{label}_all")
    results["diffs"][label] = diff_block(sub[sub.gate == 1], sub[sub.gate == 0], label)

period("2026Jan-Nov_signal", df[df.sig_month.str.startswith("2026")])
# 2026整月门关信号月子集（信号月gate_days==0）
closed_months = [f"2026-{mm:02d}" for mm in range(1, 12) if sig26[mm][1] == 0]
log(f"CLOSED_MONTHS_2026 signal_month_gate0={closed_months}")
period("2026_closed_months_only", df[df.sig_month.isin(closed_months)])
period("full_2021-2026", df)
period("2021-25", df[df.sig_month < "2026"])
period("2024-25", df[(df.sig_month >= "2024") & (df.sig_month < "2026")])
# 逐年门开/门关（信号年）
for y in range(2021, 2027):
    sub = df[df.sig_month.str.startswith(str(y))]
    if len(sub): period(f"year{y}", sub)

# ---------- canonical 8槽组合锚（P2固定表, 同2396引擎仅对账） ----------
def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands
def run_engine(cands_, K=8, Hd=10, nsim=30):
    nc = len(COSTS); curves = []; ntrs = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        curves.append(eq); ntrs.append(ntr)
    return np.array(curves), ntrs
sc, ntrs = run_engine(cands_by_entry(mask))
rc, rntrs = run_engine(cands_by_entry(elig))
dts = days[s0:e0+1]
def wk_groups(dts_):
    wk = pd.Series(dts_).str[:4] + "-" + pd.Series(pd.to_datetime(dts_)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
def weekly_from(curves, dts_):
    groups = wk_groups(dts_); out = []
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    for k in range(len(curves)):
        out.append([ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups])
    return np.array(out), len(groups)
def seg_year(cur):
    segs, yrs = [], []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs.append(float(np.median(cur[:, idx[-1]]/base)))
    return segs, yrs
we, nwk = weekly_from(eqw[None, :], dts); we = we[0]
anchor = {}
for ci, cost in enumerate(COSTS):
    cur = sc[:, :, ci]; fin = cur[:, -1]
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    segs, yrs = seg_year(cur)
    w, _ = weekly_from(cur, dts); wr, _ = weekly_from(rc[:, :, ci], dts)
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(len(cur))]
    tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))]
    rand_fin = rc[:, -1, ci]
    anchor[str(cost)] = dict(med=float(np.median(fin)), p10=float(np.percentile(fin,10)),
        p90=float(np.percentile(fin,90)), mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
        segs=segs, yrs=yrs, wk_t0=float(np.median(t0)), wk_te=float(np.median(te)),
        wk_te_p10=float(np.percentile(te,10)), wk_te_p90=float(np.percentile(te,90)),
        wk_tr=float(np.median(tr)), rand_med=float(np.median(rand_fin)),
        rand_p10=float(np.percentile(rand_fin,10)), rand_p90=float(np.percentile(rand_fin,90)),
        trades_med=float(np.median(ntrs)), rand_trades_med=float(np.median(rntrs)))
    log(f"ANCHOR_COLD62 cost={cost} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
        f"p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} "
        f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
        f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs)) +
        f" wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} "
        f"wk_t_vsEQW_p10={np.percentile(te,10):.3f} wk_t_vsEQW_p90={np.percentile(te,90):.3f} "
        f"rand_med={np.median(rand_fin):.4f} rand_p10={np.percentile(rand_fin,10):.4f} "
        f"rand_p90={np.percentile(rand_fin,90):.4f} wk_t_vsRAND_med={np.median(tr):.3f} "
        f"trades_med={np.median(ntrs):.0f} rand_trades_med={np.median(rntrs):.0f} nweeks={nwk}")
eqw_ext = np.concatenate([[1.0], eqw])
eqw_mdd = float((eqw_ext/np.maximum.accumulate(eqw_ext)-1).min())
eqw_yrs = []
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
    base = eqw[idx[0]-1] if idx[0] > 0 else 1.0
    eqw_yrs.append(float(eqw[idx[-1]]/base))
log(f"EQW terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f} yrs=" +
    ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(eqw_yrs)) + f" nweeks={nwk}")
log("CHECK anchor_med_0.5pct_vs_2396 expected=2.8759")
assert abs(anchor["0.005"]["med"] - 2.8759) < 0.00005
results["anchor"] = anchor
results["eqw"] = dict(terminal=float(eqw[-1]), mdd=eqw_mdd, yrs=eqw_yrs)
log("ROLLING_OOS 未核实（本项未做滚动选参）")
log("NOTE 重叠: 持10日相邻信号日收益窗重叠、同日多候选相关; 周t经日均值->周均值压缩仍非独立; "
    "候选单笔未受8槽/不重复持有/资金约束, 强行开仓反事实不等于可执行组合; 2026-12不在信号窗未核实")
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt")
