#!/usr/bin/env python3
"""4055 滚动样本外重做W4: 12个月训练+3个月测试, 步进3个月. paper only, formal_pass=0.

W4冻结定义(与3084/3072逐字一致, 参数全冻结):
  t日涨停 ret>=9.8%(主板面板, PIT非ST, close>=3), 前2日无涨停, rp60<=0.5
  (close口径60日相对位置), t+1开盘落在前收96-97%(低开[-4%,-3%])买入,
  t+2收盘卖出(T+1), 净扣0.5%往返.
无调参声明: 训练窗只报告笔数/净均值, 不选参、不改阈值、不按训练结果开关测试窗;
  全部测试窗无条件执行同一冻结规则. 试验计数=1套冻结参数 x N个滚动窗(非参数搜索).
窗口: 日历季度对齐. 首窗训练2021-01-01..2021-12-31, 测试2022Q1; 步进3个月;
  末窗测试2026Q4为部分窗(至数据末2026-12-08, 入场须留出t+2卖出日).
归窗口径: 按入场日(t+1)归入训练/测试窗; 卖出日可越窗界(至多1交易日), 注明.
终值口径: 单槽篮子复利(可执行): 按入场日排序, 同日多笔等权篮子, 占用至卖出日收盘,
  下一入场日须>卖出日; 窗内重置1.0. 另报全部笔等权净均值/胜率(事件口径).
"""
import sys, os, time, pathlib, datetime
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
from collections import defaultdict
t0 = time.time(); W = pathlib.Path.home() / "workspace"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C = d['O'].astype(float), d['C'].astype(float)
isST = bs['isST']
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"DATA T={len(days)} N={len(syms)} {days[0]}..{days[-1]} main_board={int(main.sum())}/{len(syms)}")
print("FROZEN ret>=0.098 prev2_no_limit rp60<=0.5 gap[-0.04,-0.03] cost=0.005 NO_TUNING train_report_only")

# ---- W4 信号 (3084 verbatim + 主板显式过滤, 面板本就全主板) ----
ret = np.full_like(C, np.nan); ret[1:] = C[1:] / C[:-1] - 1
limit = ret >= 0.098
trades = []  # (limit_t, entry_t, stock_idx, net)
funnel = dict(limit_days_cand=0, after_rp=0, after_gap_filt=0)
for t in range(60, len(days) - 2):
    if days[t][:4] < "2021": continue
    cand = np.where(limit[t] & ~limit[t-1] & ~limit[t-2] & main)[0]
    if len(cand) == 0: continue
    funnel['limit_days_cand'] += len(cand)
    w = C[t-59:t+1][:, cand]; lo = np.nanmin(w, axis=0); hi = np.nanmax(w, axis=0)
    rp = (C[t, cand] - lo) / np.where(hi > lo, hi - lo, np.nan)
    cand = cand[rp <= 0.5]
    if len(cand) == 0: continue
    funnel['after_rp'] += len(cand)
    gap = O[t+1, cand] / C[t, cand] - 1
    filt = (~isST[t, cand]) & (C[t, cand] >= 3) & np.isfinite(O[t+1, cand]) & np.isfinite(C[t+2, cand]) & (O[t+1, cand] > 0)
    fin = np.where((gap >= -0.04) & (gap <= -0.03) & filt)[0]
    funnel['after_gap_filt'] += len(fin)
    for j in fin:
        jj = int(cand[j]); trades.append((t, t+1, jj, C[t+2, jj] / O[t+1, jj] - 1 - 0.005))
trades.sort(key=lambda x: (x[1], x[2]))
n21_25 = sum(1 for x in trades if days[x[0]][:4] <= '2025')
n26 = sum(1 for x in trades if days[x[0]][:4] == '2026')
print(f"W4_REPLICA all2021-26 n={len(trades)} (3084 target 198) 2021-25={n21_25} (121) 2026={n26} (77) net_mean%={np.mean([x[3] for x in trades])*100:.3f}")
assert len(trades) == 198 and n21_25 == 121 and n26 == 77, "replica mismatch vs 3084"
print(f"FUNNEL limit_cand={funnel['limit_days_cand']} after_rp60={funnel['after_rp']} final_trades={funnel['after_gap_filt']}")

def stats(trs):
    if not trs: return dict(n=0, mean=np.nan, med=np.nan, win=np.nan, baskets=0, term=1.0, dd=0.0)
    nets = np.array([x[3] for x in trs])
    by_day = defaultdict(list)
    for x in trs: by_day[x[1]].append(x[3])
    eq = 1.0; peak = 1.0; dd = 0.0; last_exit = -1; baskets = 0
    for et in sorted(by_day):
        if et <= last_exit: continue
        eq *= (1 + float(np.mean(by_day[et]))); baskets += 1; last_exit = et + 1
        peak = max(peak, eq); dd = min(dd, eq / peak - 1)
    return dict(n=len(trs), mean=float(nets.mean()), med=float(np.median(nets)),
                win=float((nets > 0).mean()), baskets=baskets, term=eq, dd=dd)

