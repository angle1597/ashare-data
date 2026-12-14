#!/usr/bin/env python3
"""2382 退市股处理审计。

口径参考 helper2374/run.py: cache_full5_v2 + bs_aligned_v2, 主板前缀
600/601/603/605/000/001/002/003 (面板 N=3446 全为主板), traded=isfinite(C)&V>0,
Cf 为 C 前向填充, R=Cf[t]/Cf[t-1]-1, bad=|R|>25%, Rc=bad 时置 0,
P=cumprod(1+Rc), 主板等权=main&traded&~bad 日均 Rc 复利 (含 ST, 不扣成本),
净值区间 2021-01-04..2026-11-30。

疑似退市识别 (面板无退市标签, 只能按交易终止识别): last = 最后 traded 日下标;
候选 = last>=0 且 last <= T-61 (面板末日 2026-12-08 前至少 60 个交易日无交易)。
从未 traded 的 77 只单列 (面板期前已终止/无数据), 不进抽样。
抽样: 候选按代码排序, rng=default_rng(2382).choice(172, 20, replace=False),
结果再按代码排序展示。
类型 A: 最后有限 C 日 == last (C 随即变 NaN); 类型 B: C 在 last 后仍有限
(V=NaN, 价格冻结) 若干日后变 NaN。
清算价无外部数据: 未核实; 只做情景: 等权在 last+1 日对该股记 -50%/-100%
清算收益 (分母同步 +1), 以及把候选股 bad 日真实 R 计回等权的情景。
无参数搜索, 试验数=1 次审计 + 情景表。
"""
import hashlib, os, warnings
warnings.filterwarnings("ignore")
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s)

for f in (F1, F2):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
P = np.cumprod(1+Rc, axis=0)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]}")
log("TRIALS audit=1 param_search=0 sample_seed=2382 sample_n=20")

# ---------- 识别漏斗 ----------
last = np.where(traded, np.arange(T)[:, None], -1).max(0)
lastf = np.where(np.isfinite(C), np.arange(T)[:, None], -1).max(0)
rawf = np.where(np.isfinite(RAW), np.arange(T)[:, None], -1).max(0)
never = np.where(last < 0)[0]
cand = np.where((last >= 0) & (last <= T-61))[0]
recent_gap = np.where((last >= 0) & (last > T-61) & (last < T-1))[0]
A = cand[lastf[cand] == last[cand]]; B = cand[lastf[cand] > last[cand]]
never_allnan = sum(1 for i in never if not np.isfinite(C[:, i]).any())
log(f"FUNNEL N={N} never_traded={len(never)} (C_all_nan={never_allnan} "
    f"C_finite_V_never_pos={len(never)-never_allnan}) traded_ever={int((last>=0).sum())} "
    f"cand_last_le_Tminus61={len(cand)} gap1_59d={len(recent_gap)} "
    f"traded_last_day={int((last==T-1).sum())}")
log(f"TYPE A_C_nan_right_after_last={len(A)} B_C_frozen_Vnan_after_last={len(B)} "
    f"B_gap_days_med={np.median(lastf[B]-last[B]):.0f} range={int((lastf[B]-last[B]).min())}..{int((lastf[B]-last[B]).max())} "
    f"B_C_frozen_all={int(sum(np.all(C[last[i]+1:lastf[i]+1, i] == C[last[i], i]) for i in B))}/{len(B)}")
log(f"CAND last_year_counts=" + ",".join(
    f"{y}:{sum(1 for i in cand if days[last[i]][:4]==y)}" for y in sorted(set(days[last[i]][:4] for i in cand))))
rl = RAW[last[cand], cand]
log(f"CAND raw_last med={np.median(rl):.2f} lt1={int((rl<1).sum())} 1to3={int(((rl>=1)&(rl<3)).sum())} "
    f"ge3={int((rl>=3).sum())} A_raw_med={np.median(RAW[last[A],A]):.2f} B_raw_med={np.median(RAW[last[B],B]):.2f}")
