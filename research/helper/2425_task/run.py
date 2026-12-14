#!/usr/bin/env python3
"""2425 冷门池纸面日更对账: 候选当日可买性 (涨停封死/一字) 与2414口径逐只核对。
复用冷门八槽 canonical 引擎 (2394): elig r20分位>0.6 且 amt_raw分位<=0.2 且
off60分位<=0.2 (分位在(半)宇宙elig内), 门 above[s] (全主板等权水平>20日均线),
t=s+1开盘入场, 开盘涨幅<9.5%可成交 (tradable_entry), 8槽持10日, 30种子,
成本0.25/0.5/1%三档并行; 基线 assert 全2.8759/奇1.8033/偶2.2007@0.5%。
本项新增 (只读审计, 不改规则/不扫阈值/参数搜索=0):
 (1) 最近信号日逐只名单: s=2026-12-08 (面板末日, 门/elig/候选可算; t=2026-12-09
     面板外, 开盘取 data-3y/gap_sina.csv 跨源未复权价对昨收算跳空, 官方preclose
     未核实, 2415口径 amount/isST 12-09~11缺故不产生正式纸面候选/不计日);
     s=2026-12-07 (t=2026-12-08 面板内, 最近可完整核对信号日) 逐只同表。
 (2) 最近20个信号日 (s 止2026-12-07, t<=面板末日) 候选可买率: 门开日数/候选数/
     可买/停牌无交易/一字涨停/开盘涨停封死近似/开盘>=9.5%未封死 逐日+合计。
 (3) 历史对照: 净值期信号日 (2020-12-31..2026-11-27, t<=2026-11-30) 与全信号日
     (t<=2026-12-08) 两口径, 门开候选与全部候选分别统计可成交率/封死占比/一字占比;
     逐年 (信号年) 门开候选可买率。
可买性分类 (t日OHLCV, 互斥, 优先级序):
  suspended_no_trade: 非traded(C非有限或V<=0) 或 O非有限/<=0;
  one_word_limit_up: traded 且 O=H=L=C (相对容差1e-6) 且开盘涨幅>=9.5%;
  open_limit_sealed_approx: 开盘涨幅>=9.5% 且 L>=O*0.999 (日线近似, 盘口排队未核实);
  open_ge_9p5_not_sealed: 开盘涨幅>=9.5% 且 L<O*0.999 (引擎仍判不可成交);
  buyable: traded 且 O有限>0 且开盘涨幅<9.5% (与引擎 tradable_entry 逐只 assert 一致)。
  附记 close_limit_sealed: t日收盘涨幅R>=9.5%且C>=H*0.999 (开盘可买但收盘封死另记)。
数据 cache_full5_v2 + bs_aligned_v2 (sha256 assert 同2394), 面板2020-09-28..2026-12-08,
主板前缀600/601/603/605/000/001/002/003含退市, 逐日真实isST。12-14当日未核实, 不联网。
试验数: 基线3宇宙x2maskx30种子(3档并行) + 审计计数; 参数搜索=0, 阈值扫描=0。
"""
import csv, hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
GAP = os.path.expanduser("~/workspace/data-3y/gap_sina.csv")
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
log(f"INPUT {GAP} bytes={os.path.getsize(GAP)} (12-09跨源开盘, 官方preclose未核实)")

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
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS baseline=3univx2maskx30seeds(3costs_parallel) audit=count_only "
    "param_search=0 threshold_scan=0 network=0")
log("NOTE 正式过线=0(本项不报新过线); 12-09~11 amount/isST缺(2415)不产生正式候选; 12-14未核实")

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
for uname, par in (("full", None), ("odd", 1), ("even", 0)):
    mr, ec = eqw_curve(par)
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
    nc = len(COSTS); curves = []; ntrs = []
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
        curves.append(eq); ntrs.append(ntr)
    return np.array(curves), ntrs

dts = days[s0:e0+1]
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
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

