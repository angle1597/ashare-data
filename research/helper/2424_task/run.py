#!/usr/bin/env python3
"""2424 W4纸面日更首周核对: 2026-12-14起新信号逐笔记录, 与92退役线对照, 只记录不调参。
W4中心格(helper2397/2402/2408/2422冻结口径): 信号日t涨停R>=9.5%且t-1未涨停、
rp60[t]=(Cf-L60)/(H60-L60)<=0.5(H60/L60为含t共60日高/低)、main/valid/非ST/Cf>=3;
en=t+1开盘O/Cf[t] in [0.96,0.97]买、en+1收盘卖(缺失/跌停顺延), 单票1万100股整手。
纸面口径(2392/2398): 未确认信号不计、缺口写未核实、成本净因子=(卖/买)*(1-cost)。
92退役线: 2026-12-14起新信号满50笔净均值<0.005退役; >=0.01且周t>2维持观察;
中间档处置TODO92未给, 本项不自定。正式过线=0, 不调参/不选带/不分半宣称。
本地数据: 面板cache_full5_v2止2026-12-08; data-3y日线止2026-12-11(12-09~11 amount/isST缺)。
2026-12-14盘中本地无当日OHLC -> 入场/可成交/次日结果未核实, 不联网爬取, 不编价。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
CSV = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
CANDS = ("600396 600127 601086 603991 001230 600719 000759 605011 603755 001219 "
         "002623 003039 600682 603696 600706 002162 600149 002432").split()
T_DAY, EN_DAY = "2026-12-11", "2026-12-14"   # 信号日t / 入场日en(首周首日)
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)
def sha16(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for ch in iter(lambda: fh.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()

for f in (F1, F2, CSV):
    log(f"INPUT {f} sha256={sha16(f)} bytes={os.path.getsize(f)}")
log("TRIALS trials=1(只记录2026-12-14起新信号+基线复现,零调参零扫描零选带) formal_pass=0")
log("RULE92 start=2026-12-14 retire_if n>=50 and net_mean<0.005; keep_observation_if net_mean>=0.01 and weekly_t>2; middle_band=未定(TODO92未给处置,本项不自定); net=扣0.5%往返")

# ---------- 基线复现: helper2397 W4原格引擎(actual 30种子, 无随机重跑) ----------
d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = [0.0025, 0.005, 0.01]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
m_eq = main & traded & ~bad
mret = np.array([Rc[t, m_eq[t]].mean() if m_eq[t].any() else 0 for t in range(T)])
eqw = np.cumprod(1+mret[s0:e0+1]); eqw_ext = np.concatenate([[1.0], eqw])
eqw_mdd = float((eqw_ext/np.maximum.accumulate(eqw_ext)-1).min())
eqw_year = {y: float(np.prod(1+mret[[i for i in range(s0,e0+1) if yrs[i]==y][0]:
                                     [i for i in range(s0,e0+1) if yrs[i]==y][-1]+1]))
            for y in range(2021, 2027)}
log(f"EQW terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f} years=" +
    " ".join(f"{y}={eqw_year[y]:.4f}" for y in eqw_year))
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)
def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_f(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000 // (p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
preband = {}
for en in range(s0+1, e0):
    t = en-1
    cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                    & np.isfinite(rp60[t]) & (rp60[t] <= 0.5))[0]
    if len(cand): preband[en] = cand
sig = {}
for en, cand in preband.items():
    op = O[en, cand]/Cf[en-1, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep): sig[en] = keep
log(f"FUNNEL_BASE preband_candidates={sum(len(v) for v in preband.values())} preband_days={len(preband)} "
    f"signals={sum(len(v) for v in sig.values())} signal_days={len(sig)} band=[0.96,0.97]")
assert sum(len(v) for v in preband.values()) == 12993
assert sum(len(v) for v in sig.values()) == 247 and len(sig) == 186
ev_r, ev_yr = [], []
for en in sorted(sig):
    for i in sig[en]:
        if not np.isfinite(O[en, i]): continue
        x = exit_defer(en, int(i), en+1)
        if x is None or x <= en: continue
        ev_r.append(C[x, i]/O[en, i]-1); ev_yr.append(int(yrs[en]))
ev_r = np.array(ev_r); ev_yr = np.array(ev_yr)
log(f"EVENT_BASE n={len(ev_r)} gross_mean={ev_r.mean():+.4f} gross_med={np.median(ev_r):+.4f} "
    f"win={float((ev_r>0).mean()):.4f} net_mean_0.5pct={ev_r.mean()-0.005:+.4f} by_year_n=" +
    ",".join(f"{y}:{int((ev_yr==y).sum())}" for y in range(2021,2027)))
runs = []
for sd in range(30):
    rng = np.random.default_rng(sd); tl, free = [], s0
    for en in sorted(sig):
        if en < free: continue
        idx = sig[en][np.isfinite(O[en, sig[en]])]
        if len(idx) == 0: continue
        i = int(idx[rng.integers(len(idx))]); x = exit_defer(en, i, en+1)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    taken, free2 = [], s0
    for en, x, i in tl:
        if en < free2: continue
        f = lot_f(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, f=f, r=C[x, i]/O[en, i]-1, yr=int(yrs[en])))
        free2 = x+1
    runs.append(taken)
log(f"FUNNEL_BASE actual_trades_med={np.median([len(r) for r in runs]):.0f} seeds=30")
def curves_of(cost):
    out = []
    for tr in runs:
        eq = np.ones(e0-s0+1); cap = 1.0; ti = 0; cur = None
        tr = sorted(tr, key=lambda z: z["en"])
        for tt in range(s0, e0+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if tt < z["ex"]: eq[tt-s0] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]])
                elif tt == z["ex"]:
                    cap = base*(1+z["f"]*(z["r"]-cost)); eq[tt-s0] = cap; cur = None
                else: eq[tt-s0] = cap
            else: eq[tt-s0] = cap
        out.append(eq)
    return np.array(out)
dts = days[s0:e0+1]
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(cur):
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(cur))])
W_EQW = weekly(eqw[None, :])[0]
def tstat(w): return w.mean(1)/(w.std(1, ddof=1)/np.sqrt(w.shape[1]))
base_costs = {}
for cost in COSTS:
    cur = curves_of(cost); fin = cur[:, -1]
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    w = weekly(cur)
    def med_seg(lo, hi):
        return float(np.nanmedian([float(np.prod([1+t["f"]*(t["r"]-cost) for t in r
                        if lo <= t["yr"] <= hi])) if any(lo <= t["yr"] <= hi for t in r) else np.nan
                        for r in runs]))
    segs = [med_seg(2021, 2023), med_seg(2024, 2026)]
    yrs_out = [med_seg(y, y) for y in range(2021, 2027)]
    rec = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
               p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
               mdd_worst=float(mdd.min()), segs=segs, yrs=yrs_out,
               wk_t_vs0_med=float(np.median(tstat(w))),
               wk_t_vsEQW_med=float(np.median(tstat(w-W_EQW[None, :]))),
               diff_vs_eqw=float(np.median(fin)-eqw[-1]),
               ratio_vs_eqw=float(np.median(fin)/eqw[-1]))
    base_costs[str(cost)] = rec
    log(f"BASE cost={cost} actual_med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
        f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} seg21-23={segs[0]:.4f} "
        f"seg24-26={segs[1]:.4f} yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
        f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
        f"diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} nweeks={len(GROUPS)}")
assert round(base_costs["0.005"]["med"], 4) == 3.7996, base_costs["0.005"]["med"]
log("CHECK_BASE orig_med_0.5pct=3.7996 assert=PASS (2397同值)")
log("CITED_RAND2397 cost=0.005 rand_p5=0.3114 p50=0.6051 p95=1.2093 max=2.1417 wk_t_vsRAND_med=2.748 (本项未重跑随机1000,引helper2397/output.txt)")

# ---------- 纸面首周: 2026-12-14 新信号逐笔记录 ----------
df = pd.read_csv(CSV, dtype={"code": str})
latest = df.date.max()
log(f"PAPER_DATA csv_rows={len(df)} dates={df.date.min()}..{latest} entry_day={EN_DAY} "
    f"entry_day_rows={int((df.date==EN_DAY).sum())} panel_last={days[-1]} "
    f"blocker=本地无{EN_DAY}及以后OHLC(面板止{days[-1]},日线止{latest}),不联网爬取")
for dt in ("2026-12-08", "2026-12-09", "2026-12-10", T_DAY):
    sub = df[df.date == dt]
    log(f"FIELD_CHECK date={dt} rows={len(sub)} isST_missing={int(sub.isST.isna().sum())} "
        f"amount_missing={int(sub.amount.isna().sum())} turnover_missing={int(sub.turnover.isna().sum())}")
# 漏斗: t=2026-12-11 全主板 (data-3y口径; isST当日缺, 单列)
d11 = df[df.date == T_DAY].copy()
d10 = df[df.date == "2026-12-10"].set_index("code")
d08 = df[df.date == "2026-12-08"].set_index("code")
d11["ret"] = d11.close/d11.prev_close - 1
d11["ret_prev"] = d11.code.map(d10.close/d10.prev_close - 1)
# rp60: 含t共60个交易日 high/low (data-3y, 与面板同公式; 面板止12-08故用日线重算)
cal = sorted(df.date.unique()); i11 = cal.index(T_DAY)
win = df[df.date.isin(cal[i11-59:i11+1])]
g = win.groupby("code").agg(h60=("high", "max"), l60=("low", "min"), nd=("date", "nunique"))
d11 = d11.set_index("code").join(g)
d11["rp60"] = (d11.close - d11.l60)/(d11.h60 - d11.l60)
d11["isST_1208"] = d08.isST
steps = [("rows_1211", np.ones(len(d11), bool)),
         ("main_prefix", np.asarray(d11.index.str[:3].isin(["600","601","603","605","000","001","002","003"]))),
         ("limit_up_t_ret>=0.095", (d11.ret >= 0.095).values),
         ("prev_not_limit_up", (d11.ret_prev < 0.095).values),
         ("close>=3", (d11.close >= 3).values),
         ("rp60<=0.5", (d11.rp60 <= 0.5).values),
         ("isST_1208_known_nonST(当日isST缺,最近已知)", (d11.isST_1208 == 0).values)]
mask = np.ones(len(d11), bool); funnel = []
for name, m in steps:
    mask = mask & np.nan_to_num(m, nan=False).astype(bool)
    funnel.append((name, int(mask.sum())))
    log(f"FUNNEL_PAPER step={name} count={int(mask.sum())}")
pool = sorted(d11.index[mask].tolist())
log(f"FUNNEL_PAPER pool_codes={','.join(pool)} pool_n={len(pool)} "
    f"logged_candidates={len(CANDS)} pool_eq_logged={pool == sorted(CANDS)} "
    f"in_pool_not_logged={','.join(sorted(set(pool)-set(CANDS))) or '无'} "
    f"logged_not_in_pool={','.join(sorted(set(CANDS)-set(pool))) or '无'}")
ledger = []
for c in CANDS:
    r = d11.loc[c]
    lo, hi = 0.96*float(r.close), 0.97*float(r.close)
    row = dict(seq=None, signal_day=T_DAY, entry_day=EN_DAY, code=c,
               ret_t=round(float(r.ret), 4), ret_t_1=round(float(r.ret_prev), 4),
               close_t=float(r.close), rp60=round(float(r.rp60), 4),
               isST_t="未核实(12-11 isST缺)", isST_2026_12_08=(None if pd.isna(r.isST_1208) else int(r.isST_1208)),
               open_band=[round(lo, 2), round(hi, 2)], entry_open="未核实",
               open_ratio="未核实", confirmed="未核实", tradable="未核实",
               exit_day="未核实(入场次一交易日收盘,顺延规则同冻结口径)",
               exit_close="未核实", gross="未核实", net_05="未核实",
               net_025="未核实", net_1="未核实", status="候选待确认(不计入92笔数)")
    ledger.append(row)
    log(f"LEDGER2424 code={c} ret_t={row['ret_t']:+.4f} ret_t-1={row['ret_t_1']:+.4f} "
        f"close_t={row['close_t']:.2f} rp60={row['rp60']:.4f} isST_t=未核实 isST_1208={row['isST_2026_12_08']} "
        f"open_band=[{lo:.2f},{hi:.2f}] entry_open=未核实 confirmed=未核实 tradable=未核实 "
        f"exit_close=未核实 net_05=未核实 status=候选待确认")
log("LEDGER_SCHEMA seq,signal_day,entry_day,code,ret_t,ret_t-1,close_t,rp60,isST_t,open_band,"
    "entry_open,open_ratio,confirmed,tradable,exit_day,exit_close,gross,net_025,net_05,net_1,status "
    "(确认后seq按入场日序编号;net=(exit/entry)*(1-cost)-1;可成交=开盘非一字/量>0/整手f>0)")
confirmed = completed = 0
log(f"GAUGE92 confirmed_known={confirmed} completed={completed} pending_candidates={len(CANDS)} "
    f"net_mean=NA(完成0笔) weekly_t=NA distance_to_50={50-completed} "
    f"verdict=未到判停点(满50笔才判;当前只记录) formal_pass=0")
log("ROLLING_OOS NA(纸面记录本身即真样本外,无拟合) SPLIT_HALF NA(无新过线宣称)")
log(f"SUM2424 candidates={len(CANDS)} confirmed=未核实 completed=0 net_mean=NA distance_to_50=50 "
    f"base_med_0.5pct=3.7996 formal_pass=0")
results = dict(task="2424 W4纸面日更首周核对(2026-12-14起,只记录不调参,正式过线=0)",
               trials=1, formal_pass=0,
               panel=dict(T=T, N=N, first=days[0], last=days[-1]),
               csv=dict(rows=int(len(df)), first=str(df.date.min()), last=str(latest)),
               baseline=dict(preband=12993, signals=247, signal_days=186,
                             event_n=int(len(ev_r)), event_gross_mean=float(ev_r.mean()),
                             costs=base_costs, eqw_terminal=float(eqw[-1]), eqw_mdd=eqw_mdd),
               paper=dict(signal_day=T_DAY, entry_day=EN_DAY, funnel=funnel, pool=pool,
                          logged_candidates=CANDS, ledger=ledger,
                          confirmed="未核实", completed=0, net_mean=None,
                          weekly_t=None, distance_to_50=50,
                          rule92="满50笔净均值<0.005退役;>=0.01且周t>2维持观察;中间档未定"))
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
