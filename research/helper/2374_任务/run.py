#!/usr/bin/env python3
"""2374 冷门池纸面跟踪实盘化：信号日s收盘后出候选，t=s+1开盘入场。

统一口径（勿改）：cache_full5_v2 + bs_aligned_v2；主板前缀
600/601/603/605/000/001/002/003，含退市（面板内），逐日真实isST剔除。
信号日s elig：traded、nhist>=120、bad60==0（61日窗|R|>25%计数）、
r20/off60有限、raw close_bs>=3、amt_raw>0（AMTBS/100的20日均，写法同1640）。
候选 mask：elig内 r20分位>0.6 且 amt_raw分位<=0.2 且 off60分位<=0.2
（(rank+0.5)/n，elig<300跳过）。大盘门 above[s]（s=信号日，入场t=s+1即
above[t-1]，与1640修正版一致；主板等权水平>20日均线，等权收益=
main&traded&~bad日均Rc，Rc为|R|>25%置0的收益）才开新仓。
入场 t=s+1 开盘（调整价O），可成交=traded[t]&O有限>0&开盘涨幅
O[t]/Cf[t-1]-1<9.5%；一字涨停另标（涨幅>=9.5%且H/L/C与O差<=0.1%）。
canonical引擎：每日先开盘入场、后收盘退出，当日收盘退出的槽不参与
当日开盘入场；8槽固定分区各1/8、收益留槽内，候选先过滤次日开盘
可成交再随机抽（rng=default_rng((seed,t)) shuffle按代码序候选，
seed0-29），不重复持有；持有10日，t+10收盘卖，卖出日跌停封死/停牌
顺延，期末强制。收益用截尾累乘价P=cumprod(1+Rc)：ent_adj=
P[t-1,i]*O[t,i]/Cf[t-1,i]，盯市/退出比=P[day,i]/ent_adj，r=比-1，
成本往返0.25/0.5/1%三档在卖出时按cap*=(1+r-cost)扣。
随机对照 mask:=elig 同门同可成交。区间净值2021-01-04..2026-11-30，
入场窗 t in [2021-01-04, 2026-11-30)（信号 s=t-1）；candidates.csv
信号日延到2026-12-07（次日2026-12-08开盘可成交性），净值区间外
selected_seed0=0（仅清单、不进净值模拟）。
无参数搜索。试验数：2 mask（策略/随机）x 30种子，3档成本并行记账。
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
log("TRIALS masks=2 seeds=30 costs=3_parallel seed_runs=180 param_search=0")
log("TASK 2374 COSTS_PCT 0.25% 0.5% 1% slots=8 hold_days=10 seeds=0-29 "
    "r20_pct>0.6 amt_raw_pct<=0.2 off60_pct<=0.2 elig_min=300 nhist>=120 "
    "raw_close>=3 open_gap_limit=9.5% one_word_tol=0.1% gate_ma=20 "
    "prefixes=600/601/603/605/000/001/002/003")

# ---------- features (1640写法) ----------
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)   # 跌停封死（卖出顺延判定）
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
P = np.cumprod(1+Rc, axis=0)  # 截尾累乘价，Rc为|R|>25%置0

# 大盘门与主板等权
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
eqw = np.cumprod(1+mret[s0:e0+1])

# ---------- 次日开盘可成交性（对每个信号日s，t=s+1） ----------
# open_gap[t] = O[t]/Cf[t-1]-1（t为入场日）
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
open_lu = np.isfinite(open_gap) & (open_gap >= 0.095)
def _close_to_o(X):
    return np.isfinite(X) & np.isfinite(O) & (O > 0) & (np.abs(X-O)/np.where(O > 0, O, np.nan) <= 0.001)
one_word = open_lu & _close_to_o(H) & _close_to_o(L) & _close_to_o(C)
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)

def cands_by_entry(mask_):
    """entry t -> 可成交候选idx（门 above[s]=above[t-1] 开才有）。"""
    cands = [None]*T
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run(cands_, K=8, Hd=10, nsim=30):
    nc = len(COSTS); curves = []; stats_l = []; trades0 = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K
        ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0; entries = []
        for t in range(s0, e0+1):
            # 1) 先开盘入场（当日收盘退出的槽仍占用，不参与当日入场）
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; entries.append(t)
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            # 2) 后收盘退出（到期且可卖，或期末强制）
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS)); ntr += 1
                    if k == 0:
                        trades0.append(dict(
                            entry_date=days[ent[j]], signal_date=days[ent[j]-1],
                            exit_date=days[t], code=syms[i], slot=j,
                            entry_open=float(O[ent[j], i]), exit_close=float(Cf[t, i]),
                            ent_adj=float(ent_adj[j]), exit_P=float(P[t, i]),
                            open_gap=float(open_gap[ent[j], i]),
                            gross_ret=float(r), net_ret_cost005=float(r-0.005),
                            hold_trading_days=int(t-ent[j]),
                            exit_delayed=int(t > exd[j]),
                            forced_end=int(t == e0 and t > exd[j] or (t == e0 and exd[j] > e0))))
                    hold[j] = -1
            # 3) 收盘盯市
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        curves.append(eq); stats_l.append(dict(ntr=ntr, entries=len(entries), entry_days=entries))
    return np.array(curves), stats_l, trades0

# ---------- 漏斗（净值区间入场窗，信号 s=t-1） ----------
sig = list(range(s0-1, e0-1))  # s for t in [s0, e0)
def funnel(name, mask_):
    elig_n = int(sum(elig[s].sum() for s in sig))
    cand_n = int(sum(mask_[s].sum() for s in sig))
    gate_days = int(sum(1 for s in sig if above[s]))
    gate_n = int(sum(mask_[s].sum() for s in sig if above[s]))
    trad_n = int(sum((mask_[s] & tradable_entry[s+1]).sum() for s in sig if above[s]))
    lu_n = int(sum((mask_[s] & open_lu[s+1]).sum() for s in sig if above[s]))
    ow_n = int(sum((mask_[s] & one_word[s+1]).sum() for s in sig if above[s]))
    nt_n = int(sum((mask_[s] & ~traded[s+1]).sum() for s in sig if above[s]))
    log(f"FUNNEL {name} signal_days={len(sig)} elig_stockdays={elig_n} "
        f"elig_per_day_med={np.median([elig[s].sum() for s in sig]):.0f} "
        f"cand_stockdays={cand_n} cand_per_day_med={np.median([mask_[s].sum() for s in sig]):.0f} "
        f"gate_open_days={gate_days}/{len(sig)} gate_cand_stockdays={gate_n} "
        f"tradable_stockdays={trad_n} open_limit_up={lu_n} one_word_limit_up={ow_n} "
        f"not_traded_nextday={nt_n}")
    return dict(elig=elig_n, cand=cand_n, gate_days=gate_days, gate_cand=gate_n,
                tradable=trad_n, open_lu=lu_n, one_word=ow_n, not_traded=nt_n)

f_strat = funnel("62cold_nextopen", mask)
f_rand = funnel("62rand_nextopen", elig)

sc, ss, trades0 = run(cands_by_entry(mask))
rc, rs, _ = run(cands_by_entry(elig))
log(f"SELECTED 62cold_nextopen entries_seed0={ss[0]['entries']} entries_med={np.median([x['entries'] for x in ss]):.0f} "
    f"trades_seed0={ss[0]['ntr']} trades_med={np.median([x['ntr'] for x in ss]):.0f} "
    f"trades_min={min(x['ntr'] for x in ss)} trades_max={max(x['ntr'] for x in ss)}")
log(f"SELECTED 62rand_nextopen entries_seed0={rs[0]['entries']} entries_med={np.median([x['entries'] for x in rs]):.0f} "
    f"trades_seed0={rs[0]['ntr']} trades_med={np.median([x['ntr'] for x in rs]):.0f}")
wk0 = sorted(set(pd.Series([days[t] for t in ss[0]['entry_days']]).str[:4] + "-" +
                 pd.Series(pd.to_datetime([days[t] for t in ss[0]['entry_days']])).dt.isocalendar().week.astype(str).str.zfill(2)))
log(f"SAMPLE seed0_trades={len(trades0)} seed0_entry_weeks={len(wk0)} "
    f"seed0_delayed_exits={sum(x['exit_delayed'] for x in trades0)} "
    f"seed0_forced_end={sum(x['forced_end'] for x in trades0)} "
    f"seed0_gross_ret_med={np.median([x['gross_ret'] for x in trades0]):.4f} "
    f"seed0_net005_ret_med={np.median([x['net_ret_cost005'] for x in trades0]):.4f} "
    f"seed0_win_net005={np.mean([x['net_ret_cost005'] > 0 for x in trades0]):.4f}")

# ---------- 统计 ----------
def wk_groups(dts):
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
def weekly_from(curves, dts):
    groups = wk_groups(dts); out = []
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    for k in range(len(curves)):
        out.append([ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups])
    return np.array(out), len(groups)
def seg_medians(cur05):
    dts = days[s0:e0+1]; segs = []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur05[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur05))
        segs.append(float(np.median(cur05[:, idx[-1]]/base)))
    yrs = []
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur05[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur05))
        yrs.append(float(np.median(cur05[:, idx[-1]]/base)))
    return segs, yrs

def report(name, curves, rand_curves=None):
    dts = days[s0:e0+1]
    we, nwk = weekly_from(eqw[None, :], dts); we = we[0]
    out = {"costs": {}}
    for ci, cost in enumerate(COSTS):
        cur = curves[:, :, ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        out["costs"][str(cost)] = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                                       p90=float(np.percentile(fin, 90)),
                                       mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()))
        extra = ""
        if ci == 1:
            w, _ = weekly_from(cur, dts)
            t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
            te = [stats.ttest_rel(w[k], we).statistic for k in range(len(cur))]
            extra = (f" wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} "
                     f"wk_t_vsEQW_p10={np.percentile(te,10):.3f} wk_t_vsEQW_p90={np.percentile(te,90):.3f}")
            out.update(t0_med=float(np.median(t0)), t_eqw_med=float(np.median(te)),
                       t_eqw_p10=float(np.percentile(te, 10)), t_eqw_p90=float(np.percentile(te, 90)),
                       nweeks=int(nwk), wk_mean_med=float(np.median(w.mean(1))))
            if rand_curves is not None:
                wr, _ = weekly_from(rand_curves[:, :, 1], dts)
                tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))]
                extra += (f" wk_t_vsRAND_med={np.median(tr):.3f} "
                          f"wk_t_vsRAND_p10={np.percentile(tr,10):.3f} wk_t_vsRAND_p90={np.percentile(tr,90):.3f}")
                out.update(t_rand_med=float(np.median(tr)), t_rand_p10=float(np.percentile(tr, 10)),
                           t_rand_p90=float(np.percentile(tr, 90)))
            extra += f" nweeks={nwk} wk_mean_med={np.median(w.mean(1)):.5f}"
            segs, yrs = seg_medians(cur); out["segs"] = segs; out["yrs"] = yrs
        log(f"{name} cost={cost} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
            f"p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}" + extra)
    log(f"SEG {name} 2021-23={out['segs'][0]:.4f} 2024-26={out['segs'][1]:.4f} "
        + " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(out['yrs'])))
    return out

strat = report("62cold_nextopen", sc, rand_curves=rc)
rand = report("62rand_nextopen", rc)
eqw_ext = np.concatenate([[1.0], eqw])
eqw_mdd = float((eqw_ext/np.maximum.accumulate(eqw_ext)-1).min())
log(f"EQW mainboard_equal_weight terminal={eqw[-1]:.4f} mdd={eqw_mdd:.4f}")
log(f"DIFF cost=0.005 strat_med_minus_eqw={strat['costs']['0.005']['med']-eqw[-1]:+.4f} "
    f"strat_med_minus_rand_med={strat['costs']['0.005']['med']-rand['costs']['0.005']['med']:+.4f} "
    f"strat_med_over_rand_med={strat['costs']['0.005']['med']/rand['costs']['0.005']['med']:.4f}")
log("ROLLING_OOS 未核实（见2378）")
log("NOTE canonical引擎修正版: gate=above[s], 先开盘入场后收盘退出, P截尾累乘价; "
    "next_open_entry_version != 62定稿收盘入场版; 财报过滤未进elig; 面板止2026-12-08; "
    "未做奇偶分半, 不称过线候选")

# ---------- CSV / JSON ----------
sel0 = set((x["entry_date"], x["code"]) for x in trades0)
rows = []
last_sig = T-2  # 2026-12-07, 次日2026-12-08
for s in range(s0-1, last_sig+1):
    t = s+1
    for i in np.where(mask[s])[0]:
        rows.append(dict(
            signal_date=days[s], entry_date=days[t], code=syms[i],
            gate_open=int(bool(above[s])),
            signal_raw_close=float(RAW[s, i]),
            open_gap=float(open_gap[t, i]) if np.isfinite(open_gap[t, i]) else np.nan,
            one_word_limit_up=int(bool(one_word[t, i])),
            open_limit_up=int(bool(open_lu[t, i])),
            tradable=int(bool(tradable_entry[t, i])),
            selected_seed0=int((days[t], syms[i]) in sel0),
            exit_date_planned=days[t+10] if t+10 < T else ""))
cand_df = pd.DataFrame(rows)
cand_df.to_csv(f"{HERE}/candidates.csv", index=False)
log(f"CANDIDATES_CSV rows={len(cand_df)} signal_range={cand_df.signal_date.min()}..{cand_df.signal_date.max()} "
    f"entry_range={cand_df.entry_date.min()}..{cand_df.entry_date.max()} "
    f"gate_open_rows={int(cand_df.gate_open.sum())} tradable_rows={int(cand_df.tradable.sum())} "
    f"open_limit_up_rows={int(cand_df.open_limit_up.sum())} one_word_rows={int(cand_df.one_word_limit_up.sum())} "
    f"selected_seed0_rows={int(cand_df.selected_seed0.sum())} "
    f"last_signal_rows={int((cand_df.signal_date == days[last_sig]).sum())} "
    f"last_signal_gate_open={int(cand_df[cand_df.signal_date == days[last_sig]].gate_open.sum())} "
    f"last_signal_tradable={int(cand_df[cand_df.signal_date == days[last_sig]].tradable.sum())}")

log(f"LAST_SIGNAL_CANDIDATES date={days[last_sig]} codes="
    + ",".join(cand_df[cand_df.signal_date == days[last_sig]].code))
cur05 = sc[:, :, 1]
nav_df = pd.DataFrame(dict(date=days[s0:e0+1],
                           strat_med=np.median(cur05, 0),
                           strat_p10=np.percentile(cur05, 10, axis=0),
                           strat_p90=np.percentile(cur05, 90, axis=0),
                           eqw=eqw))
nav_df.to_csv(f"{HERE}/daily_nav.csv", index=False)
log(f"DAILY_NAV_CSV rows={len(nav_df)} {nav_df.date.iloc[0]}..{nav_df.date.iloc[-1]} "
    f"strat_med_last={nav_df.strat_med.iloc[-1]:.4f} strat_p10_last={nav_df.strat_p10.iloc[-1]:.4f} "
    f"strat_p90_last={nav_df.strat_p90.iloc[-1]:.4f} eqw_last={nav_df.eqw.iloc[-1]:.4f}")

tr_df = pd.DataFrame(trades0).sort_values(["entry_date", "slot"])
tr_df.to_csv(f"{HERE}/trades_seed0.csv", index=False)
log(f"TRADES_SEED0_CSV rows={len(tr_df)} entry_range={tr_df.entry_date.min()}..{tr_df.entry_date.max()} "
    f"exit_range={tr_df.exit_date.min()}..{tr_df.exit_date.max()}")

results = dict(
    panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
               nav_start=days[s0], nav_end=days[e0]),
    trials="2 masks x 30 seeds, 3 costs parallel, no param search",
    engine="canonical: gate above[s]=above[t-1]; entry-at-open before exit-at-close "
           "(exit-day slot cannot enter that morning); P=cumprod(1+Rc), "
           "ent_adj=P[t-1]*O[t]/Cf[t-1], ratio=P[day]/ent_adj; 8 fixed slots 1/8; "
           "tradable-filter then rng((seed,t)) shuffle code-order candidates",
    funnel_strat=f_strat, funnel_rand=f_rand,
    selected=dict(entries_seed0=int(ss[0]["entries"]),
                  entries_med=float(np.median([x["entries"] for x in ss])),
                  trades_seed0=int(ss[0]["ntr"]),
                  trades_med=float(np.median([x["ntr"] for x in ss])),
                  seed0_entry_weeks=len(wk0)),
    strat=strat, rand=rand,
    eqw=dict(terminal=float(eqw[-1]), mdd=eqw_mdd),
    candidates_csv=dict(rows=int(len(cand_df)),
                        signal_min=str(cand_df.signal_date.min()),
                        signal_max=str(cand_df.signal_date.max()),
                        tradable_rows=int(cand_df.tradable.sum()),
                        one_word_rows=int(cand_df.one_word_limit_up.sum()),
                        selected_seed0_rows=int(cand_df.selected_seed0.sum())),
    rolling_oos="未核实（见2378）",
)
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json {HERE}/candidates.csv "
      f"{HERE}/daily_nav.csv {HERE}/trades_seed0.csv")
