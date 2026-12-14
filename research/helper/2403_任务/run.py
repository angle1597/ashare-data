#!/usr/bin/env python3
"""2403 公告排除信号交叉冷门池: 2389负超额类公告后20日内剔除冷门候选的增量检验。
预注册剔除规则(写死, 不扫窗口/不挑类型子集): 候选信号日s, 若该股在交易日窗口
  (s-20, s] (即 s-19..s 共20个交易日) 内有 ctrl_change/contract/restructure
  任一公告, 则剔除该候选。公告事件日 = signal_date (披露后首个可交易日:
  盘前披露=当日, 盘中/盘后=次交易日; 由 disclose_ts/bucket 派生, 2389口径),
  故事件在 signal_date 当日开盘前已知, 对信号日s收盘判定 point-in-time 无前视;
  announce_date 为日历披露日, 不直接用 (盘后披露同日收盘后才知, 用 signal_date 保守)。
公告表: 2389同源 第4项六类 classified yearly CSV (04-ann/classified/
  ann_classified_2021..2026.csv, 45598行); 只取三类负超额 (2389: 四档h毛超额全负
  且按周t全<-3.1)。覆盖缺口: 表始于2021-01, 2021年1月候选的20日回望被截断
  (2020-12公告缺失), 分类为关键词规则误差未核实; 缺口写未核实, 不补爬。
冷门62八槽引擎复用2394原样: 8槽各1/8持10日, s收盘候选->t=s+1开盘入场,
  大盘门above[s]全主板等权原定义, 候选先过滤次日可成交再rng((seed,t))抽, 30种子,
  截尾累乘价P, 成本往返0.25/0.5/1%卖出cap*=(1+r-cost), T+1可执行。
基线锚(先复现, 不过停报): 2394全宇宙中位2.8759/奇1.8033/偶2.2007 @0.5%。
对照: 全/奇/偶三宇宙 基线 vs 剔除版 同种子; 随机对照基线=elig池, 剔除版=
  elig剔除同规则池 (五线随机增量各对自身池); 增量另报同种子配对终值差/比与周t。
五线(0.5%主判, 2394定义): 中位>1.44/两段均>1/p10>1/随机增量>0.2/boot_p10>1
  (中位种子槽内重抽500次 rng20261211)。任一半不过降级观察; 增量不显著不称改进。
试验数: 3宇宙x(基线+剔除+2随机mask)x30种子(3档成本并行)+bootstrap 6x500;
  参数搜索=0 窗口扫描=0 类型子集挑选=0 分半=代码末位奇偶一种。
数据 cache_full5_v2+bs_aligned_v2 sha256断言同2394; 主板含退市, 逐日真实isST。
"""
import hashlib, json, os, glob, warnings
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
parity = np.array([int(s[-1]) % 2 for s in syms])  # 1=奇 0=偶
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
UNIV = [("full", None), ("odd", 1), ("even", 0)]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log(f"PARITY odd={int((parity==1).sum())} even={int((parity==0).sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())}")
log("TRIALS 3univx(base+excl+2randmask)x30seeds(3costs_parallel) bootstrap=6x500 "
    "param_search=0 window_scan=0 type_subset=0 split=code_last_digit_only")
log("FIVE_LINES cost=0.5% med>1.44 seg21-23>1&seg24-26>1 p10>1 rand_inc>0.2 boot_p10>1")
log("NOTE 剔除规则写死: (s-20,s]交易日内ctrl_change/contract/restructure任一公告(signal_date)剔除候选; "
    "任一半五线不过降级观察; 增量不显著不称改进")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

# 等权 (全/半) + 大盘门 (全市场, 原定义)
def eqw_curve(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    mr = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    return mr, np.cumprod(1+mr[s0:e0+1])
mret, eqw = eqw_curve(None)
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

# ---------- 冷门池 ----------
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
    """2384引擎原样 + 记录各槽0.5%成本交易因子(bootstrap用)与期末未平仓盯市因子。"""
    nc = len(COSTS); curves = []; stats_l = []
    ci05 = COSTS.index(0.005)
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0; entry_days = []
        slot_fac = [[] for _ in range(K)]
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; entry_days.append(t)
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
                    slot_fac[j].append(1+r-COSTS[ci05])
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        open_mark = [float(P[e0, hold[j]]/ent_adj[j]) if hold[j] >= 0 else 1.0
                     for j in range(K)]
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, entry_days=entry_days, slot_fac=slot_fac,
                            open_mark=open_mark, n_open=int(sum(1 for j in range(K) if hold[j] >= 0))))
    return np.array(curves), stats_l