# ---------- 基线复现 (2394/2414) ----------
results = dict(task="2425 冷门池纸面日更对账 可买性逐只核对",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum())),
               baseline={}, audit={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
MASKS = {}; PCTS = {}
EXPECT = {"full": 2.8759, "odd": 1.8033, "even": 2.2007}
for uname, par in (("full", None), ("odd", 1), ("even", 0)):
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    pr, pa, po = pct_within(r20, elig), pct_within(amt_raw, elig), pct_within(off60, elig)
    mask = elig & (pr > 0.6) & (pa <= 0.2) & (po <= 0.2)
    MASKS[uname] = mask
    if uname == "full":
        PCTS = dict(r20=pr, amt=pa, off=po); ELIG_FULL = elig
    log(f"FUNNEL COLD62 {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
        f"gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
    curves, ntrs = run_cold(cands_by_entry(mask))
    rcurves, rntrs = run_cold(cands_by_entry(elig))
    w_eqw = weekly(EQW[uname]["curve"][None, :])[0]
    rec = {"costs": {}}
    for ci, cost in enumerate(COSTS):
        cur = curves[:, :, ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly(cur); wr = weekly(rcurves[:, :, ci])
        segs, yrs_out = seg_year_curve(cur)
        rfin = rcurves[:, :, ci][:, -1]
        r = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                 p90=float(np.percentile(fin, 90)), mdd_med=float(np.median(mdd)),
                 mdd_worst=float(mdd.min()), segs=segs, yrs=yrs_out,
                 wk_t_vs0_med=float(np.median([stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))])),
                 wk_t_vsEQW_med=float(np.median([stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(cur))])),
                 eqw_terminal=EQW[uname]["terminal"],
                 diff_vs_eqw=float(np.median(fin)-EQW[uname]["terminal"]),
                 rand_med=float(np.median(rfin)),
                 rand_inc=float(np.median(fin)-np.median(rfin)),
                 wk_t_vsRAND_med=float(np.median([stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))])))
        rec["costs"][str(cost)] = r
        log(f"BASELINE COLD62 {uname} cost={cost} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} "
            f"mdd_med={r['mdd_med']:.4f} mdd_worst={r['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={r['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={r['wk_t_vsEQW_med']:.3f} "
            f"eqw={r['eqw_terminal']:.4f} diff_vs_eqw={r['diff_vs_eqw']:+.4f} "
            f"rand_med={r['rand_med']:.4f} rand_inc={r['rand_inc']:+.4f} "
            f"wk_t_vsRAND_med={r['wk_t_vsRAND_med']:.3f}")
    med05 = rec["costs"]["0.005"]["med"]
    log(f"ACCEPTANCE {uname} med@0.5%={med05:.4f} expect={EXPECT[uname]:.4f} "
        f"trades_med={np.median(ntrs):.0f} rand_trades_med={np.median(rntrs):.0f} nweeks={len(GROUPS)}")
    assert abs(round(med05, 4) - EXPECT[uname]) < 5e-5, f"baseline mismatch {uname}"
    rec.update(trades_med=float(np.median(ntrs)), rand_trades_med=float(np.median(rntrs)))
    results["baseline"][uname] = rec
log("ACCEPTANCE_ALL baseline full2.8759 odd1.8033 even2.2007 @0.5% assert PASS")

# ---------- 可买性分类 ----------
CATS = ["buyable", "suspended_no_trade", "one_word_limit_up",
        "open_limit_sealed_approx", "open_ge_9p5_not_sealed"]
def classify(t, i):
    """t=入场日索引, i=股票索引; 返回 (cat, gap, close_sealed)。"""
    gap = float(open_gap[t, i]) if np.isfinite(open_gap[t, i]) else float("nan")
    close_sealed = bool(traded[t, i] and R[t, i] >= 0.095 and np.isfinite(H[t, i])
                        and C[t, i] >= H[t, i]*0.999)
    if (not traded[t, i]) or (not np.isfinite(O[t, i])) or O[t, i] <= 0 or not np.isfinite(gap):
        return "suspended_no_trade", gap, close_sealed
    if gap >= 0.095:
        o, hh, ll, cc = O[t, i], H[t, i], L[t, i], C[t, i]
        if all(np.isfinite(x) for x in (hh, ll, cc)) and \
           max(abs(hh-o), abs(ll-o), abs(cc-o)) <= 1e-6*max(o, 1.0):
            return "one_word_limit_up", gap, close_sealed
        if np.isfinite(ll) and ll >= o*0.999:
            return "open_limit_sealed_approx", gap, close_sealed
        return "open_ge_9p5_not_sealed", gap, close_sealed
    return "buyable", gap, close_sealed

