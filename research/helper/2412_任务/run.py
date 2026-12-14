#!/usr/bin/env python3
"""2412 冷门候选门开日聚集: 门开817日时间聚集与候选入场周集中度,
周收益自相关与有效独立周数估计, 校正周t乐观程度。

冻结口径复用2394/2396/2401/2404-2408 canonical冷门62八槽引擎原样
(勿改): cache_full5_v2+bs_aligned_v2 sha256断言; 主板前缀, 含退市(面板内),
逐日真实isST剔除; 信号日s elig: traded/nhist>=120/bad60==0/r20/off60有限/
raw>=3/amt_raw>0; 候选 elig内 r20分位>0.6 且 amt_raw分位<=0.2 且
off60分位<=0.2; 大盘门 above[s]=主板等权水平>20日均线才开新仓;
t=s+1开盘入场(可成交 traded/O有限>0/开盘涨幅<9.5%, 先过滤再rng((seed,t))抽);
8槽固定分区各1/8不重复持有, 每日先入场后退出; 持10日t+10收盘卖,
跌停封死/停牌顺延, 期末盯市; 截尾累乘价P; 成本0.25/0.5/1%三档并行;
净值2021-01-04..2026-11-30, 入场窗t in [s0,e0), 信号s=t-1共1430日。
验收: 门开817/1430先核(不符如实报, 本脚本assert并打印); 0.5%终值中位
2.8759复现2396; 漏斗elig3913351/cand8289/gate_cand5773/tradable5744。

预注册分析(跑前写死, 不挑lag救活, 参数搜索=0):
(1) 门聚集: 信号日门开指示g[s]的开/关游程(spell)数与长度分布/均值/中位/
    最大/>=10,20日占比; 转移数与条件概率P(开|昨开),P(开|昨关);
    与同边际p的iid Bernoulli对照: 期望游程数/期望转移数/期望平均开游程,
    Wald-Wolfowitz游程检验z; g的lag1-4日自相关(全报)。
    逐年门开天数/占比。周层面: 每ISO周(冻结周分组, 同2396)门开信号日数分布。
(2) 候选入场周集中度: 门开可成交候选股.日(5744)按入场日t所在周汇总,
    及入选笔数(30种子pooled/30=平均每种子, 明标种子重叠)按入场周汇总;
    各报: 有量周数/302, top1/5/10/20周份额, HHI=sum(share^2),
    有效周数=1/HHI, 与均匀分布HHI=1/302对照, Gini(302周含零周),
    零周数。候选日层面另报单日最大/ top10日份额。
(3) 周收益自相关与有效独立周数: 策略周收益(冻结周分组302周, 三档成本,
    30种子逐种子算再取中位/p10/p90)与超额周收益(策略-等权, 策略-随机同种子)
    的lag1-4自相关rho_k(全报, 主判0.5%); Newey-West Bartlett核
    L=4事前定死(另全报L=1..4敏感性, 不选最优): 长程方差比
    VR=1+2*sum_{k=1..L}(1-k/(L+1))*rho_k, 有效独立周数Neff=302/VR,
    NW t = 朴素t/sqrt(VR)(等价mean/(sqrt(LRV/N))); 朴素周t同2396口径。
    VR<=0时Neff记未定义(不截断救活)。Ljung-Box Q(4)逐种子中位附报。
    判读事前: VR>1.25或Neff<0.8*302视为周t明显乐观; VR in [0.8,1.25]
    视为校正幅度有限; VR<0.8视为朴素t反而保守。只标注, 不升级/撤销候选,
    不称过线(2394奇偶分半结论不变, 本项未重跑分半)。
纸面回测, 不动真钱、不下单。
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
log("TRIALS 1cell x30seeds x3costs_parallel + rand30seeds; lags1-4_all_reported NW_L=4_preregistered "
    "param_search=0 threshold_scan=0 lag_picking=0")
log("NOTE 只标注聚集/自相关校正; 不升级/撤销2394候选; 不称过线; 正式过线=0")

# ---------- features + 候选 + 门 (2396原样) ----------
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

sig = list(range(s0-1, e0-1))          # 1430 signal days s, entry t=s+1 in [s0,e0)
g = np.array([bool(above[s]) for s in sig])
gate_open = int(g.sum())
log(f"GATE_CHECK gate_open_signal_days={gate_open}/{len(sig)} expected_817/1430 match={gate_open==817 and len(sig)==1430}")
assert gate_open == 817 and len(sig) == 1430, "gate 817 mismatch - report honestly STOP"
elig_n = int(sum(elig[s].sum() for s in sig)); cand_n = int(sum(mask[s].sum() for s in sig))
gate_cand = int(sum(mask[s].sum() for s in sig if above[s]))
trad_n = int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig if above[s]))
log(f"FUNNEL signal_days={len(sig)} elig={elig_n} cand={cand_n} gate_open={gate_open} "
    f"gate_closed={len(sig)-gate_open} gate_cand={gate_cand} gate_tradable={trad_n}")
assert (elig_n, cand_n, gate_cand, trad_n) == (3913351, 8289, 5773, 5744)

def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

# ---------- 引擎 (2396原样, 记录入场日) ----------
def run(cands_, K=8, Hd=10, nsim=30):
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K
        ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0; entries = []
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd; entries.append(t)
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
        curves.append(eq); stats_l.append(dict(ntr=ntr, entries=entries))
    return np.array(curves), stats_l

sc, ss_ = run(cands_by_entry(mask))
rc, rs = run(cands_by_entry(elig))
log(f"SELECTED entries_med={np.median([len(x['entries']) for x in ss_]):.0f} "
    f"range={min(len(x['entries']) for x in ss_)}..{max(len(x['entries']) for x in ss_)} "
    f"rand_entries_med={np.median([len(x['entries']) for x in rs]):.0f}")

# ---------- 周分组 (冻结) + P2 ----------
dts = days[s0:e0+1]
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values()); NWK = len(GROUPS)
wk_of_day = {}
for wi, idx in enumerate(GROUPS):
    for j in idx: wk_of_day[s0+j] = wi
def weekly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
def seg_medians(cur):
    segs, yrs = [], []
    for y0, y1 in [(2021,2023),(2024,2026)]:
        idx = [i for i,x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        idx = [i for i,x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs.append(float(np.median(cur[:, idx[-1]]/base)))
    return segs, yrs
we = weekly(eqw[None, :])[0]
summary = {}; WSTRAT = {}; WRAND = {}
for ci, cost in enumerate(COSTS):
    cur = sc[:, :, ci]; fin = cur[:, -1]
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    segs, yrs = seg_medians(cur)
    w = weekly(cur); wr = weekly(rc[:, :, ci]); WSTRAT[cost] = w; WRAND[cost] = wr
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(30)]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(30)]
    tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(30)]
    rand_fin = rc[:, -1, ci]
    summary[str(cost)] = dict(med=float(np.median(fin)), p10=float(np.percentile(fin,10)),
        p90=float(np.percentile(fin,90)), mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
        segs=segs, yrs=yrs, wk_t0=float(np.median(t0)), wk_te=float(np.median(te)),
        wk_tr=float(np.median(tr)), rand_med=float(np.median(rand_fin)),
        rand_p10=float(np.percentile(rand_fin,10)), rand_p90=float(np.percentile(rand_fin,90)))
    log(f"COLD62 cost={cost} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} "
        f"p90={np.percentile(fin,90):.4f} mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} "
        f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
        f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i,y in enumerate(yrs)) +
        f" wk_t_vs0_med={np.median(t0):.3f} wk_t_vsEQW_med={np.median(te):.3f} "
        f"rand_med={np.median(rand_fin):.4f} rand_p10={np.percentile(rand_fin,10):.4f} "
        f"rand_p90={np.percentile(rand_fin,90):.4f} wk_t_vsRAND_med={np.median(tr):.3f} nweeks={NWK}")
assert round(summary["0.005"]["med"], 4) == 2.8759
log("ACCEPTANCE med_0.5pct=2.8759 reproduced OK")
eqw_yrs = []
for y in range(2021, 2027):
    idx = [i for i,x in enumerate(dts) if int(x[:4]) == y]
    base = eqw[idx[0]-1] if idx[0] > 0 else 1.0
    eqw_yrs.append(float(eqw[idx[-1]]/base))
log(f"EQW terminal={eqw[-1]:.4f} yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i,y in enumerate(eqw_yrs)) +
    f" nweeks={NWK}")

# ---------- (1) 门聚集 ----------
def spells(arr, val):
    out, cur = [], 0
    for x in arr:
        if x == val: cur += 1
        elif cur: out.append(cur); cur = 0
    if cur: out.append(cur)
    return np.array(out, float)
sp_o, sp_c = spells(g, True), spells(g, False)
p = g.mean(); n = len(g); n1, n0 = int(g.sum()), int((~g).sum())
trans = int((g[1:] != g[:-1]).sum())
p_open_given_open = float((g[1:] & g[:-1]).sum()/g[:-1].sum())
p_open_given_closed = float((g[1:] & ~g[:-1]).sum()/(~g[:-1]).sum())
# Wald-Wolfowitz runs test
runs_n = len(sp_o)+len(sp_c)
mu_r = 2*n1*n0/n + 1
var_r = (2*n1*n0*(2*n1*n0-n))/(n**2*(n-1))
z_runs = (runs_n-mu_r)/np.sqrt(var_r)
def acf(x, lags=4):
    x = np.asarray(x, float); xc = x-x.mean(); den = (xc**2).sum()
    return [float((xc[k:]*xc[:-k]).sum()/den) for k in range(1, lags+1)]
g_acf = acf(g.astype(float))
gate = dict(p=float(p), open_days=n1, closed_days=n0, transitions=trans,
    p_open_given_open=p_open_given_open, p_open_given_closed=p_open_given_closed,
    open_spells=len(sp_o), closed_spells=len(sp_c),
    open_spell_mean=float(sp_o.mean()), open_spell_med=float(np.median(sp_o)),
    open_spell_max=int(sp_o.max()), closed_spell_mean=float(sp_c.mean()),
    closed_spell_med=float(np.median(sp_c)), closed_spell_max=int(sp_c.max()),
    open_days_in_spells_ge10=int(sp_o[sp_o>=10].sum()), open_days_in_spells_ge20=int(sp_o[sp_o>=20].sum()),
    closed_days_in_spells_ge10=int(sp_c[sp_c>=10].sum()), closed_days_in_spells_ge20=int(sp_c[sp_c>=20].sum()),
    iid_expected_transitions=float((n-1)*2*p*(1-p)), iid_expected_open_spell=float(1/(1-p)),
    iid_expected_closed_spell=float(1/p), runs=runs_n, runs_expected=float(mu_r), runs_z=float(z_runs),
    gate_acf_lag1_4=g_acf)
log(f"GATE p_open={p:.4f} open={n1} closed={n0} transitions={trans} "
    f"iid_expected_transitions={gate['iid_expected_transitions']:.1f} "
    f"P(open|open)={p_open_given_open:.4f} P(open|closed)={p_open_given_closed:.4f}")
log(f"GATE_SPELLS open_spells={len(sp_o)} mean={sp_o.mean():.2f} med={np.median(sp_o):.0f} max={int(sp_o.max())} "
    f"iid_mean={1/(1-p):.2f} days_in_ge10={gate['open_days_in_spells_ge10']}({gate['open_days_in_spells_ge10']/n1:.4f}) "
    f"days_in_ge20={gate['open_days_in_spells_ge20']}({gate['open_days_in_spells_ge20']/n1:.4f})")
log(f"GATE_SPELLS closed_spells={len(sp_c)} mean={sp_c.mean():.2f} med={np.median(sp_c):.0f} max={int(sp_c.max())} "
    f"iid_mean={1/p:.2f} days_in_ge10={gate['closed_days_in_spells_ge10']}({gate['closed_days_in_spells_ge10']/n0:.4f}) "
    f"days_in_ge20={gate['closed_days_in_spells_ge20']}({gate['closed_days_in_spells_ge20']/n0:.4f})")
log(f"GATE_RUNS runs={runs_n} expected_iid={mu_r:.1f} z={z_runs:.3f} gate_acf_lag1_4=" +
    ",".join(f"{x:+.4f}" for x in g_acf))
# longest spells with dates
def spell_list(arr, val):
    out, start = [], None
    for i, x in enumerate(arr):
        if x == val and start is None: start = i
        if x != val and start is not None: out.append((i-start, start)); start = None
    if start is not None: out.append((len(arr)-start, start))
    return sorted(out, reverse=True)
for lab, val in (("open", True), ("closed", False)):
    top = spell_list(g, val)[:5]
    log(f"GATE_TOP_{lab}_spells " + " ".join(
        f"{ln}d:{days[sig[st]]}..{days[sig[st+ln-1]]}" for ln, st in top))
gate_by_year = {}
for y in range(2021, 2027):
    idx = [i for i,s in enumerate(sig) if int(days[s+1][:4]) == y]  # entry-year attribution
    gate_by_year[y] = dict(signal_days=len(idx), gate_open=int(g[idx].sum()),
                           share=float(g[idx].mean()))
    log(f"GATE_YEAR entry_year={y} signal_days={len(idx)} gate_open={int(g[idx].sum())} share={g[idx].mean():.4f}")
# gate-open signal days per entry week
gate_wk = np.zeros(NWK)
for i, s in enumerate(sig):
    if g[i]: gate_wk[wk_of_day[s+1]] += 1
log(f"GATE_WEEK weeks={NWK} weeks_with_gate={int((gate_wk>0).sum())} zero_gate_weeks={int((gate_wk==0).sum())} "
    f"gate_days_per_week_mean={gate_wk.mean():.3f} med={np.median(gate_wk):.0f} max={int(gate_wk.max())} "
    f"weeks_full5plus={int((gate_wk>=5).sum())} dist=" +
    ",".join(f"{k}:{int((gate_wk==k).sum())}" for k in range(0, int(gate_wk.max())+1)))

# ---------- (2) 入场周集中度 ----------
def concentration(counts, label):
    counts = np.asarray(counts, float); tot = counts.sum(); sh = counts/tot
    srt = np.sort(sh)[::-1]; hhi = float((sh**2).sum())
    xs = np.sort(counts); nn = len(xs)
    gini = float((2*np.arange(1, nn+1)@xs)/(nn*xs.sum()) - (nn+1)/nn) if xs.sum() > 0 else float("nan")
    rec = dict(total=float(tot), weeks_with=int((counts>0).sum()), zero_weeks=int((counts==0).sum()),
        top1=float(srt[:1].sum()), top5=float(srt[:5].sum()), top10=float(srt[:10].sum()),
        top20=float(srt[:20].sum()), hhi=hhi, eff_weeks=float(1/hhi),
        hhi_uniform=float(1/NWK), gini=gini, max_week=float(counts.max()),
        mean_per_week=float(counts.mean()), med_per_week=float(np.median(counts)))
    log(f"CONC {label} total={tot:.1f} weeks_with={rec['weeks_with']}/{NWK} zero={rec['zero_weeks']} "
        f"top1={rec['top1']:.4f} top5={rec['top5']:.4f} top10={rec['top10']:.4f} top20={rec['top20']:.4f} "
        f"HHI={hhi:.5f} eff_weeks={1/hhi:.1f} HHI_uniform={1/NWK:.5f} gini={gini:.4f} "
        f"max_week={counts.max():.1f} mean_wk={counts.mean():.3f} med_wk={np.median(counts):.3f}")
    return rec
cand_day = np.array([int((mask[s] & tradable_entry[s+1]).sum()) if above[s] else 0 for s in sig], float)
cand_wk = np.zeros(NWK)
for i, s in enumerate(sig): cand_wk[wk_of_day[s+1]] += cand_day[i]
conc_cand = concentration(cand_wk, "gate_tradable_candidates_by_entry_week")
srt_day = np.sort(cand_day)[::-1]
log(f"CONC candidate_by_day total={cand_day.sum():.0f} days_with={int((cand_day>0).sum())} "
    f"max_day={int(cand_day.max())} top1day_share={srt_day[0]/cand_day.sum():.4f} "
    f"top10day_share={srt_day[:10].sum()/cand_day.sum():.4f} top20day_share={srt_day[:20].sum()/cand_day.sum():.4f}")
sel_wk = np.zeros(NWK)
for x in ss_:
    for t in x["entries"]: sel_wk[wk_of_day[t]] += 1
sel_wk_avg = sel_wk/30.0
conc_sel = concentration(sel_wk_avg, "selected_entries_avg_per_seed_by_entry_week")
conc_gate = concentration(gate_wk, "gate_open_days_by_entry_week")
# top entry weeks for candidates
top_wk_idx = np.argsort(cand_wk)[::-1][:10]
wk_labels = list(wk.groupby(wk).indices.keys())
log("CONC top_candidate_weeks " + " ".join(
    f"{wk_labels[i]}:{int(cand_wk[i])}({cand_wk[i]/cand_wk.sum():.4f})" for i in top_wk_idx))
# entries overlap note: hold10 => entry week cohorts overlap next ~2 weeks
log(f"OVERLAP hold=10d entries_med={np.median([len(x['entries']) for x in ss_]):.0f} "
    f"avg_entries_per_active_week={sel_wk_avg[sel_wk_avg>0].mean():.3f} "
    f"weeks_with_entries={int((sel_wk_avg>0).sum())}")

# ---------- (3) 周收益自相关 / NW / 有效周数 ----------
def nw_stats(x, L=4):
    x = np.asarray(x, float); nn = len(x); mu = x.mean()
    rho = acf(x, 4)
    naive_t = mu/(x.std(ddof=1)/np.sqrt(nn))
    out = dict(mean=float(mu), sd=float(x.std(ddof=1)), rho=rho, naive_t=float(naive_t))
    for LL in (1, 2, 3, 4):
        vr = 1 + 2*sum((1-k/(LL+1))*rho[k-1] for k in range(1, LL+1))
        out[f"VR_L{LL}"] = float(vr)
        out[f"NWt_L{LL}"] = float(naive_t/np.sqrt(vr)) if vr > 0 else float("nan")
        out[f"Neff_L{LL}"] = float(nn/vr) if vr > 0 else float("nan")
    # Ljung-Box Q(4)
    out["LB_Q4"] = float(nn*(nn+2)*sum(rho[k-1]**2/(nn-k) for k in range(1, 5)))
    out["LB_p4"] = float(1-stats.chi2.cdf(out["LB_Q4"], 4))
    return out
def med_across_seeds(mat, label):
    recs = [nw_stats(mat[k]) for k in range(len(mat))]
    keys = ["mean","sd","naive_t","VR_L1","VR_L2","VR_L3","VR_L4",
            "NWt_L1","NWt_L2","NWt_L3","NWt_L4","Neff_L1","Neff_L2","Neff_L3","Neff_L4","LB_Q4","LB_p4"]
    agg = {k: float(np.median([r[k] for r in recs])) for k in keys}
    agg["rho_med"] = [float(np.median([r["rho"][j] for r in recs])) for j in range(4)]
    agg["rho_p10"] = [float(np.percentile([r["rho"][j] for r in recs], 10)) for j in range(4)]
    agg["rho_p90"] = [float(np.percentile([r["rho"][j] for r in recs], 90)) for j in range(4)]
    agg["VR_L4_p10"] = float(np.percentile([r["VR_L4"] for r in recs], 10))
    agg["VR_L4_p90"] = float(np.percentile([r["VR_L4"] for r in recs], 90))
    agg["NWt_L4_p10"] = float(np.percentile([r["NWt_L4"] for r in recs], 10))
    agg["NWt_L4_p90"] = float(np.percentile([r["NWt_L4"] for r in recs], 90))
    agg["Neff_L4_p10"] = float(np.percentile([r["Neff_L4"] for r in recs], 10))
    agg["Neff_L4_p90"] = float(np.percentile([r["Neff_L4"] for r in recs], 90))
    log(f"WKACF {label} nweeks={NWK} mean={agg['mean']:+.5f} sd={agg['sd']:.5f} "
        f"rho1-4_med=" + ",".join(f"{x:+.4f}" for x in agg["rho_med"]) +
        " rho1_p10p90=" + f"{agg['rho_p10'][0]:+.4f}/{agg['rho_p90'][0]:+.4f}" +
        f" naive_t_med={agg['naive_t']:+.3f} LB_Q4_med={agg['LB_Q4']:.3f} LB_p4_med={agg['LB_p4']:.4f}")
    log(f"NW {label} " + " ".join(
        f"L{LL}:VR={agg[f'VR_L{LL}']:.4f},NWt={agg[f'NWt_L{LL}']:+.3f},Neff={agg[f'Neff_L{LL}']:.1f}"
        for LL in (1,2,3,4)) +
        f" | L4 VR_p10p90={agg['VR_L4_p10']:.4f}/{agg['VR_L4_p90']:.4f} "
        f"NWt_p10p90={agg['NWt_L4_p10']:+.3f}/{agg['NWt_L4_p90']:+.3f} "
        f"Neff_p10p90={agg['Neff_L4_p10']:.1f}/{agg['Neff_L4_p90']:.1f} "
        f"t_inflation_sqrtVR_L4={np.sqrt(agg['VR_L4']):.4f}")
    return agg
wk_res = {}
for cost in COSTS:
    wk_res[f"strat_{cost}"] = med_across_seeds(WSTRAT[cost], f"strategy_cost{cost}")
    wk_res[f"excessEQW_{cost}"] = med_across_seeds(WSTRAT[cost]-we[None, :], f"excess_vsEQW_cost{cost}")
    wk_res[f"excessRAND_{cost}"] = med_across_seeds(WSTRAT[cost]-WRAND[cost], f"excess_vsRAND_cost{cost}")
# EQW itself + cross-seed median weekly series (descriptive single series)
eqw_nw = nw_stats(we)
log(f"WKACF EQW_single mean={eqw_nw['mean']:+.5f} sd={eqw_nw['sd']:.5f} rho1-4=" +
    ",".join(f"{x:+.4f}" for x in eqw_nw["rho"]) +
    f" naive_t={eqw_nw['naive_t']:+.3f} VR_L4={eqw_nw['VR_L4']:.4f} NWt_L4={eqw_nw['NWt_L4']:+.3f} Neff_L4={eqw_nw['Neff_L4']:.1f}")
med_series = np.median(WSTRAT[0.005], axis=0)
ms_nw = nw_stats(med_series)
log(f"WKACF strat_median_seed_series_cost0.005 mean={ms_nw['mean']:+.5f} sd={ms_nw['sd']:.5f} rho1-4=" +
    ",".join(f"{x:+.4f}" for x in ms_nw["rho"]) +
    f" naive_t={ms_nw['naive_t']:+.3f} VR_L4={ms_nw['VR_L4']:.4f} NWt_L4={ms_nw['NWt_L4']:+.3f} Neff_L4={ms_nw['Neff_L4']:.1f} "
    f"(descriptive; primary=per-seed median)")
log("ROLLING_OOS 未核实（本项未做滚动选参; 2404滚动OOS分半为既有记录）")
log("DONE")

results = dict(task="2412 冷门门开日聚集/入场周集中度/周收益自相关与有效独立周数",
    panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
               nav_start=days[s0], nav_end=days[e0]),
    nweeks=NWK, summary=summary, eqw_terminal=float(eqw[-1]), eqw_yrs=eqw_yrs,
    gate=gate, gate_by_year={str(k): v for k, v in gate_by_year.items()},
    conc_candidates=conc_cand, conc_selected=conc_sel, conc_gate_days=conc_gate,
    weekly=wk_res, eqw_nw=eqw_nw, median_series_nw=ms_nw,
    acceptance="gate 817/1430 and med 2.8759 reproduced",
    rolling_oos="未核实（本项未做）")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2, default=float)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
