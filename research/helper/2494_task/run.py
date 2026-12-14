#!/usr/bin/env python3
"""2494 门开低amt剔2025拼接与留一年奇偶: 2492版2423拼接法两半五线+逐年剔除, 判年代依赖.
对象=2492 open_low(elig内r20分位>0.6且off60分位<=0.2的B池内amt_raw分位<=0.2,
大盘门above[s]门开才开仓817/1430信号日, 8槽各1/8持10日, s收盘->t=s+1开盘入
可成交先过滤再rng((seed,t))抽不重复, 30种子, 截尾累乘价P, 成本卖出cap*=(1+r-cost),
T+1可执行; 分位各宇宙elig内重算). 引擎2492原样, 仅多记录入场/离场日与占用,
cands泛化到全期供逐年独立段用(全期段入场口径与2492逐笔一致, assert验收).
剔2025=2423净值拼接法(2459同法): 每种子每成本全期日净值删2025段
(2025-01-02..2025-12-31,243日), 2026段按因子curve[last2025]/curve[pre2025]缩放,
拼接终值=全期终值/该因子; 随机elig同门与等权同法拼接; 不重跑模拟、不改持仓路径,
跨年界持仓2025年内盯市变化随年段剔除. 拼接净值1188日.
五线同2394/2492定义同阈值(0.5%主判, 不因期限缩短一年改阈值): ①拼接终值中位>1.44
②两段均>1(段1=2021-23不变, 段2'=2024因子x2026因子) ③拼接p10>1
④随机增量=拼接策略中位-拼接随机中位>0.2 ⑤boot_p10>1(中位种子按拼接终值选、
槽内剔离场日在2025年的已平仓笔、保各槽笔数500次rng20261211、终值=8槽均值、
期末未平仓盯市固定乘入; 入场年剔除敏感性非主判, 2459法). 基线五线同法复算对照.
留一年=2471/2485法: 逐年独立模拟(年初现金1, 入场a<=t<b, 信号s=t-1可落上年末,
段末b到期强制/未到期估值同引擎), prod6=逐年终值中位连乘, LOYO_Y=prod6/med_Y;
等权同步剔年; 判据事前: 0.5%剔任一年任一半LOYO<=1或<=同半同剔年等权则标
靠单年撑起, 1.44只描述. 另报全期曲线逐年拼接剔除终值中位@0.5%对照不作主判.
2026为部分年(219日, 至2026-11-30).
判定: 任一半拼接<5/5加年代依赖注记降级; 两半均5/5也只称带选择偏差注记
(open_low即原三因子冷门候选, 规则经多轮消融/对照看过全期结果后形成, 本项同数据
同引擎复核非独立确认), 正式过线=0. LOYO只标注集中度不升级/不撤销.
本项敏感性复核, 不撤销2492原口径结论. 不换分半(代码末位奇偶)、不扫阈值、不选档.
验收assert复现2492: 三档终值中位/随机中位/boot_p10/候选与门开可成交数/笔数中位;
等权拼接全1.0438/奇1.0400/偶1.0475(2459/2485). 三档0.25/0.5/1%并行, 五线只判0.5%.
试验数: 1变体x3宇宙x2maskx30种子x3档并行(基线+拼接) + 逐年独立LOYO
3宇宙x6年x30种子x3档 + 曲线拼接逐年剔除对照@0.5% + bootstrap3宇宙x3x500;
参数搜索=0 阈值扫描=0 选档=0 规则改动=0 分半=代码末位1种 剔年主判=2025拼接+LOYO逐年.
纸面回测, 不动真钱、不下单.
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
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
UNIV = [("full", None), ("odd", 1), ("even", 0)]
dts = days[s0:e0+1]

# ---------- 2423净值拼接剔年 (2459/2485同法) ----------
def splice_drop(cur, year):
    cur = np.asarray(cur, float)
    iy = [i for i, x in enumerate(dts) if int(x[:4]) == year]
    if year == 2021:
        keep = [i for i in range(len(dts)) if i > iy[-1]]
        return cur[..., keep] / cur[..., iy[-1]][..., None]
    pre, last = iy[0]-1, iy[-1]
    keep = [i for i in range(len(dts)) if i not in set(iy)]
    fac = cur[..., last] / cur[..., pre]
    out = cur[..., keep].copy()
    tail = [j for j, i in enumerate(keep) if i > last]
    out[..., tail] = out[..., tail] / fac[..., None]
    return out
def splice(cur):
    return splice_drop(cur, 2025)
i25 = [i for i, x in enumerate(dts) if x[:4] == "2025"]
pre25, last25 = i25[0]-1, i25[-1]
keep25 = [i for i in range(len(dts)) if i not in set(i25)]
dts_sp = [dts[i] for i in keep25]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1} main_odd={int((main&(parity==1)).sum())} "
    f"main_even={int((main&(parity==0)).sum())}")
log(f"SPLICE drop2025 segment={dts[i25[0]]}..{dts[last25]} ndays={len(i25)} "
    f"pre_day={dts[pre25]} spliced_ndays={len(keep25)} spliced_range={dts_sp[0]}..{dts_sp[-1]}")
log("METHOD nav_splice_drop2025 terminal=full/(curve[last2025]/curve[pre2025]) "
    "rand_eqw_same_splice seg2prime=2024factor*2026factor boot=median_seed_by_spliced_"
    "slot_resample_excl_exit2025 rng20261211x500 (2423/2459)")
log("FIVE_LINES cost=0.5% spliced med>1.44 seg1>1&seg2prime>1 p10>1 rand_inc>0.2 boot_p10>1 "
    "(2492 thresholds unchanged)")
log("LOYO_CRITERION pre-registered 2471/2485: 0.5% drop any year either half LOYO<=1 or "
    "<=same-half-same-drop EQW => single-year-supported label; 1.44 descriptive only; "
    "label only no upgrade/revoke formal_pass=0")
log("TRIALS 1variant(open_low)x3univx2maskx30seedsx3costs_parallel(baseline+spliced) "
    "+ yearly_independent_LOYO_3univx6yearsx30seedsx3costs + curve_splice_drop_each_year_0.5pct_contrast "
    "+ bootstrap3univx3x500 param_search=0 threshold_scan=0 band_select=0 rule_change=0 "
    "split=code_last_digit_only")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

# 等权(全/半)+大盘门(全市场原定义)
def eqw_mret(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    return np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
EQW = {}
EXPECT_EQW_SP = {"full": 1.0438, "odd": 1.0400, "even": 1.0475}
for uname, par in UNIV:
    mr = eqw_mret(par); ec = np.cumprod(1+mr[s0:e0+1]); esp = splice(ec[None, :])[0]
    ext = np.concatenate([[1.0], ec]); ext_sp = np.concatenate([[1.0], esp])
    ey = {}
    for y in range(2021, 2027):
        idx = [i for i in range(s0, e0+1) if yrs[i] == y]
        ey[y] = float(np.prod(1+mr[idx[0]:idx[-1]+1]))
    EQW[uname] = dict(mret=mr, curve=ec, spliced=esp, terminal=float(ec[-1]),
                      spliced_terminal=float(esp[-1]), years=ey,
                      mdd=float((ext/np.maximum.accumulate(ext)-1).min()),
                      spliced_mdd=float((ext_sp/np.maximum.accumulate(ext_sp)-1).min()))
    assert round(EQW[uname]["spliced_terminal"], 4) == EXPECT_EQW_SP[uname], uname
    log(f"EQW {uname} terminal={ec[-1]:.4f} spliced_terminal={esp[-1]:.4f} "
        f"factor2025={ey[2025]:.4f} mdd={EQW[uname]['mdd']:.4f} "
        f"spliced_mdd={EQW[uname]['spliced_mdd']:.4f} years=" +
        " ".join(f"{y}={ey[y]:.4f}" for y in ey))

# ---------- 冷门引擎 (2492/2394原样) ----------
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
    for t in range(1, T):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_cold(cands_, a, b, K=8, Hd=10, nsim=30):
    """2492引擎: 入场a<=t<b先开盘后收盘退出, 曲线a..b, 段末到期强制/未到期估值;
    记录入场/离场日供bootstrap剔2025, 不改抽样记账."""
    nc = len(COSTS); curves = []; stats_l = []
    ci05 = COSTS.index(0.005)
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K
        exd = [0]*K; ent_day = [0]*K
        eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; occ = 0
        slot_tr = [[] for _ in range(K)]
        for t in range(a, b+1):
            if t < b and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    if cl:
                        rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                        for j, i in zip(free, cl):
                            hold[j] = i; exd[j] = t+Hd; ent_day[j] = t; nent += 1
                            ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
                    slot_tr[j].append((ent_day[j], t, 1+r-COSTS[ci05]))
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            occ += sum(1 for h in hold if h >= 0)
            eq[t-a] = v.sum(0)
        open_mark = [float(P[b, hold[j]]/ent_adj[j]) if hold[j] >= 0 else 1.0
                     for j in range(K)]
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, nent=nent, occ_frac=occ/((b-a+1)*K),
                            slot_tr=slot_tr, open_mark=open_mark,
                            n_open=int(sum(1 for j in range(K) if hold[j] >= 0))))
    return np.array(curves), stats_l

def boot_from_factors(slot_facs, open_mark):
    rng = np.random.default_rng(20261211)
    slot_terms = []
    for j, fac in enumerate(slot_facs):
        fac = np.array(fac)
        if len(fac) == 0:
            slot_terms.append(np.full(500, open_mark[j])); continue
        idx = rng.integers(0, len(fac), size=(500, len(fac)))
        slot_terms.append(np.prod(fac[idx], axis=1)*open_mark[j])
    boot = np.mean(np.array(slot_terms), axis=0)
    return float(np.percentile(boot, 10)), float(np.median(boot)), float(np.percentile(boot, 90))

def boot_baseline(curves05, stats_l):
    terms = curves05[:, -1]
    mi = int(np.argsort(terms)[len(terms)//2]); mrun = stats_l[mi]
    facs = [[f for (_, _, f) in tr] for tr in mrun["slot_tr"]]
    p10, med, p90 = boot_from_factors(facs, mrun["open_mark"])
    return p10, med, p90, mi, mrun

def boot_spliced(spliced05, stats_l, excl="exit"):
    terms = spliced05[:, -1]
    mi = int(np.argsort(terms)[len(terms)//2]); mrun = stats_l[mi]
    pos = 1 if excl == "exit" else 0
    facs, n_excl, n_keep = [], 0, 0
    for tr in mrun["slot_tr"]:
        kept = [tup[2] for tup in tr if yrs[tup[pos]] != 2025]
        facs.append(kept); n_keep += len(kept); n_excl += len(tr)-len(kept)
    p10, med, p90 = boot_from_factors(facs, mrun["open_mark"])
    return p10, med, p90, mi, mrun, n_keep, n_excl

# ---------- 统计 (2492周分组口径) ----------
def wk_groups(dates):
    wk = pd.Series(dates).str[:4] + "-" + pd.Series(pd.to_datetime(dates)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
G_FULL = wk_groups(dts); G_SP = wk_groups(dts_sp)
log(f"WEEKS baseline_nweeks={len(G_FULL)} spliced_nweeks={len(G_SP)} grouping=2492(year-string+iso-week)")
def weekly(curves, groups):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups]
                     for k in range(len(curves))])

def seg_year(cur, dates, spliced=False):
    segs, yrs_out = [], {}
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dates) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        if spliced and y == 2025: continue
        idx = [i for i, x in enumerate(dates) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs_out[y] = float(np.median(cur[:, idx[-1]]/base))
    return segs, yrs_out

def summarize(cur, rcur, eqw_cur, dates, groups, spliced=False):
    fin, rfin = cur[:, -1], rcur[:, -1]
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    w = weekly(cur, groups); wr = weekly(rcur, groups)
    we = weekly(eqw_cur[None, :], groups)[0]
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(len(cur))]
    tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))]
    segs, yrs_out = seg_year(cur, dates, spliced)
    return dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                p90=float(np.percentile(fin, 90)),
                mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                segs=segs, yrs={str(y): v for y, v in yrs_out.items()},
                wk_t_vs0_med=float(np.median(t0)),
                wk_t_vsEQW_med=float(np.median(te)),
                wk_t_vsEQW_p10=float(np.percentile(te, 10)),
                wk_t_vsEQW_p90=float(np.percentile(te, 90)),
                eqw_terminal=float(eqw_cur[-1]),
                diff_vs_eqw=float(np.median(fin)-eqw_cur[-1]),
                ratio_vs_eqw=float(np.median(fin)/eqw_cur[-1]),
                rand_med=float(np.median(rfin)),
                rand_p10=float(np.percentile(rfin, 10)),
                rand_p90=float(np.percentile(rfin, 90)),
                rand_inc=float(np.median(fin)-np.median(rfin)),
                wk_t_vsRAND_med=float(np.median(tr)),
                wk_t_vsRAND_p10=float(np.percentile(tr, 10)),
                wk_t_vsRAND_p90=float(np.percentile(tr, 90)))

# 2492 open_low基线验收值 (report/output逐数)
BASE = {
 "full": dict(med=[3.5119, 2.8759, 1.9273], rand=[1.3254, 1.0585, 0.6739],
              boot=1.9872, eqw=1.3631, trades=623, cand=8289, trad=5744),
 "odd":  dict(med=[2.1297, 1.8033, 1.2971], rand=[1.0965, 0.8757, 0.5577],
              boot=1.4346, eqw=1.3569, trades=513, cand=4368, trad=2940),
 "even": dict(med=[2.5594, 2.2007, 1.6375], rand=[1.2041, 0.9612, 0.6114],
              boot=1.6897, eqw=1.3691, trades=495, cand=3954, trad=2822),
}

results = dict(task="2494 门开低amt剔2025拼接与留一年奇偶 2492版2423拼接法两半五线+逐年剔除 判年代依赖 带选择偏差注记 正式过线=0",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0],
                          odd=int((parity == 1).sum()), even=int((parity == 0).sum())),
               splice=dict(segment=f"{dts[i25[0]]}..{dts[last25]}", ndays=len(i25),
                           pre_day=dts[pre25], spliced_ndays=len(keep25),
                           nweeks_full=len(G_FULL), nweeks_spliced=len(G_SP)),
               costs=list(COSTS), formal_pass=0,
               trials="1variant(open_low) x3univ x2mask x30seeds x3costs parallel(baseline+spliced) + yearly independent LOYO 3univ x6years x30seeds x3costs + curve splice drop-each-year 0.5% contrast + bootstrap 3univ x3x500; param_search=0 threshold_scan=0 band_select=0 rule_change=0 split=code_last_digit_only",
               eqw={u: dict(terminal=EQW[u]["terminal"], spliced_terminal=EQW[u]["spliced_terminal"],
                            mdd=EQW[u]["mdd"], spliced_mdd=EQW[u]["spliced_mdd"],
                            years={str(y): EQW[u]["years"][y] for y in EQW[u]["years"]})
                    for u, _ in UNIV},
               rolling_oos="未核实（本项未做滚动样本外）",
               universes={}, loyo={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
STORE = {}

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    pr, pa, po = pct_within(r20, elig), pct_within(amt_raw, elig), pct_within(off60, elig)
    mask = elig & (pr > 0.6) & (pa <= 0.2) & (po <= 0.2)  # open_low=原三因子候选
    cand_sd = int(sum(mask[s].sum() for s in sig_days))
    trad_sd = int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))
    assert cand_sd == BASE[uname]["cand"] and trad_sd == BASE[uname]["trad"], uname
    log(f"FUNNEL open_low {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} cand_stockdays={cand_sd} "
        f"cand_per_signalday={cand_sd/len(sig_days):.2f} gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={trad_sd} "
        f"rand_tradable_stockdays={int(sum((elig[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
    cands = cands_by_entry(mask)
    curves, st = run_cold(cands, s0, e0)
    rcurves, rst = run_cold(cands_by_entry(elig), s0, e0)
    by = {c: curves[:, :, i] for i, c in enumerate(COSTS)}
    rby = {c: rcurves[:, :, i] for i, c in enumerate(COSTS)}
    sp = {c: splice(by[c]) for c in COSTS}
    rsp = {c: splice(rby[c]) for c in COSTS}
    trades_med = float(np.median([x["ntr"] for x in st]))
    log(f"SELECTED open_low {uname} trades_med={trades_med:.0f} "
        f"trades_range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
        f"rand_trades_med={np.median([x['ntr'] for x in rst]):.0f} "
        f"occ_frac_med={np.median([x['occ_frac'] for x in st]):.4f} "
        f"rand_occ_frac_med={np.median([x['occ_frac'] for x in rst]):.4f} "
        f"nweeks_full={len(G_FULL)} nweeks_spliced={len(G_SP)}")
    rec = dict(trades_med=trades_med,
               trades_min=int(min(x["ntr"] for x in st)),
               trades_max=int(max(x["ntr"] for x in st)),
               rand_trades_med=float(np.median([x["ntr"] for x in rst])),
               occ_frac_med=float(np.median([x["occ_frac"] for x in st])),
               rand_occ_frac_med=float(np.median([x["occ_frac"] for x in rst])),
               signal_days=len(sig_days), gate_open_days=gate_open,
               elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
               cand_stockdays=cand_sd, tradable_stockdays=trad_sd,
               eqw_terminal=EQW[uname]["terminal"],
               eqw_spliced_terminal=EQW[uname]["spliced_terminal"],
               baseline={}, spliced={})
    for ci, cost in enumerate(COSTS):
        b = summarize(by[cost], rby[cost], EQW[uname]["curve"], dts, G_FULL)
        s_ = summarize(sp[cost], rsp[cost], EQW[uname]["spliced"], dts_sp, G_SP, spliced=True)
        fac25 = by[cost][:, last25]/by[cost][:, pre25]
        s_["factor2025_med"] = float(np.median(fac25))
        s_["factor2025_p10"] = float(np.percentile(fac25, 10))
        s_["factor2025_p90"] = float(np.percentile(fac25, 90))
        rec["baseline"][str(cost)] = b; rec["spliced"][str(cost)] = s_
        log(f"BASE open_low {uname} cost={cost} med={b['med']:.4f} p10={b['p10']:.4f} p90={b['p90']:.4f} "
            f"mdd_med={b['mdd_med']:.4f} mdd_worst={b['mdd_worst']:.4f} "
            f"seg21-23={b['segs'][0]:.4f} seg24-26={b['segs'][1]:.4f} "
            f"yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in b["yrs"].items()) +
            f" wk_t_vs0_med={b['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={b['wk_t_vsEQW_med']:.3f} "
            f"eqw={b['eqw_terminal']:.4f} diff_vs_eqw={b['diff_vs_eqw']:+.4f} ratio_vs_eqw={b['ratio_vs_eqw']:.4f} "
            f"rand_med={b['rand_med']:.4f} rand_inc={b['rand_inc']:+.4f} wk_t_vsRAND_med={b['wk_t_vsRAND_med']:.3f}")
        log(f"SPLICED open_low {uname} cost={cost} med={s_['med']:.4f} p10={s_['p10']:.4f} p90={s_['p90']:.4f} "
            f"mdd_med={s_['mdd_med']:.4f} mdd_worst={s_['mdd_worst']:.4f} "
            f"seg21-23={s_['segs'][0]:.4f} seg24+26prime={s_['segs'][1]:.4f} "
            f"yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in s_["yrs"].items()) +
            f" factor2025_med={s_['factor2025_med']:.4f} "
            f"({s_['factor2025_p10']:.4f}/{s_['factor2025_p90']:.4f}) "
            f"wk_t_vs0_med={s_['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={s_['wk_t_vsEQW_med']:.3f} "
            f"({s_['wk_t_vsEQW_p10']:.3f}/{s_['wk_t_vsEQW_p90']:.3f}) "
            f"eqw_sp={s_['eqw_terminal']:.4f} diff_vs_eqw={s_['diff_vs_eqw']:+.4f} "
            f"ratio_vs_eqw={s_['ratio_vs_eqw']:.4f} rand_med={s_['rand_med']:.4f} "
            f"rand_p10={s_['rand_p10']:.4f} rand_p90={s_['rand_p90']:.4f} "
            f"rand_inc={s_['rand_inc']:+.4f} wk_t_vsRAND_med={s_['wk_t_vsRAND_med']:.3f} "
            f"({s_['wk_t_vsRAND_p10']:.3f}/{s_['wk_t_vsRAND_p90']:.3f})")
        assert round(b["med"], 4) == BASE[uname]["med"][ci], (uname, cost, b["med"])
        assert round(b["rand_med"], 4) == BASE[uname]["rand"][ci], (uname, cost, b["rand_med"])
    assert round(EQW[uname]["terminal"], 4) == BASE[uname]["eqw"]
    assert trades_med == BASE[uname]["trades"]
    bp, bmed, bp90, bmi, bmrun = boot_baseline(by[0.005], st)
    assert round(bp, 4) == BASE[uname]["boot"], (uname, bp)
    log(f"ACCEPT {uname} med_3costs={[round(rec['baseline'][str(c)]['med'],4) for c in COSTS]} "
        f"rand_3costs={[round(rec['baseline'][str(c)]['rand_med'],4) for c in COSTS]} "
        f"boot_p10={bp:.4f} eqw={EQW[uname]['terminal']:.4f} eqw_spliced={EQW[uname]['spliced_terminal']:.4f} "
        f"cand={cand_sd} trad={trad_sd} trades_med={trades_med:.0f} == 2492open_low OK "
        f"boot_median_seed_idx={bmi} boot_seed_trades={bmrun['ntr']} boot_seed_open_slots={bmrun['n_open']}")
    sp_p10, sp_med, sp_p90, smi, smrun, n_keep, n_excl = boot_spliced(sp[0.005], st, "exit")
    se_p10, se_med, se_p90, _, _, nk2, ne2 = boot_spliced(sp[0.005], st, "entry")
    log(f"BOOT {uname} baseline_p10={bp:.4f} baseline_med={bmed:.4f} baseline_p90={bp90:.4f} | "
        f"spliced_exit_excl_p10={sp_p10:.4f} spliced_boot_med={sp_med:.4f} spliced_boot_p90={sp_p90:.4f} "
        f"median_seed_idx={smi} seed_spliced_terminal={float(sp[0.005][smi, -1]):.4f} "
        f"seed_trades={smrun['ntr']} kept={n_keep} excl_exit2025={n_excl} "
        f"open_slots={smrun['n_open']} | sensitivity_entry_excl_p10={se_p10:.4f} "
        f"kept={nk2} excl_entry2025={ne2}")
    rec.update(boot_baseline_p10=bp, boot_baseline_med=bmed, boot_baseline_p90=bp90,
               boot_baseline_seed=bmi,
               boot_spliced_p10=sp_p10, boot_spliced_med=sp_med, boot_spliced_p90=sp_p90,
               boot_spliced_seed=smi, boot_spliced_seed_terminal=float(sp[0.005][smi, -1]),
               boot_spliced_seed_trades=int(smrun["ntr"]),
               boot_spliced_kept=n_keep, boot_spliced_excl_exit2025=n_excl,
               boot_spliced_open_slots=int(smrun["n_open"]),
               boot_sensitivity_entry_p10=se_p10)
    for tag, src, bootp in (("baseline", rec["baseline"]["0.005"], bp),
                            ("spliced", rec["spliced"]["0.005"], sp_p10)):
        lines = dict(med=src["med"] > 1.44,
                     seg=src["segs"][0] > 1 and src["segs"][1] > 1,
                     p10=src["p10"] > 1,
                     rand=src["rand_inc"] > 0.2,
                     boot=bootp > 1)
        rec[f"five_{tag}"] = lines; rec[f"five_{tag}_pass"] = int(sum(lines.values()))
        log(f"FIVE {tag} open_low {uname} med={src['med']:.4f}(>1.44:{lines['med']}) "
            f"seg1={src['segs'][0]:.4f} seg2={src['segs'][1]:.4f}(both>1:{lines['seg']}) "
            f"p10={src['p10']:.4f}(>1:{lines['p10']}) rand_inc={src['rand_inc']:+.4f}"
            f"(>0.2:{lines['rand']}) boot_p10={bootp:.4f}(>1:{lines['boot']}) "
            f"pass={rec[f'five_{tag}_pass']}/5")
    results["universes"][uname] = rec
    STORE[uname] = dict(cands=cands, curve05=by[0.005])

# ---------- 留一年 (2471/2485法: 逐年独立中位连乘剔一年) ----------
YEARS = list(range(2021, 2027))
seg = {}
for y in YEARS:
    idx = [i for i in range(s0, e0+1) if yrs[i] == y]
    seg[y] = (idx[0], idx[-1])
    log(f"SEGMENT {y} {days[idx[0]]}..{days[idx[-1]]} ndays={len(idx)}")
results["years"] = YEARS
verdicts = {}
for uname, par in UNIV:
    st_ = STORE[uname]
    mr = EQW[uname]["mret"]
    eqw_y = {y: float(np.prod(1+mr[seg[y][0]:seg[y][1]+1])) for y in YEARS}
    eqw_prod6 = float(np.prod(list(eqw_y.values())))
    assert abs(eqw_prod6 - EQW[uname]["terminal"]) < 1e-9
    log(f"EQW_YEARLY {uname} prod6={eqw_prod6:.4f} years=" +
        " ".join(f"{y}={eqw_y[y]:.4f}" for y in YEARS) +
        " loyo=" + " ".join(f"drop{y}={eqw_prod6/eqw_y[y]:.4f}" for y in YEARS))
    contrast = {y: float(np.median(splice_drop(st_["curve05"], y)[:, -1])) for y in YEARS}
    log(f"CONTRAST_CURVE_SPLICE_LOYO {uname} cost=0.005 " +
        " ".join(f"drop{y}={contrast[y]:.4f}" for y in YEARS) +
        " (full curve splice removal each year, not main judge)")
    yearly = {}
    for y in YEARS:
        a, b = seg[y]
        ycur, yst = run_cold(st_["cands"], a, b, nsim=30)
        rec_y = dict(ndays=b-a+1, eqw=eqw_y[y], costs={})
        for ci, c in enumerate(COSTS):
            cur = ycur[:, :, ci]; fin = cur[:, -1]
            ext = np.hstack([np.ones((len(cur), 1)), cur])
            mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
            rec_y["costs"][str(c)] = dict(
                med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                trades_med=float(np.median([x["ntr"] for x in yst])),
                entries_med=float(np.median([x["nent"] for x in yst])),
                occ_frac_med=float(np.median([x["occ_frac"] for x in yst])),
                fin_by_seed=[float(x) for x in fin])
        yearly[y] = rec_y
        r05 = rec_y["costs"]["0.005"]
        log(f"YEARLY open_low {uname} {y} ndays={b-a+1} med_0.25={rec_y['costs']['0.0025']['med']:.4f} "
            f"med_0.5={r05['med']:.4f} p10_0.5={r05['p10']:.4f} p90_0.5={r05['p90']:.4f} "
            f"mdd_med_0.5={r05['mdd_med']:.4f} med_1={rec_y['costs']['0.01']['med']:.4f} "
            f"eqw={eqw_y[y]:.4f} trades_med={r05['trades_med']:.0f} entries_med={r05['entries_med']:.0f} "
            f"occ_frac_med={r05['occ_frac_med']:.4f}")
    loyo = {}
    for c in COSTS:
        meds = {y: yearly[y]["costs"][str(c)]["med"] for y in YEARS}
        prod6 = float(np.prod(list(meds.values())))
        fin_mat = np.array([yearly[y]["costs"][str(c)]["fin_by_seed"] for y in YEARS])
        rows = {}
        for y in YEARS:
            ly = prod6/meds[y]; eqw_ly = eqw_prod6/eqw_y[y]
            rows[y] = dict(year_med=meds[y], loyo=float(ly),
                           drop_pct=float(1-ly/prod6), gt_1=bool(ly > 1),
                           gt_144=bool(ly > 1.44), eqw_loyo=float(eqw_ly),
                           gt_eqw=bool(ly > eqw_ly),
                           ratio_vs_eqw_loyo=float(ly/eqw_ly),
                           log_contrib=float(np.log(meds[y])/np.log(prod6)) if prod6 > 0 and prod6 != 1 else float("nan"),
                           excess_log_contrib=float(np.log(meds[y]/eqw_y[y]) /
                                                    np.log(prod6/eqw_prod6)) if prod6 != eqw_prod6 else float("nan"),
                           per_seed_loyo_med=float(np.median(np.prod(
                               np.delete(fin_mat, YEARS.index(y), axis=0), axis=0))))
            log(f"LOYO {uname} cost={c} drop={y} year_med={meds[y]:.4f} loyo={ly:.4f} "
                f"drop_pct={rows[y]['drop_pct']*100:.2f}% gt1={rows[y]['gt_1']} "
                f"gt1.44={rows[y]['gt_144']} eqw_loyo={eqw_ly:.4f} gt_eqw={rows[y]['gt_eqw']} "
                f"ratio_vs_eqw={rows[y]['ratio_vs_eqw_loyo']:.4f} "
                f"log_contrib={rows[y]['log_contrib']*100:.2f}% "
                f"excess_log_contrib={rows[y]['excess_log_contrib']*100:.2f}% "
                f"per_seed_loyo_med={rows[y]['per_seed_loyo_med']:.4f}")
        max_y = max(YEARS, key=lambda y: rows[y]["log_contrib"])
        max_ex_y = max(YEARS, key=lambda y: rows[y]["excess_log_contrib"])
        worst_y = min(YEARS, key=lambda y: rows[y]["loyo"])
        loyo[str(c)] = dict(prod6=prod6,
                            per_seed_prod6_med=float(np.median(np.prod(fin_mat, axis=0))),
                            eqw_prod6=eqw_prod6,
                            ratio_vs_eqw_prod6=float(prod6/eqw_prod6),
                            max_log_contrib_year=max_y,
                            max_log_contrib=rows[max_y]["log_contrib"],
                            max_excess_year=max_ex_y,
                            max_excess_contrib=rows[max_ex_y]["excess_log_contrib"],
                            min_loyo_year=worst_y, min_loyo=rows[worst_y]["loyo"],
                            rows={str(y): rows[y] for y in YEARS})
        log(f"LOYO_SUM {uname} cost={c} prod6={prod6:.4f} "
            f"per_seed_prod6_med={loyo[str(c)]['per_seed_prod6_med']:.4f} "
            f"eqw_prod6={eqw_prod6:.4f} ratio_vs_eqw={prod6/eqw_prod6:.4f} "
            f"max_log_contrib={max_y}:{rows[max_y]['log_contrib']*100:.2f}% "
            f"max_excess_contrib={max_ex_y}:{rows[max_ex_y]['excess_log_contrib']*100:.2f}% "
            f"min_loyo=drop{worst_y}:{rows[worst_y]['loyo']:.4f}")
    rows05 = loyo["0.005"]["rows"]
    fails = [y for y in YEARS if not rows05[str(y)]["gt_1"] or not rows05[str(y)]["gt_eqw"]]
    verdicts[uname] = fails
    log(f"CRITERION_CHECK {uname} cost=0.005 fail_drop_years={fails} "
        f"(LOYO<=1 or <=eqw_loyo) min_loyo={loyo['0.005']['min_loyo']:.4f} "
        f"at drop{loyo['0.005']['min_loyo_year']}")
    results["loyo"][uname] = dict(
        eqw_years={str(y): eqw_y[y] for y in YEARS}, eqw_prod6=eqw_prod6,
        contrast_curve_splice_loyo_05={str(y): contrast[y] for y in YEARS},
        yearly={str(y): yearly[y] for y in YEARS}, loyo=loyo,
        criterion_fail_drop_years_05=fails)

half_fails = {u: verdicts[u] for u in ("odd", "even")}
label = any(half_fails.values())
log(f"VERDICT_LOYO halves_fail={half_fails} single_year_supported_label={label} "
    f"(label only; not upgraded/revoked; formal_pass=0)")
results["verdict_loyo"] = dict(halves_fail=half_fails,
                               single_year_supported_label=bool(label),
                               note="label only, no upgrade/revoke; formal_pass=0")
o = results["universes"]["odd"]["five_spliced_pass"]
e = results["universes"]["even"]["five_spliced_pass"]
f = results["universes"]["full"]["five_spliced_pass"]
verdict = ("两半剔2025拼接均5/5: 只称带选择偏差注记, 正式过线=0"
           if o == 5 and e == 5 else
           "任一半剔2025拼接<5/5: 加年代依赖注记降级, 不称剔2025后仍过线/维持, 正式过线=0")
log(f"VERDICT open_low spliced_drop2025 odd={o}/5 even={e}/5 full_ref={f}/5 {verdict}")
results["verdict"] = dict(odd_pass_spliced=o, even_pass_spliced=e, full_pass_spliced_ref=f,
                          verdict=verdict, formal_pass=0)
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
