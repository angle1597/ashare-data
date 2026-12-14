#!/usr/bin/env python3
"""4003 冷门池容量与冲击: paper only, formal_pass=0 (容量测算, 非策略过线判定).
信号层逐字复用 ref3071/3061 冻结口径: 主板前缀, 上市>=120日, 价>=3, PIT逐日isST剔除,
近60日无|单日收益|>25%, 候选=20日涨幅分位>0.6+20日均成交额分位<=0.2+相对60日高回撤分位<=0.2.
样本: 信号日 2021-01-04..2026-11-30 前一交易日 (入场日 T+1 <=2026-11-30, 与3071 sig口径一致),
入场可执行候选 = mask[T] & traded[T+1] & elig[T+1] & ~封涨停[T+1].
成交额: 引擎 AMT=Cf*V; 本项先验证 V 单位再换算元 (见 UNIT_CHECK: 与 bs_aligned_v2 的 amt 对照).
滑点公式/系数与容量判据均为自设假设, 未核实 (无真实成交/盘口校准数据).
"""
import sys, os, math, time, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
AMT_BS = bs['amt'].astype(float).copy()   # bs 真实成交额 (元), 仅作单位核对
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 冷门引擎信号层 (ref3071 verbatim) ----------
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
sig = list(range(s, e))   # 信号日 s..e-1, 入场 s+1..e
print(f"WINDOW signal {days[s]}..{days[e-1]} entry {days[s+1]}..{days[e]} sig_days={len(sig)}")

# ---------- 单位验证: V 是股还是手? ----------
# 若 V=股, Cf*V 即元; 若 V=手(100股), Cf*V*100 为元. 用 bs amt (元) 对照判定.
m_all = traded & np.isfinite(AMT_BS) & (AMT_BS > 0) & (AMT > 0)
ratio_all = AMT_BS[m_all] / AMT[m_all]
print(f"UNIT_CHECK bs_amt/(Cf*V) all n={int(m_all.sum())} median={np.median(ratio_all):.4f} "
      f"p10={np.percentile(ratio_all,10):.4f} p90={np.percentile(ratio_all,90):.4f}")
for date in ('2021-01-04', '2024-06-03', '2026-11-30'):
    t = days.index(date); mm = traded[t] & np.isfinite(AMT_BS[t]) & (AMT_BS[t] > 0)
    print(f"UNIT_DAY {date} n={int(mm.sum())} sum_CfV_x100_yi={AMT[t,mm].sum()*100/1e8:.1f} "
          f"sum_bs_amt_yi={AMT_BS[t,mm].sum()/1e8:.1f} median_stock_CfV_x100_wan={np.median(AMT[t,mm])*100/1e4:.1f} "
          f"median_stock_bs_amt_wan={np.median(AMT_BS[t,mm])/1e4:.1f}")
t = days.index('2021-01-04'); i = syms.index('sh600519')
print(f"UNIT_EXAMPLE 2021-01-04 sh600519 Cf={Cf[t,i]:.2f} V={V[t,i]:.0f} CfV_x100_yi={AMT[t,i]*100/1e8:.2f} bs_amt_yi={AMT_BS[t,i]/1e8:.2f}")
print("UNIT_CONCLUSION V=手(100股)推断成立: bs_amt/(Cf*V)中位约100; 成交额元=Cf*V*100. "
      "Cf为粗复权价, 故逐笔与bs_amt有偏差(p10/p90见上), 量级换算已验证, 逐笔精确值未核实.")

# ---------- 入场候选样本 ----------
rows_t, rows_i, burst_flags = [], [], []
cand_sig_total = 0
for t in sig:
    cand_sig_total += int(mask[t].sum())
    mm = mask[t] & traded[t+1] & elig[t+1] & ~luS[t+1]
    ii = np.where(mm)[0]
    rows_t.extend([t+1]*len(ii)); rows_i.extend(ii.tolist())
    burst_flags.extend([int(mask[t].sum()) > 20]*len(ii))
rows_t = np.array(rows_t); rows_i = np.array(rows_i); burst_flags = np.array(burst_flags, dtype=bool)
amt_yuan = AMT[rows_t, rows_i] * 100.0        # 入场日成交额 (元)
amt_bs_entry = AMT_BS[rows_t, rows_i]
ok_bs = np.isfinite(amt_bs_entry) & (amt_bs_entry > 0)
print(f"FUNNEL cand_signal_total={cand_sig_total} entry_executable_n={len(amt_yuan)} "
      f"entry_on_burst_signal_n={int(burst_flags.sum())} entry_nonburst_n={int((~burst_flags).sum())} "
      f"bs_amt_available_n={int(ok_bs.sum())}")
r_entry = amt_bs_entry[ok_bs] / (AMT[rows_t, rows_i][ok_bs])
print(f"UNIT_ENTRY bs_amt/(Cf*V) median={np.median(r_entry):.4f} p10={np.percentile(r_entry,10):.4f} p90={np.percentile(r_entry,90):.4f}")

def dist_line(tag, x):
    q = np.percentile(x, [1, 10, 25, 50, 75, 90, 99])
    print(f"{tag} n={len(x)} p1={q[0]:.0f} p10={q[1]:.0f} p25={q[2]:.0f} median={q[3]:.0f} "
          f"p75={q[4]:.0f} p90={q[5]:.0f} p99={q[6]:.0f} mean={x.mean():.0f} "
          f"median_wan={q[3]/1e4:.1f} p10_wan={q[1]/1e4:.1f} p25_wan={q[2]/1e4:.1f}")
    return q

