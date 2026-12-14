#!/usr/bin/env python3
"""2504 门开低amt(open_low,2492/2499)与确定性冷门袖(2406/2486)重叠奇偶:
候选同日重叠率/收益相关, 判是否同一赌注、不可互作独立确认。

事前口径(不扫阈值/不换分半/不改规则):
- 两掩码各自按原出处公式独立构造: open_low(2499式序)与确定性冷门(2486式序)
  均为 elig(主板/逐日真实isST剔除/含退市,traded,nhist>=120,bad60==0,
  r20/off60有限,raw close>=3,amt_raw>0,分位各半elig内重算)内
  r20分位>0.6 & off60分位<=0.2 & amt_raw分位<=0.2; 大盘门above[s]
  (全主板等权>MA20,门开817/1430)才开仓; 8槽各1/8持10日,信号s收盘->
  t=s+1开盘入(可成交先过滤剔已持仓),t+10收盘卖跌停/停牌顺延,截尾累乘价P,
  成本卖出cap*=(1+r-cost)三档0.25/0.5/1%(0.5%主判),T+1可执行。
- 唯一差别在候选内选票: open_low=rng((seed,t))随机抽(seed0..29);
  确定性冷门=amt_raw[s]升序(同值代码序)确定性分配空槽(单路径)。
- 重叠四层(奇偶两半): (1)信号日候选股票日 (2)门开可成交入场候选股票日
  (3)实际入选(t,股票) (4)每日收盘持仓股票日; 各报交集/并集/Jaccard/
  交集占各自比例/同日集合完全一致天数占比(候选层)或30种子分布(入选/持仓层)。
- 收益相关: 全期日收益(1431日)与ISO年-周周收益(303周) Pearson(另Spearman日),
  open_low每种子vs确定性单路径分布+中位曲线; 超额(减同半等权)日/周相关;
  两段2021-23/2024-26与逐年日相关(中位曲线); open_low种子间两两日相关作
  随机选票噪声对照; 确定性终值在open_low种子终值分布中的分位。
- 判定逻辑(事前): 若候选集恒等(Jaccard=1), 则两袖是同一候选池的两种选票
  方式, 属同一赌注, 收益相关<1只反映选票方式分歧, 不构成独立确认;
  候选不恒等才按Jaccard/相关量级讨论。正式过线=0, 只带选择偏差注记
  (open_low/冷门规则经多轮看过全期2021-26后形成,2492), 不升级。
- 滚动样本外: open_low同2499拼接(2024-26逐年独立seeds0-19中位连乘)assert
  复现; 确定性冷门同口径逐年独立单路径连乘(本项新算,固定规则时间分段,
  非规则发现真样本外)。
验收assert: open_low全期奇1.8033/偶2.2007@0.5%(2492),漏斗奇elig1999421/
cand4368/trad2940、偶1913930/3954/2822; 确定性冷门@0.5%奇1.8854/偶2.2684、
笔数512/495(2406/2486); 等权奇1.3569/偶1.3691; 拼接open_low奇1.4982/
偶1.5288、随机1.1220/1.1339、等权连乘1.1152/1.1252(2499)。
试验数: 2袖x2半x(全期open30+det1+随机30+逐年2024-26 open20x3+rand20x3+det1x3)
3档并行; 参数/阈值/权重/排序搜索=0,分半=代码末位。纸面不动真钱不下单。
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
log("TRIALS 2sleevesx2halvesx(full open30+det1+rand30 + yearly2024-26 open20x3+rand20x3+det1x3) "
    "3costs_parallel param_search=0 threshold_scan=0 weight_search=0 sort_search=0 split=code_last_digit_only")
log("NOTE candidate masks built independently per 2499/2486 formula order; only selection differs "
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
                      rand_splice=1.1220, eqw_prod=1.1152),
          "even": dict(open_med=2.2007, det=2.2684, det_trades=495, eqw=1.3691,
                       elig=1913930, cand=3954, trad=2822, splice=1.5288,
                       rand_splice=1.1339, eqw_prod=1.1252)}
results = dict(task="2504 open_low vs deterministic cold sleeve overlap/correlation odd/even, formal_pass=0",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=e0-s0+1,
                          odd=int((main&(parity==1)).sum()), even=int((main&(parity==0)).sum())),
               costs=list(COSTS),
               trials="2sleevesx2halvesx(full open30+det1+rand30+yearly2024-26 open20x3+rand20x3+det1x3) "
                      "3costs parallel; param/threshold/weight/sort search=0; split=code_last_digit",
               verdict_def="candidate Jaccard=1 => same candidate pool, two selection rules = same bet, "
                           "return corr<1 is selection divergence only, not independent confirmation",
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
        formal_pass=0)

log("VERDICT candidate masks identical both halves (Jaccard=1.0000 signal-day and gate-open tradable); "
    "open_low and deterministic cold sleeve are two selection rules on the same candidate pool = same bet; "
    "entry/holding overlap and return correlation quantify selection divergence only; "
    "neither can serve as independent confirmation of the other; formal_pass=0")
log("ROLLING_OOS open splice assert-reproduced 2499; det splice computed same caliber; "
    "fixed-rule time-segment only, not rule-discovery OOS (selection-bias note)")
log("DONE")
results["formal_pass"] = 0
results["verdict"] = ("同一候选池两种选票=同一赌注,不可互作独立确认;正式过线=0,只带选择偏差注记")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