mask_full = MASKS["full"]
# 逐只与引擎一致性 assert: 全信号日候选 buyable == tradable_entry[t]
chk_n = chk_bad = 0
for s in range(0, T-1):
    for i in np.where(mask_full[s])[0]:
        cat, _, _ = classify(s+1, int(i))
        chk_n += 1
        if (cat == "buyable") != bool(tradable_entry[s+1, i]):
            chk_bad += 1
log(f"CONSISTENCY candidate_stockdays_all_panel={chk_n} buyable_vs_tradable_entry_mismatch={chk_bad}")
assert chk_bad == 0

def audit_range(s_list, label, gate_only):
    cnt = {c: 0 for c in CATS}; cand = 0; close_sealed_buyable = 0; gdays = 0
    for s in s_list:
        if gate_only and not above[s]:
            continue
        gdays += 1
        for i in np.where(mask_full[s])[0]:
            cat, _, cs = classify(s+1, int(i))
            cnt[cat] += 1; cand += 1
            if cat == "buyable" and cs:
                close_sealed_buyable += 1
    def rate(x): return x/cand if cand else float("nan")
    sealed = cnt["one_word_limit_up"] + cnt["open_limit_sealed_approx"]
    log(f"AUDIT {label} gate_only={int(gate_only)} signal_days_counted={gdays} cand={cand} "
        f"buyable={cnt['buyable']} buyable_rate={rate(cnt['buyable']):.4f} "
        f"suspended_no_trade={cnt['suspended_no_trade']} ({rate(cnt['suspended_no_trade']):.4f}) "
        f"one_word_limit_up={cnt['one_word_limit_up']} ({rate(cnt['one_word_limit_up']):.4f}) "
        f"open_limit_sealed_approx={cnt['open_limit_sealed_approx']} ({rate(cnt['open_limit_sealed_approx']):.4f}) "
        f"sealed_total={sealed} sealed_rate={rate(sealed):.4f} "
        f"open_ge_9p5_not_sealed={cnt['open_ge_9p5_not_sealed']} ({rate(cnt['open_ge_9p5_not_sealed']):.4f}) "
        f"buyable_but_close_limit_sealed={close_sealed_buyable}")
    return dict(label=label, gate_only=gate_only, days=gdays, cand=cand, counts=cnt,
                buyable_rate=rate(cnt["buyable"]), sealed_rate=rate(sealed),
                one_word_rate=rate(cnt["one_word_limit_up"]),
                buyable_close_sealed=close_sealed_buyable)

# 历史对照: 净值期信号日 s in [s0-1, e0-2] (t<=e0-1? 引擎入场t<e0) 与全期 t<=T-1
hist_nav_s = list(range(s0-1, e0-1))          # 同2394 sig_days, t=s+1<=e0
hist_all_s = list(range(s0-1, T-1))           # t<=2026-12-08
results["audit"]["hist_nav_gate"] = audit_range(hist_nav_s, f"hist_nav {days[hist_nav_s[0]]}..{days[hist_nav_s[-1]]}", True)
results["audit"]["hist_nav_all"] = audit_range(hist_nav_s, f"hist_nav {days[hist_nav_s[0]]}..{days[hist_nav_s[-1]]}", False)
results["audit"]["hist_all_gate"] = audit_range(hist_all_s, f"hist_all {days[hist_all_s[0]]}..{days[hist_all_s[-1]]}", True)
for y in range(2021, 2027):
    ys = [s for s in hist_all_s if yrs[s] == y]
    if ys:
        results["audit"][f"year{y}_gate"] = audit_range(ys, f"year{y}", True)

