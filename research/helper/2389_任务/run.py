#!/usr/bin/env python3
"""2389 R2公告窄口事件研究: 六类公告披露后首个可交易日开盘入场,
h=1/3/5/10 (入场后第h个交易日收盘离场, en+h; h=1即次日收盘, T+1可卖)
超额 = 个股 O[en]->C[en+h] 收益(截尾累乘价P口径, 同2384) - 同期主板等权篮子同窗收益。
公告表: 第4项六类45598行 classified yearly CSV (04-ann), signal_date=
盘前披露->当日, 盘中/盘后->次交易日, 即披露后首个可交易日; en=signal_date。
可买组: 主板前缀/含退市/逐日真实isST剔除(en日)/RAW[en-1]>=3/traded[en]/
O有限>0/open_gap=O[en]/Cf[en-1]-1<9.5%; 不可买组=open_gap>=9.5%(其余条件同)。
去重: 分类型 code+signal_date+category; ALL code+signal_date(保首类)。
共同样本: en in [2021-01-04,2026-11-30] 且 en+10<T, 四个h同一样本。
对照: (1)主板等权篮子 main&traded[en]&~bad[en] 同窗 O->C 均值(2384等权宇宙,
固定篮子开盘买入版); (2)同期随机=同en日可买宇宙(main/非ST/价>=3/可成交)
全体均值超额(随机抽1只的解析期望, 无种子噪声)。
按周t: 入场ISO周内事件等权均值, 再跨周单样本t。成本0.25/0.5/1%往返从个股收益扣。
试验数: 6类+ALL x 4h =28格, 3档成本并行, 无参数搜索/不扫阈值/未分半/不称过线。
"""
import hashlib, json, os, glob, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
ANN = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
HS = (1, 3, 5, 10); COSTS = (0.0025, 0.005, 0.01)
CATS = ["ctrl_change", "earn_up", "buyback", "increase", "contract", "restructure"]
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
s0 = day_idx["2021-01-04"]; e0 = day_idx["2026-11-30"]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} entry={days[s0]}..{days[e0]}")
log("TRIALS cells=7groups(6cat+ALL)x4horizons=28 costs=3parallel random=analytic_same_day_mean "
    "param_search=0 threshold_scan=0 split_half=0")
log("NOTE 正式过线=0; 事件研究无组合终值; 未分半不称过线; 滚动样本外未核实")

# 入场日资格矩阵
elig_base = np.zeros((T, N), bool)   # 不含 open_gap 条件
elig_base[1:] = (main & traded[1:] & ~ISST[1:] & np.isfinite(O[1:]) & (O[1:] > 0)
                 & np.isfinite(RAW[:-1]) & (RAW[:-1] >= 3) & np.isfinite(open_gap[1:]))
buyable = elig_base & (open_gap < 0.095)
unbuyable = elig_base & (open_gap >= 0.095)
lowopen = buyable & (open_gap <= -0.095)

# 每入场日每h: 个股收益矩阵只算需要的 (en,i); 基准/随机为当日均值
# ret_h[en,i] = P[en+h,i]/(P[en-1,i]*O[en,i]/Cf[en-1,i])-1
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
        cnt = m.sum(1)
        s = np.where(m, RET[h], 0.0).sum(1)
        store[h] = np.where(cnt > 0, s/np.maximum(cnt, 1), np.nan)
    log(f"BENCH h={h} eqw_basket_mean_over_entry_days={np.nanmean(BENCH[h][s0:e0+1]):.4f} "
        f"rand_universe_mean_excess_over_entry_days={np.nanmean(RAND[h][s0:e0+1]-BENCH[h][s0:e0+1]):+.4f} "
        f"eqw_n_med={int(np.median((eqw_mask[s0:e0+1]).sum(1)))} rand_n_med={int(np.median(buyable[s0:e0+1].sum(1)))}")

# 公告表
cls = pd.concat([pd.read_csv(f, dtype=str) for f in ann_files], ignore_index=True)
log(f"ANN raw={len(cls)} cats=" + ",".join(f"{c}={int((cls.category==c).sum())}" for c in CATS) +
    f" signal_range={cls.signal_date.min()}..{cls.signal_date.max()} bucket=" +
    ",".join(f"{k}={int(v)}" for k, v in cls.bucket.value_counts().items()))