def boot_cold(curves05, stats_l):
    terms = curves05[:, -1]
    mrun = stats_l[int(np.argsort(terms)[len(terms)//2])]
    rng = np.random.default_rng(20261211)
    slot_terms = []
    for j, fac in enumerate(mrun["slot_fac"]):
        fac = np.array(fac)
        if len(fac) == 0:
            slot_terms.append(np.full(500, mrun["open_mark"][j])); continue
        idx = rng.integers(0, len(fac), size=(500, len(fac)))
        slot_terms.append(np.prod(fac[idx], axis=1)*mrun["open_mark"][j])
    boot = np.mean(np.array(slot_terms), axis=0)
    return float(np.percentile(boot, 10)), mrun

# ---------- 统一统计 ----------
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

def seg_year_trades(runs):
    def med(lo, hi):
        vals = [float(np.prod([1+t["f"]*(t["r"]-t["cost"]) for t in r["trades"]
                                if lo <= t["yr"] <= hi])) if any(lo <= t["yr"] <= hi for t in r["trades"])
                else np.nan for r in runs]
        return float(np.nanmedian(vals))
    return [med(2021, 2023), med(2024, 2026)], [med(y, y) for y in range(2021, 2027)]

def summarize(name, uname, curves_by_cost, rand_curves_by_cost, seg_fn, boot_p10):
    out = {"costs": {}}
    w_eqw = weekly(EQW[uname]["curve"][None, :])[0]
    for cost in COSTS:
        cur = curves_by_cost[cost]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly(cur)
        t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
        te = [stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(cur))]
        segs, yrs_out = seg_fn(cost)
        rcur = rand_curves_by_cost[cost]; rfin = rcur[:, -1]
        wr = weekly(rcur)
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
    r05 = out["costs"]["0.005"]
    lines = dict(med=r05["med"] > 1.44,
                 seg=r05["segs"][0] > 1 and r05["segs"][1] > 1,
                 p10=r05["p10"] > 1,
                 rand=r05["rand_inc"] > 0.2,
                 boot=boot_p10 > 1)
    out["boot_p10"] = boot_p10; out["five_lines"] = lines
    out["five_pass"] = int(sum(lines.values()))
    log(f"FIVE {name} {uname} boot_p10={boot_p10:.4f} lines={lines} pass={out['five_pass']}/5")
    return out

# ---------- 公告排除矩阵 (2389同源表, 三类负超额) ----------
ANN = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified")
EXCL_CATS = ["ctrl_change", "contract", "restructure"]
ann_files = sorted(glob.glob(f"{ANN}/ann_classified_20??.csv"))
cls = pd.concat([pd.read_csv(f, dtype=str) for f in ann_files], ignore_index=True)
day_idx = {x: i for i, x in enumerate(days)}
code_idx = {}
for i, s in enumerate(syms): code_idx.setdefault(s[-6:], i)
log(f"ANN_FILES {len(ann_files)} raw={len(cls)} signal_range={cls.signal_date.min()}..{cls.signal_date.max()} "
    f"announce_range={cls.announce_date.min()}..{cls.announce_date.max()} "
    f"cats=" + ",".join(f"{c}={int((cls.category==c).sum())}" for c in EXCL_CATS))
log("ANN_COVERAGE_GAP 表始于2021-01(signal_date>=2021-01-04), 2021-01候选20日回望截断(2020-12公告缺失)未核实; "
    "关键词分类误差未核实; 2026表至signal 2026-12-01")
# ann_recent_cat[cat][s,i]=True 若 (s-20,s] 内有该类公告(signal_date索引)
ann_recent = {}
ann_stats = {}
for cat in EXCL_CATS:
    sub = cls[cls.category == cat].drop_duplicates(["code", "signal_date"], keep="first")
    ev = np.zeros((T, N), bool); n_in = n_code_miss = n_day_miss = 0
    for code, sd in zip(sub.code, sub.signal_date):
        code6 = str(code).zfill(6)
        if sd not in day_idx: n_day_miss += 1; continue
        if code6 not in code_idx: n_code_miss += 1; continue
        ev[day_idx[sd], code_idx[code6]] = True; n_in += 1
    cs = np.cumsum(ev, 0)
    rec = cs.copy(); rec[20:] = cs[20:] - cs[:-20]  # rec[s]=sum ev[s-19..s] = (s-20,s]
    ann_recent[cat] = rec > 0
    ann_stats[cat] = dict(raw=int((cls.category == cat).sum()), dedup=int(len(sub)),
                          mapped=n_in, code_miss=n_code_miss, day_miss=n_day_miss)
    log(f"ANN_CAT {cat} raw={ann_stats[cat]['raw']} dedup_code_signal={len(sub)} mapped={n_in} "
        f"code_not_in_panel={n_code_miss} signal_not_in_calendar={n_day_miss}")
ann_any = ann_recent[EXCL_CATS[0]] | ann_recent[EXCL_CATS[1]] | ann_recent[EXCL_CATS[2]]

results = dict(task="2403 公告排除(ctrl/contract/restructure, (s-20,s]交易日)交叉冷门62增量检验 奇偶分半",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0],
                          odd=int((parity == 1).sum()), even=int((parity == 0).sum())),
               costs=list(COSTS), nweeks=len(GROUPS),
               trials="3univ x (base+excl+2rand) x30seeds 3costs parallel; bootstrap 6x500; "
                      "no param/window/type search",
               excl_rule="(s-20,s]交易日内ctrl_change/contract/restructure任一公告(signal_date=披露后首个可交易日)剔除候选",
               ann_stats=ann_stats,
               ann_coverage_gap="未核实: 表始2021-01, 2021-01候选回望截断; 关键词分类误差未核实",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"],
                            years={str(y): EQW[u]["years"][y] for y in EQW[u]["years"]})
                    for u, _ in UNIV},
               rolling_oos="未核实（本项未做滚动样本外）",
               base={}, excl={}, increment={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
ANCHOR = {"full": 2.8759, "odd": 1.8033, "even": 2.2007}

# 先算三宇宙候选/剔除mask与漏斗, 基线复现锚过后再跑剔除版
store = {}
for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    mask_ex = mask & ~ann_any
    elig_ex = elig & ~ann_any
    def sd_count(m, gate_trad=False):
        if gate_trad:
            return int(sum((m[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))
        return int(sum(m[s].sum() for s in sig_days))
    funnel = dict(univ_main=int((main & pm).sum()),
                  elig_stockdays=sd_count(elig), cand_stockdays=sd_count(mask),
                  cand_excluded_stockdays=sd_count(mask & ann_any),
                  cand_kept_stockdays=sd_count(mask_ex),
                  cand_gate_tradable=sd_count(mask, True),
                  cand_excluded_gate_tradable=sd_count(mask & ann_any, True),
                  cand_kept_gate_tradable=sd_count(mask_ex, True),
                  elig_excluded_stockdays=sd_count(elig & ann_any))
    for cat in EXCL_CATS:
        funnel[f"cand_excluded_by_{cat}"] = sd_count(mask & ann_recent[cat])
    funnel["cand_excluded_share"] = funnel["cand_excluded_stockdays"] / max(funnel["cand_stockdays"], 1)
    funnel["cand_excluded_gate_tradable_share"] = (funnel["cand_excluded_gate_tradable"]
                                                   / max(funnel["cand_gate_tradable"], 1))
    log(f"FUNNEL {uname} univ_main={funnel['univ_main']} signal_days={len(sig_days)} gate_open={gate_open} "
        f"elig={funnel['elig_stockdays']} cand={funnel['cand_stockdays']} "
        f"cand_excluded={funnel['cand_excluded_stockdays']}({funnel['cand_excluded_share']:.4f}) "
        f"cand_kept={funnel['cand_kept_stockdays']} "
        f"gate_tradable_cand={funnel['cand_gate_tradable']} "
        f"gate_tradable_excluded={funnel['cand_excluded_gate_tradable']}"
        f"({funnel['cand_excluded_gate_tradable_share']:.4f}) "
        f"gate_tradable_kept={funnel['cand_kept_gate_tradable']} "
        f"by_cat=" + ",".join(f"{c}={funnel[f'cand_excluded_by_{c}']}" for c in EXCL_CATS) +
        f" elig_excluded={funnel['elig_excluded_stockdays']}")
    store[uname] = dict(elig=elig, mask=mask, mask_ex=mask_ex, elig_ex=elig_ex, funnel=funnel)

for uname, par in UNIV:
    st_ = store[uname]
    curves, st = run_cold(cands_by_entry(st_["mask"]))
    rcurves, rst = run_cold(cands_by_entry(st_["elig"]))
    by = {c: curves[:, :, i] for i, c in enumerate(COSTS)}
    rby = {c: rcurves[:, :, i] for i, c in enumerate(COSTS)}
    med05 = float(np.median(by[0.005][:, -1]))
    log(f"ANCHOR {uname} base_med05={med05:.4f} expect2394={ANCHOR[uname]:.4f} diff={med05-ANCHOR[uname]:+.4f}")
    assert abs(med05 - ANCHOR[uname]) < 0.0005, f"基线复现不过 {uname} STOP"
    bp, mrun = boot_cold(by[0.005], st)
    log(f"SELECTED BASE {uname} trades_med={np.median([x['ntr'] for x in st]):.0f} "
        f"range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
        f"rand_trades_med={np.median([x['ntr'] for x in rst]):.0f} boot_open_slots={mrun['n_open']}")
    res = summarize("BASE", uname, by, rby, lambda c, by=by: seg_year_curve(by[c]), bp)
    res.update(funnel=st_["funnel"], trades_med=float(np.median([x["ntr"] for x in st])),
               trades_min=int(min(x["ntr"] for x in st)), trades_max=int(max(x["ntr"] for x in st)),
               rand_trades_med=float(np.median([x["ntr"] for x in rst])))
    results["base"][uname] = res
    store[uname].update(base_by=by, base_st=st)
log("ANCHOR_ALL_PASS 基线复现2394全2.8759/奇1.8033/偶2.2007 @0.5%")

for uname, par in UNIV:
    st_ = store[uname]
    curves, st = run_cold(cands_by_entry(st_["mask_ex"]))
    rcurves, rst = run_cold(cands_by_entry(st_["elig_ex"]))
    by = {c: curves[:, :, i] for i, c in enumerate(COSTS)}
    rby = {c: rcurves[:, :, i] for i, c in enumerate(COSTS)}
    bp, mrun = boot_cold(by[0.005], st)
    log(f"SELECTED EXCL {uname} trades_med={np.median([x['ntr'] for x in st]):.0f} "
        f"range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
        f"rand_excl_trades_med={np.median([x['ntr'] for x in rst]):.0f} boot_open_slots={mrun['n_open']}")
    res = summarize("EXCL", uname, by, rby, lambda c, by=by: seg_year_curve(by[c]), bp)
    res.update(funnel=st_["funnel"], trades_med=float(np.median([x["ntr"] for x in st])),
               trades_min=int(min(x["ntr"] for x in st)), trades_max=int(max(x["ntr"] for x in st)),
               rand_trades_med=float(np.median([x["ntr"] for x in rst])))
    results["excl"][uname] = res
    # 同种子配对增量 (0.5%主判, 三档终值差)
    inc = {}
    for c in COSTS:
        bf = st_["base_by"][c][:, -1]; ef = by[c][:, -1]
        inc[str(c)] = dict(med_diff=float(np.median(ef) - np.median(bf)),
                           paired_diff_med=float(np.median(ef - bf)),
                           paired_diff_p10=float(np.percentile(ef - bf, 10)),
                           paired_diff_p90=float(np.percentile(ef - bf, 90)),
                           paired_ratio_med=float(np.median(ef / bf)),
                           seeds_improved=int((ef > bf).sum()), nseeds=len(bf))
    wb = weekly(st_["base_by"][0.005]); we = weekly(by[0.005])
    t_pair = [stats.ttest_rel(we[k], wb[k]).statistic for k in range(len(we))]
    inc["wk_t_excl_vs_base_med"] = float(np.median(t_pair))
    inc["wk_t_excl_vs_base_p10"] = float(np.percentile(t_pair, 10))
    inc["wk_t_excl_vs_base_p90"] = float(np.percentile(t_pair, 90))
    results["increment"][uname] = inc
    log(f"INCREMENT {uname} " + " ".join(
        f"cost{c}:med_diff={inc[str(c)]['med_diff']:+.4f},paired_diff_med={inc[str(c)]['paired_diff_med']:+.4f}"
        f"[{inc[str(c)]['paired_diff_p10']:+.4f},{inc[str(c)]['paired_diff_p90']:+.4f}],"
        f"paired_ratio_med={inc[str(c)]['paired_ratio_med']:.4f},"
        f"seeds_improved={inc[str(c)]['seeds_improved']}/{inc[str(c)]['nseeds']}" for c in COSTS) +
        f" wk_t_excl_vs_base_med={inc['wk_t_excl_vs_base_med']:.3f}"
        f"[{inc['wk_t_excl_vs_base_p10']:.3f},{inc['wk_t_excl_vs_base_p90']:.3f}]")

for name in ("base", "excl"):
    o, e = results[name]["odd"]["five_pass"], results[name]["even"]["five_pass"]
    verdict = "两半都过" if o == 5 and e == 5 else "任一半不过=降级观察只写文件"
    log(f"VERDICT {name.upper()} odd={o}/5 even={e}/5 full={results[name]['full']['five_pass']}/5 {verdict}")
    results[name]["verdict"] = verdict
log(f"EQW_REF full={EQW['full']['terminal']:.4f} odd={EQW['odd']['terminal']:.4f} even={EQW['even']['terminal']:.4f} nweeks={len(GROUPS)}")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
