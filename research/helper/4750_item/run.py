#!/usr/bin/env python3
"""4750 事件研究: 放量突破60日新高后10日收益. formal_pass=0 观察,非买信号.
冻结定义(预注册一格,不扫参):
 信号日T: C_T > max(C_{T-60..T-1}) 且 V_T > 2*mean(V_{T-20..T-1}) (放量=本项定义);
 主板/T日点时非ST/C_T>=3/含退市; 前60收盘与前20量须全有限.
 入场 T+1开盘; T+1一字封涨停(开盘涨幅>=9.5%且(H-L)/O<=0.1%)或停牌缺失剔除计数.
 离场 T+10收盘; 当日一字封跌停(收盘跌幅<=-9.5%且(H-L)/C<=0.1%)或停牌缺失顺延至下一可卖日收盘,计数;
 名义离场或顺延后超出面板剔除计数. 净收益=(1+毛)*(1-往返成本)-1.
 对照: 同入场日、T日主板非ST且C_T>=3、入场可成交(同封板/缺失规则)、同离场规则的股票10日等权均值;
 配对差=事件净@0.5% - 对照净@0.5%(对照毛均值同法扣成本).
 分层: 本地无市值面板(未核实), 用bs_aligned_v2 amt信号日前20日均额代理规模;
 每信号日在当日主板非ST价>=3且amt均额有限股中取五分位断点给事件分层.
面板 cache_full5_v2+bs_aligned_v2; 复权口径面板未标注,未核实; isST bool无缺失格(fail-closed无触发,面板外未核实)."""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT = bs["amt"].astype(float)
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} isST_share={ISST.mean():.4f} amt_finite={np.isfinite(AMT).mean():.4f} amt_med={np.nanmedian(AMT):.4g}(单位未核实)")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"MAIN all={main.all()} n={main.sum()}")
yrs = np.array([int(x[:4]) for x in days])
traded = np.isfinite(C) & np.isfinite(V) & (V > 0)

# --- 信号特征 ---
prior60max = pd.DataFrame(C).rolling(60, min_periods=60).max().shift(1).to_numpy()
prior20v = pd.DataFrame(V).rolling(20, min_periods=20).mean().shift(1).to_numpy()
prior20amt = pd.DataFrame(AMT).rolling(20, min_periods=1).mean().shift(1).to_numpy()
# amt均额要求前20日至少10日有限,否则记缺失
amt_cnt = pd.DataFrame(np.isfinite(AMT).astype(float)).rolling(20).sum().shift(1).to_numpy()
prior20amt = np.where(amt_cnt >= 10, prior20amt, np.nan)

# --- 可卖收盘价(封跌停/停牌顺延): sell_px[t]=t日起首个可卖日收盘, sell_day[t]=该日下标 ---
prevC = np.full_like(C, np.nan); prevC[1:] = C[:-1]
sealed_down = traded & np.isfinite(O) & np.isfinite(H) & np.isfinite(L) & \
    (C / prevC - 1 <= -0.095) & ((H - L) / np.where(C > 0, C, np.nan) <= 0.001)
sellable = traded & ~sealed_down
sell_px = np.full_like(C, np.nan); sell_day = np.full((T, N), -1, dtype=int)
next_px = np.full(N, np.nan); next_day = np.full(N, -1, dtype=int)
for t in range(T - 1, -1, -1):
    m = sellable[t]
    next_px = np.where(m, C[t], next_px); next_day = np.where(m, t, next_day)
    sell_px[t] = next_px; sell_day[t] = next_day
print(f"SEALED_DOWN cells={int(sealed_down.sum())}")

# --- 入场可成交: 开盘有限/有量/非一字封涨停(相对前收) ---
sealed_up_entry = np.isfinite(O) & np.isfinite(H) & np.isfinite(L) & traded & \
    (O / prevC - 1 >= 0.095) & ((H - L) / np.where(O > 0, O, np.nan) <= 0.001)
entry_ok = np.isfinite(O) & (O > 0) & traded & ~sealed_up_entry
print(f"SEALED_UP_ENTRY cells={int(sealed_up_entry.sum())}")

