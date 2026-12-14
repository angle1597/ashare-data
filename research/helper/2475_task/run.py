#!/usr/bin/env python3
"""2455 冷门只amt版奇偶五线逐线判定 (2452只amt奇1.7629/偶1.8667@0.5%).
复用2452引擎与口径: elig内 amt_raw分位<=0.2 单因子, 8槽各1/8持10日,
信号s收盘->t=s+1开盘入场, 大盘门above[s], 候选先过滤可成交再rng((seed,t))抽,
30种子, 截尾累乘价P, 成本卖出cap*=(1+r-cost), T+1可执行; 分位各宇宙elig内重算.
五线(2394/2380定义, 0.5%主判): 终值中位>1.44 / 两段2021-23与2024-26均>1 /
p10>1 / 随机增量(策略中位-随机elig中位)>0.2 / bootstrap重抽p10>1
(中位种子槽内重抽500次保各槽笔数, rng20261211, 终值=8槽终值均值,
期末未平仓盯市因子固定乘入, 2394 boot_cold原样).
报告门槛: 任一半不过只写文件降级观察; 两半都过才称候选带注记;
不换分半方式、不扫阈值、不选新组合. 全宇宙只作参照不作判定.
复现assert@0.5%: 只amt全1.6415/奇1.7629/偶1.8667 (2452, 4位小数).
试验数: 1变体x3宇宙x30种子(3档并行)+随机3宇宙x30种子+bootstrap3x500; 参数搜索=0.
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
VARIANTS = ["only_amt"]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log(f"PARITY odd={int((parity==1).sum())} even={int((parity==0).sum())}")
log("TRIALS 2sleeves(only_amt30seeds+det_cold1path+rand_elig30seeds)x3univx3costs_parallel param_search=0 threshold_scan=0 split=code_last_digit_only new_pass_claim=0")
log("NOTE 奇偶分别判是否同一赌注; 全宇宙只作参照; 本项不做五线新判定不报新过线正式过线0")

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

def run_sleeve(cands_, mode="random", K=8, Hd=10, nsim=30):
    """2455/2406引擎原样 + 记录每日持仓集(入场后退出前)与入场(t,i)集."""
    if mode == "det": nsim = 1
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0
        daily_hold = []; entries = []
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    if mode == "det":
                        cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                    else:
                        rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
                        entries.append((t, i))
            daily_hold.append(frozenset(h for h in hold if h >= 0))
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, daily_hold=daily_hold, entries=entries,
                            n_open=int(sum(1 for j in range(K) if hold[j] >= 0))))
    return np.array(curves), stats_l

dts = days[s0:e0+1]
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    curves = np.atleast_2d(curves); ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
def daily_ret(curves):
    curves = np.atleast_2d(curves); ext = np.hstack([np.ones((len(curves), 1)), curves])
    return ext[:, 1:]/ext[:, :-1]-1
def corr(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    m = np.isfinite(a) & np.isfinite(b)
    if m.sum() < 3 or a[m].std() == 0 or b[m].std() == 0: return float("nan")
    return float(np.corrcoef(a[m], b[m])[0, 1])
def agg(vals):
    v = np.array(vals, float)
    return dict(med=float(np.median(v)), p10=float(np.percentile(v, 10)),
                p90=float(np.percentile(v, 90)), min=float(v.min()), max=float(v.max()))
def fmt_agg(a, nd=4): return f"med={a['med']:.{nd}f} p10={a['p10']:.{nd}f} p90={a['p90']:.{nd}f}"

def overlap_stats(det_st, other_st):
    """det单路径 vs other每种子: 同日持仓/入场/曾持股票重叠."""
    dh = det_st["daily_hold"]; de = set(det_st["entries"])
    det_ever = set().union(*dh) if dh else set()
    rows = []
    for st in other_st:
        oh = st["daily_hold"]
        inter = np.array([len(a & b) for a, b in zip(dh, oh)], float)
        dsz = np.array([len(a) for a in dh], float); osz = np.array([len(b) for b in oh], float)
        union = dsz + osz - inter
        both = (dsz > 0) & (osz > 0)
        oe = set(st["entries"]); oever = set().union(*oh) if oh else set()
        rows.append(dict(
            days_both=int(both.sum()), det_hold_mean=float(dsz[both].mean()),
            oth_hold_mean=float(osz[both].mean()), inter_mean=float(inter[both].mean()),
            jaccard_mean=float((inter[both]/union[both]).mean()),
            ov_det_pooled=float(inter.sum()/dsz.sum()), ov_oth_pooled=float(inter.sum()/osz.sum()),
            jaccard_pooled=float(inter.sum()/union.sum()),
            days_any=float((inter[both] > 0).mean()), days_ge2=float((inter[both] >= 2).mean()),
            entry_match=len(de & oe), entry_ov_det=len(de & oe)/len(de),
            entry_ov_oth=len(de & oe)/len(oe),
            ever_det=len(det_ever), ever_oth=len(oever), ever_inter=len(det_ever & oever),
            ever_ov_det=len(det_ever & oever)/len(det_ever),
            ever_jaccard=len(det_ever & oever)/len(det_ever | oever)))
    keys = rows[0].keys()
    return {k: agg([r[k] for r in rows]) for k in keys}

EXP_AMT = {"full": 1.6415, "odd": 1.7629, "even": 1.8667}      # 2455 @0.5%中位
EXP_DET = {"full": 3.5854, "odd": 1.8854, "even": 2.2684}      # 2406/2462 @0.5%
EXP_DET_TR = {"full": 622, "odd": 512, "even": 495}
EXP_AMT_TR = 720
results = dict(task="2475 只amt与确定性冷门袖同日重叠率/收益相关奇偶",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0],
                          odd=int((parity == 1).sum()), even=int((parity == 0).sum())),
               costs=list(COSTS), nweeks=len(GROUPS), ndays=e0-s0+1,
               trials="2 sleeves (only_amt 30 seeds + det cold 1 path + rand elig control 30 seeds) x3 univ x3 costs parallel; param_search=0 threshold_scan=0 split=code_last_digit; no new pass claim, formal pass=0",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"]) for u, _ in UNIV},
               rolling_oos="未核实（本项未做滚动样本外）", universes={})
sig_days = list(range(s0-1, e0-1)); gate_open = int(sum(1 for s in sig_days if above[s]))
yr_arr = np.array([int(x[:4]) for x in dts])

for uname, par in UNIV:
    pm = pmask(par); elig = elig_base & pm[None, :]
    pa = pct_within(amt_raw, elig)
    mask_amt = elig & (pa <= 0.2)
    mask_cold = elig & (pct_within(r20, elig) > 0.6) & (pa <= 0.2) & (pct_within(off60, elig) <= 0.2)
    # 候选池包含关系(信号日口径, 构造性)
    cand_amt = int(sum(mask_amt[s].sum() for s in sig_days))
    cand_cold = int(sum(mask_cold[s].sum() for s in sig_days))
    cand_both = int(sum((mask_amt[s] & mask_cold[s]).sum() for s in sig_days))
    trad_amt = int(sum((mask_amt[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))
    trad_cold = int(sum((mask_cold[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))
    log(f"FUNNEL {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} gate_open={gate_open}/{len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_only_amt={cand_amt} cand_cold={cand_cold} cand_both={cand_both} "
        f"cand_cold_in_amt_share={cand_both/cand_cold:.4f} cand_both_of_amt={cand_both/cand_amt:.4f} "
        f"tradable_gateopen only_amt={trad_amt} cold={trad_cold}")
    assert cand_both == cand_cold, "cold candidate pool must be subset of only_amt pool"
    amt_curves, amt_st = run_sleeve(cands_by_entry(mask_amt), "random")
    det_curves, det_st = run_sleeve(cands_by_entry(mask_cold), "det")
    rnd_curves, rnd_st = run_sleeve(cands_by_entry(elig), "random")
    ci05 = COSTS.index(0.005)
    amt_med05 = float(np.median(amt_curves[:, -1, ci05])); det_term05 = float(det_curves[0, -1, ci05])
    amt_tr_med = float(np.median([s["ntr"] for s in amt_st]))
    log(f"BASELINE {uname} only_amt_med05={amt_med05:.4f} expect2455={EXP_AMT[uname]:.4f} "
        f"det_term05={det_term05:.4f} expect2406={EXP_DET[uname]:.4f} "
        f"det_trades={det_st[0]['ntr']} expect={EXP_DET_TR[uname]} amt_trades_med={amt_tr_med:.0f} expect={EXP_AMT_TR}")
    assert abs(amt_med05-EXP_AMT[uname]) < 0.00015, "only_amt baseline FAIL"
    assert abs(det_term05-EXP_DET[uname]) < 0.00015, "det baseline FAIL"
    assert det_st[0]["ntr"] == EXP_DET_TR[uname] and amt_tr_med == EXP_AMT_TR
    ov = overlap_stats(det_st[0], amt_st)
    ov_rnd = overlap_stats(det_st[0], rnd_st)
    for tag, o in (("det_vs_onlyamt", ov), ("det_vs_randctrl", ov_rnd)):
        log(f"OVERLAP {uname} {tag} days_both={o['days_both']['med']:.0f} det_hold_mean={o['det_hold_mean']['med']:.4f} "
            f"oth_hold_mean={o['oth_hold_mean']['med']:.4f} inter_mean={fmt_agg(o['inter_mean'])} "
            f"jaccard_mean={fmt_agg(o['jaccard_mean'])} ov_det_pooled={fmt_agg(o['ov_det_pooled'])} "
            f"ov_oth_pooled={fmt_agg(o['ov_oth_pooled'])} jaccard_pooled={fmt_agg(o['jaccard_pooled'])} "
            f"days_any={fmt_agg(o['days_any'])} days_ge2={fmt_agg(o['days_ge2'])} "
            f"entry_match={fmt_agg(o['entry_match'],1)} entry_ov_det={fmt_agg(o['entry_ov_det'])} "
            f"entry_ov_oth={fmt_agg(o['entry_ov_oth'])} ever_det={o['ever_det']['med']:.0f} ever_oth={fmt_agg(o['ever_oth'],1)} "
            f"ever_inter={fmt_agg(o['ever_inter'],1)} ever_ov_det={fmt_agg(o['ever_ov_det'])} ever_jaccard={fmt_agg(o['ever_jaccard'])}")
    # 收益相关: 三档; 日/周; 原始与对等权超额; 分段日相关@0.5%
    eqw_d = daily_ret(EQW[uname]["curve"])[0]; eqw_w = weekly(EQW[uname]["curve"])[0]
    corr_out = {}
    for ci, cost in enumerate(COSTS):
        det_d = daily_ret(det_curves[0, :, ci])[0]; det_w = weekly(det_curves[0, :, ci])[0]
        amt_d = daily_ret(amt_curves[:, :, ci]); amt_w = weekly(amt_curves[:, :, ci])
        rnd_d = daily_ret(rnd_curves[:, :, ci]); rnd_w = weekly(rnd_curves[:, :, ci])
        rec = dict(
            det_terminal=float(det_curves[0, -1, ci]),
            amt_med=float(np.median(amt_curves[:, -1, ci])),
            amt_p10=float(np.percentile(amt_curves[:, -1, ci], 10)),
            amt_p90=float(np.percentile(amt_curves[:, -1, ci], 90)),
            daily_corr_det_amt=agg([corr(det_d, amt_d[k]) for k in range(30)]),
            weekly_corr_det_amt=agg([corr(det_w, amt_w[k]) for k in range(30)]),
            daily_excess_corr_det_amt=agg([corr(det_d-eqw_d, amt_d[k]-eqw_d) for k in range(30)]),
            weekly_excess_corr_det_amt=agg([corr(det_w-eqw_w, amt_w[k]-eqw_w) for k in range(30)]),
            daily_corr_det_rand=agg([corr(det_d, rnd_d[k]) for k in range(30)]),
            weekly_corr_det_rand=agg([corr(det_w, rnd_w[k]) for k in range(30)]),
            daily_corr_amt_rand=agg([corr(amt_d[k], rnd_d[k]) for k in range(30)]),
            daily_corr_det_eqw=corr(det_d, eqw_d), weekly_corr_det_eqw=corr(det_w, eqw_w),
            daily_corr_amt_eqw=agg([corr(amt_d[k], eqw_d) for k in range(30)]),
            weekly_corr_amt_eqw=agg([corr(amt_w[k], eqw_w) for k in range(30)]),
            daily_vol_det=float(det_d.std(ddof=1)),
            daily_vol_amt=agg([float(amt_d[k].std(ddof=1)) for k in range(30)]),
            beta_amt_on_det=agg([float(np.cov(amt_d[k], det_d, ddof=1)[0, 1]/np.var(det_d, ddof=1)) for k in range(30)]))
        if cost == 0.005:
            for tag, m in (("seg21_23", yr_arr <= 2023), ("seg24_26", yr_arr >= 2024),
                           ("y2026", yr_arr == 2026)):
                rec[f"daily_corr_{tag}"] = agg([corr(det_d[m], amt_d[k][m]) for k in range(30)])
                rec[f"daily_excess_corr_{tag}"] = agg([corr(det_d[m]-eqw_d[m], amt_d[k][m]-eqw_d[m]) for k in range(30)])
                rec[f"ndays_{tag}"] = int(m.sum())
        corr_out[str(cost)] = rec
        log(f"CORR {uname} cost={cost} det_term={rec['det_terminal']:.4f} amt_med={rec['amt_med']:.4f} "
            f"daily_det_amt={fmt_agg(rec['daily_corr_det_amt'])} weekly_det_amt={fmt_agg(rec['weekly_corr_det_amt'])} "
            f"daily_excess={fmt_agg(rec['daily_excess_corr_det_amt'])} weekly_excess={fmt_agg(rec['weekly_excess_corr_det_amt'])} "
            f"daily_det_rand={fmt_agg(rec['daily_corr_det_rand'])} weekly_det_rand={fmt_agg(rec['weekly_corr_det_rand'])} "
            f"daily_amt_rand={fmt_agg(rec['daily_corr_amt_rand'])} "
            f"det_eqw_d={rec['daily_corr_det_eqw']:.4f} det_eqw_w={rec['weekly_corr_det_eqw']:.4f} "
            f"amt_eqw_d={fmt_agg(rec['daily_corr_amt_eqw'])} amt_eqw_w={fmt_agg(rec['weekly_corr_amt_eqw'])} "
            f"vol_det={rec['daily_vol_det']:.4f} vol_amt={fmt_agg(rec['daily_vol_amt'])} beta_amt_on_det={fmt_agg(rec['beta_amt_on_det'])}")
        if cost == 0.005:
            for tag in ("seg21_23", "seg24_26", "y2026"):
                log(f"CORR_SEG {uname} {tag} ndays={rec[f'ndays_{tag}']} daily={fmt_agg(rec[f'daily_corr_{tag}'])} "
                    f"daily_excess={fmt_agg(rec[f'daily_excess_corr_{tag}'])}")
    results["universes"][uname] = dict(
        funnel=dict(elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
                    cand_only_amt=cand_amt, cand_cold=cand_cold, cand_both=cand_both,
                    tradable_only_amt=trad_amt, tradable_cold=trad_cold, gate_open=gate_open),
        baseline=dict(only_amt_med05=amt_med05, det_term05=det_term05,
                      det_trades=det_st[0]["ntr"], amt_trades_med=amt_tr_med),
        overlap_det_vs_onlyamt=ov, overlap_det_vs_randctrl=ov_rnd, corr=corr_out)

o = results["universes"]["odd"]; e = results["universes"]["even"]
log(f"VERDICT_INPUT odd ov_det_pooled_med={o['overlap_det_vs_onlyamt']['ov_det_pooled']['med']:.4f} "
    f"jaccard_pooled_med={o['overlap_det_vs_onlyamt']['jaccard_pooled']['med']:.4f} "
    f"daily_corr_med={o['corr']['0.005']['daily_corr_det_amt']['med']:.4f} "
    f"daily_excess_med={o['corr']['0.005']['daily_excess_corr_det_amt']['med']:.4f} | "
    f"even ov_det_pooled_med={e['overlap_det_vs_onlyamt']['ov_det_pooled']['med']:.4f} "
    f"jaccard_pooled_med={e['overlap_det_vs_onlyamt']['jaccard_pooled']['med']:.4f} "
    f"daily_corr_med={e['corr']['0.005']['daily_corr_det_amt']['med']:.4f} "
    f"daily_excess_med={e['corr']['0.005']['daily_excess_corr_det_amt']['med']:.4f}")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("NO_NEW_PASS 本项不报新过线 正式过线0 纸面回测不动真钱不下单")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh: json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh: fh.write("\n".join(LINES)+"\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