def build_events(cat):
    """cat=None -> ALL (code+signal去重). 返回 funnel dict + 事件 DataFrame(可买组) + 不可买数"""
    sub = cls if cat is None else cls[cls.category == cat]
    raw = len(sub)
    keys = ["code", "signal_date"] if cat is None else ["code", "signal_date", "category"]
    sub = sub.drop_duplicates(keys, keep="first")
    funnel = dict(raw=raw, dedup=len(sub))
    recs = []; skips = {}
    for code, sd in zip(sub.code, sub.signal_date):
        code6 = str(code).zfill(6)
        if sd not in day_idx: skips["signal_not_in_calendar"] = skips.get("signal_not_in_calendar", 0)+1; continue
        en = day_idx[sd]
        if en < s0 or en > e0 or en+10 >= T: skips["entry_out_of_window"] = skips.get("entry_out_of_window", 0)+1; continue
        if code6 not in code_idx: skips["code_not_in_universe"] = skips.get("code_not_in_universe", 0)+1; continue
        i = code_idx[code6]
        if not main[i]: skips["non_main"] = skips.get("non_main", 0)+1; continue
        if ISST[en, i]: skips["st_entry"] = skips.get("st_entry", 0)+1; continue
        if not (np.isfinite(RAW[en-1, i]) and RAW[en-1, i] >= 3):
            skips["price_lt3_or_missing"] = skips.get("price_lt3_or_missing", 0)+1; continue
        if not (traded[en, i] and np.isfinite(O[en, i]) and O[en, i] > 0 and np.isfinite(open_gap[en, i])):
            skips["no_open_or_suspended"] = skips.get("no_open_or_suspended", 0)+1; continue
        recs.append((en, i))
    funnel["skips"] = skips
    ev = pd.DataFrame(recs, columns=["en", "i"])
    if len(ev):
        ev["buyable"] = buyable[ev.en.values, ev.i.values]
        ev["lowopen"] = lowopen[ev.en.values, ev.i.values]
    else:
        ev["buyable"] = []; ev["lowopen"] = []
    funnel["eligible"] = int(len(ev))
    funnel["buyable"] = int(ev.buyable.sum()) if len(ev) else 0
    funnel["unbuyable_gap_ge_9p5"] = funnel["eligible"] - funnel["buyable"]
    funnel["unbuyable_share"] = (funnel["unbuyable_gap_ge_9p5"]/funnel["eligible"]) if funnel["eligible"] else float("nan")
    funnel["lowopen_le_-9p5_in_buyable"] = int(ev.lowopen.sum()) if len(ev) else 0
    return funnel, ev[ev.buyable].reset_index(drop=True) if len(ev) else ev

def wk_t(en_arr, vals):
    """按入场ISO周等权: 周均值跨周单样本t; 返回 (t, nweeks)"""
    if len(vals) == 0: return float("nan"), 0
    wk = pd.Series([days[e] for e in en_arr])
    key = wk.str[:4] + "-" + pd.to_datetime(wk).dt.isocalendar().week.astype(str).str.zfill(2).values
    wm = pd.Series(vals).groupby(key.values).mean()
    if len(wm) < 3 or wm.std(ddof=1) == 0: return float("nan"), len(wm)
    return float(stats.ttest_1samp(wm, 0).statistic), len(wm)