log(f"CAND isST_at_last A_true={int(ISST[last[A],A].sum())}/{len(A)} B_true={int(ISST[last[B],B].sum())}/{len(B)} "
    f"isST_any_prior60 A={int(sum(ISST[max(0,last[i]-59):last[i]+1,i].any() for i in A))}/{len(A)} "
    f"B={int(sum(ISST[max(0,last[i]-59):last[i]+1,i].any() for i in B))}/{len(B)}")
log(f"CHECK Cf_end_eq_C_last={int((Cf[-1,cand]==C[last[cand],cand]).sum())}/{len(cand)} "
    f"P_end_over_P_last_eq1={int((np.abs(P[-1,cand]/P[last[cand],cand]-1)<1e-12).sum())}/{len(cand)} "
    f"C_last_eq_RAW_last={int((np.abs(C[last[cand],cand]-RAW[last[cand],cand])<1e-6).sum())}/{len(cand)}")
log(f"CHECK RAW_after_last A_gap_med={np.median(rawf[A]-last[A]):.0f} A_raw_frozen_while_finite="
    f"{int(sum(np.all(RAW[last[i]+1:rawf[i]+1,i]==RAW[last[i],i]) for i in A if rawf[i]>last[i]))}/"
    f"{int((rawf[A]>last[A]).sum())} B_rawf_eq_lastf={int((rawf[B]==lastf[B]).sum())}/{len(B)} "
    f"raw_finite_to_panel_end={int((rawf[cand]==T-1).sum())}")
for i in never:
    if np.isfinite(C[:, i]).any():
        f = np.where(np.isfinite(C[:, i]))[0]
        log(f"NEVER_FINITE {syms[i]} C_finite {days[f[0]]}..{days[f[-1]]} n={len(f)} "
            f"C_first={C[f[0],i]:.2f} C_last={C[f[-1],i]:.2f} V_max={np.nanmax(V[:,i]):.0f}")

# ---------- Rc 截尾与末段收益 ----------
Rlast = R[last[cand], cand]
log(f"R_LAST med={np.median(Rlast):.4f} min={Rlast.min():.4f} max={Rlast.max():.4f} "
    f"lt_minus9pct={int((Rlast<-0.09).sum())} bad_on_last={int(bad[last[cand],cand].sum())} "
    f"bad_after_last={int(sum(bad[last[i]+1:,i].sum() for i in cand))}")
bt, bi = np.where(bad); candset = set(cand.tolist())
cb = [(int(t), int(i)) for t, i in zip(bt, bi) if i in candset]
log(f"BAD panel_total={int(bad.sum())} cand_total={len(cb)} cand_neg={sum(R[t,i]<0 for t,i in cb)} "
    f"cand_pos={sum(R[t,i]>0 for t,i in cb)} cand_R_med={np.median([R[t,i] for t,i in cb]):.4f} "
    f"cand_R_min={min(R[t,i] for t,i in cb):.4f} cand_R_max={max(R[t,i] for t,i in cb):.4f} "
    f"all_at_last_minus14={all(t==last[i]-14 for t,i in cb)}")
for t, i in cb:
    log(f"BAD_CAND {syms[i]} date={days[t]} R={R[t,i]:.4f} Rc=0 last_traded={days[last[i]]} raw={RAW[t,i]:.2f}")
r20 = Cf[last[cand], cand]/Cf[np.maximum(last[cand]-20, 0), cand]-1
log(f"RET_LAST20CAL med={np.median(r20):.4f} p10={np.percentile(r20,10):.4f} p90={np.percentile(r20,90):.4f}")

# ---------- 等权终值情景 ----------
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0.0 for t in range(T)])
def term(mr): return float(np.cumprod(1+mr[s0:e0+1])[-1])
base = term(mret)
log(f"EQW base_terminal={base:.4f} nav={days[s0]}..{days[e0]} n_per_day_med={np.median(m[s0:e0+1].sum(1)):.0f} "
    f"cand_last_in_nav={int(((last[cand]>=s0)&(last[cand]<=e0)).sum())} before_nav={int((last[cand]<s0).sum())}")