# --- 对照组: 每入场日e, T=e-1口径主板非ST C_T>=3, 入场可成交, 离场名义e+9顺延 ---
ctrl_gross_by_entry = np.full(T, np.nan); ctrl_n_by_entry = np.zeros(T, dtype=int)
for e in range(1, T - 9):
    elig = main & (~ISST[e - 1]) & (C[e - 1] >= 3) & entry_ok[e] & np.isfinite(sell_px[e + 9])
    if elig.sum() == 0: continue
    r = sell_px[e + 9, elig] / O[e, elig] - 1
    r = r[np.isfinite(r)]
    ctrl_gross_by_entry[e] = r.mean(); ctrl_n_by_entry[e] = len(r)
print(f"CTRL entry_days_with_ctrl={int(np.isfinite(ctrl_gross_by_entry).sum())} ctrl_n_med={np.median(ctrl_n_by_entry[ctrl_n_by_entry>0]):.0f}")

# --- 漏斗(信号日T: 2021-01-01起, T<=T-2保证入场日在面板内) ---
t0 = next(i for i, x in enumerate(days) if x >= "2021-01-01")
cand = np.zeros((T, N), dtype=bool); cand[t0:T - 1, :] = True
steps = []
def step(name, mask):
    steps.append((name, int(mask.sum()))); print(f"FUNNEL {name} n={int(mask.sum())}"); return mask
m = step("0_候选股日(T>=2021-01-01且入场日在面板内)", cand)
m = step("1_主板", m & main[None, :])
m = step("2_T日成交(C/V有限且V>0)", m & traded)
m = step("3_前60收盘与前20量全有限", m & np.isfinite(prior60max) & np.isfinite(prior20v) & (prior20v > 0))
m = step("4_突破60日新高(C_T>前60最高)", m & (C > prior60max))
m = step("5_放量(V_T>2x前20均量)", m & (V > 2 * prior20v))
m = step("6_T日点时非ST", m & ~ISST)
m = step("7_T日收盘>=3_信号", m & (C >= 3))
sig_t, sig_j = np.where(m)
n_sig = len(sig_t)
entry_t = sig_t + 1; nominal_exit = sig_t + 10
entry_missing = ~(np.isfinite(O[entry_t, sig_j]) & (O[entry_t, sig_j] > 0) & traded[entry_t, sig_j])
entry_sealed = sealed_up_entry[entry_t, sig_j] & ~entry_missing
exit_trunc = nominal_exit > T - 1
keep = ~entry_missing & ~entry_sealed & ~exit_trunc
print(f"FUNNEL 8a_入场停牌缺失剔除 n={int(entry_missing.sum())}")
print(f"FUNNEL 8b_入场一字封涨停剔除 n={int(entry_sealed.sum())}")
print(f"FUNNEL 8c_名义离场超出面板截断剔除 n={int((exit_trunc & ~entry_missing & ~entry_sealed).sum())}")
sig_t, sig_j, entry_t, nominal_exit = sig_t[keep], sig_j[keep], entry_t[keep], nominal_exit[keep]
exit_day = sell_day[nominal_exit, sig_j]; exit_px = sell_px[nominal_exit, sig_j]
deferred = exit_day > nominal_exit
final_ok = np.isfinite(exit_px) & (exit_day >= 0)
print(f"FUNNEL 9a_离场顺延(封跌停/停牌)事件 n={int((deferred & final_ok).sum())} 顺延天数中位={np.median((exit_day-nominal_exit)[deferred & final_ok]) if (deferred & final_ok).any() else float('nan'):.0f} 最大={int((exit_day-nominal_exit)[final_ok].max()) if final_ok.any() else -1}")
print(f"FUNNEL 9b_顺延后仍无可卖日剔除 n={int((~final_ok).sum())}")
sig_t, sig_j, entry_t, nominal_exit, exit_day, exit_px = [a[final_ok] for a in (sig_t, sig_j, entry_t, nominal_exit, exit_day, exit_px)]
print(f"FUNNEL 10_最终事件 n={len(sig_t)} 信号日范围 {days[sig_t.min()]}..{days[sig_t.max()]} 涉及股票 {len(np.unique(sig_j))}只")
last_tr = np.where(traded.any(0), T - 1 - np.argmax(traded[::-1], 0), -1)
print(f"DELISTED_PROXY 面板内末次成交早于窗末60日股票={int((last_tr < T-61).sum())} 其中事件涉及={len(set(sig_j.tolist()) & set(np.where(last_tr < T-61)[0].tolist()))}只(真退市名单未核实)")

