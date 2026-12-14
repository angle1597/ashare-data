#!/usr/bin/env python3
"""2467 冷门候选amt_raw绝对金额五档: 单笔与只取各档终值(全/奇/偶), 只诊断容量不选档.
复用2394冷门引擎(经2452同口径): elig内 r20分位>0.6 且 amt_raw分位<=0.2 且 off60分位<=0.2,
8槽各1/8持10日, 信号s收盘->t=s+1开盘入场, 大盘门above[s](全主板等权>20日均线),
候选先过滤次日开盘可成交再rng((seed,t))抽, 30种子, 截尾累乘价P, 成本卖出cap*=(1+r-cost).
基线assert @0.5%: 全2.8759/奇1.8033/偶2.2007 (4位小数).
绝对五档事前写定(圆整亿界, 不扫边界, 与2458分位档对照): amt_yi=amt_raw/1e6亿元
(amt_raw=20日均AMTBS/100, 元=amt_raw*100); abs1 amt_yi<0.10 / abs2 [0.10,0.20) /
abs3 [0.20,0.30) / abs4 [0.30,0.50) / abs5 >=0.50; 在基线候选内分档, 五档和=基线assert.
容量代理事前写定: 门开可成交事件amt_yi中位/p10/p90; 总资金10万/100万/1000万(槽=总/8)
对amt中位参与率; 100万/1000万下事件参与率>1%/>5%占比; 5%参与上限隐含总容量
=8*0.05*amt(中位与p10两口径). 参与率以20日均额为分母, 非当日可成交量, 只作量级诊断.
每档两读数: (a)单笔净收益=该档全部"门开且次日可成交"候选事件逐笔假设计价(t开盘入,
t+10收盘出, 跌停封死/停牌顺延, 期末e0强制截尾同引擎), net=r-cost, 报n/均值/中位/胜率/p10/p90/sd/朴素t
(事件重叠且同日多票, t未处理依赖, 只作诊断量级); (b)只取该档候选跑同8槽30种子终值(三档成本/两段/逐年/
周t vs等权/随机), 与基线差. 注意(b)受该档候选密度/满槽率混杂(笔数中位同报), (a)不受槽位混杂但含重叠.
梯度判读事前写定: 以0.5%单笔均值与只取终值中位两序列各算Spearman(档序1..5 vs 值)与相邻步同向数;
只描述单调/非单调形态, 不选档、不改amt<=0.2规则、不报新过线、不判五线.
试验数: 6变体(基线+5档)x3宇宙x30种子(3档并行) + 随机elig 3宇宙x30种子 + 单笔事件6变体x3宇宙; 参数搜索=0.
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
valid = np.isfinite(C) & ~bad
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
UNIV = [("full", None), ("odd", 1), ("even", 0)]
VARIANTS = ["baseline", "abs1", "abs2", "abs3", "abs4", "abs5"]
BANDS = [(0.0,0.10),(0.10,0.20),(0.20,0.30),(0.30,0.50),(0.50,float("inf"))]  # amt_yi亿元, [lo,hi)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log(f"PARITY odd={int((parity==1).sum())} even={int((parity==0).sum())}")
log("TRIALS 6variants(baseline+5amt_abs_bands)x3univx30seeds(3costs_parallel) + rand_elig 3univx30seeds + single_trade_events 6variantsx3univ + capacity_proxy 6variantsx3univ param_search=0 band_boundary_scan=0 band_selection=0")
log("NOTE 只诊断amt_raw绝对金额容量; 不选档不改amt<=0.2规则; 不报新过线不判五线; 正式过线=0不变")
log("BANDS abs1=amt_yi<0.10 abs2=[0.10,0.20) abs3=[0.20,0.30) abs4=[0.30,0.50) abs5>=0.50 amt_yi=amt_raw/1e6亿元 within_baseline_candidate")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

def eqw_curve(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    mr = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    return mr, np.cumprod(1+mr[s0:e0+1])
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
EQW = {}
for uname, par in UNIV:
    mr, ec = eqw_curve(par)
    ext = np.concatenate([[1.0], ec])
    ey = {}
    for y in range(2021, 2027):
        idx = [i for i in range(s0, e0+1) if yrs[i] == y]
        ey[y] = float(np.prod(1+mr[idx[0]:idx[-1]+1]))
    EQW[uname] = dict(curve=ec, terminal=float(ec[-1]),
                      mdd=float((ext/np.maximum.accumulate(ext)-1).min()), years=ey)
    log(f"EQW {uname} terminal={ec[-1]:.4f} mdd={EQW[uname]['mdd']:.4f} years=" +
        " ".join(f"{y}={ey[y]:.4f}" for y in ey))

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
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_cold(cands_, K=8, Hd=10, nsim=30):
    nc = len(COSTS); curves = []; stats_l = []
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
        curves.append(eq); stats_l.append(dict(ntr=ntr))
    return np.array(curves), stats_l

dts = days[s0:e0+1]
def wk_groups():
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
GROUPS = wk_groups()
def weekly(curves):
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

def summarize(name, uname, curves, rcurves):
    out = {"costs": {}}
    w_eqw = weekly(EQW[uname]["curve"][None, :])[0]
    for ci, cost in enumerate(COSTS):
        cur = curves[:, :, ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly(cur)
        t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
        te = [stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(cur))]
        segs, yrs_out = seg_year_curve(cur)
        rcur = rcurves[:, :, ci]; rfin = rcur[:, -1]; wr = weekly(rcur)
        tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))]
        rec = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                   p90=float(np.percentile(fin, 90)),
                   mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                   segs=segs, yrs=yrs_out,
                   wk_t_vs0_med=float(np.median(t0)),
                   wk_t_vsEQW_med=float(np.median(te)),
                   wk_t_vsEQW_p10=float(np.percentile(te, 10)),
                   wk_t_vsEQW_p90=float(np.percentile(te, 90)),
                   eqw_terminal=EQW[uname]["terminal"],
                   diff_vs_eqw=float(np.median(fin)-EQW[uname]["terminal"]),
                   ratio_vs_eqw=float(np.median(fin)/EQW[uname]["terminal"]),
                   rand_med=float(np.median(rfin)),
                   rand_p10=float(np.percentile(rfin, 10)),
                   rand_p90=float(np.percentile(rfin, 90)),
                   rand_inc=float(np.median(fin)-np.median(rfin)),
                   wk_t_vsRAND_med=float(np.median(tr)))
        out["costs"][str(cost)] = rec
        log(f"{name} {uname} cost={cost} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"wk_t_vsEQW_p10={rec['wk_t_vsEQW_p10']:.3f} wk_t_vsEQW_p90={rec['wk_t_vsEQW_p90']:.3f} "
            f"eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} "
            f"rand_med={rec['rand_med']:.4f} rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f} "
            f"rand_inc={rec['rand_inc']:+.4f} wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f}")
    return out

def single_trades(mask_, pa_):
    """全部门开且次日可成交候选事件逐笔: t开盘入, t+10收盘出顺延, 期末e0强制. 返回逐成本统计."""
    rs=[]; pcts=[]; amts=[]; n_trunc=0
    for s_ in sig_days_global:
        if not above[s_]: continue
        t=s_+1
        idx=np.where(mask_[s_] & tradable_entry[t])[0]
        for i in idx:
            x=t+10
            while x<e0 and not (traded[x,i] and not dnS[x,i]): x+=1
            if x>e0: x=e0; n_trunc+=1
            ent=P[t-1,i]*O[t,i]/Cf[t-1,i]
            rs.append(P[x,i]/ent-1); pcts.append(pa_[s_,i]); amts.append(amt_raw[s_,i]/1e6)
    rs=np.array(rs); pcts=np.array(pcts); amts=np.array(amts)
    cap={}
    if len(amts):
        med=float(np.median(amts)); p10=float(np.percentile(amts,10)); p90=float(np.percentile(amts,90))
        cap=dict(amt_yi_med=med,amt_yi_p10=p10,amt_yi_p90=p90,amt_yi_mean=float(amts.mean()))
        for tot in (100000,1000000,10000000):
            slot=tot/8; part=slot/(amts*1e8)
            cap[f"part_med_tot{tot}"]=float(slot/(med*1e8))
            cap[f"share_part_gt1pct_tot{tot}"]=float((part>0.01).mean())
            cap[f"share_part_gt5pct_tot{tot}"]=float((part>0.05).mean())
        cap["implied_total_cap_5pct_med_yuan"]=float(8*0.05*med*1e8)
        cap["implied_total_cap_5pct_p10_yuan"]=float(8*0.05*p10*1e8)
        cap["implied_total_cap_1pct_med_yuan"]=float(8*0.01*med*1e8)
    out={"n_events":int(len(rs)),"n_trunc_end":int(n_trunc),
        "amt_pct_med":float(np.median(pcts)) if len(pcts) else None,"capacity":cap,"costs":{}}
    for cost in COSTS:
        net=rs-cost
        out["costs"][str(cost)]=dict(mean=float(net.mean()),med=float(np.median(net)),
            win=float((net>0).mean()),p10=float(np.percentile(net,10)),p90=float(np.percentile(net,90)),
            sd=float(net.std(ddof=1)),t_naive=float(stats.ttest_1samp(net,0).statistic))
    return out

results = dict(task="2467 冷门候选amt_raw绝对金额五档 单笔与只取各档终值 全/奇/偶 只诊断容量不选档",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0],
                          odd=int((parity == 1).sum()), even=int((parity == 0).sum())),
               costs=list(COSTS), nweeks=len(GROUPS),
               trials="6variants(baseline+5amt_abs_bands) x3univ x30seeds 3costs parallel + rand 3univ x30seeds + single-trade events 6x3 + capacity proxy 6x3; no param search; no band scan; no band selection",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"],
                            years={str(y): EQW[u]["years"][y] for y in EQW[u]["years"]})
                    for u, _ in UNIV},
               rolling_oos="未核实（本项未做滚动样本外）",
               variants={})
sig_days = list(range(s0-1, e0-1))
sig_days_global = sig_days
gate_open = int(sum(1 for s in sig_days if above[s]))
EXPECT = {"full": 2.8759, "odd": 1.8033, "even": 2.2007}

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    pr, pa, po = pct_within(r20, elig), pct_within(amt_raw, elig), pct_within(off60, elig)
    cond = {"r20": pr > 0.6, "amt": pa <= 0.2, "off60": po <= 0.2}
    masks = {"baseline": elig & cond["r20"] & cond["amt"] & cond["off60"]}
    amt_yi = amt_raw/1e6
    for bi,(lo,hi) in enumerate(BANDS,1):
        masks[f"abs{bi}"] = masks["baseline"] & (amt_yi>=lo) & (amt_yi<hi)
    _sum=sum(int(sum(masks[f"abs{bi}"][s].sum() for s in sig_days)) for bi in range(1,6))
    _base=int(sum(masks["baseline"][s].sum() for s in sig_days))
    log(f"ABS_SUM_ASSERT {uname} sum_abs={_sum} baseline={_base}")
    assert _sum==_base, f"abs bands sum mismatch {uname} {_sum} vs {_base}"
    rcurves, rst = run_cold(cands_by_entry(elig))
    for vname in VARIANTS:
        mask = masks[vname]
        cand_sd = int(sum(mask[s].sum() for s in sig_days))
        trad_sd = int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))
        log(f"FUNNEL {vname} {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
            f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} cand_stockdays={cand_sd} "
            f"cand_per_signalday={cand_sd/len(sig_days):.2f} gate_open_days={gate_open}/{len(sig_days)} "
            f"tradable_stockdays={trad_sd} rand_tradable_stockdays={int(sum((elig[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
        curves, st = run_cold(cands_by_entry(mask))
        log(f"SELECTED {vname} {uname} trades_med={np.median([x['ntr'] for x in st]):.0f} "
            f"trades_range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
            f"rand_trades_med={np.median([x['ntr'] for x in rst]):.0f}")
        res = summarize(vname, uname, curves, rcurves)
        res.update(trades_med=float(np.median([x["ntr"] for x in st])),
                   trades_min=int(min(x["ntr"] for x in st)), trades_max=int(max(x["ntr"] for x in st)),
                   rand_trades_med=float(np.median([x["ntr"] for x in rst])),
                   cand_stockdays=cand_sd, tradable_stockdays=trad_sd,
                   elig_stockdays=int(sum(elig[s].sum() for s in sig_days)))
        sg = single_trades(mask, pa); res["single"] = sg
        for cost in COSTS:
            c = sg["costs"][str(cost)]
            log(f"SINGLE {vname} {uname} cost={cost} n_events={sg['n_events']} n_trunc_end={sg['n_trunc_end']} "
                f"amt_pct_med={sg['amt_pct_med']:.4f} mean_net={c['mean']:+.4f} med_net={c['med']:+.4f} "
                f"win={c['win']:.4f} p10={c['p10']:+.4f} p90={c['p90']:+.4f} sd={c['sd']:.4f} t_naive={c['t_naive']:.3f}")
        cp=sg["capacity"]
        if cp:
            log(f"CAPACITY {vname} {uname} amt_yi_med={cp['amt_yi_med']:.4f} amt_yi_p10={cp['amt_yi_p10']:.4f} amt_yi_p90={cp['amt_yi_p90']:.4f} amt_yi_mean={cp['amt_yi_mean']:.4f} "
                f"part_med_tot100k={cp['part_med_tot100000']:.6f} part_med_tot1m={cp['part_med_tot1000000']:.6f} part_med_tot10m={cp['part_med_tot10000000']:.6f} "
                f"share_gt1pct_tot1m={cp['share_part_gt1pct_tot1000000']:.4f} share_gt5pct_tot1m={cp['share_part_gt5pct_tot1000000']:.4f} "
                f"share_gt1pct_tot10m={cp['share_part_gt1pct_tot10000000']:.4f} share_gt5pct_tot10m={cp['share_part_gt5pct_tot10000000']:.4f} "
                f"implied_cap5pct_med_wan={cp['implied_total_cap_5pct_med_yuan']/1e4:.1f} implied_cap5pct_p10_wan={cp['implied_total_cap_5pct_p10_yuan']/1e4:.1f} implied_cap1pct_med_wan={cp['implied_total_cap_1pct_med_yuan']/1e4:.1f}")
        results["variants"].setdefault(vname, {})[uname] = res
        if vname == "baseline":
            med05 = res["costs"]["0.005"]["med"]
            log(f"BASELINE_ASSERT {uname} med05={med05:.4f} expect={EXPECT[uname]:.4f}")
            assert round(med05, 4) == EXPECT[uname], f"baseline mismatch {uname} {med05}"

# 与基线差 (各档-基线; 只取终值受候选密度/满槽率混杂, 非纯档位alpha)
for vname in VARIANTS[1:]:
    for uname, _ in UNIV:
        for cost in COSTS:
            a = results["variants"][vname][uname]["costs"][str(cost)]
            b = results["variants"]["baseline"][uname]["costs"][str(cost)]
            log(f"DELTA {vname}-baseline {uname} cost={cost} d_med={a['med']-b['med']:+.4f} "
                f"ratio_med={a['med']/b['med']:.4f} d_p10={a['p10']-b['p10']:+.4f} d_p90={a['p90']-b['p90']:+.4f} "
                f"d_seg21-23={a['segs'][0]-b['segs'][0]:+.4f} d_seg24-26={a['segs'][1]-b['segs'][1]:+.4f} "
                f"d_wk_t_vsEQW={a['wk_t_vsEQW_med']-b['wk_t_vsEQW_med']:+.3f} d_mdd_med={a['mdd_med']-b['mdd_med']:+.4f}")
        ca = results["variants"][vname][uname]; cb = results["variants"]["baseline"][uname]
        log(f"DELTA_CAND {vname}-baseline {uname} cand_stockdays {cb['cand_stockdays']}->{ca['cand_stockdays']} "
            f"x{ca['cand_stockdays']/cb['cand_stockdays']:.2f} trades_med {cb['trades_med']:.0f}->{ca['trades_med']:.0f}")

# 梯度形态 (0.5%: 单笔均值序列 + 只取终值中位序列, 档序1..5)
for uname,_ in UNIV:
    sm=[results["variants"][f"abs{bi}"][uname]["single"]["costs"]["0.005"]["mean"] for bi in range(1,6)]
    smean_med=[results["variants"][f"abs{bi}"][uname]["single"]["costs"]["0.005"]["med"] for bi in range(1,6)]
    tm=[results["variants"][f"abs{bi}"][uname]["costs"]["0.005"]["med"] for bi in range(1,6)]
    tr=[results["variants"][f"abs{bi}"][uname]["trades_med"] for bi in range(1,6)]
    def grad_stats(v):
        rho=float(stats.spearmanr([1,2,3,4,5],v).statistic)
        steps=[v[i+1]-v[i] for i in range(4)]
        return rho, steps
    rho_s,steps_s=grad_stats(sm); rho_t,steps_t=grad_stats(tm)
    log(f"GRADIENT {uname} cost=0.005 single_mean_net=" + ",".join(f"{x:+.4f}" for x in sm) +
        f" spearman_rho={rho_s:+.3f} steps=" + ",".join(f"{x:+.4f}" for x in steps_s) +
        f" n_steps_down={sum(1 for x in steps_s if x<0)}/4 n_steps_up={sum(1 for x in steps_s if x>0)}/4")
    log(f"GRADIENT {uname} cost=0.005 single_med_net=" + ",".join(f"{x:+.4f}" for x in smean_med))
    log(f"GRADIENT {uname} cost=0.005 only_band_term_med=" + ",".join(f"{x:.4f}" for x in tm) +
        f" spearman_rho={rho_t:+.3f} steps=" + ",".join(f"{x:+.4f}" for x in steps_t) +
        f" n_steps_down={sum(1 for x in steps_t if x<0)}/4 n_steps_up={sum(1 for x in steps_t if x>0)}/4" +
        " trades_med=" + ",".join(f"{x:.0f}" for x in tr))
    results.setdefault("gradient",{})[uname]=dict(single_mean_net_005=sm,single_med_net_005=smean_med,
        only_band_term_med_005=tm,trades_med=tr,spearman_single_mean=rho_s,spearman_term=rho_t,
        steps_single_mean=steps_s,steps_term=steps_t)
log(f"EQW_REF full_terminal={EQW['full']['terminal']:.4f} nweeks={len(GROUPS)} cost=none")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
