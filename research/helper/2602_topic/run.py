"""2602 W4偶2026无垫填充复核(只压力/诊断, formal_pass=0, 不报过线).
背景: 2597偶2026带臂增量成本垫delta=-0.2383%往返、平衡往返总成本0.2617%
(<基准0.5%), 带项Shapley log@0.5%=-0.0628. 本项判无垫是成本还是信号质量:
复核2026偶信号填充率/跳过率与带项逐季符号. 引擎/W4定义/奇偶分半/成本口径
全同2597(源2584/2589): 前日涨停、~LU[t-1]、rp60<=0.5、面板价>=3、次日开盘
落前收[0.96,0.97]; 四臂涨停池/涨停+低开带/涨停+其余无带/W4同W4入场日、
序贯不重叠、1万整手、开盘入次日收盘出(跌停顺延)、税后分红div_factor=0.8、
seed0..29均匀抽1只、代码末位奇偶分半不换、段重置. cost=每笔往返一次性扣除
(非单边, 单边等价=往返/2仅算术换算). 不扫阈值、不换分半、不挑季.

先assert复现2597偶2026基线(日34/信号45/W4交易中位28/W4中位0.7367/
带log共同成本0.25/0.5/1%=-0.0616/-0.0628/-0.0645/delta=-0.2383%/
平衡往返0.2617%)与2594偶2026逐季带log@0.5%(Q1+0.0434/Q2-0.1568/
Q3+0.0037/Q4+0.0080, 季段重置口径同2594)后才判读.

填充/跳过定义(事前写定; 历史项只报信号数/入场日/交易中位, 无填充率口径,
故本项新定义但分子分母与历史三数逐一对应, 可由历史output复算对照):
- 入场日=段内W4信号日(a<=en<b, 段末日排除同2589/2594); 信号=该些日W4候选
  股票数之和. 主口径日填充率=每种子实际成交笔数/入场日数(30种子中位/均值),
  日跳过率=1-日填充率. 副口径信号填充率=成交笔数/信号数(同日多信号引擎
  设计只抽1只, 机械偏低, 只作对照不主判).
- 跳过分解(每种子计数, 合计=入场日-成交): overlap=序贯持仓未平跳过
  (en<free, 含跌停顺延拉长占用); pool_empty=该臂当日池空/无有限开盘价;
  no_exit=抽中票无可执行离场日; lot_zero=1万整手为0(开盘价>100);
  overlap2=二遍序贯复核跳过(引擎原样保留). 另报成交日信号数与
  同日未抽信号数=成交日信号-成交笔数、跳过日信号数.
- 对照: 偶2021-25逐年W4日填充率(历史)、奇2026同口径、四臂2026偶填充差
  (带臂vs无带臂交易中位差, 判填充是否差分压带项).

带项逐季符号: 偶2026Q1-Q4季段重置(同2594: 季首/末交易日为段界, Q4至
2026-11-30未满季), 带Shapley log两顺序平均, 报共同成本0%/0.25%/0.5%/1%
四档符号(0%为毛带项, 判成本贡献). 另报偶逐年带log@0%与@0.5%、四臂毛
单笔收益r(开盘入离场收盘出, 未扣成本, 30种子成交池汇总+种子均值中位;
种子间同票重复计, 只描述)与胜率.

判据(事前写定, 区分成本 vs 信号质量):
(1) cost_driven: 偶2026年带log@0%(毛)>0 且 @0.5%<=0, 即收费才翻负;
(2) signal_quality_single_quarter: 毛带log<=0(未收费已负) 且2026逐季
    @0.5%正季>=3/4 且去最差季后逐季和>0;
(3) signal_quality_broad: 毛带log<=0 且正季<=2/4;
(4) 其余 mixed. 填充塌陷标记(独立于主判): 偶2026 W4日填充率中位
    < 偶2021-25逐年日填充率中位之最小值-0.10(10pp) 才称fill_collapse,
    否则fill_not_collapsed; 差分填充标记: 带两臂交易中位均值比无带两臂
    低>=2笔称differential_fill_gap, 否则无差分填充缺口.
试验计数: 偶逐年6格+奇2026 1格+偶2026逐季4格=11格x4臂x30种子段跑,
成本四档解析终值(与引擎逐种子assert), delta求根1次(二分70步, 压力求根
非阈值扫描). 执行/真实滑点/滚动样本外未核实. 需pyarrow: 见report复跑命令.
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"; F3 = f"{W}/data/daily_bs.parquet"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)
CHECKS = [0, 0]
def check(cond, label):
    CHECKS[1] += 1
    if cond: CHECKS[0] += 1
    else: log(f"CHECK_FAIL {label}")
    assert cond, label

for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"),
               (F3, "4d6797284bb9cd15b0b4044c6f996a88a2e5af87bc4ee23774bc174cb2cc2fbc")):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
    check(h.hexdigest() == exp, "SHA mismatch STOP")

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
check(list(bs["days"]) == days and list(bs["syms"]) == syms, "bs align STOP")
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
BASE = 0.005; COSTS = (0.0, 0.0025, 0.005, 0.01)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("NOTE 2602只压力/诊断: W4偶2026无垫填充复核(填充/跳过分解+带项逐季符号+毛带log@0%判成本vs信号质量)事前写定见docstring; "
    "不扫阈值不换分半不判五线不报过线候选, formal_pass=0; 执行/真实滑点/滚动样本外未核实")

def pmask(par): return parity == par
P = np.cumprod(1+Rc, axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_f(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000 // (p*100))*100
    return sh*p/10000 if sh > 0 else 0.0

def w4_signals(par):
    sig = {}; pm = pmask(par)
    for en in range(s0, e0):
        t = en-1
        cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                        & np.isfinite(rp60[t]) & (rp60[t] <= 0.5) & pm)[0]
        if len(cand) == 0: continue
        op = O[en, cand]/Cf[t, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): sig[en] = keep
    return sig

def run_segment(pool, entry_days, a, b, cost=BASE, seeds=range(30), div_factor=0.8):
    """2597引擎原样 + 跳过原因计数(rng消费顺序不变). entry_days=W4入场日全集."""
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl, free = [], a
        sk = dict(overlap=0, pool_empty=0, no_exit=0, lot_zero=0, overlap2=0)
        for en in entry_days:
            if en < free: sk["overlap"] += 1; continue
            cand = pool.get(en, np.array([], dtype=int))
            idx = cand[np.isfinite(O[en, cand])] if len(cand) else cand
            if len(idx) == 0: sk["pool_empty"] += 1; continue
            i = int(idx[rng.integers(len(idx))]); x = exit_defer(en, i, en+1)
            if x is None or x <= en: sk["no_exit"] += 1; continue
            tl.append((en, x, i)); free = x+1
        taken, free2 = [], a
        for en, x, i in tl:
            if en < free2: sk["overlap2"] += 1; continue
            f = lot_f(O[en, i])
            if f <= 0: sk["lot_zero"] += 1; continue
            ent_adj_w = P[en-1, i]*O[en, i]/Cf[en-1, i]
            div_cum = {}
            if div_factor:
                acc = 0.0
                for tt in range(en+1, min(x, b)+1):
                    if YDIV[tt, i] > 0:
                        acc += div_factor*YDIV[tt, i]*P[tt-1, i]/ent_adj_w
                    div_cum[tt] = acc
            taken.append(dict(en=en, ex=x, i=i, f=f,
                              r=(C[x, i]/O[en, i]-1) if x <= b else (Cf[b, i]/O[en, i]-1),
                              realized=bool(x <= b), cost=cost, yr=int(yrs[en]),
                              div_frac=(div_cum.get(min(x, b), 0.0) if div_factor else 0.0),
                              div_cum=div_cum, hold=int(x-en)))
            free2 = x+1
        eq = np.ones(b-a+1); cap = 1.0; ti = 0
        tr = sorted(taken, key=lambda z: z["en"]); cur = None
        for tt in range(a, b+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if tt < min(z["ex"], b+1) and tt < b or (tt == b and not z["realized"]):
                    eq[tt-a] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]]
                                     + z["f"]*z["div_cum"].get(tt, 0.0))
                elif tt == z["ex"] and z["realized"]:
                    cap = base*(1+z["f"]*(z["r"]-z["cost"]+z["div_frac"])); eq[tt-a] = cap; cur = None
                else: eq[tt-a] = cap
            else: eq[tt-a] = cap
        runs.append(dict(seed=sd, terminal=float(eq[-1]), trades=taken, curve=eq, skips=sk))
    return runs

def mdd_of(curve):
    ext = np.concatenate([[1.0], curve])
    return float((ext/np.maximum.accumulate(ext)-1).min())

# 除息识别(同2597)
try:
    import pyarrow.parquet as pq
except ImportError:
    raise SystemExit("需要 pyarrow: python3 -m venv --system-site-packages /tmp/v2564 && "
                     "/tmp/v2564/bin/pip install -q pyarrow==16.1.0 && /tmp/v2564/bin/python run.py")
df = pq.read_table(F3, columns=["date", "code", "preclose", "close"]).to_pandas()
dayidx = {x: i for i, x in enumerate(days)}; symidx = {s: i for i, s in enumerate(syms)}
ti = df["date"].astype(str).str[:10].map(dayidx); ii = df["code"].str.replace(".", "", regex=False).map(symidx)
ok = ti.notna() & ii.notna()
PRE = np.full((T, N), np.nan); CL = np.full((T, N), np.nan)
PRE[ti[ok].astype(int), ii[ok].astype(int)] = df.loc[ok, "preclose"].astype(float)
CL[ti[ok].astype(int), ii[ok].astype(int)] = df.loc[ok, "close"].astype(float)
ratio = np.where(np.isfinite(C) & np.isfinite(RAW) & (RAW > 0), C/np.where(RAW > 0, RAW, np.nan), np.nan)
prev_raw = pd.DataFrame(CL).ffill().shift(1).values
prev_ratio = pd.DataFrame(ratio).ffill().shift(1).values
with np.errstate(invalid="ignore", divide="ignore"):
    Jm = np.where(np.isfinite(ratio) & np.isfinite(prev_ratio) & (prev_ratio > 0), ratio/prev_ratio, 1.0)
    Yall = (prev_raw - PRE*Jm)/prev_raw
YDIV = np.where(np.isfinite(Yall) & (Yall > 0.0005), Yall, 0.0)
win = np.zeros(T, bool); win[s0:e0+1] = True
sel = win[:, None] & main[None, :] & np.isfinite(PRE/prev_raw)
ev = sel & (Yall > 0.0005); cash = ev & (Jm <= 1.001)
log(f"DIV_FUNNEL window_main_stockdays={int(sel.sum())} events_y_gt_0.0005={int(ev.sum())} "
    f"cash_only={int(cash.sum())} payer_stocks={int((ev.sum(0) > 0).sum())} of main={int(main.sum())}")
Rraw = np.full_like(C, np.nan); Rraw[1:] = Cf[1:]/Cf[:-1]-1
log(f"DIV_VALIDATE cash_exdiv_close_ret mean={np.nanmean(Rraw[cash]):.4f} mean_y={Yall[cash].mean():.4f} "
    f"ret_plus_y_mean={np.nanmean(Rraw[cash]+Yall[cash]):.4f}")
check(abs(np.nanmean(Rraw[cash]+Yall[cash])) < 0.002, "exdiv validation fail STOP")

ARMS = ("limitup_pool", "lu_band", "lu_other_noband", "w4")
def build_pools(par):
    pm = pmask(par)
    sig_all = w4_signals(par); sig = {en: v for en, v in sig_all.items() if en > s0}
    pools = {"w4": sig}
    for name in ("limitup_pool", "lu_band", "lu_other_noband"):
        sp = {}
        for en in sig:
            t = en - 1
            idx = np.where(main & pm & LU[t] & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                           & tradable_entry[en])[0]
            if name == "lu_band" and len(idx):
                op = O[en, idx]/Cf[t, idx]
                idx = idx[(op >= 0.96) & (op <= 0.97)]
            elif name == "lu_other_noband" and len(idx):
                idx = idx[(~LU[t-1, idx]) & np.isfinite(rp60[t, idx]) & (rp60[t, idx] <= 0.5)]
            if len(idx): sp[en] = idx
        pools[name] = sp
    return sig, pools

def terminal_at(trades, b, cost):
    term = 1.0
    for z in trades:
        if z["realized"]: term *= 1 + z["f"]*(z["r"] - cost + z["div_frac"])
        else: term *= (1 - z["f"] + z["f"]*Cf[b, z["i"]]/O[z["en"], z["i"]]
                       + z["f"]*z["div_cum"].get(b, 0.0))
    return term
def med_at(runs, b, cost):
    return float(np.median([terminal_at(r["trades"], b, cost) for r in runs]))
def band_log_uniform(runs_by_arm, b, cost):
    med = {n: med_at(runs_by_arm[n], b, cost) for n in ARMS}
    a_ = float(np.log(med["lu_band"]/med["limitup_pool"]))
    b_ = float(np.log(med["w4"]/med["lu_other_noband"]))
    return (a_+b_)/2, a_, b_, med

def run_cell(uname, label, a, b, sig, pools):
    entry_days = sorted(en for en in sig if a <= en < b)
    n_sig = int(sum(len(sig[en]) for en in entry_days))
    runs_by_arm, rec = {}, dict(label=label, seg_start=days[a], seg_end=days[b],
                                w4_days=len(entry_days), w4_signals=n_sig, arms={})
    for name in ARMS:
        sp = {en: v for en, v in pools[name].items() if a <= en < b}
        runs = run_segment(sp, entry_days, a, b)
        runs_by_arm[name] = runs
        err = max(abs(terminal_at(r["trades"], b, BASE) - r["terminal"]) for r in runs)
        check(err < 1e-12, f"analytic {uname} {label} {name} STOP")
        for r in runs:
            check(len(r["trades"]) + sum(r["skips"].values()) == len(entry_days),
                  f"fill accounting {uname} {label} {name} seed{r['seed']} STOP")
        terms = np.array([r["terminal"] for r in runs])
        ntr = np.array([len(r["trades"]) for r in runs], float)
        sk_med = {k: float(np.median([r["skips"][k] for r in runs]))
                  for k in ("overlap", "pool_empty", "no_exit", "lot_zero", "overlap2")}
        sk_mean = {k: float(np.mean([r["skips"][k] for r in runs])) for k in sk_med}
        fill_day = ntr/len(entry_days) if entry_days else np.array([np.nan])
        fill_sig = ntr/n_sig if n_sig else np.array([np.nan])
        # 信号侧: 成交日信号数(种子中位)
        sig_taken_day = float(np.median([sum(len(sig[z["en"]]) for z in r["trades"]) for r in runs]))
        rs = np.array([z["r"] for r in runs for z in r["trades"]])
        seed_mean_r = np.array([np.mean([z["r"] for z in r["trades"]]) if r["trades"] else np.nan
                                for r in runs])
        med_curve = np.median(np.array([r["curve"] for r in runs]), axis=0)
        arec = dict(med05=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                    p90=float(np.percentile(terms, 90)), trades_med=float(np.median(ntr)),
                    trades_mean=float(ntr.mean()), trades_min=float(ntr.min()), trades_max=float(ntr.max()),
                    fill_day_med=float(np.median(fill_day)), fill_day_mean=float(fill_day.mean()),
                    skip_day_med=float(1-np.median(fill_day)),
                    fill_signal_med=float(np.median(fill_sig)),
                    skips_med=sk_med, skips_mean=sk_mean,
                    signals_on_taken_days_med=sig_taken_day,
                    signals_not_picked_same_day_med=float(sig_taken_day-np.median(ntr)),
                    signals_on_skipped_days_med=float(n_sig-sig_taken_day),
                    gross_r_mean=float(rs.mean()) if len(rs) else None,
                    gross_r_med=float(np.median(rs)) if len(rs) else None,
                    gross_win=float((rs > 0).mean()) if len(rs) else None,
                    gross_seed_mean_r_med=float(np.nanmedian(seed_mean_r)),
                    pooled_trades=int(len(rs)),
                    hold_gt1_frac=float(np.mean([z["hold"] > 1 for r in runs for z in r["trades"]]))
                    if len(rs) else None,
                    unre_med=float(np.median([sum(1 for z in r["trades"] if not z["realized"]) for r in runs])),
                    mdd_medcurve=mdd_of(med_curve), analytic_max_err=float(err))
        rec["arms"][name] = arec
        log(f"CELL_ARM {uname} {label} {name} med05={arec['med05']:.4f} p10={arec['p10']:.4f} p90={arec['p90']:.4f} "
            f"trades_med={arec['trades_med']:.0f} trades_range={arec['trades_min']:.0f}-{arec['trades_max']:.0f} "
            f"unre_med={arec['unre_med']:.0f} mdd_medcurve={arec['mdd_medcurve']:.4f}")
        log(f"FILL {uname} {label} {name} entry_days={len(entry_days)} signals={n_sig} "
            f"fill_day_med={arec['fill_day_med']:.4f} fill_day_mean={arec['fill_day_mean']:.4f} "
            f"skip_day_med={arec['skip_day_med']:.4f} fill_signal_med={arec['fill_signal_med']:.4f} "
            f"skip_med overlap={sk_med['overlap']:.1f} pool_empty={sk_med['pool_empty']:.1f} "
            f"no_exit={sk_med['no_exit']:.1f} lot_zero={sk_med['lot_zero']:.1f} overlap2={sk_med['overlap2']:.1f} "
            f"skip_mean overlap={sk_mean['overlap']:.2f} pool_empty={sk_mean['pool_empty']:.2f} "
            f"no_exit={sk_mean['no_exit']:.2f} lot_zero={sk_mean['lot_zero']:.2f} overlap2={sk_mean['overlap2']:.2f} "
            f"signals_on_taken_days_med={sig_taken_day:.1f} not_picked_same_day_med={arec['signals_not_picked_same_day_med']:.1f} "
            f"signals_on_skipped_days_med={arec['signals_on_skipped_days_med']:.1f}")
        log(f"GROSS {uname} {label} {name} pooled_trades={arec['pooled_trades']} gross_r_mean={arec['gross_r_mean']:+.4f} "
            f"gross_r_med={arec['gross_r_med']:+.4f} gross_win={arec['gross_win']:.4f} "
            f"seed_mean_r_med={arec['gross_seed_mean_r_med']:+.4f} hold_gt1_frac={arec['hold_gt1_frac']:.4f}")
    band = {}
    for cost in COSTS:
        shap, ba, bb, med = band_log_uniform(runs_by_arm, b, cost)
        band[str(cost)] = dict(shap_log=shap, bandA_log=ba, bandB_log=bb, med=med)
        log(f"BAND {uname} {label} cost={cost} shap_log={shap:+.4f} bandA_log={ba:+.4f} bandB_log={bb:+.4f} "
            f"med lu={med['limitup_pool']:.4f} lu_band={med['lu_band']:.4f} "
            f"lu_other={med['lu_other_noband']:.4f} w4={med['w4']:.4f}")
    rec["band_uniform"] = band
    return rec, runs_by_arm

results = dict(
    task="2602 W4 even-2026 no-cushion fill review (stress/diagnostic only, formal_pass=0): "
         "fill/skip decomposition + quarterly band-term sign + gross band log at 0% cost, "
         "2597/2594 engine/definitions reused, code-last-digit parity",
    panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
               main_odd=int((main & (parity == 1)).sum()), main_even=int((main & (parity == 0)).sum()),
               nav_start=days[s0], nav_end=days[e0]),
    definition=dict(
        fill_day="taken trades per seed / W4 entry days in segment (median/mean over 30 seeds); skip_day=1-fill_day",
        fill_signal="taken trades / W4 signals (stock-days); same-day multi-signal mechanically caps at 1 pick/day, secondary only",
        skips="overlap=sequential holding not yet exited; pool_empty=arm pool empty/no finite open; "
              "no_exit=no executable exit; lot_zero=10000 lot rounds to 0; overlap2=second-pass sequential recheck",
        history_note="prior items reported signals/entry-days/trades_med only, no fill-rate; numerator/denominators identical so history recomputable",
        band_log="Shapley log two-ordering average, uniform cost on all arms; 0% = gross band term"),
    criteria="cost_driven iff even2026 band_log@0%>0 and @0.5%<=0; signal_quality_single_quarter iff gross<=0 "
             "and 2026 quarters pos>=3/4@0.5% and sum ex worst quarter>0; signal_quality_broad iff gross<=0 "
             "and pos<=2/4; else mixed. fill_collapse iff even2026 w4 fill_day_med < min(even2021-25 yearly "
             "fill_day_med)-0.10. differential_fill_gap iff band arms trades_med mean >=2 below noband arms.",
    trials="11 cells (even yearly 6 + odd2026 1 + even2026 quarters 4) x4 arms x30 seeds segment runs; "
           "4 uniform costs analytic; 1 delta root solve (70-step bisection, stress root-finding); "
           "thresholds fixed, no scan, split=code_last_digit_only",
    execution="未核实", rolling_oos="未核实（本项未做滚动样本外）", formal_pass=0, cells={})

sig_e, pools_e = build_pools(0); sig_o, pools_o = build_pools(1)
log(f"FUNNEL even univ_main={int((main & pmask(0)).sum())} w4_signals={sum(len(v) for v in sig_e.values())} w4_signal_days={len(sig_e)}")
log(f"FUNNEL odd univ_main={int((main & pmask(1)).sum())} w4_signals={sum(len(v) for v in sig_o.values())} w4_signal_days={len(sig_o)}")

# 偶逐年
even_yearly, runs_e2026, b_e2026 = {}, None, None
EXP_EVEN_SIG = {2021: (12, 13, 10), 2022: (26, 32, 19), 2023: (5, 5, 5),
                2024: (14, 15, 13), 2025: (12, 13, 10), 2026: (34, 45, 28)}
for y in range(2021, 2027):
    idx_y = [i for i in range(s0, e0+1) if yrs[i] == y]
    rec, runs = run_cell("even", f"year={y}", idx_y[0], idx_y[-1], sig_e, pools_e)
    ed, es, et = EXP_EVEN_SIG[y]
    check(rec["w4_days"] == ed and rec["w4_signals"] == es
          and rec["arms"]["w4"]["trades_med"] == et, f"2597 even signals {y} STOP")
    even_yearly[str(y)] = rec
    if y == 2026: runs_e2026, b_e2026 = runs, idx_y[-1]
results["cells"]["even_yearly"] = even_yearly

# 2597偶2026基线assert + delta复解
r26 = even_yearly["2026"]
check(round(r26["arms"]["w4"]["med05"], 4) == 0.7367, "2597 w4 med2026 STOP")
for cost, exp in ((0.0025, -0.0616), (0.005, -0.0628), (0.01, -0.0645)):
    check(round(r26["band_uniform"][str(cost)]["shap_log"], 4) == exp,
          f"2597 band log {cost} STOP")
noband_med = {n: r26["arms"][n]["med05"] for n in ("limitup_pool", "lu_other_noband")}
def band_log_delta(delta):
    m_band = med_at(runs_e2026["lu_band"], b_e2026, BASE+delta)
    m_w4 = med_at(runs_e2026["w4"], b_e2026, BASE+delta)
    return (np.log(m_band/noband_med["limitup_pool"]) + np.log(m_w4/noband_med["lu_other_noband"]))/2
lo, hi = -0.02, 0.08
check(band_log_delta(lo) > 0 and band_log_delta(hi) < 0, "delta bracket STOP")
for _ in range(70):
    mid = (lo+hi)/2
    if band_log_delta(mid) > 0: lo = mid
    else: hi = mid
delta = (lo+hi)/2; breakeven = BASE+delta
check(round(delta*100, 4) == -0.2383 and round(breakeven*100, 4) == 0.2617,
      f"2597 delta/breakeven STOP delta={delta*100:.4f} be={breakeven*100:.4f}")
log(f"REPRO2597 even year=2026 w4_days={r26['w4_days']} w4_signals={r26['w4_signals']} "
    f"w4_trades_med={r26['arms']['w4']['trades_med']:.0f} w4_med05={r26['arms']['w4']['med05']:.4f} "
    f"band_log 0.25%={r26['band_uniform']['0.0025']['shap_log']:+.4f} "
    f"0.5%={r26['band_uniform']['0.005']['shap_log']:+.4f} 1%={r26['band_uniform']['0.01']['shap_log']:+.4f} "
    f"delta_cushion_roundtrip={delta*100:+.4f}% breakeven_total_roundtrip={breakeven*100:.4f}% "
    f"breakeven_oneway_equiv={breakeven*50:.4f}% OK")
results["repro2597_even2026"] = dict(delta_cushion_roundtrip=float(delta),
                                     breakeven_total_roundtrip=float(breakeven),
                                     breakeven_oneway_equiv=float(breakeven/2))

# 奇2026对照
idx_o = [i for i in range(s0, e0+1) if yrs[i] == 2026]
rec_o, _ = run_cell("odd", "year=2026", idx_o[0], idx_o[-1], sig_o, pools_o)
check(rec_o["w4_days"] == 31 and rec_o["w4_signals"] == 40
      and rec_o["arms"]["w4"]["trades_med"] == 27, "2597 odd2026 signals STOP")
check(round(rec_o["band_uniform"]["0.005"]["shap_log"], 4) == 0.3775, "2597 odd2026 band STOP")
log(f"REPRO2597 odd year=2026 w4_days={rec_o['w4_days']} w4_signals={rec_o['w4_signals']} "
    f"w4_trades_med={rec_o['arms']['w4']['trades_med']:.0f} band_log05={rec_o['band_uniform']['0.005']['shap_log']:+.4f} OK")
results["cells"]["odd_2026"] = rec_o

# 偶2026逐季(2594季段重置)
def q_of(en):
    return int(days[en][:4]), (int(days[en][5:7])-1)//3+1
EXP_Q_BAND05 = {"2026Q1": 0.0434, "2026Q2": -0.1568, "2026Q3": 0.0037, "2026Q4": 0.0080}
quarters = {}
for q in range(1, 5):
    idx_q = [i for i in range(s0, e0+1) if q_of(i) == (2026, q)]
    rec, _ = run_cell("even", f"2026Q{q}", idx_q[0], idx_q[-1], sig_e, pools_e)
    check(round(rec["band_uniform"]["0.005"]["shap_log"], 4) == EXP_Q_BAND05[f"2026Q{q}"],
          f"2594 quarter band 2026Q{q} STOP")
    log(f"REPRO2594 even 2026Q{q} w4_days_inseg={rec['w4_days']} w4_signals_inseg={rec['w4_signals']} "
        f"band_log05={rec['band_uniform']['0.005']['shap_log']:+.4f} expect={EXP_Q_BAND05[f'2026Q{q}']:+.4f} OK")
    quarters[f"2026Q{q}"] = rec
results["cells"]["even_2026_quarters"] = quarters

# 判读(事前判据)
gross = r26["band_uniform"]["0.0"]["shap_log"]
net05 = r26["band_uniform"]["0.005"]["shap_log"]
q_logs05 = [quarters[f"2026Q{q}"]["band_uniform"]["0.005"]["shap_log"] for q in range(1, 5)]
q_logs0 = [quarters[f"2026Q{q}"]["band_uniform"]["0.0"]["shap_log"] for q in range(1, 5)]
pos_q = int(sum(1 for v in q_logs05 if v > 0)); pos_q0 = int(sum(1 for v in q_logs0 if v > 0))
worst_q = int(np.argmin(q_logs05))+1
sum_q = float(sum(q_logs05)); sum_ex_worst = float(sum_q-min(q_logs05))
neg_sum = float(sum(v for v in q_logs05 if v < 0))
worst_share = float(abs(min(q_logs05))/abs(neg_sum)) if neg_sum < 0 else 0.0
fill_hist = [even_yearly[str(y)]["arms"]["w4"]["fill_day_med"] for y in range(2021, 2026)]
fill_26 = r26["arms"]["w4"]["fill_day_med"]
fill_collapse = bool(fill_26 < min(fill_hist)-0.10)
band_tr = float(np.mean([r26["arms"][n]["trades_med"] for n in ("lu_band", "w4")]))
noband_tr = float(np.mean([r26["arms"][n]["trades_med"] for n in ("limitup_pool", "lu_other_noband")]))
diff_fill_gap = bool(noband_tr-band_tr >= 2)
if gross > 0 and net05 <= 0: verdict = "cost_driven"
elif gross <= 0 and pos_q >= 3 and sum_ex_worst > 0: verdict = "signal_quality_single_quarter"
elif gross <= 0 and pos_q <= 2: verdict = "signal_quality_broad"
else: verdict = "mixed"
log("FILL_HIST even w4 fill_day_med_by_year=" + ",".join(
    f"{y}:{even_yearly[str(y)]['arms']['w4']['fill_day_med']:.4f}" for y in range(2021, 2027)) +
    f" hist2021-25_min={min(fill_hist):.4f} hist2021-25_med={float(np.median(fill_hist)):.4f} "
    f"fill2026={fill_26:.4f} fill_collapse={fill_collapse} (threshold=min_hist-0.10={min(fill_hist)-0.10:.4f})")
log("FILL_HIST even w4 fill_signal_med_by_year=" + ",".join(
    f"{y}:{even_yearly[str(y)]['arms']['w4']['fill_signal_med']:.4f}" for y in range(2021, 2027)) +
    " signals_per_day_by_year=" + ",".join(
    f"{y}:{even_yearly[str(y)]['w4_signals']/even_yearly[str(y)]['w4_days']:.4f}" for y in range(2021, 2027)))
log(f"FILL_DIFF even year=2026 band_arms_trades_med_mean={band_tr:.1f} noband_arms_trades_med_mean={noband_tr:.1f} "
    f"gap_noband_minus_band={noband_tr-band_tr:+.1f} differential_fill_gap={diff_fill_gap} "
    f"odd2026_w4_fill_day_med={rec_o['arms']['w4']['fill_day_med']:.4f}")
log("BAND_YEAR even shap_log_by_year@0%=" + ",".join(
    f"{y}:{even_yearly[str(y)]['band_uniform']['0.0']['shap_log']:+.4f}" for y in range(2021, 2027)) +
    " @0.5%=" + ",".join(
    f"{y}:{even_yearly[str(y)]['band_uniform']['0.005']['shap_log']:+.4f}" for y in range(2021, 2027)))
log(f"QUARTER_SIGN even 2026 shap_log@0.5%=" + ",".join(f"Q{q}:{q_logs05[q-1]:+.4f}" for q in range(1, 5)) +
    f" pos_q={pos_q}/4 shap_log@0%=" + ",".join(f"Q{q}:{q_logs0[q-1]:+.4f}" for q in range(1, 5)) +
    f" pos_q_gross={pos_q0}/4 sum_q05={sum_q:+.4f} worst=2026Q{worst_q}:{min(q_logs05):+.4f} "
    f"worst_share_neg={worst_share:.4f} sum_ex_worst={sum_ex_worst:+.4f} "
    f"(quarter-reset sum != year-reset band log, pattern only)")
log(f"COST_VS_SIGNAL even year=2026 band_log_gross@0%={gross:+.4f} band_log@0.25%={r26['band_uniform']['0.0025']['shap_log']:+.4f} "
    f"band_log@0.5%={net05:+.4f} band_log@1%={r26['band_uniform']['0.01']['shap_log']:+.4f} "
    f"cost_drag_0_to_05={net05-gross:+.4f} delta_cushion={delta*100:+.4f}% breakeven_roundtrip={breakeven*100:.4f}%")
log(f"VERDICT2602 even2026 verdict={verdict} gross_band_log={gross:+.4f} net05={net05:+.4f} pos_q={pos_q}/4 "
    f"sum_ex_worst={sum_ex_worst:+.4f} fill_day_med={fill_26:.4f} skip_day_med={r26['arms']['w4']['skip_day_med']:.4f} "
    f"fill_collapse={fill_collapse} differential_fill_gap={diff_fill_gap} "
    f"(pre-stated criteria, stress/diagnostic only, formal_pass=0)")
results["verdict2602"] = dict(verdict=verdict, gross_band_log=float(gross), net05_band_log=float(net05),
                              cost_drag_0_to_05=float(net05-gross),
                              quarter_logs05=q_logs05, quarter_logs0=q_logs0,
                              pos_q=pos_q, pos_q_gross=pos_q0, worst_quarter=f"2026Q{worst_q}",
                              sum_q05=sum_q, sum_ex_worst=sum_ex_worst, worst_share_neg=worst_share,
                              fill_day_med_2026=float(fill_26), fill_hist2021_25=fill_hist,
                              fill_collapse=fill_collapse, differential_fill_gap=diff_fill_gap,
                              band_arms_trades_med_mean=band_tr, noband_arms_trades_med_mean=noband_tr)
log("TRIALS cells=11 arms=4 seeds_per_cell=30 segment_runs=44 uniform_costs=4 delta_root_solves=1 "
    "threshold_scan=none split=code_last_digit_only")
check(CHECKS[0] == CHECKS[1], "checks incomplete STOP")
log(f"CHECKS {CHECKS[0]}/{CHECKS[1]} passed")
results["checks"] = f"{CHECKS[0]}/{CHECKS[1]}"
log("NOTE 2602 stress/diagnostic only: fill/skip + quarterly sign + gross-vs-net band log, pre-stated criteria, "
    "no threshold scan, no five-line verdict, no pass candidate, formal_pass=0; execution/real slippage/rolling OOS 未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