def add_months(y, m, k):
    m2 = m - 1 + k; return y + m2 // 12, m2 % 12 + 1

# ---- 滚动窗: 训练12月 + 测试3月, 步进3月, 日历季度对齐 ----
windows = []
y, m = 2022, 1  # 首个测试窗起始 2022-01
while True:
    ty, tm = add_months(y, m, -12)
    train_lo, train_hi = f"{ty:04d}-{tm:02d}-01", f"{y:04d}-{m:02d}-01"  # [lo,hi)
    ey, em = add_months(y, m, 3)
    test_lo, test_hi = f"{y:04d}-{m:02d}-01", f"{ey:04d}-{em:02d}-01"
    if test_lo > days[-1]: break
    windows.append((train_lo, train_hi, test_lo, test_hi))
    y, m = ey, em
print(f"WINDOWS n={len(windows)} first_test={windows[0][2]}..{windows[0][3]} last_test={windows[-1][2]}..{windows[-1][3]} (last partial to {days[-1]})")

all_test = []
print("WIN train | train_n train_mean% | test | test_n test_mean% test_med% win% baskets term dd")
for i, (trlo, trhi, telo, tehi) in enumerate(windows, 1):
    tr = [x for x in trades if trlo <= days[x[1]] < trhi]
    te = [x for x in trades if telo <= days[x[1]] < tehi]
    all_test += te
    a, b = stats(tr), stats(te)
    partial = " PARTIAL" if tehi > days[-1] else ""
    print(f"WIN{i:02d} {trlo}..{trhi} | n={a['n']} mean%={a['mean']*100:+.3f} | {telo}..{tehi}{partial} | "
          f"n={b['n']} mean%={b['mean']*100:+.3f} med%={b['med']*100:+.3f} win%={b['win']*100:.1f} baskets={b['baskets']} term={b['term']:.4f} dd={b['dd']:.4f}")

# ---- 拼接测试期 (2022-01 起全部测试窗, 无重叠无遗漏) ----
s = stats(all_test)
nets = np.array([x[3] for x in all_test])
# 按周t: 入场ISO周等权均值, 无信号周不计 (事件口径, 注明); 另报逐笔t
by_week = defaultdict(list)
for x in all_test:
    dt = datetime.date.fromisoformat(days[x[1]]); by_week[dt.isocalendar()[:2]].append(x[3])
wk = np.array([np.mean(v) for v in by_week.values()])
t_wk = wk.mean() / (wk.std(ddof=1) / np.sqrt(len(wk))) if len(wk) > 1 else np.nan
t_tr = nets.mean() / (nets.std(ddof=1) / np.sqrt(len(nets)))
print(f"STITCHED_TEST {windows[0][2]}..{days[-1]} n={s['n']} mean%={s['mean']*100:+.3f} med%={s['med']*100:+.3f} "
      f"win%={s['win']*100:.1f} baskets={s['baskets']} term_single_slot={s['term']:.4f} dd={s['dd']:.4f}")
print(f"STITCHED_T trade_t={t_tr:.3f} active_week_t={t_wk:.3f} active_weeks={len(wk)}")
# 拼接分段: 2022-23 / 2024-25 / 2026 (测试期内)
for lab, lo, hi in [("2022-23", "2022-01-01", "2024-01-01"), ("2024-25", "2024-01-01", "2026-01-01"), ("2026", "2026-01-01", "2027-01-01")]:
    seg = [x for x in all_test if lo <= days[x[1]] < hi]; a = stats(seg)
    print(f"SEG {lab} n={a['n']} mean%={a['mean']*100:+.3f} med%={a['med']*100:+.3f} win%={a['win']*100:.1f} baskets={a['baskets']} term={a['term']:.4f} dd={a['dd']:.4f}")
# 测试窗胜负计数
win_terms = []
for trlo, trhi, telo, tehi in windows:
    te = [x for x in trades if telo <= days[x[1]] < tehi]
    if te: win_terms.append(stats(te)['term'])
print(f"TEST_WINDOWS_WITH_TRADES {len(win_terms)}/{len(windows)} term>1: {sum(1 for v in win_terms if v>1)} term<1: {sum(1 for v in win_terms if v<1)}")
print("TRIALS 1 frozen parameter set; rolling windows are evaluation only, no tuning/selection on train")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
