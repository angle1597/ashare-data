#!/usr/bin/env python3
"""2554 缩池一致性: 冷门池定稿规则逐年入池数量与稳定性, 是否存在空池周(只诊断).

事前写定口径(不改定稿规则/不扫阈值/不换分半/不重判五线, 正式过线=0):
引擎复用2517/2539确定性冷门det单袖逐字: 主板/point-in-time非ST/RAW价>=3/上市>=120日/
近61日无异常(|R|>25%)/r20与off60有限/amt_raw(20日均)>0 为elig; 候选mask=elig且
r20分位>0.6、amt_raw分位<=0.20、off60分位<=0.20(分位在当半elig内); MA20门(全主板等权
净值>MA20)信号日s=t-1开(门lag1)才在入场日t开盘入(开盘跳空<9.5%且可交易), amt_raw升序
填8槽, 持10日后收盘出(跌停封死顺延). 题面"剔亏损"在本地引擎无独立亏损字段, 未单独剔,
以引擎为准明标. 代码末位奇偶分半; 成本三档0.25/0.5/1%往返(退出一次扣), 0.5%为主.
assert复现基线: det终值@0.5%奇1.8854/偶2.2684, @0.25%奇2.2212/偶2.6086,
@1%奇1.3622/偶1.7179(2550), 等权奇1.3569/偶1.3691; 不符即停.
时间轴: 入场日t=s0..e0-1共1430日(信号日s=t-1), 逐年按入场日历年份归属, 2026为残年
(入场日至2026-11-27, 净值至2026-11-30)单独标注不与整年直接比总量. 门为全市场同一门,
两半门开日数相同.
候选池主口径=门开日可入候选数|mask[s] & tradable_entry[t]|; 并列mask原始数与elig数.
空池日=门开但可入候选0; 空池周按ISO年-周(入场日分组, 归ISO年)分三类并列:
门整周未开 / 门开过但整周可入候选合计0 / 整周无新开仓(含门未开/池空/槽满等因).
八槽填满=每日收盘实际持仓只数(入场后当日到期退出后)分布0..8, 填满率=均值/8,
并列入场后退出前只数均值. Jaccard主口径=相邻信号日mask集合(不论门开闭, 池本身稳定性),
并列相邻入场日两日皆门开的可入候选集合; 两集皆空的相邻对剔除并计数, 按后一日年份归属.
萎缩判读: 2021 vs 2025(末整年)候选均值/中位、门开占比、填满率、Jaccard中位对照,
2021-2025逐年均值线性斜率(描述性, 非显著性检验); 2026残年只看率/均值不看总量.
执行口径/真实滑点/滚动样本外/同期随机对照未核实; 纸面不动真钱.
试验数: 2半 x det1路径 x 3成本档; 参数搜索=0.
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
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
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01); CI = 1
UNIV = [("odd", 1), ("even", 0)]
ND = e0 - s0 + 1
ENTRY_TS = list(range(s0, e0))          # 入场日 t, 信号日 s=t-1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={ND} entry_days={len(ENTRY_TS)} "
    f"entry={days[ENTRY_TS[0]]}..{days[ENTRY_TS[-1]]} signal={days[s0-1]}..{days[e0-2]}")
log("TRIALS 2halves x cold_det_1path x 3costs(0.25/0.5/1%); pool_diag per year x parity; param_search=0 threshold_scan=0 split=code_last_digit_only")
log("NOTE 只诊断池宽/空池/填满/重叠, 不改定稿规则不升级; 正式过线=0; 引擎无独立亏损字段未单独剔; 执行口径/真实滑点/滚动样本外/随机对照未核实")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

def eqw_mret(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    return np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
mret_g_mask = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mr_g = np.array([Rc[t, mret_g_mask[t]].mean() if mret_g_mask[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mr_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
EQW = {}
for uname, par in UNIV:
    mr = eqw_mret(par); ec = np.cumprod(1+mr[s0:e0+1])
    ext = np.concatenate([[1.0], ec])
    EQW[uname] = dict(curve=ec, terminal=float(ec[-1]),
                      mdd=float((ext/np.maximum.accumulate(ext)-1).min()))
    log(f"EQW {uname} terminal={ec[-1]:.4f} mdd={EQW[uname]['mdd']:.4f}")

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

def run_cold_det(cands_, a, b, K=8, Hd=10):
    """2517/2539引擎逐字 + 每日收盘持仓只数/入场后只数/逐日新开仓数记录."""
    nc = len(COSTS)
    cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
    eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0
    nhold_close = np.zeros(b-a+1, int); nhold_after_entry = np.zeros(b-a+1, int)
    entries_day = {}
    for t in range(a, b+1):
        if t < b and cands_[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i: (amt_raw[t-1, i], syms[i]))
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; nent += 1
                        entries_day[t] = entries_day.get(t, 0) + 1
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
        nhold_after_entry[t-a] = sum(1 for h in hold if h >= 0)
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                r = P[t, i]/ent_adj[j]-1
                cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
        nhold_close[t-a] = sum(1 for h in hold if h >= 0)
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
        eq[t-a] = v.sum(0)
    return eq, dict(ntr=ntr, nent=nent), nhold_close, nhold_after_entry, entries_day

# ISO周分组(入场日)
_iso = pd.Series(pd.to_datetime([days[t] for t in ENTRY_TS])).dt.isocalendar()
wk_label = [f"{int(y)}-{int(w):02d}" for y, w in zip(_iso.year, _iso.week)]
wk_iso_year = [int(y) for y in _iso.year]
weeks = []  # (label, iso_year, [entry positions])
for pos, lab in enumerate(wk_label):
    if weeks and weeks[-1][0] == lab:
        weeks[-1][2].append(pos)
    else:
        weeks.append((lab, wk_iso_year[pos], [pos]))
log(f"WEEKS n={len(weeks)} first={weeks[0][0]}(ndays={len(weeks[0][2])}) last={weeks[-1][0]}(ndays={len(weeks[-1][2])}) gate_open_total={int(sum(1 for t in ENTRY_TS if above[t-1]))}/{len(ENTRY_TS)}")

EXP_DET = {"odd": {0.0025: 2.2212, 0.005: 1.8854, 0.01: 1.3622},
           "even": {0.0025: 2.6086, 0.005: 2.2684, 0.01: 1.7179}}
EXP_EQW = {"odd": 1.3569, "even": 1.3691}
dts = days[s0:e0+1]
def wk_groups_nav():
    iso = pd.Series(pd.to_datetime(dts)).dt.isocalendar()
    wk = iso.year.astype(str) + "-" + iso.week.astype(str).str.zfill(2)
    return list(wk.groupby(wk, sort=False).indices.values())
GROUPS = wk_groups_nav()
def weekly(cur):
    ext = np.concatenate([[1.0], cur])
    return np.array([ext[idx[-1]+1]/ext[idx[0]]-1 for idx in GROUPS])
def wk_t(x):
    x = np.asarray(x, float)
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x) > 1 and x.std(ddof=1) > 0 else float("nan")
def qstats(x):
    x = np.asarray(x, float)
    if len(x) == 0:
        return dict(n=0, mean=None, med=None, p10=None, p90=None, min=None, max=None)
    return dict(n=int(len(x)), mean=float(x.mean()), med=float(np.median(x)),
                p10=float(np.percentile(x, 10)), p90=float(np.percentile(x, 90)),
                min=float(x.min()), max=float(x.max()))
def fmt_q(q):
    if q["n"] == 0: return "n=0"
    return (f"n={q['n']} mean={q['mean']:.4f} med={q['med']:.4f} p10={q['p10']:.4f} "
            f"p90={q['p90']:.4f} min={q['min']:.0f} max={q['max']:.0f}")
def max_streak(flags):
    best = cur = 0
    for f in flags:
        cur = cur+1 if f else 0; best = max(best, cur)
    return int(best)

results = dict(
    task="2554 cold-pool consistency by year x parity: gate-open days, candidate pool size, empty-pool days/weeks, 8-slot fill, adjacent-day Jaccard; diagnostic only, formal_pass=0",
    panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
               main_odd=int((main&(parity==1)).sum()), main_even=int((main&(parity==0)).sum()),
               nav_start=days[s0], nav_end=days[e0], ndays=ND,
               entry_start=days[ENTRY_TS[0]], entry_end=days[ENTRY_TS[-1]],
               entry_days=len(ENTRY_TS), nweeks_entry=len(weeks), nweeks_nav=len(GROUPS)),
    costs=list(COSTS),
    definition="entry day t in [2021-01-04,2026-11-27], signal s=t-1, gate above[s]; cand=|mask[s]&tradable_entry[t]| on gate-open days; empty day=gate open & cand=0; ISO weeks over entry days; holdings=close count after exits; Jaccard mask adjacent signal days + tradable adjacent both-gate-open; 2026 residual year",
    trials="2halves x cold_det_1path x 3costs; param_search=0; split=code_last_digit_only",
    execution="未核实", rolling_oos="未核实（本项未做滚动样本外）",
    random_control="未核实（本项未做同期随机对照）",
    loss_filter="未核实（本地引擎无独立亏损字段，未单独剔）",
    formal_pass=0, universes={})

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    cands = cands_by_entry(mask)
    det_eq, det_st, nhold, nhold_ae, entries_day = run_cold_det(cands, s0, e0)
    # 基线assert
    for c, cost in enumerate(COSTS):
        assert round(float(det_eq[-1, c]), 4) == EXP_DET[uname][cost], f"det mismatch {uname} {cost} STOP"
    assert round(EQW[uname]["terminal"], 4) == EXP_EQW[uname], "eqw mismatch STOP"
    ext = np.vstack([np.ones(len(COSTS)), det_eq])
    mdd = (ext/np.maximum.accumulate(ext, 0)-1).min(0)
    log(f"REPRO_ASSERT {uname} det025={det_eq[-1,0]:.4f} det05={det_eq[-1,1]:.4f} det1={det_eq[-1,2]:.4f} "
        f"expect05={EXP_DET[uname][0.005]} eqw={EQW[uname]['terminal']:.4f} trades={det_st['ntr']} entries={det_st['nent']} OK")
    log(f"BASELINE {uname} cost025_term={det_eq[-1,0]:.4f} mdd={mdd[0]:.4f} cost05_term={det_eq[-1,1]:.4f} mdd={mdd[1]:.4f} "
        f"cost1_term={det_eq[-1,2]:.4f} mdd={mdd[2]:.4f} eqw={EQW[uname]['terminal']:.4f} eqw_mdd={EQW[uname]['mdd']:.4f}")
    # 逐年净值倍数/两段/周t @0.5%
    cur = det_eq[:, CI]
    def seg_mult(y0, y1, curve):
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = curve[idx[0]-1] if idx[0] > 0 else 1.0
        return float(curve[idx[-1]]/base)
    segs = [seg_mult(2021, 2023, cur), seg_mult(2024, 2026, cur)]
    yearly_mult = {str(y): seg_mult(y, y, cur) for y in range(2021, 2027)}
    wk_c, wk_e = weekly(cur), weekly(EQW[uname]["curve"])
    log(f"SEG {uname} seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} yearly@05=" +
        ",".join(f"{y}:{yearly_mult[str(y)]:.4f}" for y in range(2021, 2027)) +
        f" wk_n={len(wk_c)} wk_t_vs0={wk_t(wk_c):.3f} wk_t_diff_vs_eqw={wk_t(wk_c-wk_e):.3f}")

    # 逐入场日序列
    gate = np.array([bool(above[t-1]) for t in ENTRY_TS])
    cand_n = np.array([int((mask[t-1] & tradable_entry[t]).sum()) for t in ENTRY_TS])
    mask_n = np.array([int(mask[t-1].sum()) for t in ENTRY_TS])
    elig_n = np.array([int(elig[t-1].sum()) for t in ENTRY_TS])
    ent_n = np.array([entries_day.get(t, 0) for t in ENTRY_TS])
    entry_year = np.array([int(days[t][:4]) for t in ENTRY_TS])
    mask_sets = [set(np.where(mask[t-1])[0].tolist()) for t in ENTRY_TS]
    trad_sets = [set(np.where(mask[t-1] & tradable_entry[t])[0].tolist()) for t in ENTRY_TS]
    log(f"FUNNEL {uname} univ_main={int((main&pm).sum())} elig_stockdays_signal={int(elig_n.sum())} "
        f"mask_stockdays_signal={int(mask_n.sum())} gate_open={int(gate.sum())}/{len(ENTRY_TS)} "
        f"cand_stockdays_gateopen={int(cand_n[gate].sum())} entries={int(ent_n.sum())} trades={det_st['ntr']}")

    def pool_block(sel_entry, sel_nav):
        """sel_entry: 入场日bool数组; sel_nav: 净值日bool数组(持仓)."""
        g = gate[sel_entry]
        cand_g = cand_n[sel_entry][g]
        empty = g & (cand_n[sel_entry] == 0)
        nh = nhold[sel_nav]; nhae = nhold_ae[sel_nav]
        dist = {str(k): int((nh == k).sum()) for k in range(9)}
        return dict(
            entry_days=int(sel_entry.sum()), gate_open_days=int(g.sum()),
            gate_open_frac=float(g.mean()) if len(g) else None,
            elig_per_day=qstats(elig_n[sel_entry]),
            mask_per_day_gateopen=qstats(mask_n[sel_entry][g]),
            cand_per_day_gateopen=qstats(cand_g),
            cand_per_day_all=qstats(cand_n[sel_entry]),
            empty_pool_days=int(empty.sum()),
            empty_frac_of_gateopen=float(empty.sum()/g.sum()) if g.sum() else None,
            mask_empty_gateopen_days=int((g & (mask_n[sel_entry] == 0)).sum()),
            max_streak_empty_gateopen=max_streak(empty.tolist()),
            max_streak_no_entry=max_streak((ent_n[sel_entry] == 0).tolist()),
            entries=int(ent_n[sel_entry].sum()),
            entry_days_with_entry=int((ent_n[sel_entry] > 0).sum()),
            nav_days=int(sel_nav.sum()),
            hold_close=qstats(nh), hold_after_entry_mean=float(nhae.mean()) if len(nhae) else None,
            fill_rate=float(nh.mean()/8) if len(nh) else None,
            frac_full8=float((nh == 8).mean()) if len(nh) else None,
            frac_ge6=float((nh >= 6).mean()) if len(nh) else None,
            frac_zero_hold=float((nh == 0).mean()) if len(nh) else None,
            hold_dist=dist)

    nav_year = np.array([int(x[:4]) for x in dts])
    years = {}
    for y in range(2021, 2027):
        blk = pool_block(entry_year == y, nav_year == y)
        # Jaccard: 相邻对后一日入场年份=y
        jm, jm_excl, jt, jt_excl = [], 0, [], 0
        for pos in range(1, len(ENTRY_TS)):
            if entry_year[pos] != y: continue
            a, b = mask_sets[pos-1], mask_sets[pos]
            if not a and not b: jm_excl += 1
            else: jm.append(len(a & b)/len(a | b))
            if gate[pos-1] and gate[pos]:
                a2, b2 = trad_sets[pos-1], trad_sets[pos]
                if not a2 and not b2: jt_excl += 1
                else: jt.append(len(a2 & b2)/len(a2 | b2))
        blk["jaccard_mask_adj"] = qstats(jm); blk["jaccard_mask_excl_both_empty"] = jm_excl
        blk["jaccard_trad_gateopen_adj"] = qstats(jt); blk["jaccard_trad_excl_both_empty"] = jt_excl
        blk["residual_year"] = bool(y == 2026)
        years[str(y)] = blk
        cq, mq, eq_ = blk["cand_per_day_gateopen"], blk["mask_per_day_gateopen"], blk["elig_per_day"]
        jq, jtq = blk["jaccard_mask_adj"], blk["jaccard_trad_gateopen_adj"]
        log(f"YEAR {uname} {y}{'残年' if y==2026 else ''} entry_days={blk['entry_days']} gate_open={blk['gate_open_days']} "
            f"gate_frac={blk['gate_open_frac']:.4f} elig_mean={eq_['mean']:.2f} "
            f"mask_gateopen {fmt_q(mq)} cand_gateopen {fmt_q(cq)} "
            f"empty_days={blk['empty_pool_days']} empty_frac_gate={blk['empty_frac_of_gateopen']:.4f} "
            f"mask_empty_days={blk['mask_empty_gateopen_days']} max_streak_empty={blk['max_streak_empty_gateopen']} "
            f"max_streak_no_entry={blk['max_streak_no_entry']} entries={blk['entries']} entry_days_with={blk['entry_days_with_entry']}")
        log(f"HOLD {uname} {y}{'残年' if y==2026 else ''} nav_days={blk['nav_days']} hold_close {fmt_q(blk['hold_close'])} "
            f"hold_after_entry_mean={blk['hold_after_entry_mean']:.4f} fill_rate={blk['fill_rate']:.4f} "
            f"frac_full8={blk['frac_full8']:.4f} frac_ge6={blk['frac_ge6']:.4f} frac_zero={blk['frac_zero_hold']:.4f} "
            f"dist0-8=" + ",".join(str(blk['hold_dist'][str(k)]) for k in range(9)))
        log(f"JACC {uname} {y}{'残年' if y==2026 else ''} mask_adj {fmt_q(jq) if jq['n'] else 'n=0'} excl_both_empty={jm_excl} "
            f"trad_gateopen_adj {fmt_q(jtq) if jtq['n'] else 'n=0'} excl_both_empty={jt_excl}")

    # 空池周(ISO)
    wk_rows = []
    for lab, iy, poss in weeks:
        g = gate[poss]; cand_sum = int(cand_n[poss][g].sum()) if g.any() else 0
        ent_sum = int(ent_n[poss].sum())
        wk_rows.append(dict(label=lab, iso_year=iy, ndays=len(poss),
                            gate_open_days=int(g.sum()), cand_sum_gateopen=cand_sum,
                            entries=ent_sum,
                            gate_never_open=bool(g.sum() == 0),
                            gate_open_no_cand=bool(g.sum() > 0 and cand_sum == 0),
                            no_cand=bool(cand_sum == 0),
                            no_entry=bool(ent_sum == 0)))
    wk_by_year = {}
    for y in range(2021, 2027):
        rows = [r for r in wk_rows if r["iso_year"] == y]
        if not rows: continue
        rec = dict(n_weeks=len(rows),
                   gate_never_open_weeks=int(sum(r["gate_never_open"] for r in rows)),
                   gate_open_no_cand_weeks=int(sum(r["gate_open_no_cand"] for r in rows)),
                   no_cand_weeks=int(sum(r["no_cand"] for r in rows)),
                   no_entry_weeks=int(sum(r["no_entry"] for r in rows)),
                   no_entry_frac=float(np.mean([r["no_entry"] for r in rows])),
                   gate_open_no_cand_labels=[r["label"] for r in rows if r["gate_open_no_cand"]],
                   no_entry_labels=[r["label"] for r in rows if r["no_entry"]])
        wk_by_year[str(y)] = rec
        log(f"WEEK {uname} iso{y}{'残年' if y==2026 else ''} n_weeks={rec['n_weeks']} "
            f"gate_never_open={rec['gate_never_open_weeks']} gate_open_no_cand={rec['gate_open_no_cand_weeks']} "
            f"no_cand_total={rec['no_cand_weeks']} no_entry={rec['no_entry_weeks']} no_entry_frac={rec['no_entry_frac']:.4f} "
            f"gate_open_no_cand_labels={','.join(rec['gate_open_no_cand_labels']) or '-'}")
    wk_total = dict(n_weeks=len(wk_rows),
                    gate_never_open_weeks=int(sum(r["gate_never_open"] for r in wk_rows)),
                    gate_open_no_cand_weeks=int(sum(r["gate_open_no_cand"] for r in wk_rows)),
                    no_cand_weeks=int(sum(r["no_cand"] for r in wk_rows)),
                    no_entry_weeks=int(sum(r["no_entry"] for r in wk_rows)),
                    max_streak_no_entry_weeks=max_streak([r["no_entry"] for r in wk_rows]),
                    gate_open_no_cand_labels=[r["label"] for r in wk_rows if r["gate_open_no_cand"]])
    log(f"WEEK_TOTAL {uname} n_weeks={wk_total['n_weeks']} gate_never_open={wk_total['gate_never_open_weeks']} "
        f"gate_open_no_cand={wk_total['gate_open_no_cand_weeks']} no_cand_total={wk_total['no_cand_weeks']} "
        f"no_entry={wk_total['no_entry_weeks']} max_streak_no_entry_weeks={wk_total['max_streak_no_entry_weeks']} "
        f"labels={','.join(wk_total['gate_open_no_cand_labels']) or '-'}")

    overall = pool_block(np.ones(len(ENTRY_TS), bool), np.ones(ND, bool))
    jm_all = []
    for pos in range(1, len(ENTRY_TS)):
        a, b = mask_sets[pos-1], mask_sets[pos]
        if a or b: jm_all.append(len(a & b)/len(a | b))
    overall["jaccard_mask_adj"] = qstats(jm_all)
    log(f"OVERALL {uname} entry_days={overall['entry_days']} gate_open={overall['gate_open_days']} gate_frac={overall['gate_open_frac']:.4f} "
        f"cand_gateopen {fmt_q(overall['cand_per_day_gateopen'])} empty_days={overall['empty_pool_days']} "
        f"empty_frac_gate={overall['empty_frac_of_gateopen']:.4f} entries={overall['entries']} "
        f"hold_close {fmt_q(overall['hold_close'])} fill_rate={overall['fill_rate']:.4f} frac_full8={overall['frac_full8']:.4f} "
        f"frac_zero={overall['frac_zero_hold']:.4f} dist0-8=" + ",".join(str(overall['hold_dist'][str(k)]) for k in range(9)) +
        f" jaccard_mask {fmt_q(overall['jaccard_mask_adj'])}")

    # 萎缩判读量: 2021 vs 2025 + 2021-2025斜率
    y21, y25, y26 = years["2021"], years["2025"], years["2026"]
    yrs_full = list(range(2021, 2026))
    cand_means = [years[str(y)]["cand_per_day_gateopen"]["mean"] for y in yrs_full]
    slope = float(np.polyfit(yrs_full, cand_means, 1)[0])
    trend = dict(cand_mean_2021=y21["cand_per_day_gateopen"]["mean"],
                 cand_mean_2025=y25["cand_per_day_gateopen"]["mean"],
                 cand_mean_ratio_2025_over_2021=y25["cand_per_day_gateopen"]["mean"]/y21["cand_per_day_gateopen"]["mean"],
                 cand_med_2021=y21["cand_per_day_gateopen"]["med"],
                 cand_med_2025=y25["cand_per_day_gateopen"]["med"],
                 cand_mean_2026resid=y26["cand_per_day_gateopen"]["mean"],
                 gate_frac_2021=y21["gate_open_frac"], gate_frac_2025=y25["gate_open_frac"],
                 gate_frac_2026resid=y26["gate_open_frac"],
                 fill_2021=y21["fill_rate"], fill_2025=y25["fill_rate"], fill_2026resid=y26["fill_rate"],
                 jaccard_med_2021=y21["jaccard_mask_adj"]["med"],
                 jaccard_med_2025=y25["jaccard_mask_adj"]["med"],
                 jaccard_med_2026resid=y26["jaccard_mask_adj"]["med"],
                 elig_mean_2021=y21["elig_per_day"]["mean"], elig_mean_2025=y25["elig_per_day"]["mean"],
                 elig_mean_2026resid=y26["elig_per_day"]["mean"],
                 cand_mean_slope_per_year_2021_2025=slope, cand_means_2021_2025=cand_means)
    log(f"TREND {uname} cand_mean 2021={trend['cand_mean_2021']:.4f} 2025={trend['cand_mean_2025']:.4f} "
        f"ratio25/21={trend['cand_mean_ratio_2025_over_2021']:.4f} cand_med 2021={trend['cand_med_2021']:.4f} 2025={trend['cand_med_2025']:.4f} "
        f"cand_mean2026残={trend['cand_mean_2026resid']:.4f} slope21-25={slope:.4f}/yr "
        f"gate_frac 2021={trend['gate_frac_2021']:.4f} 2025={trend['gate_frac_2025']:.4f} 2026残={trend['gate_frac_2026resid']:.4f} "
        f"fill 2021={trend['fill_2021']:.4f} 2025={trend['fill_2025']:.4f} 2026残={trend['fill_2026resid']:.4f} "
        f"jaccard_med 2021={trend['jaccard_med_2021']:.4f} 2025={trend['jaccard_med_2025']:.4f} 2026残={trend['jaccard_med_2026resid']:.4f} "
        f"elig_mean 2021={trend['elig_mean_2021']:.2f} 2025={trend['elig_mean_2025']:.2f} 2026残={trend['elig_mean_2026resid']:.2f}")

    results["universes"][uname] = dict(
        univ_main=int((main&pm).sum()),
        det_terminal_by_cost={str(c): float(det_eq[-1, i]) for i, c in enumerate(COSTS)},
        det_mdd_by_cost={str(c): float(mdd[i]) for i, c in enumerate(COSTS)},
        eqw_terminal=EQW[uname]["terminal"], eqw_mdd=EQW[uname]["mdd"],
        trades=int(det_st["ntr"]), entries=int(det_st["nent"]),
        segs_05=segs, yearly_mult_05=yearly_mult,
        wk_n=int(len(wk_c)), wk_t_vs0=wk_t(wk_c), wk_t_diff_vs_eqw=wk_t(wk_c-wk_e),
        overall=overall, years=years, weeks_by_iso_year=wk_by_year,
        weeks_total=wk_total, trend=trend)

log("VERDICT 见YEAR/HOLD/JACC/WEEK/TREND两半; 只诊断不改定稿规则不升级不扫阈值不换分半 执行口径/真实滑点未核实 正式过线=0不称过线")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
