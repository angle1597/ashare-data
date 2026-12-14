#!/usr/bin/env python3
"""2395 buyback公告窄口复核: 2389唯一微正类(buyback)持5/10/20日+金额分档(字段可得性先核)
+两段+滚动样本外, 不扫阈值。
引擎/口径复用2389: 公告表第4项classified, signal_date=披露后首个可交易日, en开盘入场,
en+h收盘离场(h=5/10/20, T+1可卖), 可买组 open_gap<9.5%/主板含退市/逐日isST剔除/
RAW[en-1]>=3/traded, 截尾累乘价P, 超额=个股-主板等权篮子同窗, 随机=同日可买宇宙解析均值,
按周等权t, 成本0.25/0.5/1%往返扣个股。
共同样本: en in [2021-01-04, T-21] (en+20在面板内), 三档h同一样本(与2389的en+10样本略不同)。
金额分档: 先核字段——classified列中无金额/股数/比例字段, 标题正则金额命中极少且为比例,
故金额分档 n=0 未核实, 不编、不以stage冒充金额。
滚动样本外: 无参数拟合的事件研究, 以逐年块(2021..2026)与24月滚动窗(步12月,按入场年
2021-22/22-23/23-24/24-25/25-26)作序贯样本外评估, 不调参。
奇偶分半: 代码末位奇/偶两半各自报净超额与周t(事件口径, 无组合五线), 仅作降级判定参考。
试验数: 1组x3h=3格 + 两段/逐年/滚动窗/分半为同一规则的切分报告, 无参数搜索/不扫阈值。
"""
import hashlib, json, os, glob, re, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
ANN = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
HS = (5, 10, 20); COSTS = (0.0025, 0.005, 0.01)
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

for f in (F1, F2):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
ann_files = sorted(glob.glob(f"{ANN}/ann_classified_20??.csv"))
log(f"ANN_FILES {len(ann_files)} " + " ".join(os.path.basename(x) for x in ann_files))