q = dist_line("ENTRY_AMT_YUAN", amt_yuan)
dist_line("ENTRY_AMT_YUAN_NONBURST", amt_yuan[~burst_flags])
dist_line("ENTRY_AMT_BS_YUAN", amt_bs_entry[ok_bs])   # bs真实成交额口径对照

# ---------- 占比分布 ----------
SIZES = [10000, 50000, 200000, 500000]   # 1万为纸面参照, 5/20/50万为任务三档
for size in SIZES:
    share = size / amt_yuan
    print(f"SHARE size_yuan={size} median_pct={np.median(share)*100:.4f} p90_pct={np.percentile(share,90)*100:.4f} "
          f"p99_pct={np.percentile(share,99)*100:.4f} gt1pct_share={np.mean(share>0.01):.4f} "
          f"gt5pct_share={np.mean(share>0.05):.4f} gt10pct_share={np.mean(share>0.10):.4f} "
          f"gt1pct_n={int((share>0.01).sum())} gt5pct_n={int((share>0.05).sum())} gt10pct_n={int((share>0.10).sum())}")

# ---------- 滑点估计 (假设, 未核实) ----------
# 单边滑点 slip = a * sqrt(share), share=单笔/当日成交额. 中性 a=0.01, 保守 a=0.03.
# 例: share=1% -> 中性10bp/保守30bp; share=5% -> 22.4/67.1bp; share=10% -> 31.6/94.9bp.
print("SLIP_MODEL slip_one_side=a*sqrt(share) a_neutral=0.01 a_conservative=0.03 ASSUMPTION_UNVERIFIED")
for sh in (0.001, 0.005, 0.01, 0.05, 0.10):
    print(f"SLIP_AT_SHARE share_pct={sh*100:.1f} neutral_bp={0.01*math.sqrt(sh)*1e4:.1f} conservative_bp={0.03*math.sqrt(sh)*1e4:.1f}")
for size in SIZES:
    share = size / amt_yuan
    for lab, a in (('neutral', 0.01), ('conservative', 0.03)):
        slip = a * np.sqrt(share)
        print(f"SLIP size_yuan={size} model={lab} median_bp={np.median(slip)*1e4:.2f} "
              f"p90_bp={np.percentile(slip,90)*1e4:.2f} p99_bp={np.percentile(slip,99)*1e4:.2f} "
              f"gt15bp_share={np.mean(slip>0.0015):.4f}")
# 按占比分档: 三档资金各档笔数占比
bins = [(0, 0.001), (0.001, 0.005), (0.005, 0.01), (0.01, 0.05), (0.05, 0.10), (0.10, np.inf)]
for size in (50000, 200000, 500000):
    share = size / amt_yuan
    parts = []
    for lo, hi in bins:
        parts.append(f"{lo*100:g}-{hi*100 if np.isfinite(hi) else 'inf'}%:{np.mean((share>lo)&(share<=hi)):.4f}")
    print(f"SHARE_BINS size_yuan={size} " + " ".join(parts))

# ---------- 容量上限 (判据自设) ----------
# 判据A p90占比<=1%  -> size <= 0.01 * p10(amt)
# 判据B 中位占比<=0.5% -> size <= 0.005 * median(amt)
# 判据C p99占比<=5%  -> size <= 0.05 * p1(amt)
capA = 0.01 * q[1]; capB = 0.005 * q[3]; capC = 0.05 * q[0]
cap = min(capA, capB, capC)
print(f"CAPACITY_CRITERIA self_set A_p90share<=1pct cap_yuan={capA:.0f} B_medianshare<=0.5pct cap_yuan={capB:.0f} "
      f"C_p99share<=5pct cap_yuan={capC:.0f}")
print(f"CAPACITY single_cap_yuan={cap:.0f} single_cap_wan={cap/1e4:.2f} binding={'A' if cap==capA else 'B' if cap==capB else 'C'} "
      f"eight_slot_total_cap_yuan={8*cap:.0f} eight_slot_total_cap_wan={8*cap/1e4:.2f}")
for size in SIZES:
    share = size / amt_yuan
    print(f"CAP_CHECK size_yuan={size} p90share_pct={np.percentile(share,90)*100:.4f} passA={int(np.percentile(share,90)<=0.01)} "
          f"medianshare_pct={np.median(share)*100:.4f} passB={int(np.median(share)<=0.005)} "
          f"p99share_pct={np.percentile(share,99)*100:.4f} passC={int(np.percentile(share,99)<=0.05)} "
          f"eight_slot_total_wan={8*size/1e4:.0f}")
qb = np.percentile(amt_bs_entry[ok_bs], [1, 10, 50]); qn = np.percentile(amt_yuan[~burst_flags], [1, 10, 50])
print(f"CAPACITY_SENSITIVITY bs_amt口径 capA_yuan={0.01*qb[1]:.0f} capB_yuan={0.005*qb[2]:.0f} capC_yuan={0.05*qb[0]:.0f} "
      f"min_yuan={min(0.01*qb[1],0.005*qb[2],0.05*qb[0]):.0f} | nonburst_CfV口径 capA_yuan={0.01*qn[1]:.0f} "
      f"capB_yuan={0.005*qn[2]:.0f} capC_yuan={0.05*qn[0]:.0f} min_yuan={min(0.01*qn[1],0.005*qn[2],0.05*qn[0]):.0f}")
print("NOTE capacity assumes 8 slots in 8 distinct stocks, single-stock cap applies per name; "
      "same-day multi-entry into same name not modelled; entry at T+1 close vs intraday participation not modelled.")
print("PAPER_LINK paper_1wan_per_name vs 62_slippage_kill_line_median_one_side_gt0.15pct: see SLIP size_yuan=10000")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