# ---------- 最近20信号日逐日 ----------
last20_s = list(range(T-21, T-1))   # s 止 T-2=2026-12-07, t<=2026-12-08
log(f"RECENT20 signal_days {days[last20_s[0]]}..{days[last20_s[-1]]} entry {days[last20_s[0]+1]}..{days[last20_s[-1]+1]}")
recent_rows = []
for s in last20_s:
    idx = np.where(mask_full[s])[0]
    cnt = {c: 0 for c in CATS}
    for i in idx:
        cnt[classify(s+1, int(i))[0]] += 1
    sealed = cnt["one_word_limit_up"] + cnt["open_limit_sealed_approx"]
    log(f"RECENT20_DAY s={days[s]} t={days[s+1]} gate={int(above[s])} elig={int(ELIG_FULL[s].sum())} "
        f"cand={len(idx)} buyable={cnt['buyable']} suspended={cnt['suspended_no_trade']} "
        f"one_word={cnt['one_word_limit_up']} sealed_approx={cnt['open_limit_sealed_approx']} "
        f"sealed_total={sealed} open_ge9p5_notsealed={cnt['open_ge_9p5_not_sealed']} "
        f"codes=" + (",".join(syms[int(i)][-6:] for i in idx) if len(idx) else "-"))
    recent_rows.append(dict(s=days[s], t=days[s+1], gate=bool(above[s]),
                            elig=int(ELIG_FULL[s].sum()), cand=int(len(idx)), counts=cnt,
                            codes=[syms[int(i)][-6:] for i in idx]))
results["audit"]["recent20_gate"] = audit_range(last20_s, "recent20", True)
results["audit"]["recent20_all"] = audit_range(last20_s, "recent20", False)
g20 = [r for r in recent_rows if r["gate"]]
log(f"RECENT20_SUMMARY days={len(recent_rows)} gate_open_days={len(g20)} "
    f"gate_cand_per_gate_day={sum(r['cand'] for r in g20)/max(len(g20),1):.4f} "
    f"cand_per_day_all={sum(r['cand'] for r in recent_rows)/len(recent_rows):.4f}")
results["recent20_days"] = recent_rows

# ---------- 逐只名单: s=2026-12-07 (面板内) 与 s=2026-12-08 (t跨源) ----------
def cand_rows_panel(s):
    rows = []
    for i in np.where(mask_full[s])[0]:
        i = int(i); cat, gap, cs = classify(s+1, i)
        rows.append(dict(code=syms[i][-6:], sym=syms[i], s=days[s], t=days[s+1],
                         gate=bool(above[s]), elig=int(ELIG_FULL[s].sum()),
                         r20_pct=float(PCTS["r20"][s, i]), amt_pct=float(PCTS["amt"][s, i]),
                         off_pct=float(PCTS["off"][s, i]), amt_raw=float(amt_raw[s, i]),
                         raw_close_s=float(RAW[s, i]), open_t=float(O[s+1, i]),
                         prev_cf=float(Cf[s, i]), gap=gap, high_t=float(H[s+1, i]),
                         low_t=float(L[s+1, i]), close_t=float(C[s+1, i]),
                         vol_t=float(V[s+1, i]), cat=cat, close_limit_sealed=cs,
                         buyable=bool(tradable_entry[s+1, i])))
        log(f"CAND s={days[s]} t={days[s+1]} gate={int(above[s])} code={syms[i][-6:]} "
            f"r20pct={PCTS['r20'][s,i]:.4f} amtpct={PCTS['amt'][s,i]:.4f} offpct={PCTS['off'][s,i]:.4f} "
            f"amt_raw={amt_raw[s,i]:.1f} raw_close_s={RAW[s,i]:.4f} open_t={O[s+1,i]:.4f} "
            f"prev_cf={Cf[s,i]:.4f} gap={gap*100:+.4f}% H_t={H[s+1,i]:.4f} L_t={L[s+1,i]:.4f} "
            f"C_t={C[s+1,i]:.4f} V_t={V[s+1,i]:.0f} cat={cat} close_limit_sealed={int(cs)} "
            f"buyable={int(tradable_entry[s+1,i])}")
    if not rows:
        log(f"CAND s={days[s]} t={days[s+1]} gate={int(above[s])} elig={int(ELIG_FULL[s].sum())} cand=0")
    return rows

