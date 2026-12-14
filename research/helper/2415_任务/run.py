#!/usr/bin/env python3
"""2415 纸面数据源补齐核查: 2409 缺口逐项核本地可得性 (只读本地, 不联网).

缺口(2409): ①amount/isST 日更源(12-09~11全缺) ②官方preclose ③盘口/竞价
④费用费率 ⑤除权除息复权因子. 本项核 ①②⑤ + 12-09~12-11 候选试算(降级口径,
标注不可执行处); ③④ 非本地行情字段, 只记未核实. 不改规则/不扫阈值/参数搜索=0.
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.expanduser("~/workspace")
F1, F2 = f"{W}/18w-work/data/cache_full5_v2.npz", f"{W}/18w-work/bs_aligned_v2.npz"
F3 = f"{W}/18w-work/turn_aligned_v2.npz"
CSV3Y = f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
GAP = f"{W}/data-3y/gap_sina.csv"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)
res = {"task": "2415 paper data-source gap audit", "param_search": 0}

# ---------- 1. 本地文件/字段盘点 ----------
for f in (F1, F2, F3, CSV3Y, GAP):
    log(f"FILE {f} bytes={os.path.getsize(f)}")
d = np.load(F1, allow_pickle=True); bs = np.load(F2, allow_pickle=True); tn = np.load(F3, allow_pickle=True)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMT = bs["amt"].astype(float)
T, N = C.shape
log(f"PANEL cache_full5_v2 keys={list(d.files)} shape={C.shape} {days[0]}..{days[-1]}")
log(f"PANEL bs_aligned_v2 keys={list(bs.files)} turn_aligned_v2 keys={list(tn.files)}")
log("FIELD_SEARCH adj_factor/preclose_official in npz keys: NONE "
    "(keys are O/C/H/L/V/isST/amt/close_bs/turn/days/syms only)")

df = pd.read_csv(CSV3Y, dtype={"code": str})
log(f"CSV3Y rows={len(df)} cols={list(df.columns)} {df.date.min()}..{df.date.max()} "
    f"ndays={df.date.nunique()} nsyms={df.symbol.nunique()}")
gap = pd.read_csv(GAP)
log(f"GAP_SINA rows={len(gap)} cols={list(gap.columns)} {gap.date.min()}..{gap.date.max()}")
log("FIELD_SEARCH adj_factor/preclose_official in csv/gap cols: NONE "
    "(only prev_close, derived prior close per manifest+collect_3y.py prev_of chain)")
for c in df.columns:
    log(f"CSV3Y_NULL col={c} null={int(df[c].isna().sum())} nonnull_rate={df[c].notna().mean():.4f}")
res["csv3y"] = {"rows": int(len(df)), "max_date": str(df.date.max()),
                "nulls": {c: int(df[c].isna().sum()) for c in df.columns}}

# ---------- 2. 逐日覆盖 2026-12-01..11 ----------
log("DAILY date rows src amount_nonnull isST_nonnull prevclose_nonnull turnover_nonnull vol_nonnull close_nonnull")
daily = {}
for dt, g in df[df.date >= "2026-12-01"].groupby("date"):
    daily[dt] = {c: int(g[c].notna().sum()) for c in ("amount", "isST", "prev_close", "turnover", "volume", "close")}
    log(f"DAILY {dt} rows={len(g)} src={sorted(g.source.unique())} "
        f"amount={daily[dt]['amount']} isST={daily[dt]['isST']} prev_close={daily[dt]['prev_close']} "
        f"turnover={daily[dt]['turnover']} volume={daily[dt]['volume']} close={daily[dt]['close']}")
res["daily_dec"] = daily
log(f"HAS_2026-12-14 rows={int((df.date=='2026-12-14').sum())} (本地无12-14行)")

# ---------- 3. 重叠日对账: csv vs 冻结面板 (12-07, 12-08) ----------
sym_idx = {s: i for i, s in enumerate(syms)}
for dt in ("2026-12-07", "2026-12-08"):
    t = days.index(dt); g = df[df.date == dt].copy()
    g["i"] = g.symbol.map(sym_idx); g = g[g.i.notna()]; i = g.i.astype(int).values
    def cmp(name, a, b):
        m = np.isfinite(a) & np.isfinite(b); diff = np.abs(a[m] - b[m])
        log(f"OVERLAP {dt} {name} n={int(m.sum())} exact={int((diff==0).sum())} "
            f"le_0.005={int((diff<=0.005).sum())} maxdiff={diff.max() if len(diff) else float('nan'):.6g}")
    cmp("close_vs_RAW(close_bs)", g.close.values, RAW[t, i])
    cmp("close_vs_C(panel)", g.close.values, C[t, i])
    cmp("open_vs_O", g.open.values, O[t, i]); cmp("high_vs_H", g.high.values, H[t, i])
    cmp("low_vs_L", g.low.values, L[t, i])
    cmp("volume/100_vs_V(lots)", g.volume.values / 100, V[t, i])
    cmp("amount_vs_amt", g.amount.values, AMT[t, i])
    m = g.isST.notna().values
    log(f"OVERLAP {dt} isST n={int(m.sum())} agree={int((g.isST.values[m].astype(bool)==ISST[t,i][m]).sum())} "
        f"csv_ST={int((g.isST.values[m]==True).sum())} panel_ST={int(ISST[t,i][m].sum())}")

# ---------- 4. prev_close 链核查 (=昨收推导, 非官方 preclose) ----------
df = df.sort_values(["symbol", "date"])
df["prior_close"] = df.groupby("symbol").close.shift(1)
df["prior_date"] = df.groupby("symbol").date.shift(1)
# 仅相邻交易日(用全市场交易日历判定)
cal = sorted(df.date.unique()); nxt = {cal[k]: cal[k+1] for k in range(len(cal)-1)}
adj = df[df.apply(lambda r: nxt.get(r.prior_date) == r.date, axis=1)] if False else None
# 向量化相邻判定
cal_idx = {d_: k for k, d_ in enumerate(cal)}
df["di"] = df.date.map(cal_idx); df["pdi"] = df.prior_date.map(cal_idx)
adj = df[(df.di - df.pdi == 1) & df.prev_close.notna() & df.prior_close.notna()]
for lab, sub in (("ALL", adj), ("2026", adj[adj.date >= "2026-01-01"]),
                 ("GAP_12-09..11", adj[adj.date >= "2026-12-09"])):
    diff = (sub.prev_close - sub.prior_close).abs()
    log(f"PREVCLOSE_CHAIN {lab} n={len(sub)} eq_prior_close={int((diff<1e-9).sum())} "
        f"ne={int((diff>=1e-9).sum())} maxdiff={diff.max():.6g}")
log("PREVCLOSE_VERDICT prev_close==prior close by construction (collect_3y.py: prev_of[b]=a['close']); "
    "official preclose (ex-div adjusted) NOT in any local file -> 未核实, 除权日跳空过滤(<9.5%)口径不可核")

# ---------- 5. amount 估计误差标定 (重叠段: amount vs volume*close / volume*typical) ----------
calib = df[(df.date >= "2026-11-10") & (df.date <= "2026-12-08")].dropna(subset=["amount", "volume", "close"])
calib = calib[(calib.volume > 0) & (calib.amount > 0)]
for name, est in (("vol*close", calib.volume * calib.close),
                  ("vol*typical(HLC/3)", calib.volume * (calib.high + calib.low + calib.close) / 3),
                  ("vol*(O+C)/2", calib.volume * (calib.open + calib.close) / 2)):
    r = calib.amount / est
    log(f"AMT_EST_CALIB {name} n={len(calib)} ratio_med={r.median():.4f} p10={r.quantile(.1):.4f} "
        f"p90={r.quantile(.9):.4f} mape={((r-1).abs()).mean():.4%} within1pct={float(((r-1).abs()<=0.01).mean()):.4f}")
log("AMT_VERDICT 12-09..11 amount 本地无真值; vol*close 只是估计(误差见上), 非冻结 amt_raw 定义, 用=改口径")

# ---------- 6. isST 携带风险 + 复权因子 ----------
st1208 = ISST[-1]; log(f"ISST_2026-12-08 ST_count={int(st1208.sum())}/{N} (面板末日, 12-09起无本地isST)")
for lab, sl in (("2026YTD", slice(days.index("2026-01-05") if "2026-01-05" in days else T-228, T)),
                ("last60d", slice(T-60, T))):
    flips = (ISST[sl][1:] != ISST[sl][:-1])
    log(f"ISST_FLIP {lab} days={flips.shape[0]} flip_events={int(flips.sum())} "
        f"stocks_flipped={int((flips.sum(0)>0).sum())} per_day_mean={flips.sum()/flips.shape[0]:.3f}")
ratio = np.where(np.isfinite(C[-1]) & np.isfinite(RAW[-1]) & (RAW[-1] > 0), C[-1] / RAW[-1], np.nan)
log(f"ADJ_PROXY_12-08 C/RAW n={int(np.isfinite(ratio).sum())} eq1={int((np.abs(ratio-1)<1e-9).sum())} "
    f"ne1={int((np.abs(ratio-1)>=1e-9).sum())} med={np.nanmedian(ratio):.4f} "
    f"max_abs_ratio_minus1={np.nanmax(np.abs(ratio-1)):.3g} (float32舍入量级, C与RAW同为不复权价)")
log("ADJ_VERDICT 无复权因子字段; C/RAW 只是面板内隐含比值(到12-08), 12-09起 csv 只有不复权价, "
    "因子不可延伸核实 -> 未核实; r20/off60 跨12-08拼接用不复权价, 除权股会有跳变污染(逐股未核实)")

# ---------- 7. 12-09~11 候选试算 (降级口径, 非冻结可执行) ----------
# 扩展面板: gap 三日 OHLC=csv 不复权价, V=volume/100, AMT=NaN, isST=未知
gap_days = ["2026-12-09", "2026-12-10", "2026-12-11"]; G = len(gap_days)
def ext(a): return np.vstack([a, np.full((G, N), np.nan)])
Oe, Ce, He, Le, Ve, RAWe, AMTe = ext(O), ext(C), ext(H), ext(L), ext(V), ext(RAW), ext(AMT)
# 注: Ce gap 段填不复权 close (与 C 的复权口径可能不一致, 标注污染); RAWe 同填
for k, dt in enumerate(gap_days):
    g = df[df.date == dt]; i = g.symbol.map(sym_idx); m = i.notna().values
    ii = i[m].astype(int).values; gg = g[m]
    Oe[T+k, ii], He[T+k, ii], Le[T+k, ii] = gg.open.values, gg.high.values, gg.low.values
    Ce[T+k, ii] = RAWe[T+k, ii] = gg.close.values; Ve[T+k, ii] = gg.volume.values / 100
days_e = days + gap_days; Te = T + G
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(Ce) & (np.nan_to_num(Ve) > 0)
Cf = Ce.copy()
for t in range(1, Te): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(Ce); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
m_gate = main & traded & ~bad & (np.arange(Te)[:, None] > 0)
mret = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(Te)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
r20 = np.full_like(Ce, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
Hf = np.where(np.isfinite(He), He, Cf)
hi60 = np.full_like(Ce, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
known_amt = traded & np.isfinite(AMTe) & (AMTe > 0)
amtA = rsum(np.where(known_amt, AMTe/100.0, 0.0), 20)/20                      # A 字面: 缺失=0
cnt_known = rsum(known_amt.astype(float), 20)
amtB = np.where(cnt_known > 0, rsum(np.where(known_amt, AMTe/100.0, 0.0), 20)/np.maximum(cnt_known, 1), 0)  # B 已知日重归一
AMTest = AMTe.copy()
for k in range(G): AMTest[T+k] = np.where(traded[T+k], Ve[T+k]*100*RAWe[T+k], np.nan)  # vol_shares*close
amtC = rsum(np.where(traded & np.isfinite(AMTest) & (AMTest > 0), AMTest/100.0, 0.0), 20)/20  # C 估计amount
amtD = np.tile(amtB[T-1], (Te, 1))  # D 冻结12-08 amt_raw(陈旧, 仅对照; 12-08 B=A因窗口全已知? 见cnt)
log(f"AMT_WINDOW_KNOWN_DAYS " + " ".join(
    f"{gap_days[k]}:med={np.median(cnt_known[T+k][traded[T+k]]):.0f}/20" for k in range(G)) +
    f" 2026-12-08:med={np.median(cnt_known[T-1][traded[T-1]]):.0f}/20")
variants = {"A_missing0": amtA, "B_renorm_known": amtB, "C_est_vol_close": amtC, "D_stale_1208": amtD}
base_elig = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
             & main & np.isfinite(RAWe) & (RAWe >= 3))
def cand_at(s, amt, isst_mode):
    e = base_elig[s] & (amt[s] > 0)
    if isst_mode == "carry1208": e = e & (~st1208)
    idx = np.where(e)[0]
    def pct(x):
        p = np.full(N, np.nan); o = np.argsort(np.argsort(x[idx])); p[idx] = (o+0.5)/len(idx); return p
    cand = e & (pct(r20[s]) > 0.6) & (pct(amt[s]) <= 0.2) & (pct(off60[s]) <= 0.2)
    order = sorted(np.where(cand)[0], key=lambda i: (amt[s, i], syms[i]))
    return int(e.sum()), [syms[i][-6:] for i in order], order
trial = {}
for k, dt in enumerate(gap_days):
    s = T + k
    log(f"TRIAL {dt} gate_above={int(above[s])} traded={int(traded[s].sum())} "
        f"base_elig_no_amt_no_isST={int(base_elig[s].sum())} "
        f"base_elig_carryST={int((base_elig[s] & ~st1208).sum())}")
    ref = set(cand_at(s, amtB, "carry1208")[1])
    for vn, amt in variants.items():
        ne, codes, _ = cand_at(s, amt, "carry1208")
        jac = (len(set(codes) & ref)/len(set(codes) | ref) if (set(codes) | ref) else 1.0) if ref is not None else float("nan")
        log(f"TRIAL {dt} variant={vn} isST=carry1208 elig={ne} cand={len(codes)} "
            f"jaccard_vs_B={jac:.3f} codes_amt_asc={','.join(codes) if codes else '-'}")
        trial.setdefault(dt, {})[vn] = codes
    ne, codes, _ = cand_at(s, amtB, "ignore")
    log(f"TRIAL {dt} variant=B_renorm_known isST=ignore elig={ne} cand={len(codes)} "
        f"codes_amt_asc={','.join(codes) if codes else '-'}")
    trial[dt]["B_ignore_isST"] = codes
# 入场日可得性: B+carry 候选次日开盘/跳空(对csv prev_close=昨收, 非官方)
for k, dt in enumerate(gap_days):
    codes = trial[dt]["B_renorm_known"][:8]
    if k + 1 < G:
        ndt = gap_days[k+1]; g = df[df.date == ndt].set_index("symbol")
        for code in codes:
            sym = [x for x in g.index if x[-6:] == code]
            if sym:
                r = g.loc[sym[0]]; log(f"ENTRY signal={dt} entry={ndt} code={code} open={r.open:.4f} "
                    f"prev_close_csv={r.prev_close:.4f} gap={r.open/r.prev_close-1:+.4%} "
                    f"gap_lt_9.5pct={int(r.open/r.prev_close-1 < 0.095)} (官方preclose未核实)")
            else: log(f"ENTRY signal={dt} entry={ndt} code={code} open=未核实(no_row)")
    else:
        log(f"ENTRY signal={dt} entry=2026-12-14 open=未核实(本地无12-14行) cand_top8={','.join(codes)}")
res["trial"] = trial; res["gate"] = {gap_days[k]: bool(above[T+k]) for k in range(G)}
for code in ("002743","603378","002816","001234","600719","000668"):
    i = [j for j,s_ in enumerate(syms) if s_[-6:]==code][0]
    log(f"CHECK code={code} isST_2026-12-08={int(st1208[i])} raw_close_1208={RAW[-1,i]:.4f}")
log("EXECUTABILITY r20/off60/bad60/nhist/RAW>=3/gate: 可算(不复权拼接,除权污染未核实); "
    "amt_raw分位: 不可按冻结口径算(amount缺失, A/B/C/D均为改口径); isST剔除: 不可算(carry/ignore均非点时真值); "
    "入场跳空<9.5%: 只能对昨收算, 官方preclose未核实; 按2409规则14三日均不产生正式候选")
log("GAPS_REMAIN amount/isST/官方preclose/复权因子: 本地不可补(证据见上); 盘口竞价源/费用费率: 未核实(非本地行情字段); "
    "补齐路径=新数据源日更(本项不联网, 403/429停)")
log("TRIALS audit_only=1 param_search=0 threshold_scan=0 backtest=0 paper_only=1")
with open(f"{HERE}/output.txt", "w") as fh: fh.write("\n".join(LINES)+"\n")
json.dump(res, open(f"{HERE}/results.json", "w"), ensure_ascii=False, indent=1)