def scenario(subset, liq=None, untrunc=False, label=""):
    from collections import defaultdict
    add = defaultdict(list)  # t -> extra returns added to eqw mean
    if untrunc:
        for t, i in cb:
            if i in set(subset.tolist()) and s0 <= t <= e0: add[t].append(R[t, i])
    nliq = 0
    if liq is not None:
        for i in subset:
            t = last[i]+1
            if s0 <= t <= e0: add[t].append(liq); nliq += 1
    mr = mret.copy()
    for t, xs in add.items():
        mr[t] = (Rc[t, m[t]].sum() + sum(xs)) / (m[t].sum() + len(xs))
    tv = term(mr)
    log(f"EQW_SENS {label} liq={liq} untrunc={untrunc} n_liq_in_nav={nliq} "
        f"terminal={tv:.4f} diff_vs_base={tv-base:+.4f} rel={tv/base-1:+.4%}")
    return tv
scenario(cand, untrunc=True, label="all172")
for liq in (-0.5, -1.0):
    scenario(cand, liq=liq, label="all172")
    scenario(cand, liq=liq, untrunc=True, label="all172")
    scenario(A, liq=liq, label="typeA103")
    scenario(B, liq=liq, label="typeB69")
    scenario(cand[rl < 1], liq=liq, label="raw_last_lt1")
    scenario(cand[rl >= 3], liq=liq, label="raw_last_ge3")

# ---------- 策略持有口径 ----------
eligish = traded & ~ISST & np.isfinite(RAW) & (RAW >= 3)
log(f"STRAT eligish_rawge3_nonST_traded on_last_day={int(eligish[last[cand],cand].sum())}/{len(cand)} "
    f"any_prior60={int(sum(eligish[max(0,last[i]-59):last[i]+1,i].any() for i in cand))}/{len(cand)} "
    f"ever={int(eligish[:,cand].any(0).sum())}/{len(cand)}")
log(f"STRAT canonical_exit: hold10d, exit delayed while not traded or limit-down sealed, "
    f"forced only at nav_end={days[e0]} at P[e0] (P frozen after last => last-price equivalent); "
    f"slot_locked_until_nav_end_if_delists_during_hold")
trades_path = os.path.expanduser("~/workspace/helper2374/trades_seed0.csv")
if os.path.exists(trades_path):
    import csv
    rows = list(csv.DictReader(open(trades_path)))
    cmap = {syms[i]: i for i in cand}
    hits = [r for r in rows if r["code"] in cmap]
    over = [r for r in hits if r["entry_date"] <= days[last[cmap[r["code"]]]-14] <= r["exit_date"]]
    log(f"STRAT2374 seed0_trades={len(rows)} trades_in_cand172={len(hits)} "
        f"codes={len(set(r['code'] for r in hits))} held_over_last_minus14={len(over)} "
        f"all_exit_before_last={all(r['exit_date'] < days[last[cmap[r['code']]]] for r in hits)}")

# ---------- 抽样 20 只 ----------
cand_sorted = sorted(cand, key=lambda i: syms[i])
rng = np.random.default_rng(2382)
sel = sorted(rng.choice(len(cand_sorted), size=20, replace=False).tolist())
log(f"SAMPLE seed=2382 codes=" + ",".join(syms[cand_sorted[j]] for j in sel))
for j in sel:
    i = cand_sorted[j]; l = last[i]
    log(f"SAMPLE_ROW {syms[i]} type={'A' if lastf[i]==l else 'B'} last_traded={days[l]} "
        f"C_last={C[l,i]:.2f} RAW_last={RAW[l,i]:.2f} isST_last={bool(ISST[l,i])} "
        f"last_finite_C={days[lastf[i]]} raw_last_finite={days[rawf[i]]} "
        f"no_trade_days_to_panel_end={T-1-l} R_last={R[l,i]:.4f} "
        f"bad_prior60={int(bad[max(0,l-59):l+1,i].sum())} "
        f"ret_last20cal={Cf[l,i]/Cf[max(l-20,0),i]-1:.4f} "
        f"Cf_end={Cf[-1,i]:.2f} P_end_over_P_last={P[-1,i]/P[l,i]:.4f} "
        f"eqw_last_included={days[l] if m[l,i] else 'not_included_bad_or_untraded'} "
        f"liq_price=未核实")
log("NOTE liquidation_price=未核实 (no external data); cand=交易终止识别, 非官方退市名单; "
    "merger/absorption delistings may pay cash/shares, -50%/-100% are scenarios not estimates")
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt")
