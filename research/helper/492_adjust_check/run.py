#!/usr/bin/env python3
"""492 复权口径一致性: 前复权Cf(cache C, 只调送转见387) / 后复权Cb(构造) /
不复权Cr(close_bs) 对收益与涨跌停判定的影响, 除权日误判核对.

构造: ratio=Cf/Cr (分段常数, 台阶=送转除权日, 阈值0.05%同387);
Cb = Cf / ratio_first(每股首个双有效日ratio) 即锚定首价的后复权式缩放,
与 Cf 只差每股常数因子 => 日收益恒等(本脚本实测, 非假设).
真实OHL = OCHL/ratio_t, 后复权OHL = OCHL/ratio_first: 封板 C==H / C==L
在三口径下不变(同日同缩放), 差异只来自收益分母.
现金分红: 两npz无分红/除权因子/涨跌停价字段 => 除息日逐日识别未核实,
只报理论阈值表 + 非台阶日超限异常计数(疑似, 不冒充识别).
统一口径: 沪深主板3446含退市, PIT isST[t-1], Cf[t-1]>=3(472规范),
收益窗2021-01-04..2026-11-30, 成本0.25/0.5/1%月度换手法同472.
审计项无选股/无参数搜索: 同期随机对照不适用; 滚动=252日滚动窗诊断.
"""
import os, hashlib, math
from datetime import date
import numpy as np
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print("TRIALS 1 audit calibre set (Cf/Cb/Cr) + 2 EW decompositions (same-elig returns / own-gate), no search/selection")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
BS = bs["close_bs"].astype(float); ISST = bs["isST"].astype(bool)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
yrs = np.array([int(x[:4]) for x in days]); mon = np.array([int(x[5:7]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
S, E = di["2021-01-04"], di["2026-11-30"]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} keys_cache={list(d.keys())} keys_bs={list(bs.keys())} # 无分红/因子/涨跌停价字段")
print(f"WINDOW returns {days[S]}..{days[E]} ndays={E-S+1} base_close={days[S-1]}")

both = np.isfinite(C) & np.isfinite(BS) & (C > 0) & (BS > 0)
ratio = np.where(both, C / np.where(BS == 0, np.nan, BS), np.nan)
# 后复权构造: 每股除以首个双有效 ratio
r_first = np.full(N, np.nan)
for j in range(N):
    ii = np.where(both[:, j])[0]
    if len(ii):
        r_first[j] = ratio[ii[0], j]
Cb = C / r_first  # 广播列
print(f"CONSTRUCT Cb=Cf/ratio_first stocks_with_ratio={int(np.isfinite(r_first).sum())}/{N} "
      f"ratio_first med={np.nanmedian(r_first):.4f} p10={np.nanquantile(r_first,.1):.4f} min={np.nanmin(r_first):.4f} "
      f"share_ratio_first<0.99={np.nanmean(r_first<0.99):.4%}")

def rets(P):
    R = np.full_like(P, np.nan); R[1:] = P[1:] / P[:-1] - 1
    return R
Rf, Rb, Rr = rets(C), rets(Cb), rets(BS)
# 台阶日(送转除权): ratio 相邻跳变>0.05%, 两日双有效
step = np.zeros_like(both)
step[1:] = both[1:] & both[:-1] & (np.abs(ratio[1:] / ratio[:-1] - 1) > 5e-4)
step_sz = np.where(step, ratio / np.vstack([np.full((1, N), np.nan), ratio[:-1]]) - 1, np.nan)

# ---- 涨跌停判定样本: PIT非ST, Cf[t-1]>=3, age>10, 两日有量, 窗内 ----
age = np.cumsum(np.isfinite(C), axis=0)  # 至t的累计有效日数(含t)
traded = np.isfinite(C) & np.isfinite(H) & np.isfinite(L) & (np.nan_to_num(V) > 0)
lim = np.zeros_like(both)
lim[1:] = (main & traded[1:] & traded[:-1] & both[1:] & both[:-1]
           & ~ISST[:-1] & ~ISST[1:] & (C[:-1] >= 3) & (age[1:] > 10))
lim[:S] = False; lim[E+1:] = False
sealed_hi = np.isfinite(C) & np.isfinite(H) & (C >= H * 0.9995)
sealed_lo = np.isfinite(C) & np.isfinite(L) & (C <= L * 1.0005)
weeks = sorted({date(*map(int, days[t].split("-"))).isocalendar()[:2] for t in range(S, E+1)})
step_weeks = sorted({date(*map(int, days[t].split("-"))).isocalendar()[:2]
                     for t in range(S, E+1) if (step[t] & lim[t]).any()})
print(f"FUNNEL panel_cells={T*N} both_valid={int(both.sum())} lim_sample_cells={int(lim.sum())} "
      f"step_cells_in_lim={int((step&lim).sum())} step_stocks_in_lim={int((step&lim).any(0).sum())} "
      f"window_weeks={len(weeks)} weeks_with_step={len(step_weeks)}")
print(f"STEP step_size med={np.nanmedian(step_sz[step&lim]):.2%} p10={np.nanquantile(step_sz[step&lim],.1):.2%} "
      f"p90={np.nanquantile(step_sz[step&lim],.9):.2%} max={np.nanmax(step_sz[step&lim]):.2%} "
      f"share_step_down={(step_sz[step&lim]<0).mean():.4%}")

def judge(R):
    return (R >= 0.095) & sealed_hi, (R <= -0.095) & sealed_lo, R >= 0.095, R <= -0.095
names = ["Cf_front", "Cb_back", "Cr_raw"]
Rs = [Rf, Rb, Rr]
jud = [judge(R) for R in Rs]
for nm, (lu, ld, up, dn) in zip(names, jud):
    print(f"LIMIT {nm} sealedLU={int((lu&lim).sum())} sealedLD={int((ld&lim).sum())} "
          f"ret>=9.5%={int((up&lim).sum())} ret<=-9.5%={int((dn&lim).sum())} "
          f"sealedLU_rate={(lu&lim).sum()/lim.sum():.4%} sealedLD_rate={(ld&lim).sum()/lim.sum():.4%}")
# 混淆: 以Cf为参照(送转已调), Cr/Cb 对照; 分台阶/非台阶
for k, nm in [(1, "Cb_back"), (2, "Cr_raw")]:
    for lab, m in [("all", lim), ("step", lim & step), ("nonstep", lim & ~step)]:
        out = []
        for i, kind in enumerate(["sealedLU", "sealedLD", "up9.5", "dn9.5"]):
            a, b = jud[0][i] & m, jud[k][i] & m
            out.append(f"{kind}:Cf={int(a.sum())} {nm}={int(b.sum())} false+={int((b&~a).sum())} miss={int((a&~b).sum())}")
        print(f"CONFUSE {nm}_vs_Cf {lab} n={int(m.sum())} " + " | ".join(out))
# 台阶日收益分布三口径
for nm, R in zip(names, Rs):
    x = R[step & lim]
    print(f"STEPRET {nm} n={len(x)} med={np.median(x):.2%} p10={np.quantile(x,.1):.2%} p90={np.quantile(x,.9):.2%} "
          f"share<=-9.5%={(x<=-0.095).mean():.2%} share>=9.5%={(x>=0.095).mean():.2%}")
x = Rf[lim & ~step]; y = Rr[lim & ~step]
print(f"NONSTEP ret_diff_Cf_minus_Cr n={len(x)} share|diff|>0.1%={(np.abs(x-y)>0.001).mean():.4%} max|diff|={np.abs(x-y).max():.4%}")
x = Rf[lim]; y = Rb[lim]
print(f"BACK_IDENTITY ret_diff_Cb_minus_Cf n={len(x)} max|diff|={np.abs(x-y).max():.2e} share|diff|>1e-9={(np.abs(x-y)>1e-9).mean():.4%}")
# 台阶日逐年误判(Cr sealedLD false+ / up miss)
for yy in range(2021, 2027):
    m = lim & step & (yrs[:, None] == yy)
    if m.sum() == 0:
        continue
    fp_ld = int((jud[2][1] & ~jud[0][1] & m).sum()); fp_dn = int((jud[2][3] & ~jud[0][3] & m).sum())
    miss_up = int((jud[0][2] & ~jud[2][2] & m).sum())
    print(f"STEPYEAR {yy} step_cells={int(m.sum())} Cr_false_sealedLD={fp_ld} Cr_false_dn9.5={fp_dn} Cr_miss_up9.5={miss_up}")
# 最差台阶案例 top10 by step size
idx = np.argwhere(step & lim)
order = idx[np.argsort(-step_sz[step & lim])[:10]]
print("WORST_STEP date,sym,step_pct,R_Cf,R_Cr,sealed_lo")
for t, j in order:
    print(f"  {days[t]},{syms[j]},{step_sz[t,j]:.2%},{Rf[t,j]:.2%},{Rr[t,j]:.2%},{bool(sealed_lo[t,j])}")

# ---- 非台阶超限异常: 疑现金除息参考价下调/复牌/数据, 未核实 ----
for thr in (0.105, 0.11):
    m = lim & ~step
    up = m & (Rf > thr); dn = m & (Rf < -thr)
    print(f"ANOM nonstep |Rf|>{thr:.1%} up={int(up.sum())} dn={int(dn.sum())} "
          f"up_sealed_hi={int((up&sealed_hi).sum())} dn_sealed_lo={int((dn&sealed_lo).sum())} "
          f"dn_months_MayJul={int((dn & ((mon>=5)&(mon<=7))[:,None]).sum())}/{int(dn.sum())} "
          f"up_months_MayJul={int((up & ((mon>=5)&(mon<=7))[:,None]).sum())}/{int(up.sum())}")
print("DIV_THEORY cash-dividend yield d -> true LU close return vs unadjusted prev close =1.10*(1-d)-1; "
      "true LD =0.90*(1-d)-1 (Cf/Cb/Cr三口径同错, 因Cf不调现金分红见387)")
for dv in (0.01, 0.02, 0.03, 0.05):
    print(f"  d={dv:.0%} LU_ret={1.10*(1-dv)-1:.2%} LD_ret={0.90*(1-dv)-1:.2%} "
          f"LU_missed_by_9.5proxy={1.10*(1-dv)-1 < 0.095}")

# ---- 等权分解A: 同472规范elig, 只换收益口径 ----
Cf_ff = C.copy()
for t in range(1, T):
    Cf_ff[t] = np.where(np.isfinite(Cf_ff[t]), Cf_ff[t], Cf_ff[t-1])
R472 = np.zeros_like(Cf_ff); R472[1:] = Cf_ff[1:] / Cf_ff[:-1] - 1
R472[~np.isfinite(R472)] = 0; R472[0] = 0
valid = np.isfinite(C) & (np.abs(R472) <= 0.25)
elig = np.zeros_like(valid)
elig[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf_ff[:-1] >= 3) & valid[1:]
print(f"FUNNEL472 elig_stockdays_window={int(elig[S:E+1].sum())} per_day={elig[S:E+1].sum()/(E-S+1):.1f}")

def ew_series(elig_m, Rmat):
    # Rmat 含 nan 处按0计(elig内应极少); 报告 elig内 nan 数
    nan_in = int((elig_m[S:E+1] & ~np.isfinite(Rmat[S:E+1])).sum())
    Rm = np.where(np.isfinite(Rmat), Rmat, 0.0)
    cnt = elig_m.sum(axis=1)
    r = np.where(cnt > 0, np.where(elig_m, Rm, 0).sum(axis=1) / np.maximum(cnt, 1), 0.0)
    return r, cnt, nan_in

def report(r, label):
    seg = r[S:E+1]; term = float(np.prod(1 + seg))
    eq = np.cumprod(1 + seg); mdd = float((eq / np.maximum.accumulate(eq) - 1).min())
    yr = {yy: float(np.prod(1 + r[(yrs == yy) & (np.arange(T) >= S) & (np.arange(T) <= E)])) for yy in range(2021, 2027)}
    s1 = float(np.prod(1 + r[S:di["2023-12-29"] + 1])); s2 = term / s1
    wk = {}
    for t in range(S, E + 1):
        k = date(*map(int, days[t].split("-"))).isocalendar()[:2]
        wk[k] = wk.get(k, 0.0) + math.log1p(r[t])
    wv = np.array(list(wk.values())); tt, pp = stats.ttest_1samp(wv, 0)
    print(f"EW {label} term_gross={term:.4f} mdd={mdd:.4f} seg21-23={s1:.4f} seg24-26={s2:.4f} "
          + " ".join(f"y{yy}={yr[yy]:.4f}" for yy in yr))
    print(f"EW {label} weekly_log n={len(wv)} mean={wv.mean()*100:.4f}% std={wv.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f}")
    return term, r

def cost_terms(elig_m, r, Rmat, label):
    Rm = np.where(np.isfinite(Rmat), Rmat, 0.0)
    months = {}
    for t in range(S, E):
        idx = np.where(elig_m[t])[0]; nxt = np.where(elig_m[t + 1])[0]
        w = np.zeros(N); w[idx] = (1.0 / len(idx)) * (1 + Rm[t, idx]) / (1 + r[t])
        tgt = np.zeros(N); tgt[nxt] = 1.0 / len(nxt)
        months[days[t][:7]] = months.get(days[t][:7], 0.0) + 0.5 * np.abs(w - tgt).sum()
    tot = sum(months.values()); out = []
    for rate in (0.0025, 0.005, 0.01):
        eq = peak = 1.0; mdd = 0.0
        for t in range(S, E + 1):
            eq *= (1 + r[t])
            if t == E or days[t + 1][:7] != days[t][:7]:
                eq *= (1 - rate * months.get(days[t][:7], 0.0))
            peak = max(peak, eq); mdd = min(mdd, eq / peak - 1)
        out.append(f"cost{rate:.2%} term={eq:.4f} mdd={mdd:.4f}")
    print(f"COST {label} total_oneway_turnover={tot:.4f} months={len(months)} " + " ".join(out))

series = {}
for nm, R in zip(names, Rs):
    # 472口径: 前向填充收益在停牌日=0; 三口径统一用相邻收益, elig内nan->0
    r, cnt, nan_in = ew_series(elig, R)
    term, _ = report(r, f"A_same_elig_ret_{nm}")
    cost_terms(elig, r, R, f"A_same_elig_ret_{nm}")
    series[nm] = (term, r)
    print(f"EW A_same_elig_ret_{nm} elig_nan_ret_cells={nan_in}")
for nm in ("Cb_back", "Cr_raw"):
    diff = series[nm][1][S:E+1] - series["Cf_front"][1][S:E+1]
    td, pd_ = stats.ttest_1samp(diff, 0)
    print(f"PAIRED A {nm}-Cf daily_mean={diff.mean()*100:+.4f}%/day t={td:.2f} p={pd_:.4g} "
          f"term_ratio={series[nm][0]/series['Cf_front'][0]:.4f} term_diff={series[nm][0]-series['Cf_front'][0]:+.4f}")
# 滚动252日: Cr/Cf 终值比分布(诊断, 非OOS拟合)
def roll_ratio(ra, rb, win=252):
    la = np.log1p(ra[S:E+1]); lb = np.log1p(rb[S:E+1])
    ca = np.convolve(la, np.ones(win), "valid"); cb = np.convolve(lb, np.ones(win), "valid")
    return np.exp(cb - ca), np.exp(ca)
rr_, cf_roll = roll_ratio(series["Cf_front"][1], series["Cr_raw"][1])
print(f"ROLL252 Cr/Cf term_ratio n={len(rr_)} med={np.median(rr_):.4f} p10={np.quantile(rr_,.1):.4f} "
      f"p90={np.quantile(rr_,.9):.4f} min={rr_.min():.4f} max={rr_.max():.4f} | Cf_roll_term med={np.median(cf_roll):.4f}")

# ---- 等权分解B: 收益固定Cf, 价格门用各口径水平价>=3 ----
gates = {"Cf_front": Cf_ff, "Cb_back": np.where(np.isfinite(Cb), Cb, np.nan), "Cr_raw": BS}
# Cb/Cr 前向填充仅为门判定对齐472时点(t-1已知)
def ff(P):
    Q = P.copy()
    for t in range(1, T):
        Q[t] = np.where(np.isfinite(Q[t]), Q[t], Q[t-1])
    return Q
gate_series = {}
for nm, P in gates.items():
    Pf = ff(P.astype(float))
    e = np.zeros_like(valid)
    e[1:] = main & valid[:-1] & ~ISST[:-1] & (Pf[:-1] >= 3) & valid[1:]
    r, cnt, nan_in = ew_series(e, Rf)
    term, _ = report(r, f"B_own_gate3_ret_Cf_{nm}")
    print(f"EW B_own_gate3_ret_Cf_{nm} elig_stockdays={int(e[S:E+1].sum())} per_day={e[S:E+1].sum()/(E-S+1):.1f}")
    gate_series[nm] = (term, r, e)
for nm in ("Cb_back", "Cr_raw"):
    diff = gate_series[nm][1][S:E+1] - gate_series["Cf_front"][1][S:E+1]
    td, pd_ = stats.ttest_1samp(diff, 0)
    flip = int((gate_series[nm][2][S:E+1] != gate_series["Cf_front"][2][S:E+1]).sum())
    print(f"PAIRED B {nm}_gate-Cf_gate daily_mean={diff.mean()*100:+.4f}%/day t={td:.2f} p={pd_:.4g} "
          f"term_ratio={gate_series[nm][0]/gate_series['Cf_front'][0]:.4f} elig_flip_cells={flip}")

# 10日持有窗口收益差 Cf vs Cr (lim样本相邻收益连乘, 跨台阶窗口)
print("NOTE 同期随机对照不适用: 本项无选股信号, 对照=472主板等权PIT规范毛终值1.3380(本脚本A_Cf复现核对) + 三口径配对差")
print("DONE")