gross = exit_px / O[entry_t, sig_j] - 1
ctrl_g = ctrl_gross_by_entry[entry_t]
assert np.isfinite(ctrl_g).all(), "对照缺失事件存在"
def net(g, c): return (1 + g) * (1 - c) - 1
net05 = net(gross, 0.005); ctrl_net05 = net(ctrl_g, 0.005); diff = net05 - ctrl_net05
sig_year = yrs[sig_t]

def desc(name, x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    print(f"{name} n={len(x)} mean={x.mean():+.4%} med={np.median(x):+.4%} p10={np.quantile(x,.1):+.4%} p90={np.quantile(x,.9):+.4%} "
          f"win={np.mean(x>0):.4f} hit50={np.mean(x>=0.5):.4f} min={x.min():+.4%} max={x.max():+.4%}")
    return x
for c in (0.0, 0.0025, 0.005, 0.01):
    desc(f"EVENT net@{c:.2%}", net(gross, c))
desc("CTRL gross(逐事件配对的同日对照均值)", ctrl_g)
desc("CTRL net@0.50%", ctrl_net05)
desc("DIFF net@0.50%-ctrl_net@0.50%", diff)
print(f"EXTREME gross>100% n={int((gross>1).sum())} gross<-50% n={int((gross<-0.5).sum())} (复权未核实,未剔除)")

def seg(name, mask):
    if mask.sum() == 0: print(f"{name} n=0"); return
    print(f"{name} n={int(mask.sum())} net05_mean={net05[mask].mean():+.4%} med={np.median(net05[mask]):+.4%} "
          f"win={np.mean(net05[mask]>0):.4f} hit50={np.mean(net05[mask]>=0.5):.4f} diff_mean={diff[mask].mean():+.4%} diff_med={np.median(diff[mask]):+.4%}")
seg("SEG 2021-23", sig_year <= 2023); seg("SEG 2024-26", sig_year >= 2024)
for y in range(2021, 2027): seg(f"YEAR {y}", sig_year == y)

# --- 按入场周聚合 t ---
def weekly_t(name, x):
    wk = {}
    for i, e in enumerate(entry_t):
        dte = dt.date.fromisoformat(days[e]); wk.setdefault(dte.isocalendar()[:2], []).append(x[i])
    wm = np.array([np.mean(v) for v in wk.values()])
    tt = stats.ttest_1samp(wm, 0)
    print(f"WEEKLY {name} weeks={len(wm)} weekly_mean={wm.mean():+.4%} t={tt.statistic:.3f} p={tt.pvalue:.4f}")
weekly_t("net@0.50%", net05); weekly_t("diff@0.50%", diff)

# --- amt代理分层: 每信号日横截面五分位 ---
quint = np.full(len(sig_t), -1, dtype=int)
for t in np.unique(sig_t):
    pool = main & (~ISST[t]) & (C[t] >= 3) & traded[t] & np.isfinite(prior20amt[t]) & (prior20amt[t] > 0)
    if pool.sum() < 50: continue
    qs = np.quantile(prior20amt[t, pool], [0.2, 0.4, 0.6, 0.8])
    idx = np.where(sig_t == t)[0]
    vals = prior20amt[t, sig_j[idx]]
    q = np.searchsorted(qs, vals, side="left")  # 0..4
    quint[idx] = np.where(np.isfinite(vals) & (vals > 0), q, -1)
print(f"STRATA amt代理缺失事件 n={int((quint<0).sum())} (市值未核实,amt代理)")
for q in range(5):
    mask = quint == q
    if mask.sum() == 0: print(f"STRATA Q{q+1} n=0"); continue
    print(f"STRATA Q{q+1}({'最小' if q==0 else '最大' if q==4 else ''}amt) n={int(mask.sum())} share={mask.mean():.4f} "
          f"net05_mean={net05[mask].mean():+.4%} med={np.median(net05[mask]):+.4%} win={np.mean(net05[mask]>0):.4f} "
          f"hit50={np.mean(net05[mask]>=0.5):.4f} diff_mean={diff[mask].mean():+.4%} diff_med={np.median(diff[mask]):+.4%} "
          f"amt20_med={np.median(prior20amt[sig_t[mask], sig_j[mask]]):.4g}")
print("SUMMARY formal_pass=0 observation_not_buy_signal prereg_one_cell_no_scan split_half=not_run rolling_oos=not_applicable")