d = np.load(F1, allow_pickle=True)
O, C, V = d["O"].astype(float), d["C"].astype(float), d["V"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
day_idx = {x: i for i, x in enumerate(days)}
code_idx = {}
for i, s in enumerate(syms): code_idx.setdefault(s[-6:], i)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
P = np.cumprod(1+Rc, axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
s0 = day_idx["2021-01-04"]; e0 = T - 21  # en+20 < T
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} entry={days[s0]}..{days[e0]} (en+20 in panel)")
log("TRIALS cells=1group(buyback)x3horizons(5/10/20)=3 costs=3parallel amount_tiers=0(field_absent) "
    "segments/yearly/rolling24m/split_half=same_rule_slices param_search=0 threshold_scan=0")
log("NOTE 正式过线=0; 事件研究无组合终值; 不称过线候选")

elig_base = np.zeros((T, N), bool)
elig_base[1:] = (main & traded[1:] & ~ISST[1:] & np.isfinite(O[1:]) & (O[1:] > 0)
                 & np.isfinite(RAW[:-1]) & (RAW[:-1] >= 3) & np.isfinite(open_gap[1:]))
buyable = elig_base & (open_gap < 0.095)
unbuyable = elig_base & (open_gap >= 0.095)
lowopen = buyable & (open_gap <= -0.095)

def ret_matrix(h):
    out = np.full((T, N), np.nan)
    en = np.arange(1, T-h)
    ent = P[en-1] * O[en] / Cf[en-1]
    with np.errstate(invalid="ignore", divide="ignore"):
        out[en] = P[en+h] / ent - 1
    return out
RET = {h: ret_matrix(h) for h in HS}
eqw_mask = main & traded & ~bad & np.isfinite(O) & (O > 0) & np.isfinite(open_gap)
BENCH = {}; RAND = {}
for h in HS:
    for name, mask, store in (("eqw", eqw_mask, BENCH), ("rand", buyable, RAND)):
        m = mask & np.isfinite(RET[h])
        cnt = m.sum(1); s = np.where(m, RET[h], 0.0).sum(1)
        store[h] = np.where(cnt > 0, s/np.maximum(cnt, 1), np.nan)
    log(f"BENCH h={h} eqw_basket_mean_over_entry_days={np.nanmean(BENCH[h][s0:e0+1]):.4f} "
        f"rand_universe_mean_excess_over_entry_days={np.nanmean(RAND[h][s0:e0+1]-BENCH[h][s0:e0+1]):+.4f} "
        f"eqw_n_med={int(np.median((eqw_mask[s0:e0+1]).sum(1)))} rand_n_med={int(np.median(buyable[s0:e0+1].sum(1)))}")

cls = pd.concat([pd.read_csv(f, dtype=str) for f in ann_files], ignore_index=True)
bb = cls[cls.category == "buyback"].copy()
# --- 金额字段可得性核查 ---
log(f"AMOUNT_FIELD_CHECK columns={list(cls.columns)}")
amt_cols = [c for c in cls.columns if re.search(r"amount|money|金额|股数|比例|price|价格", c, re.I)]
pat = re.compile(r"(\d+(?:\.\d+)?)\s*(亿元|亿|万元)")
hits = bb.title.fillna("").apply(lambda t: bool(pat.search(t)))
pat_pct = re.compile(r"(\d+(?:\.\d+)?)\s*%")
hits_pct = bb.title.fillna("").apply(lambda t: bool(pat_pct.search(t)))
log(f"AMOUNT_FIELD amount_like_columns={amt_cols} buyback_raw={len(bb)} "
    f"title_yuan_amount_hits={int(hits.sum())} title_pct_hits={int(hits_pct.sum())} "
    f"stage_counts={bb.stage.value_counts().to_dict()}")
log("AMOUNT_TIERS n=0 未核实 (无金额字段, 标题金额命中不足以分档, 不编; stage不冒充金额)")
log(f"ANN raw_all={len(cls)} buyback_raw={len(bb)} signal_range={bb.signal_date.min()}..{bb.signal_date.max()} "
    f"bucket=" + ",".join(f"{k}={int(v)}" for k, v in bb.bucket.value_counts().items()))

sub = bb.drop_duplicates(["code", "signal_date", "category"], keep="first")
recs = []; skips = {}
for code, sd in zip(sub.code, sub.signal_date):
    code6 = str(code).zfill(6)
    if sd not in day_idx: skips["signal_not_in_calendar"] = skips.get("signal_not_in_calendar", 0)+1; continue
    en = day_idx[sd]
    if en < s0 or en > e0: skips["entry_out_of_window"] = skips.get("entry_out_of_window", 0)+1; continue
    if code6 not in code_idx: skips["code_not_in_universe"] = skips.get("code_not_in_universe", 0)+1; continue
    i = code_idx[code6]
    if not main[i]: skips["non_main"] = skips.get("non_main", 0)+1; continue
    if ISST[en, i]: skips["st_entry"] = skips.get("st_entry", 0)+1; continue
    if not (np.isfinite(RAW[en-1, i]) and RAW[en-1, i] >= 3):
        skips["price_lt3_or_missing"] = skips.get("price_lt3_or_missing", 0)+1; continue
    if not (traded[en, i] and np.isfinite(O[en, i]) and O[en, i] > 0 and np.isfinite(open_gap[en, i])):
        skips["no_open_or_suspended"] = skips.get("no_open_or_suspended", 0)+1; continue
    recs.append((en, i, code6))
ev_all = pd.DataFrame(recs, columns=["en", "i", "code6"])
ev_all["buyable"] = buyable[ev_all.en.values, ev_all.i.values]
ev_all["lowopen"] = lowopen[ev_all.en.values, ev_all.i.values]
ev = ev_all[ev_all.buyable].reset_index(drop=True)
unb = ev_all[~ev_all.buyable].reset_index(drop=True)
log(f"FUNNEL buyback raw={len(bb)} dedup={len(sub)} eligible={len(ev_all)} buyable={len(ev)} "
    f"unbuyable={len(unb)} unbuyable_share={len(unb)/max(len(ev_all),1):.4f} "
    f"lowopen_in_buyable={int(ev.lowopen.sum())} skips={skips}")

def wk_t(en_arr, vals):
    if len(vals) == 0: return float("nan"), 0
    wk = pd.Series([days[e] for e in en_arr])
    key = wk.str[:4] + "-" + pd.to_datetime(wk).dt.isocalendar().week.astype(str).str.zfill(2).values
    wm = pd.Series(vals).groupby(key.values).mean()
    if len(wm) < 3 or wm.std(ddof=1) == 0: return float("nan"), len(wm)
    return float(stats.ttest_1samp(wm, 0).statistic), len(wm)

en = ev.en.values; ii = ev.i.values; yr = yrs[en]
odd = np.array([int(c[-1]) % 2 == 1 for c in ev.code6])
results = {"horizons": {}}
for h in HS:
    stock = RET[h][en, ii]; bench = BENCH[h][en]; rand = RAND[h][en]
    exc = stock - bench; diff = exc - (rand - bench)
    t_exc, nwk = wk_t(en, exc); t_net05, _ = wk_t(en, exc - 0.005); t_diff, _ = wk_t(en, diff)
    exit_nt = float(np.mean(~traded[en+h, ii]))
    seg = {lab: dict(n=int(m.sum()), mean_exc=float(exc[m].mean()),
                     net05=float(exc[m].mean()-0.005), wk_t=wk_t(en[m], exc[m])[0])
           for lab, m in (("2021-23", yr <= 2023), ("2024-26", yr >= 2024))}
    yearly = {int(y): dict(n=int((yr == y).sum()),
                            mean_exc=float(exc[yr == y].mean()) if (yr == y).any() else float("nan"),
                            net05=float(exc[yr == y].mean()-0.005) if (yr == y).any() else float("nan"))
              for y in range(2021, 2027)}
    # 滚动样本外: 24月窗步12月(入场年对) + 逐年块即yearly
    roll = {}
    for y0 in range(2021, 2026):
        m = (yr >= y0) & (yr <= y0+1)
        roll[f"{y0}-{y0+1}"] = dict(n=int(m.sum()), mean_exc=float(exc[m].mean()),
                                     net05=float(exc[m].mean()-0.005), wk_t=wk_t(en[m], exc[m])[0])
    half = {}
    for lab, m in (("odd", odd), ("even", ~odd)):
        half[lab] = dict(n=int(m.sum()), mean_exc=float(exc[m].mean()),
                         net05=float(exc[m].mean()-0.005), wk_t=wk_t(en[m], exc[m])[0],
                         wk_t_net05=wk_t(en[m], exc[m]-0.005)[0])
    r = dict(n=int(len(ev)), nweeks=int(nwk), mean_stock=float(stock.mean()),
             med_stock=float(np.median(stock)), mean_bench=float(bench.mean()),
             mean_exc=float(exc.mean()), med_exc=float(np.median(exc)),
             p10_exc=float(np.percentile(exc, 10)), p90_exc=float(np.percentile(exc, 90)),
             hit_exc=float(np.mean(exc > 0)),
             net_mean_exc={str(c): float(exc.mean()-c) for c in COSTS},
             net_mean_stock={str(c): float(stock.mean()-c) for c in COSTS},
             wk_t_exc=t_exc, wk_t_net05=t_net05, wk_t_diff_vs_rand=t_diff,
             rand_mean_exc=float((rand-bench).mean()), diff_vs_rand=float(diff.mean()),
             seg=seg, yearly=yearly, rolling24m=roll, split_half=half,
             exit_not_traded_share=exit_nt)
    results["horizons"][str(h)] = r
    log(f"EV buyback h={h} n={r['n']} nweeks={nwk} mean_stock={r['mean_stock']:+.4f} "
        f"med_stock={r['med_stock']:+.4f} mean_bench_eqw={r['mean_bench']:+.4f} "
        f"mean_exc={r['mean_exc']:+.4f} med_exc={r['med_exc']:+.4f} p10_exc={r['p10_exc']:+.4f} "
        f"p90_exc={r['p90_exc']:+.4f} hit_exc={r['hit_exc']:.3f} "
        f"net_exc_025={r['net_mean_exc']['0.0025']:+.4f} net_exc_05={r['net_mean_exc']['0.005']:+.4f} "
        f"net_exc_1={r['net_mean_exc']['0.01']:+.4f} wk_t_exc={t_exc:.3f} wk_t_net05={t_net05:.3f} "
        f"rand_mean_exc={r['rand_mean_exc']:+.4f} diff_vs_rand={r['diff_vs_rand']:+.4f} wk_t_diff={t_diff:.3f} "
        f"exit_not_traded={exit_nt:.4f}")
    log(f"SEG buyback h={h} " + " ".join(
        f"{lab}:n={seg[lab]['n']},exc={seg[lab]['mean_exc']:+.4f},net05={seg[lab]['net05']:+.4f},wk_t={seg[lab]['wk_t']:.3f}"
        for lab in ("2021-23", "2024-26")))
    log(f"YEAR buyback h={h} " + " ".join(
        f"{y}:n={yearly[y]['n']},exc={yearly[y]['mean_exc']:+.4f},net05={yearly[y]['net05']:+.4f}"
        for y in range(2021, 2027)))
    log(f"ROLL24M buyback h={h} " + " ".join(
        f"{k}:n={v['n']},exc={v['mean_exc']:+.4f},net05={v['net05']:+.4f},wk_t={v['wk_t']:.3f}"
        for k, v in roll.items()))
    log(f"SPLIT_HALF buyback h={h} " + " ".join(
        f"{lab}:n={half[lab]['n']},exc={half[lab]['mean_exc']:+.4f},net05={half[lab]['net05']:+.4f},"
        f"wk_t={half[lab]['wk_t']:.3f},wk_t_net05={half[lab]['wk_t_net05']:.3f}" for lab in ("odd", "even")))

if len(unb):
    parts = []
    for h in HS:
        exc = RET[h][unb.en.values, unb.i.values] - BENCH[h][unb.en.values]
        parts.append(f"h{h}_mean_exc={exc.mean():+.4f}")
    log(f"UNBUYABLE buyback n={len(unb)} " + " ".join(parts) + " (纸面, 实际买不到)")
else:
    log("UNBUYABLE buyback n=0")

hh = results["horizons"]
log("CONCLUSION_INPUT buyback " + " ".join(
    f"h{h}_exc={hh[str(h)]['mean_exc']:+.4f},net05={hh[str(h)]['net_mean_exc']['0.005']:+.4f},"
    f"wk_t={hh[str(h)]['wk_t_exc']:.3f},seg21-23={hh[str(h)]['seg']['2021-23']['mean_exc']:+.4f},"
    f"seg24-26={hh[str(h)]['seg']['2024-26']['mean_exc']:+.4f}" for h in HS) +
    " amount_tiers_n=0未核实")

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(dict(task="2395 buyback窄口复核", panel=dict(T=T, N=N, first=days[0], last=days[-1],
                   main=int(main.sum()), entry_start=days[s0], entry_end=days[e0]),
                   horizons=list(HS), costs=list(COSTS), amount_tiers="n=0 未核实(无金额字段)",
                   results=results), fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
