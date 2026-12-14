#!/usr/bin/env python3
"""2509 确定性冷门袖周收益尾部奇偶: 单袖周分位/最差10周/周VaR与open_low及等权对照,
判选票方式是否改尾部(只描述尾部)。

口径: 两袖同候选池(2504 assert掩码恒等): elig(主板/逐日真实isST剔除/含退市,traded,
nhist>=120,bad60==0,r20/off60有限,raw close>=3,amt_raw>0,分位各半elig内重算)内
r20分位>0.6 & off60分位<=0.2 & amt_raw分位<=0.2; 大盘门above[s](全主板等权>MA20,
门开817/1430)才开仓; 8槽各1/8持10日,信号s收盘->t=s+1开盘入(可成交先过滤剔已持仓),
t+10收盘卖跌停/停牌顺延,截尾累乘价P,成本卖出cap*=(1+r-cost)三档0.25/0.5/1%
(0.5%主判),T+1可执行。唯一差别选票: det=amt_raw[s]升序(同值代码序)单路径;
open_low=rng((seed,t))随机抽(seed0..29)。
尾部口径(同2505): 全期2021-01-04..2026-11-30 ISO年-周周收益(nweeks=303,周收益=
该周末日净值/上周末日净值-1,首周以1为基),历史分位p1/p5/p10/p50/p90/p95
(np.percentile线性插值),周VaR95=-p5/VaR99=-p1,ES95/ES99=<=对应分位周均值取负,
最差10周(ISO周+同周对照),均值/标准差/负周/零周占比。det为单账户单路径;
open_low对照两层缺一不可:(a)30种子逐日中位曲线尾部(2505口径,平滑偏乐观)
(b)逐种子尾部指标分布+合并种子-周(9090,同周相关非独立),报det指标在逐种子
分布中的位置(高于/深于多少种子)——单路径vs单路径才是选票方式尾部对照。
等权=同半main&traded&~bad日均Rc复利未扣成本,同一ISO周口径。
判定逻辑(事前): 若det的VaR/最差周落在open逐种子分布内部(非极端分位)且与
中位曲线差同量级于种子间离散,则选票方式未可辨地改尾部,尾部由候选池/门/
占用决定;det系统性落在分布外才称选票改尾部。不立规则、不扫阈值、不换分半
(代码末位奇偶)、不选档、不升级;两袖同源(2504同一赌注),规则看过全期后形成
(2492选择偏差注记),正式过线=0,纸面不动真钱不下单。
验收assert: det@0.5%奇1.8854(512笔)/偶2.2684(495笔)(2406/2486/2504);
open_low@0.5%奇1.8033/偶2.2007(2492);open中位曲线周尾部@0.5%复现2505
(奇VaR95 0.0339/VaR99 0.0610/最差-0.0735,偶0.0311/0.0458/-0.0712);
漏斗奇elig1999421/cand4368/trad2940、偶1913930/3954/2822;等权奇1.3569/
偶1.3691;拼接open奇1.4982/偶1.5288、det奇1.5616/偶1.5436(2504)、
随机1.1220/1.1339、等权连乘1.1152/1.1252(2499)。sha256 assert。
试验数: 2袖x2半x(全期open30+det1+随机30+逐年2024-26 open20x3+rand20x3+det1x3)
3档并行;参数/阈值/排序搜索=0。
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
COSTS = (0.0025, 0.005, 0.01); CI = 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS 2sleevesx2halvesx(full open30+det1+rand30 + yearly2024-26 open20x3+rand20x3+det1x3) tail_descriptive_only=1 "
    "3costs_parallel param_search=0 threshold_scan=0 weight_search=0 sort_search=0 split=code_last_digit_only")
log("NOTE 2509 det single-path weekly tail vs open_low (median-curve 2505 caliber + per-seed distribution) and EQW; candidate masks identical (2504); only selection differs "
    "(rng shuffle vs amt_raw ascending); selection-bias note (2492); formal_pass=0; paper only")

Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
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
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
exec_ok = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)

def half_mret(par):
    m = main & (parity == par)[None, :] & traded & ~bad & (np.arange(T)[:, None] > 0)
    return np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])

def cand_lists(mask):
    cands = [None]*T
    for t in range(1, T):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask[s] & exec_ok[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_segment(cands, a, b, nsim, mode):
    """2499 run_segment原样(mode=rand) + 2486确定性选票(mode=det,nsim=1);
    另记录入选(t,i)与每日收盘持仓集合。entries a<=t<b, curve a..b."""
    K = 8; nc = len(COSTS); curves = []; ntrs = []; nents = []
    entries_all = []; holds_all = []
    costs = np.array(COSTS)
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; entries = []; holds = []
        for t in range(a, b+1):
            if t < b and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands[t] if int(i) not in held]
                    if cl:
                        if mode == "det":
                            cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                        else:
                            rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                        for j, i in zip(free, cl):
                            hold[j] = i; exd[j] = t+10; nent += 1
                            ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
                            entries.append((t, i))
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                    r_ = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r_-costs); hold[j] = -1; ntr += 1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-a] = v.sum(0)
            holds.append(frozenset(h for h in hold if h >= 0))
        curves.append(eq); ntrs.append(ntr); nents.append(nent)
        entries_all.append(entries); holds_all.append(holds)
    return np.array(curves), np.array(ntrs), np.array(nents), entries_all, holds_all

years = list(range(2021, 2027))
seg = {}
for y in years:
    idx = [i for i in range(s0, e0+1) if yrs[i] == y]
    seg[y] = (idx[0], idx[-1])
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
log(f"FUNNEL gate_above_s_days={gate_open}/{len(sig_days)} signal_window={days[sig_days[0]]}..{days[sig_days[-1]]}")

def weekly(curve, a, b):
    dts = pd.to_datetime(days[a:b+1]); iso = dts.isocalendar()
    wk = iso["year"].astype(str) + "-" + iso["week"].astype(str).str.zfill(2)
    groups = list(wk.groupby(wk.values).indices.values())
    ext = np.concatenate([[1.0], curve])
    wr = np.array([ext[idx[-1]+1]/ext[idx[0]]-1 for idx in groups])
    assert abs(np.prod(1+wr) - curve[-1]) < 1e-9, "weekly product != terminal"
    return wr

def daily_ret(curve):
    ext = np.concatenate([[1.0], curve]); return ext[1:]/ext[:-1]-1

def dist(x):
    x = np.asarray(x, float)
    return dict(med=float(np.median(x)), p10=float(np.percentile(x, 10)),
                p90=float(np.percentile(x, 90)), min=float(x.min()), max=float(x.max()),
                mean=float(x.mean()))

def corr(x, y):
    return float(np.corrcoef(x, y)[0, 1])

def weekly_labels(a, b):
    dts = pd.to_datetime(days[a:b+1]); iso = dts.isocalendar()
    wk = iso["year"].astype(str) + "-" + iso["week"].astype(str).str.zfill(2)
    return list(dict.fromkeys(wk.values))

def tail_stats(wr):
    wr = np.asarray(wr, float)
    qs = {f"p{q}": float(np.percentile(wr, q)) for q in (1, 5, 10, 50, 90, 95)}
    return dict(nweeks=int(len(wr)), mean=float(wr.mean()), std=float(wr.std(ddof=1)),
                min=float(wr.min()), max=float(wr.max()),
                neg_share=float((wr < 0).mean()), zero_share=float((wr == 0).mean()),
                **qs, var95=-qs["p5"], var99=-qs["p1"],
                es95=float(-wr[wr <= qs["p5"]].mean()), es99=float(-wr[wr <= qs["p1"]].mean()),
                n_le_p5=int((wr <= qs["p5"]).sum()), n_le_p1=int((wr <= qs["p1"]).sum()),
                worst10_mean=float(np.sort(wr)[:10].mean()))

def tail_log(tag, hname, cost, ts, extra=""):
    log(f"{tag} {hname} cost={cost} nweeks={ts['nweeks']} mean={ts['mean']:.5f} std={ts['std']:.5f} "
        f"p1={ts['p1']:.4f} p5={ts['p5']:.4f} p10={ts['p10']:.4f} p50={ts['p50']:.4f} "
        f"p90={ts['p90']:.4f} p95={ts['p95']:.4f} min={ts['min']:.4f} max={ts['max']:.4f} "
        f"neg_share={ts['neg_share']:.4f} zero_share={ts['zero_share']:.4f} "
        f"VaR95={ts['var95']:.4f} VaR99={ts['var99']:.4f} "
        f"ES95={ts['es95']:.4f}(n={ts['n_le_p5']}) ES99={ts['es99']:.4f}(n={ts['n_le_p1']}) "
        f"worst10_mean={ts['worst10_mean']:.4f}{extra}")

def sleeve_stats(curves, ntrs, nents, eqw_curve, rand_curves):
    """curves (nsim,ndays,3); det时nsim=1, med=p10=p90=单路径值."""
    dts_full = days[s0:e0+1]
    def ratio_med(cur, y0, y1):
        idx = [i for i, x in enumerate(dts_full) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        return float(np.median(cur[:, idx[-1]]/base))
    we = weekly(eqw_curve, s0, e0)
    wr_med_curve = np.median(rand_curves[:, :, CI], axis=0)
    wr = weekly(wr_med_curve, s0, e0)
    by_cost = []
    for c, cost in enumerate(COSTS):
        cur = curves[:, :, c]; rcur = rand_curves[:, :, c]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        rec = dict(cost=cost, med=float(np.median(cur[:, -1])),
                   p10=float(np.percentile(cur[:, -1], 10)), p90=float(np.percentile(cur[:, -1], 90)),
                   mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                   segs=[ratio_med(cur, 2021, 2023), ratio_med(cur, 2024, 2026)],
                   yearly=[ratio_med(cur, y, y) for y in years],
                   eqw_terminal=float(eqw_curve[-1]),
                   diff_vs_eqw=float(np.median(cur[:, -1]) - eqw_curve[-1]),
                   ratio_vs_eqw=float(np.median(cur[:, -1]) / eqw_curve[-1]),
                   rand_med=float(np.median(rcur[:, -1])),
                   rand_p10=float(np.percentile(rcur[:, -1], 10)),
                   rand_p90=float(np.percentile(rcur[:, -1], 90)),
                   rand_inc=float(np.median(cur[:, -1]) - np.median(rcur[:, -1])))
        by_cost.append(rec)
    t0, te, tr = [], [], []
    for k in range(len(curves)):
        wk_ = weekly(curves[k, :, CI], s0, e0)
        t0.append(float(stats.ttest_1samp(wk_, 0).statistic))
        te.append(float(stats.ttest_rel(wk_, we).statistic))
        tr.append(float(stats.ttest_rel(wk_, wr).statistic))
    # 随机对照周t的同种子配对口径(open_low同2499: vs同种子随机曲线)
    tr_same = []
    if len(curves) == len(rand_curves):
        for k in range(len(curves)):
            tr_same.append(float(stats.ttest_rel(weekly(curves[k, :, CI], s0, e0),
                                                 weekly(rand_curves[k, :, CI], s0, e0)).statistic))
    return dict(by_cost=by_cost, trades_med=float(np.median(ntrs)),
                trades_min=int(ntrs.min()), trades_max=int(ntrs.max()),
                entries_med=float(np.median(nents)), nweeks=int(len(we)),
                wk_t_vs0=dist(t0), wk_t_vsEQW=dist(te),
                wk_t_vsRANDmedcurve=dist(tr),
                wk_t_vsRANDsameseed=dist(tr_same) if tr_same else None)

EXPECT = {"odd": dict(open_med=1.8033, det=1.8854, det_trades=512, eqw=1.3569,
                      elig=1999421, cand=4368, trad=2940, splice=1.4982,
                      rand_splice=1.1220, eqw_prod=1.1152, det_splice=1.5616,
                      open_var95=0.0339, open_var99=0.0610, open_worst=-0.0735),
          "even": dict(open_med=2.2007, det=2.2684, det_trades=495, eqw=1.3691,
                       elig=1913930, cand=3954, trad=2822, splice=1.5288,
                       rand_splice=1.1339, eqw_prod=1.1252, det_splice=1.5436,
                       open_var95=0.0311, open_var99=0.0458, open_worst=-0.0712)}
results = dict(task="2509 deterministic cold sleeve weekly-return tail odd/even vs open_low and EQW, descriptive only, formal_pass=0",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=e0-s0+1,
                          odd=int((main&(parity==1)).sum()), even=int((main&(parity==0)).sum())),
               costs=list(COSTS),
               trials="2sleevesx2halvesx(full open30+det1+rand30+yearly2024-26 open20x3+rand20x3+det1x3) "
                      "3costs parallel; param/threshold/weight/sort search=0; split=code_last_digit",
               tail_def="ISO year-week returns nweeks=303; VaR95=-p5 VaR99=-p1 historical percentile; "
                        "ES neg mean <=quantile; det=single path; open_low=median-curve (2505) + per-seed "
                        "tail distribution + pooled seed-weeks (correlated); eqw same half/weeks; "
                        "det position within per-seed distribution is the selection-rule tail comparison; "
                        "no rule/threshold/split change; no upgrade; same candidate pool (2504)",
               halves={})

for hname, par in [("odd", 1), ("even", 0)]:
    exp = EXPECT[hname]
    log(f"===== HALF {hname} parity={par} main_n={int((main&(parity==par)).sum())} =====")
    elig = elig_base & (parity == par)[None, :]
    pr, pa, po = pct_within(r20, elig), pct_within(amt_raw, elig), pct_within(off60, elig)
    mask_open = elig & (pr > 0.6) & (po <= 0.2) & (pa <= 0.2)          # 2499式序
    mask_det = elig & (pr > 0.6) & (pa <= 0.2) & (po <= 0.2)           # 2486式序
    elig_sd = int(sum(elig[s].sum() for s in sig_days))
    cand_o = int(sum(mask_open[s].sum() for s in sig_days))
    cand_d = int(sum(mask_det[s].sum() for s in sig_days))
    trad_o = int(sum((mask_open[s] & exec_ok[s+1]).sum() for s in sig_days if above[s]))
    trad_d = int(sum((mask_det[s] & exec_ok[s+1]).sum() for s in sig_days if above[s]))
    log(f"FUNNEL {hname} elig_stockdays={elig_sd} cand_open={cand_o} cand_det={cand_d} "
        f"gate_open_days={gate_open}/{len(sig_days)} tradable_open={trad_o} tradable_det={trad_d}")
    assert (elig_sd, cand_o, trad_o) == (exp["elig"], exp["cand"], exp["trad"]), "2492 funnel mismatch STOP"
    assert cand_d == exp["cand"] and trad_d == exp["trad"], "2486 funnel mismatch STOP"

    # ---- 重叠层1/2: 候选(信号日)与门开可成交(入场日) ----
    def overlap_layer(get_a, get_b, day_list):
        inter = union = na = nb = same_days = nonempty = 0
        jac_days = []
        for s in day_list:
            A = set(np.where(get_a(s))[0].tolist()); B = set(np.where(get_b(s))[0].tolist())
            inter += len(A & B); union += len(A | B); na += len(A); nb += len(B)
            if A == B: same_days += 1
            if A | B:
                nonempty += 1; jac_days.append(len(A & B)/len(A | B))
        return dict(na=na, nb=nb, inter=inter, union=union,
                    jaccard=inter/union if union else None,
                    inter_over_a=inter/na if na else None, inter_over_b=inter/nb if nb else None,
                    ndays=len(day_list), same_set_days=same_days,
                    same_set_frac=same_days/len(day_list), nonempty_days=nonempty,
                    daily_jaccard_mean=float(np.mean(jac_days)) if jac_days else None,
                    daily_jaccard_med=float(np.median(jac_days)) if jac_days else None)
    ov_cand = overlap_layer(lambda s: mask_open[s], lambda s: mask_det[s], sig_days)
    entry_days = [s+1 for s in sig_days if above[s]]
    ov_trad = overlap_layer(lambda t: mask_open[t-1] & exec_ok[t],
                            lambda t: mask_det[t-1] & exec_ok[t], entry_days)
    for nm, ov in (("CAND", ov_cand), ("TRAD", ov_trad)):
        log(f"OVERLAP_{nm} {hname} na={ov['na']} nb={ov['nb']} inter={ov['inter']} union={ov['union']} "
            f"jaccard={ov['jaccard']:.4f} inter_over_open={ov['inter_over_a']:.4f} "
            f"inter_over_det={ov['inter_over_b']:.4f} same_set_days={ov['same_set_days']}/{ov['ndays']} "
            f"daily_jaccard_mean={ov['daily_jaccard_mean']:.4f} med={ov['daily_jaccard_med']:.4f} "
            f"nonempty_days={ov['nonempty_days']}")
    mask_identical = bool(np.array_equal(mask_open, mask_det))
    log(f"MASK_IDENTICAL {hname} full_panel_array_equal={mask_identical}")
    assert mask_identical, "masks differ - verdict logic branch changes, STOP and rethink"

    hmret = half_mret(par)
    eqw_curve = np.cumprod(1+hmret[s0:e0+1])
    ext_eq = np.concatenate([[1.0], eqw_curve])
    eqw_mdd = float((ext_eq/np.maximum.accumulate(ext_eq)-1).min())
    assert round(float(eqw_curve[-1]), 4) == exp["eqw"], "EQW repro mismatch STOP"
    log(f"EQW {hname} terminal={eqw_curve[-1]:.4f} mdd={eqw_mdd:.4f} expect={exp['eqw']}")

    cands = cand_lists(mask_open); rand_cands = cand_lists(elig)
    curves, ntrs, nents, entries_o, holds_o = run_segment(cands, s0, e0, 30, "rand")
    dcurves, dntrs, dnents, entries_d, holds_d = run_segment(cand_lists(mask_det), s0, e0, 1, "det")
    rcurves, rntrs, rnents, _, _ = run_segment(rand_cands, s0, e0, 30, "rand")
    open_st = sleeve_stats(curves, ntrs, nents, eqw_curve, rcurves)
    det_st = sleeve_stats(dcurves, dntrs, dnents, eqw_curve, rcurves)
    for nm, st in (("OPEN", open_st), ("DET", det_st)):
        for rec in st["by_cost"]:
            log(f"FULL_{nm} {hname} cost={rec['cost']} med={rec['med']:.4f} p10={rec['p10']:.4f} "
                f"p90={rec['p90']:.4f} mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
                f"seg21-23={rec['segs'][0]:.4f} seg24-26={rec['segs'][1]:.4f} "
                f"yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in zip(years, rec["yearly"])) +
                f" eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} "
                f"ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} rand_med={rec['rand_med']:.4f} "
                f"rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f} "
                f"rand_inc={rec['rand_inc']:+.4f} trades_med={st['trades_med']:g} "
                f"trades_range={st['trades_min']}..{st['trades_max']} entries_med={st['entries_med']:g}")
        log(f"FULL_WEEKLY_{nm} {hname} nweeks={st['nweeks']} wk_t_vs0_med={st['wk_t_vs0']['med']:.3f} "
            f"wk_t_vsEQW_med={st['wk_t_vsEQW']['med']:.3f} wk_t_vsEQW_p10={st['wk_t_vsEQW']['p10']:.3f} "
            f"wk_t_vsEQW_p90={st['wk_t_vsEQW']['p90']:.3f} "
            f"wk_t_vsRANDmedcurve_med={st['wk_t_vsRANDmedcurve']['med']:.3f} "
            + (f"wk_t_vsRANDsameseed_med={st['wk_t_vsRANDsameseed']['med']:.3f}" if st['wk_t_vsRANDsameseed'] else "wk_t_vsRANDsameseed=NA(det单路径)"))
    assert round(open_st["by_cost"][CI]["med"], 4) == exp["open_med"], "2492 open repro mismatch STOP"
    assert round(det_st["by_cost"][CI]["med"], 4) == exp["det"], "2406 det repro mismatch STOP"
    assert int(dntrs[0]) == exp["det_trades"], "det trades mismatch STOP"
    log(f"REPRO_ASSERT {hname} open_med05={open_st['by_cost'][CI]['med']:.4f} expect2492={exp['open_med']} "
        f"det05={det_st['by_cost'][CI]['med']:.4f} expect2406={exp['det']} det_trades={int(dntrs[0])}")

    # ---- 重叠层3/4: 入选与持仓(open每种子 vs det) ----
    det_entry_set = set(entries_d[0]); det_hold_sd = sum(len(h) for h in holds_d[0])
    ent_jac, ent_over_o, ent_over_d, ent_inter = [], [], [], []
    hold_jac, hold_over_o, hold_over_d, hold_inter, hold_any = [], [], [], [], []
    for k in range(30):
        A = set(entries_o[k]); inter = len(A & det_entry_set)
        ent_inter.append(inter); ent_jac.append(inter/len(A | det_entry_set))
        ent_over_o.append(inter/len(A)); ent_over_d.append(inter/len(det_entry_set))
        hi = sum(len(holds_o[k][i] & holds_d[0][i]) for i in range(e0-s0+1))
        hu = sum(len(holds_o[k][i] | holds_d[0][i]) for i in range(e0-s0+1))
        ho = sum(len(h) for h in holds_o[k])
        hold_inter.append(hi); hold_jac.append(hi/hu)
        hold_over_o.append(hi/ho); hold_over_d.append(hi/det_hold_sd)
        hold_any.append(np.mean([len(holds_o[k][i] & holds_d[0][i]) > 0
                                 for i in range(e0-s0+1)]))
    ov_entry = dict(det_entries=len(det_entry_set), inter=dist(ent_inter),
                    jaccard=dist(ent_jac), inter_over_open=dist(ent_over_o),
                    inter_over_det=dist(ent_over_d),
                    open_entries_med=float(np.median([len(e) for e in entries_o])))
    ov_hold = dict(det_hold_stockdays=det_hold_sd, inter=dist(hold_inter),
                   jaccard_pooled=dist(hold_jac), inter_over_open=dist(hold_over_o),
                   inter_over_det=dist(hold_over_d), frac_days_any_overlap=dist(hold_any),
                   open_hold_stockdays_med=float(np.median(
                       [sum(len(h) for h in holds_o[k]) for k in range(30)])))
    log(f"OVERLAP_ENTRY {hname} open_entries_med={ov_entry['open_entries_med']:g} det_entries={len(det_entry_set)} "
        f"inter_med={ov_entry['inter']['med']:g} inter_p10={ov_entry['inter']['p10']:.1f} inter_p90={ov_entry['inter']['p90']:.1f} "
        f"jaccard_med={ov_entry['jaccard']['med']:.4f} jaccard_p10={ov_entry['jaccard']['p10']:.4f} jaccard_p90={ov_entry['jaccard']['p90']:.4f} "
        f"inter_over_open_med={ov_entry['inter_over_open']['med']:.4f} inter_over_det_med={ov_entry['inter_over_det']['med']:.4f}")
    log(f"OVERLAP_HOLD {hname} open_hold_stockdays_med={ov_hold['open_hold_stockdays_med']:g} det_hold_stockdays={det_hold_sd} "
        f"inter_med={ov_hold['inter']['med']:g} jaccard_pooled_med={ov_hold['jaccard_pooled']['med']:.4f} "
        f"jaccard_p10={ov_hold['jaccard_pooled']['p10']:.4f} jaccard_p90={ov_hold['jaccard_pooled']['p90']:.4f} "
        f"inter_over_open_med={ov_hold['inter_over_open']['med']:.4f} inter_over_det_med={ov_hold['inter_over_det']['med']:.4f} "
        f"frac_days_any_overlap_med={ov_hold['frac_days_any_overlap']['med']:.4f}")

    # ---- 收益相关(0.5%主判; 另两档终值已在FULL行) ----
    det_curve = dcurves[0, :, CI]; det_dr = daily_ret(det_curve)
    det_wr = weekly(det_curve, s0, e0)
    eqw_dr = daily_ret(eqw_curve); eqw_wr = weekly(eqw_curve, s0, e0)
    med_curve = np.median(curves[:, :, CI], axis=0)
    c_daily, c_weekly, c_daily_sp, c_ex_d, c_ex_w, beta = [], [], [], [], [], []
    for k in range(30):
        dr = daily_ret(curves[k, :, CI]); wr = weekly(curves[k, :, CI], s0, e0)
        c_daily.append(corr(dr, det_dr)); c_weekly.append(corr(wr, det_wr))
        c_daily_sp.append(float(stats.spearmanr(dr, det_dr).statistic))
        c_ex_d.append(corr(dr-eqw_dr, det_dr-eqw_dr))
        c_ex_w.append(corr(wr-eqw_wr, det_wr-eqw_wr))
        beta.append(float(np.polyfit(det_dr, dr, 1)[0]))
    seedseed = [corr(daily_ret(curves[i, :, CI]), daily_ret(curves[j, :, CI]))
                for i in range(30) for j in range(i+1, 30)]
    corr_rec = dict(
        daily_pearson=dist(c_daily), weekly_pearson=dist(c_weekly),
        daily_spearman=dist(c_daily_sp), excess_daily=dist(c_ex_d),
        excess_weekly=dist(c_ex_w), beta_open_on_det_daily=dist(beta),
        medcurve_daily=corr(daily_ret(med_curve), det_dr),
        medcurve_weekly=corr(weekly(med_curve, s0, e0), det_wr),
        medcurve_excess_daily=corr(daily_ret(med_curve)-eqw_dr, det_dr-eqw_dr),
        medcurve_excess_weekly=corr(weekly(med_curve, s0, e0)-eqw_wr, det_wr-eqw_wr),
        seed_seed_daily=dist(seedseed),
        det_vs_eqw_daily=corr(det_dr, eqw_dr), det_vs_eqw_weekly=corr(det_wr, eqw_wr),
        open_med_vs_eqw_daily=corr(daily_ret(med_curve), eqw_dr),
        ndays=int(e0-s0+1), nweeks=int(len(det_wr)))
    log(f"CORR {hname} cost=0.005 ndays={corr_rec['ndays']} nweeks={corr_rec['nweeks']} "
        f"daily_pearson_med={corr_rec['daily_pearson']['med']:.4f} p10={corr_rec['daily_pearson']['p10']:.4f} p90={corr_rec['daily_pearson']['p90']:.4f} "
        f"weekly_pearson_med={corr_rec['weekly_pearson']['med']:.4f} p10={corr_rec['weekly_pearson']['p10']:.4f} p90={corr_rec['weekly_pearson']['p90']:.4f} "
        f"daily_spearman_med={corr_rec['daily_spearman']['med']:.4f} "
        f"excess_daily_med={corr_rec['excess_daily']['med']:.4f} excess_weekly_med={corr_rec['excess_weekly']['med']:.4f} "
        f"beta_med={corr_rec['beta_open_on_det_daily']['med']:.4f} "
        f"medcurve_daily={corr_rec['medcurve_daily']:.4f} medcurve_weekly={corr_rec['medcurve_weekly']:.4f} "
        f"medcurve_excess_daily={corr_rec['medcurve_excess_daily']:.4f} medcurve_excess_weekly={corr_rec['medcurve_excess_weekly']:.4f} "
        f"seed_seed_daily_med={corr_rec['seed_seed_daily']['med']:.4f} seed_seed_p10={corr_rec['seed_seed_daily']['p10']:.4f} seed_seed_p90={corr_rec['seed_seed_daily']['p90']:.4f} "
        f"det_vs_eqw_daily={corr_rec['det_vs_eqw_daily']:.4f} open_med_vs_eqw_daily={corr_rec['open_med_vs_eqw_daily']:.4f}")
    # 两段/逐年日相关(中位曲线)
    dts_full = days[s0:e0+1]
    seg_corr, yr_corr = {}, {}
    for nm, (y0, y1) in (("2021-23", (2021, 2023)), ("2024-26", (2024, 2026))):
        idx = [i for i, x in enumerate(dts_full) if y0 <= int(x[:4]) <= y1]
        seg_corr[nm] = corr(daily_ret(med_curve)[idx], det_dr[idx])
    for y in years:
        idx = [i for i, x in enumerate(dts_full) if int(x[:4]) == y]
        yr_corr[str(y)] = corr(daily_ret(med_curve)[idx], det_dr[idx])
    corr_rec["seg_daily_medcurve"] = seg_corr; corr_rec["year_daily_medcurve"] = yr_corr
    log(f"CORR_SEG {hname} " + " ".join(f"{k}={v:.4f}" for k, v in seg_corr.items()) +
        " years=" + ",".join(f"{y}:{yr_corr[str(y)]:.4f}" for y in years) + " (open中位曲线日收益)")
    det_pctile = float((curves[:, -1, CI] < det_curve[-1]).mean())
    log(f"DET_IN_OPEN_DIST {hname} det_terminal05={det_curve[-1]:.4f} open_med={np.median(curves[:,-1,CI]):.4f} "
        f"open_p10={np.percentile(curves[:,-1,CI],10):.4f} open_p90={np.percentile(curves[:,-1,CI],90):.4f} "
        f"frac_open_seeds_below_det={det_pctile:.4f}")

    # ---- 滚动拼接2024-26(逐年独立; open/rand seeds0-19, det单路径) ----
    splice = {}
    for nm, cd, nsim, mode in (("open", cands, 20, "rand"), ("rand", rand_cands, 20, "rand"),
                               ("det", cand_lists(mask_det), 1, "det")):
        yr_med, yr_med_costs, yr_curves_med = [], [], []
        for y in (2024, 2025, 2026):
            a, b = seg[y]
            cv, nt, ne, _, _ = run_segment(cd, a, b, nsim, mode)
            yr_med.append(float(np.median(cv[:, -1, CI])))
            yr_med_costs.append([float(np.median(cv[:, -1, c])) for c in range(3)])
            yr_curves_med.append(np.median(cv[:, :, CI], axis=0))
        prod_costs = [float(np.prod([yr_med_costs[i][c] for i in range(3)])) for c in range(3)]
        w_all = np.concatenate([weekly(yr_curves_med[i], *seg[y])
                                for i, y in enumerate((2024, 2025, 2026))])
        splice[nm] = dict(yearly_med=yr_med, prod=float(np.prod(yr_med)),
                          prod_by_cost=prod_costs, weekly=w_all)
        log(f"SPLICE_{nm.upper()} {hname} yearly_med=" + ",".join(f"{v:.4f}" for v in yr_med) +
            f" prod={splice[nm]['prod']:.4f} prod_costs={[round(x,4) for x in prod_costs]}")
    eqw_year = {y: float(np.prod(1+hmret[seg[y][0]:seg[y][1]+1])) for y in years}
    eqw_prod = float(np.prod([eqw_year[y] for y in (2024, 2025, 2026)]))
    w_eq = np.concatenate([weekly(np.cumprod(1+hmret[seg[y][0]:seg[y][1]+1]), *seg[y])
                           for y in (2024, 2025, 2026)])
    log(f"SPLICE_EQW {hname} yearly=" + ",".join(f"{eqw_year[y]:.4f}" for y in (2024, 2025, 2026)) +
        f" prod={eqw_prod:.4f} nweeks_splice={len(w_eq)}")
    assert round(splice["open"]["prod"], 4) == exp["splice"], "2499 splice mismatch STOP"
    assert round(splice["rand"]["prod"], 4) == exp["rand_splice"], "2499 rand splice mismatch STOP"
    assert round(splice["det"]["prod"], 4) == exp["det_splice"], "2504 det splice mismatch STOP"
    assert round(eqw_prod, 4) == exp["eqw_prod"], "2499 eqw prod mismatch STOP"
    splice_t = {}
    for nm in ("open", "det"):
        r = stats.ttest_rel(splice[nm]["weekly"], w_eq)
        splice_t[nm] = dict(t=float(r.statistic), p=float(r.pvalue),
                            mean_diff=float(np.mean(splice[nm]["weekly"]-w_eq)))
        log(f"SPLICE_WEEKLY_T {hname} {nm} vsEQW t={splice_t[nm]['t']:.3f} p={splice_t[nm]['p']:.4f} "
            f"mean_diff={splice_t[nm]['mean_diff']:.5f} nweeks={len(w_eq)} prod={splice[nm]['prod']:.4f} eqw_prod={eqw_prod:.4f} "
            f"diff={splice[nm]['prod']-eqw_prod:+.4f} ratio={splice[nm]['prod']/eqw_prod:.4f}")
    splice_corr_w = corr(splice["open"]["weekly"], splice["det"]["weekly"])
    log(f"SPLICE_CORR {hname} weekly_open_medcurve_vs_det={splice_corr_w:.4f} nweeks={len(w_eq)}")


    # ---- 周收益尾部(本项唯一新增,只描述): det单路径 vs open中位曲线/逐种子 vs 等权 ----
    labels = weekly_labels(s0, e0)
    assert len(labels) == 303, "week labels mismatch STOP"
    eqw_wr_full = weekly(eqw_curve, s0, e0)
    eqw_tail = tail_stats(eqw_wr_full)
    tail_log("TAIL_EQW", hname, "nocost", eqw_tail)
    tail_by_cost = []
    det_wr05 = open_med_wr05 = None
    for c, cost in enumerate(COSTS):
        d_wr = weekly(dcurves[0, :, c], s0, e0)
        o_wr = weekly(np.median(curves[:, :, c], axis=0), s0, e0)
        if c == CI: det_wr05, open_med_wr05 = d_wr, o_wr
        d_ts, o_ts = tail_stats(d_wr), tail_stats(o_wr)
        tail_log("TAIL_DET", hname, cost, d_ts,
                 f" vsOPENmed VaR95diff={d_ts['var95']-o_ts['var95']:+.4f} VaR99diff={d_ts['var99']-o_ts['var99']:+.4f} "
                 f"mindiff={d_ts['min']-o_ts['min']:+.4f} vsEQW VaR95diff={d_ts['var95']-eqw_tail['var95']:+.4f} "
                 f"VaR99diff={d_ts['var99']-eqw_tail['var99']:+.4f} mindiff={d_ts['min']-eqw_tail['min']:+.4f}")
        tail_log("TAIL_OPEN_MEDCURVE", hname, cost, o_ts,
                 f" vsEQW VaR95diff={o_ts['var95']-eqw_tail['var95']:+.4f} VaR99diff={o_ts['var99']-eqw_tail['var99']:+.4f}")
        tail_by_cost.append(dict(cost=cost, det=d_ts, open_medcurve=o_ts,
                                 det_minus_openmed_var95=d_ts["var95"]-o_ts["var95"],
                                 det_minus_openmed_var99=d_ts["var99"]-o_ts["var99"],
                                 det_minus_openmed_min=d_ts["min"]-o_ts["min"],
                                 det_minus_eqw_var95=d_ts["var95"]-eqw_tail["var95"],
                                 det_minus_eqw_var99=d_ts["var99"]-eqw_tail["var99"],
                                 det_minus_eqw_min=d_ts["min"]-eqw_tail["min"]))
    o05 = tail_by_cost[CI]["open_medcurve"]
    assert round(o05["var95"], 4) == exp["open_var95"] and round(o05["var99"], 4) == exp["open_var99"] \
        and round(o05["min"], 4) == exp["open_worst"], "2505 open tail repro mismatch STOP"
    log(f"TAIL_REPRO_ASSERT {hname} open_medcurve05 VaR95={o05['var95']:.4f} VaR99={o05['var99']:.4f} "
        f"worst={o05['min']:.4f} expect2505={exp['open_var95']}/{exp['open_var99']}/{exp['open_worst']}")
    # 最差10周三方同周对照(@0.5%)
    def worst10(wr, others):
        out = []
        for i in np.argsort(wr)[:10]:
            rec = dict(week=labels[i], ret=float(wr[i]))
            for nm, ow in others.items(): rec[nm] = float(ow[i])
            out.append(rec)
        return out
    det_w10 = worst10(det_wr05, dict(open_med=open_med_wr05, eqw=eqw_wr_full))
    open_w10 = worst10(open_med_wr05, dict(det=det_wr05, eqw=eqw_wr_full))
    eqw_w10 = worst10(eqw_wr_full, dict(det=det_wr05, open_med=open_med_wr05))
    for rank, w_ in enumerate(det_w10, 1):
        log(f"WORST10_DET {hname} rank={rank} week={w_['week']} ret={w_['ret']:.4f} "
            f"open_med_same={w_['open_med']:.4f} eqw_same={w_['eqw']:.4f} "
            f"diff_vs_open={w_['ret']-w_['open_med']:+.4f} diff_vs_eqw={w_['ret']-w_['eqw']:+.4f}")
    for rank, w_ in enumerate(open_w10, 1):
        log(f"WORST10_OPEN_MED {hname} rank={rank} week={w_['week']} ret={w_['ret']:.4f} "
            f"det_same={w_['det']:.4f} eqw_same={w_['eqw']:.4f}")
    for rank, w_ in enumerate(eqw_w10, 1):
        log(f"WORST10_EQW {hname} rank={rank} week={w_['week']} eqw_ret={w_['ret']:.4f} "
            f"det_same={w_['det']:.4f} open_med_same={w_['open_med']:.4f}")
    ov_det_open = len(set(w_["week"] for w_ in det_w10) & set(w_["week"] for w_ in open_w10))
    ov_det_eqw = len(set(w_["week"] for w_ in det_w10) & set(w_["week"] for w_ in eqw_w10))
    det_w10_lose_open = int(sum(1 for w_ in det_w10 if w_["ret"] < w_["open_med"]))
    det_w10_lose_eqw = int(sum(1 for w_ in det_w10 if w_["ret"] < w_["eqw"]))
    log(f"WORST10_OVERLAP {hname} det_vs_open_med={ov_det_open}/10 det_vs_eqw={ov_det_eqw}/10 "
        f"det_worst10_lose_vs_open_sameweek={det_w10_lose_open}/10 lose_vs_eqw_sameweek={det_w10_lose_eqw}/10")
    # 差值周收益与分段尾部(@0.5%)
    diffs = {}
    for nm, dw in (("det_minus_open_med", det_wr05-open_med_wr05),
                   ("det_minus_eqw", det_wr05-eqw_wr_full),
                   ("open_med_minus_eqw", open_med_wr05-eqw_wr_full)):
        dt_ = tail_stats(dw); diffs[nm] = dt_
        log(f"TAIL_DIFF {hname} {nm} mean={dt_['mean']:.5f} std={dt_['std']:.5f} p1={dt_['p1']:.4f} "
            f"p5={dt_['p5']:.4f} p10={dt_['p10']:.4f} p50={dt_['p50']:.4f} p90={dt_['p90']:.4f} "
            f"p95={dt_['p95']:.4f} min={dt_['min']:.4f} neg_share={dt_['neg_share']:.4f}")
    seg_tail = {}
    for seg_name, sel in (("2021-2023", [i for i, l in enumerate(labels) if int(l[:4]) <= 2023]),
                          ("2024-2026", [i for i, l in enumerate(labels) if int(l[:4]) >= 2024])):
        seg_tail[seg_name] = dict(det=tail_stats(det_wr05[sel]),
                                  open_medcurve=tail_stats(open_med_wr05[sel]),
                                  eqw=tail_stats(eqw_wr_full[sel]))
        a_, b_, e_ = seg_tail[seg_name]["det"], seg_tail[seg_name]["open_medcurve"], seg_tail[seg_name]["eqw"]
        log(f"TAIL_SEG {hname} {seg_name} nweeks={a_['nweeks']} det VaR95={a_['var95']:.4f} VaR99={a_['var99']:.4f} "
            f"min={a_['min']:.4f} neg_share={a_['neg_share']:.4f} zero_share={a_['zero_share']:.4f} | "
            f"open_med VaR95={b_['var95']:.4f} VaR99={b_['var99']:.4f} min={b_['min']:.4f} | "
            f"eqw VaR95={e_['var95']:.4f} VaR99={e_['var99']:.4f} min={e_['min']:.4f}")
    # 逐种子尾部敏感性 + det在逐种子分布中的位置(@0.5%,单路径vs单路径)
    seed_wr = np.array([weekly(curves[k, :, CI], s0, e0) for k in range(30)])
    pooled = tail_stats(seed_wr.ravel())
    per_seed = [tail_stats(seed_wr[k]) for k in range(30)]
    det05 = tail_by_cost[CI]["det"]
    def seed_agg(key):
        v = np.array([d[key] for d in per_seed])
        return dict(med=float(np.median(v)), p10=float(np.percentile(v, 10)),
                    p90=float(np.percentile(v, 90)), min=float(v.min()), max=float(v.max()),
                    det_value=float(det05[key]),
                    frac_seeds_below_det=float((v < det05[key]).mean()),
                    frac_seeds_above_det=float((v > det05[key]).mean()))
    seed_keys = ("var95", "var99", "es95", "es99", "min", "p5", "p1", "worst10_mean",
                 "std", "neg_share", "zero_share", "mean", "p95", "max")
    per_seed_agg = {k: seed_agg(k) for k in seed_keys}
    tail_log("TAIL_POOLED_SEEDWEEK_OPEN", hname, COSTS[CI], pooled)
    log(f"TAIL_POOLED_NOTE {hname} n_seed_weeks={seed_wr.size} correlated same-week seeds, sensitivity only")
    for k in seed_keys:
        a_ = per_seed_agg[k]
        log(f"TAIL_PERSEED_VS_DET {hname} {k} det={a_['det_value']:.4f} seed_med={a_['med']:.4f} "
            f"seed_p10={a_['p10']:.4f} seed_p90={a_['p90']:.4f} seed_min={a_['min']:.4f} seed_max={a_['max']:.4f} "
            f"frac_seeds_below_det={a_['frac_seeds_below_det']:.4f} frac_seeds_above_det={a_['frac_seeds_above_det']:.4f}")
    # det最差周在逐种子同周收益中的位置 / det最差10周种子同周中位
    det_worst_i = int(np.argmin(det_wr05))
    log(f"DET_WORST_WEEK_SEEDPOS {hname} week={labels[det_worst_i]} det={det_wr05[det_worst_i]:.4f} "
        f"open_seed_sameweek_med={np.median(seed_wr[:, det_worst_i]):.4f} "
        f"frac_seeds_below_det_sameweek={float((seed_wr[:, det_worst_i] < det_wr05[det_worst_i]).mean()):.4f} "
        f"eqw_same={eqw_wr_full[det_worst_i]:.4f}")

    results["halves"][hname] = dict(
        parity=par, main_n=int((main&(parity==par)).sum()),
        funnel=dict(elig_stockdays=elig_sd, cand_open=cand_o, cand_det=cand_d,
                    tradable_open=trad_o, tradable_det=trad_d,
                    gate_open_days=gate_open, signal_days=len(sig_days)),
        mask_identical=mask_identical, overlap_cand=ov_cand, overlap_trad=ov_trad,
        overlap_entry=ov_entry, overlap_hold=ov_hold, corr=corr_rec,
        det_frac_open_seeds_below=det_pctile,
        open=open_st, det=det_st,
        eqw=dict(terminal=float(eqw_curve[-1]), mdd=eqw_mdd, yearly=eqw_year),
        splice=dict(open_prod=splice["open"]["prod"], open_prod_by_cost=splice["open"]["prod_by_cost"],
                    open_yearly=splice["open"]["yearly_med"],
                    det_prod=splice["det"]["prod"], det_prod_by_cost=splice["det"]["prod_by_cost"],
                    det_yearly=splice["det"]["yearly_med"],
                    rand_prod=splice["rand"]["prod"], eqw_prod=eqw_prod,
                    weekly_t=splice_t, weekly_corr_open_det=splice_corr_w,
                    nweeks=int(len(w_eq))),
        tail=dict(by_cost=tail_by_cost, eqw=eqw_tail,
                  det_worst10=det_w10, open_med_worst10=open_w10, eqw_worst10=eqw_w10,
                  worst10_overlap_det_open=ov_det_open, worst10_overlap_det_eqw=ov_det_eqw,
                  det_worst10_lose_vs_open=det_w10_lose_open,
                  det_worst10_lose_vs_eqw=det_w10_lose_eqw,
                  diffs=diffs, segments=seg_tail,
                  pooled_seedweek_open=dict(n_seed_weeks=int(seed_wr.size), **pooled),
                  per_seed_vs_det=per_seed_agg),
        formal_pass=0)

log("VERDICT descriptive tail only: det single-path weekly tail vs open_low median-curve (2505) + per-seed "
    "distribution and EQW; same candidate pool (2504 Jaccard=1), selection rule only; "
    "no new rule/threshold/split; formal_pass=0")
log("ROLLING_OOS open splice assert-reproduced 2499; det splice assert-reproduced 2504; "
    "fixed-rule time-segment only, not rule-discovery OOS (selection-bias note)")
log("DONE")
results["formal_pass"] = 0
results["verdict"] = ("只描述尾部:det单路径周尾部与open_low(中位曲线+逐种子分布)/等权对照,同候选池选票方式对照;正式过线=0,只带选择偏差注记")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
