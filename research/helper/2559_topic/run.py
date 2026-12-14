#!/usr/bin/env python3
"""2559 面板复权口径核实 (2552风险项): cache_full5_v2 OCHLV 是前复权/后复权/不复权.
方法: 面板close C 与 bs_aligned_v2 close_bs=RAW (2517口径, 未复权真实价) 逐股日比值 ratio=C/RAW.
判据(事前写定): 不复权=>ratio恒1; 后复权=>ratio>1阶梯上升; 前复权=>ratio<=1阶梯上升至末端=1,
跳变日=除权日代理. 跳变幅度分布判现金分红是否调整(现金分红因子跳变通常<10%, 送转跳变大).
影响: 冷门RAW>=3 vs W4面板Cf>=3价门不一致股日占比(全量+逐年+W4候选日), 面板收益是否含分红.
全样本统计(奇偶无关, 非策略回测, 不扫阈值不立规则); 正式过线=0; 纸面不动真钱.
数据 sha256 assert 同2517; 面板生产来源未核实, 只以内部比值证据判定.
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))
W = f"{HOME}/workspace/18w-work"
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

d = np.load(F1, allow_pickle=True); bs = np.load(F2, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
assert list(bs["days"]) == days and list(bs["syms"]) == syms
RAW = bs["close_bs"].astype(float); ISST = bs["isST"].astype(bool)
T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}")
log("TRIALS ratio_audit_full_sample_1config; param_search=0 threshold_scan=0 split=none(audit) formal_pass=0")

# ---- funnel ----
m = np.isfinite(C) & np.isfinite(RAW) & (RAW > 0) & (C > 0)
log(f"FUNNEL stock_days_total={T*N} finite_C_RAW_pos={int(m.sum())} "
    f"stocks_with_obs={int((m.sum(0) > 0).sum())} stocks_no_obs={int((m.sum(0) == 0).sum())}")
ratio = np.where(m, C / RAW, np.nan)
r = ratio[np.isfinite(ratio)]
eq1 = np.abs(r - 1) <= 1e-6
log(f"RATIO n={len(r)} min={r.min():.6f} p01={np.quantile(r,0.01):.6f} p05={np.quantile(r,0.05):.6f} "
    f"median={np.median(r):.6f} max={r.max():.8f}")
log(f"RATIO eq1_tol1e-6={eq1.mean():.6f} below_1={np.mean(r < 1-1e-6):.6f} above_1={np.mean(r > 1+1e-6):.6f} "
    f"n_below={int((r < 1-1e-6).sum())} n_above={int((r > 1+1e-6).sum())}")
below = r[r < 0.999]
log(f"RATIO_BELOW1 n={len(below)} quantiles=" +
    ",".join(f"{q}:{np.quantile(below,q):.4f}" for q in (0, .05, .25, .5, .75, .95, 1)))
for y in sorted(set(yrs.tolist())):
    ry = ratio[yrs == y]; ry = ry[np.isfinite(ry)]
    log(f"RATIO_YEAR {y} n={len(ry)} eq1={np.mean(np.abs(ry-1)<=1e-6):.6f} below1={np.mean(ry<0.999):.6f}")

# ---- per-stock levels / last ratio / monotonic ----
levels, last_ratio, first_ratio, jump_counts = [], [], [], []
always1 = 0
for i in range(N):
    idx = np.where(m[:, i])[0]
    if len(idx) == 0: continue
    x = ratio[idx, i]
    levels.append(len(np.unique(np.round(x, 6))))
    last_ratio.append(x[-1]); first_ratio.append(x[0])
    jump_counts.append(int((np.abs(np.diff(x)) > 1e-6).sum()))
    if np.all(np.abs(x - 1) <= 1e-6): always1 += 1
levels = np.array(levels); last_ratio = np.array(last_ratio)
log(f"STOCKS with_obs={len(levels)} always_ratio1={always1} with_jumps={int((np.array(jump_counts)>0).sum())} "
    f"max_jumps_per_stock={max(jump_counts)} levels_dist=" +
    str({int(k): int((levels == k).sum()) for k in sorted(set(levels.tolist()))}))
log(f"LAST_RATIO eq1_tol1e-6_frac={np.mean(np.abs(last_ratio-1)<=1e-6):.6f} min={last_ratio.min():.8f} max={last_ratio.max():.8f}")
log(f"FIRST_RATIO min={min(first_ratio):.6f} frac_below_0.5={np.mean(np.array(first_ratio)<0.5):.6f}")

# ---- jumps: adjacent rows + finite-diff (gap) ----
jump = np.full_like(C, np.nan); jump[1:] = ratio[1:] / ratio[:-1] - 1
jt, ji = np.where(np.abs(jump) > 1e-6)
jj = jump[jt, ji]
log(f"JUMPS_ADJACENT n={len(jj)} stocks={len(set(ji.tolist()))} up={int((jj>0).sum())} down={int((jj<0).sum())} "
    f"min={jj.min():.6f} median={np.median(jj):.6f} p95={np.quantile(jj,0.95):.6f} max={jj.max():.6f}")
for th in (1e-6, 1e-4, 1e-3, 0.01, 0.05, 0.10):
    log(f"JUMP_COUNT |j|>{th}: {int((np.abs(jump[np.isfinite(jump)])>th).sum())}")
gaps, mags = [], []
for i in range(N):
    idx = np.where(m[:, i])[0]; x = ratio[idx, i]
    for k in np.where(np.abs(np.diff(x)) > 1e-6)[0]:
        gaps.append(int(idx[k+1] - idx[k])); mags.append(float(x[k+1] / x[k] - 1))
gaps = np.array(gaps); mags = np.array(mags)
log(f"JUMPS_FINITE_DIFF n={len(gaps)} adjacent={int((gaps==1).sum())} gap_gt1={int((gaps>1).sum())} "
    f"gap_max={int(gaps.max())} mag_min={mags.min():.6f} down={int((mags<0).sum())} "
    f"gap_jump_mag_median={np.median(mags[gaps>1]):.6f} gap_jump_mag_max={mags[gaps>1].max():.6f}")

# jump-day returns: panel smooth vs RAW cliff
pr = C[jt, ji] / C[jt-1, ji] - 1; rr = RAW[jt, ji] / RAW[jt-1, ji] - 1
log(f"JUMPDAY panel_ret median={np.median(pr):.6f} frac_abs_le_10.5pct={np.mean(np.abs(pr)<=0.105):.6f} "
    f"RAW_ret median={np.median(rr):.6f} frac_RAW_ret_lt_-10.5pct={np.mean(rr<-0.105):.6f}")
# non-jump days: panel return == RAW return (cash ex-div drop fully in panel)
mask = np.isfinite(jump) & (np.abs(jump) <= 1e-6)
pr2 = (C[1:] / C[:-1] - 1)[mask[1:]]; rr2 = (RAW[1:] / RAW[:-1] - 1)[mask[1:]]
log(f"NONJUMP n={int(mask.sum())} panel_vs_RAW_ret_absdiff median={np.median(np.abs(pr2-rr2)):.3e} "
    f"p99={np.quantile(np.abs(pr2-rr2),0.99):.3e} max={np.abs(pr2-rr2).max():.3e}")

# ---- examples (deterministic) ----
order = np.argsort(-jj)[:5]
for k in order:
    t, i = jt[k], ji[k]
    log(f"EXAMPLE_TOPJUMP {syms[i]} {days[t]} C {C[t-1,i]:.4f}->{C[t,i]:.4f} RAW {RAW[t-1,i]:.4f}->{RAW[t,i]:.4f} "
        f"ratio {ratio[t-1,i]:.6f}->{ratio[t,i]:.6f} jump={jj[k]:.4f}")
for sym in ("sh600519", "sh600000", "sh601318"):
    i = syms.index(sym); x = ratio[m[:, i], i]
    log(f"EXAMPLE_ALWAYS1 {sym} n={len(x)} ratio_min={x.min():.8f} ratio_max={x.max():.8f} jumps={int((np.abs(np.diff(x))>1e-6).sum())}")
tmin, imin = np.unravel_index(np.nanargmin(ratio), ratio.shape)
idx = np.where(m[:, imin])[0]; x = ratio[idx, imin]
kchg = np.where(np.abs(np.diff(x)) > 1e-6)[0]
log(f"EXAMPLE_MINRATIO {syms[imin]} {days[tmin]} ratio={ratio[tmin,imin]:.6f} C={C[tmin,imin]:.4f} RAW={RAW[tmin,imin]:.4f} "
    f"changes={[(days[idx[k]], round(float(x[k]),6), days[idx[k+1]], round(float(x[k+1]),6), int(idx[k+1]-idx[k])) for k in kchg]}")

# ---- OHL consistency / open artifact on jump days ----
mm = np.isfinite(O) & np.isfinite(C) & np.isfinite(H) & np.isfinite(L)
viol = int((mm & ((H < np.maximum(O, C) - 1e-9) | (L > np.minimum(O, C) + 1e-9))).sum())
og_jump = O[jt, ji] / C[jt-1, ji] - 1
log(f"OHLC ordering_violations={viol} of {int(mm.sum())}; JUMPDAY open_gap_vs_prevC max_abs={np.abs(og_jump).max():.3e} "
    f"exact_O_eq_prevC_frac={np.mean(O[jt,ji]==C[jt-1,ji]):.6f}")

# ---- price-gate disagreement ----
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
window = np.zeros(T, bool); window[s0:e0+1] = True
sel = main[None, :] & m & window[:, None]
a, b = (RAW >= 3) & sel, (Cf >= 3) & sel
dis = sel & ((RAW >= 3) != (Cf >= 3))
log(f"GATE window=2021-01-04..2026-11-30 n={int(sel.sum())} RAW_ge3={int(a.sum())} Cf_ge3={int(b.sum())} "
    f"disagree={int(dis.sum())} disagree_frac={dis.sum()/sel.sum():.6f} "
    f"RAWpass_Cffail={int((a & ~b).sum())} Cfpass_RAWfail={int((b & ~a).sum())} "
    f"stocks_ever_disagree={int((dis.sum(0)>0).sum())} of main={int(main.sum())}")
gate_year = {}
for y in sorted(set(yrs[window].tolist())):
    sy = sel & (yrs == y)[:, None]
    gate_year[str(y)] = float((sy & ((RAW >= 3) != (Cf >= 3))).sum() / sy.sum())
    log(f"GATE_YEAR {y} n={int(sy.sum())} disagree_frac={gate_year[str(y)]:.6f}")

# W4 candidate-day impact (2517 w4_signals pre-price-gate conditions)
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)
base = np.zeros_like(LU)
for en in range(s0, e0):
    t = en - 1
    base[t] = LU[t] & ~LU[t-1] & valid[t] & ~ISST[t] & main & np.isfinite(rp60[t]) & (rp60[t] <= 0.5)
log(f"W4_CANDIDATES pre_price_gate={int(base.sum())} Cf_ge3_pass={int((base&(Cf>=3)).sum())} "
    f"RAW_ge3_pass={int((base&(RAW>=3)).sum())} excluded_by_Cf_but_RAW_pass={int((base&(Cf<3)&(RAW>=3)).sum())} "
    f"Cf_pass_RAW_fail={int((base&(Cf>=3)&(RAW<3)).sum())}")

# ---- checks (assert = verdict evidence; fail loud) ----
checks = {
    "ratio_never_above_1": bool((r > 1 + 1e-6).sum() == 0),
    "ratio_below_1_exists": bool((r < 1 - 1e-6).sum() > 0),
    "last_ratio_eq1_all_stocks": bool(np.all(np.abs(last_ratio - 1) <= 1e-6)),
    "jumps_all_up": bool((mags < 0).sum() == 0 and (jj < 0).sum() == 0),
    "no_small_jumps_min_gt_10pct": bool(mags.min() > 0.10),
    "nonjump_panel_ret_eq_RAW_ret": bool(np.abs(pr2 - rr2).max() < 1e-6),
    "gate_disagreement_one_directional": bool((b & ~a).sum() == 0 and (a & ~b).sum() > 0),
    "ohlc_ordering_ok": bool(viol == 0),
}
for k, v in checks.items():
    log(f"CHECK {k}={v}")
    assert v, f"CHECK FAILED {k}"
log("VERDICT panel=前复权(仅送转/拆股类股本变动调整, 现金分红不调整): ratio<=1阶梯升至末端=1, "
    "跳变全向上且最小>10%(无现金分红小跳变), 非跳变日面板收益=RAW收益(除息跌幅全额进面板收益, 无分红再投资)")
log("IMPACT W4 Cf>=3价门比冷门RAW>=3更严(单向排除真实价>=3股), 不一致随锚点临近衰减; "
    "比值型信号(r20/off60/rp60)均匀缩放抵消无实质前视, 绝对价门是唯一未来因子通道; "
    "面板收益=价格收益+送转连续性, 不含现金分红, 终值系统性低估总收益(幅度未核实)")
log("NOTE 面板生产来源/OHL逐项因子/HL无RAW对照未核实; 除权日O=前收盘(构造痕迹, 原因未核实); 正式过线=0")

results = {
    "task": "2559 panel adjustment-basis audit (2552 risk item), formal_pass=0",
    "panel": {"T": T, "N": N, "days": [days[0], days[-1]], "main": int(main.sum())},
    "ratio": {"n": int(len(r)), "min": float(r.min()), "median": float(np.median(r)), "max": float(r.max()),
              "eq1_frac": float(eq1.mean()), "below1_frac": float(np.mean(r < 1-1e-6)),
              "above1_n": int((r > 1+1e-6).sum())},
    "stocks": {"with_obs": int(len(levels)), "always_ratio1": int(always1),
               "with_jumps": int((np.array(jump_counts) > 0).sum()),
               "last_ratio_eq1_frac": float(np.mean(np.abs(last_ratio-1) <= 1e-6))},
    "jumps_adjacent": {"n": int(len(jj)), "stocks": int(len(set(ji.tolist()))),
                       "up": int((jj > 0).sum()), "down": int((jj < 0).sum()),
                       "min": float(jj.min()), "median": float(np.median(jj)), "max": float(jj.max())},
    "jumps_finite_diff": {"n": int(len(gaps)), "gap_gt1": int((gaps > 1).sum()),
                          "mag_min": float(mags.min()), "down": int((mags < 0).sum())},
    "jumpday": {"panel_ret_median": float(np.median(pr)), "RAW_ret_median": float(np.median(rr)),
                "frac_RAW_ret_lt_-10.5pct": float(np.mean(rr < -0.105))},
    "nonjump_ret_absdiff_max": float(np.abs(pr2 - rr2).max()),
    "gate": {"window": "2021-01-04..2026-11-30", "n": int(sel.sum()),
             "disagree": int(dis.sum()), "disagree_frac": float(dis.sum()/sel.sum()),
             "RAWpass_Cffail": int((a & ~b).sum()), "Cfpass_RAWfail": int((b & ~a).sum()),
             "stocks_ever_disagree": int((dis.sum(0) > 0).sum()), "by_year_frac": gate_year},
    "w4_candidates": {"pre_price_gate": int(base.sum()), "Cf_ge3_pass": int((base & (Cf >= 3)).sum()),
                      "RAW_ge3_pass": int((base & (RAW >= 3)).sum()),
                      "excluded_by_Cf_but_RAW_pass": int((base & (Cf < 3) & (RAW >= 3)).sum())},
    "ohlc_ordering_violations": viol,
    "jumpday_open_gap_max_abs": float(np.abs(og_jump).max()),
    "checks": checks,
    "verdict": "qfq_split_only_no_cash_dividend_adjustment",
    "unverified": ["panel production source", "H/L factor (no RAW H/L to compare)",
                   "dividend-yield magnitude of terminal understatement",
                   "cause of ex-date open == prev close construction"],
}
with open(f"{HERE}/output.txt", "w") as fh: fh.write("\n".join(LINES) + "\n")
with open(f"{HERE}/results.json", "w") as fh: json.dump(results, fh, ensure_ascii=False, indent=1)
log(f"WROTE {HERE}/output.txt {HERE}/results.json")