results = {}
for cat in CATS + [None]:
    name = cat or "ALL"
    funnel, ev = build_events(cat)
    log(f"FUNNEL {name} raw={funnel['raw']} dedup={funnel['dedup']} eligible={funnel['eligible']} "
        f"buyable={funnel['buyable']} unbuyable={funnel['unbuyable_gap_ge_9p5']} "
        f"unbuyable_share={funnel['unbuyable_share']:.4f} lowopen_in_buyable={funnel['lowopen_le_-9p5_in_buyable']} "
        f"skips={funnel['skips']}")
    rec = dict(funnel=funnel, horizons={})
    if len(ev) == 0:
        results[name] = rec; continue
    en = ev.en.values; ii = ev.i.values; yr = yrs[en]
    exit_not_traded = {h: float(np.mean(~traded[en+h, ii])) for h in HS}
    log(f"EXIT_NOT_TRADED_SHARE {name} " + " ".join(f"h{h}={exit_not_traded[h]:.4f}" for h in HS) +
        " (离场日停牌/无量, 收益用Cf前填标记)")
    for h in HS:
        stock = RET[h][en, ii]; bench = BENCH[h][en]; rand = RAND[h][en]
        exc = stock - bench; rand_exc = rand - bench; diff = exc - rand_exc
        t_exc, nwk = wk_t(en, exc)
        t_net05, _ = wk_t(en, exc - 0.005)
        t_diff, _ = wk_t(en, diff)
        seg = {}
        for lab, m in (("2021-23", yr <= 2023), ("2024-26", yr >= 2024)):
            seg[lab] = dict(n=int(m.sum()), mean_exc=float(exc[m].mean()) if m.any() else float("nan"))
        yearly = {int(y): dict(n=int((yr == y).sum()),
                                mean_exc=float(exc[yr == y].mean()) if (yr == y).any() else float("nan"))
                  for y in range(2021, 2027)}
        r = dict(n=int(len(ev)), nweeks=int(nwk),
                 mean_stock=float(stock.mean()), med_stock=float(np.median(stock)),
                 mean_bench=float(bench.mean()), mean_exc=float(exc.mean()),
                 med_exc=float(np.median(exc)), p10_exc=float(np.percentile(exc, 10)),
                 p90_exc=float(np.percentile(exc, 90)), hit_exc=float(np.mean(exc > 0)),
                 net_mean_exc={str(c): float(exc.mean()-c) for c in COSTS},
                 net_mean_stock={str(c): float(stock.mean()-c) for c in COSTS},
                 wk_t_exc=t_exc, wk_t_net05=t_net05, wk_t_diff_vs_rand=t_diff,
                 rand_mean_exc=float(rand_exc.mean()), diff_vs_rand=float(diff.mean()),
                 seg=seg, yearly=yearly, exit_not_traded_share=exit_not_traded[h])
        rec["horizons"][str(h)] = r
        log(f"EV {name} h={h} n={r['n']} nweeks={nwk} mean_stock={r['mean_stock']:+.4f} "
            f"med_stock={r['med_stock']:+.4f} mean_bench_eqw={r['mean_bench']:+.4f} "
            f"mean_exc={r['mean_exc']:+.4f} med_exc={r['med_exc']:+.4f} p10_exc={r['p10_exc']:+.4f} "
            f"p90_exc={r['p90_exc']:+.4f} hit_exc={r['hit_exc']:.3f} "
            f"net_exc_025={r['net_mean_exc']['0.0025']:+.4f} net_exc_05={r['net_mean_exc']['0.005']:+.4f} "
            f"net_exc_1={r['net_mean_exc']['0.01']:+.4f} "
            f"net_stock_025={r['net_mean_stock']['0.0025']:+.4f} net_stock_05={r['net_mean_stock']['0.005']:+.4f} "
            f"net_stock_1={r['net_mean_stock']['0.01']:+.4f} "
            f"wk_t_exc={t_exc:.3f} wk_t_net05={t_net05:.3f} "
            f"rand_mean_exc={r['rand_mean_exc']:+.4f} diff_vs_rand={r['diff_vs_rand']:+.4f} "
            f"wk_t_diff={t_diff:.3f} seg21-23_n={seg['2021-23']['n']} seg21-23_exc={seg['2021-23']['mean_exc']:+.4f} "
            f"seg24-26_n={seg['2024-26']['n']} seg24-26_exc={seg['2024-26']['mean_exc']:+.4f}")
        log(f"YEAR {name} h={h} " + " ".join(
            f"{y}:n={yearly[y]['n']},exc={yearly[y]['mean_exc']:+.4f}" for y in range(2021, 2027)))
    results[name] = rec

# 不可买组事后收益(仅描述不可成交的纸面收益, 不计入可买组)
log("UNBUYABLE_PAPER note=open_gap>=9.5%组若按开盘价纸面买入的超额(实际买不到, 仅量级对照)")
for cat in CATS + [None]:
    name = cat or "ALL"
    sub = cls if cat is None else cls[cls.category == cat]
    keys = ["code", "signal_date"] if cat is None else ["code", "signal_date", "category"]
    sub = sub.drop_duplicates(keys, keep="first")
    recs = []
    for code, sd in zip(sub.code, sub.signal_date):
        if sd not in day_idx: continue
        en = day_idx[sd]
        if en < s0 or en > e0 or en+10 >= T: continue
        code6 = str(code).zfill(6)
        if code6 not in code_idx: continue
        i = code_idx[code6]
        if unbuyable[en, i]: recs.append((en, i))
    if not recs:
        log(f"UNBUYABLE {name} n=0"); continue
    en = np.array([x[0] for x in recs]); ii = np.array([x[1] for x in recs])
    parts = []
    for h in HS:
        exc = RET[h][en, ii] - BENCH[h][en]
        parts.append(f"h{h}_mean_exc={exc.mean():+.4f}")
    log(f"UNBUYABLE {name} n={len(recs)} " + " ".join(parts))

log("ROLLING_OOS 未核实（本项未做滚动样本外）")
allh = results["ALL"]["horizons"]
log("CONCLUSION_INPUT ALL " + " ".join(
    f"h{h}_mean_exc={allh[str(h)]['mean_exc']:+.4f},wk_t={allh[str(h)]['wk_t_exc']:.3f},"
    f"net05={allh[str(h)]['net_mean_exc']['0.005']:+.4f}" for h in HS))

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(dict(task="2389 R2公告窄口事件研究", panel=dict(T=T, N=N, first=days[0], last=days[-1],
                   main=int(main.sum()), entry_start=days[s0], entry_end=days[e0]),
                   horizons=list(HS), costs=list(COSTS), results=results,
                   rolling_oos="未核实（本项未做）"), fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