s_last_verif = T-2   # 2026-12-07
log(f"LATEST_VERIFIABLE s={days[s_last_verif]} t={days[s_last_verif+1]} gate={int(above[s_last_verif])} "
    f"elig={int(ELIG_FULL[s_last_verif].sum())} cand={int(mask_full[s_last_verif].sum())}")
results["cand_latest_verifiable"] = cand_rows_panel(s_last_verif)

s_last = T-1         # 2026-12-08, t=2026-12-09 面板外
gap_rows = {}
with open(GAP) as fh:
    for row in csv.DictReader(fh):
        if row["date"] == "2026-12-09":
            gap_rows[row["symbol"]] = row
log(f"LATEST_SIGNAL s={days[s_last]} t=2026-12-09(panel外) gate={int(above[s_last])} "
    f"elig={int(ELIG_FULL[s_last].sum())} cand={int(mask_full[s_last].sum())} "
    f"gap_sina_2026-12-09_rows={len(gap_rows)} official_preclose=未核实 formal_paper_cand=0(2415规则14)")
rows08 = []
for i in np.where(mask_full[s_last])[0]:
    i = int(i); g = gap_rows.get(syms[i])
    if g is None:
        log(f"CAND08 s={days[s_last]} code={syms[i][-6:]} t_open=未核实(gap_sina无行) cat=未核实")
        rows08.append(dict(code=syms[i][-6:], sym=syms[i], s=days[s_last], cat="未核实"))
        continue
    o_t, h_t, l_t, c_t = (float(g[k]) for k in ("open", "high", "low", "close"))
    prev = float(g["prev_close"]); vol = float(g["volume_shares"])
    gap = o_t/prev - 1
    if vol <= 0 or o_t <= 0:
        cat = "suspended_no_trade"
    elif gap >= 0.095 and max(abs(h_t-o_t), abs(l_t-o_t), abs(c_t-o_t)) <= 1e-6*max(o_t, 1.0):
        cat = "one_word_limit_up"
    elif gap >= 0.095 and l_t >= o_t*0.999:
        cat = "open_limit_sealed_approx"
    elif gap >= 0.095:
        cat = "open_ge_9p5_not_sealed"
    else:
        cat = "buyable_cross_source_unverified_preclose"
    log(f"CAND08 s={days[s_last]} t=2026-12-09 code={syms[i][-6:]} "
        f"r20pct={PCTS['r20'][s_last,i]:.4f} amtpct={PCTS['amt'][s_last,i]:.4f} offpct={PCTS['off'][s_last,i]:.4f} "
        f"amt_raw={amt_raw[s_last,i]:.1f} raw_close_s={RAW[s_last,i]:.4f} open_t_cross={o_t:.4f} "
        f"prev_close_cross={prev:.4f} gap={gap*100:+.4f}% H_t={h_t:.4f} L_t={l_t:.4f} C_t={c_t:.4f} "
        f"vol_shares={vol:.0f} cat={cat} official_preclose=未核实")
    rows08.append(dict(code=syms[i][-6:], sym=syms[i], s=days[s_last], t="2026-12-09",
                       gate=bool(above[s_last]), elig=int(ELIG_FULL[s_last].sum()),
                       r20_pct=float(PCTS["r20"][s_last, i]), amt_pct=float(PCTS["amt"][s_last, i]),
                       off_pct=float(PCTS["off"][s_last, i]), amt_raw=float(amt_raw[s_last, i]),
                       raw_close_s=float(RAW[s_last, i]), open_t_cross=o_t,
                       prev_close_cross=prev, gap=gap, high_t=h_t, low_t=l_t, close_t=c_t,
                       vol_shares=vol, cat=cat))
results["cand_latest_signal_1208"] = rows08
log("UNVERIFIED 2026-12-09..11 amount/isST缺(2415) 2026-12-14当日未核实 官方preclose未核实 盘口排队未核实")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
