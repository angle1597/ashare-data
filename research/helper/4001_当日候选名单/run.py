#!/usr/bin/env python3
"""4001 62冷门池v2当日候选名单落盘: paper only, 不下单.
信号层逐字复用3071/3068/3061冻结引擎: 主板前缀, 上市>=120日, 价>=3,
PIT逐日isST剔除, 近60日无|单日收益|>25%, 候选=20日涨幅分位>0.6+
20日均成交额分位<=0.2+相对60日高回撤分位<=0.2.
数据 cache_full5_v2.npz + bs_aligned_v2.npz (止于2026-12-08, 脚本打印核实).
当日=缓存最新信号日(末日). 冻结引擎无财报字段, 「最近财报不亏」未核实.
涨停封死: 冻结引擎在入场日T+1复核luS; 本表另报信号日luS标记与剔除后计数,
爆发日判定按3071口径 mask[T].sum()>20 (全候选计数).
输出全部数字写入同目录 output.txt 并打印.
"""
import sys, os, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
W = pathlib.Path.home() / "workspace"
OUT = pathlib.Path(__file__).resolve().parent / "output.txt"
lines = []
def p(s=""):
    print(s); lines.append(s)

d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
p(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 冷门引擎信号层 (3071 verbatim) ----------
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
Pr, Pa, Po = pct(r20), pct(amt20), pct(off60)
mask = elig & (Pr > 0.6) & (Pa <= 0.2) & (Po <= 0.2)

# ---------- 最新信号日 ----------
t = T - 1
p(f"LATEST_SIGNAL_DAY {days[t]} index={t} cache_end={days[-1]}")
p(f"NOTE data_lag: today_run=2026-12-15 cache_end={days[-1]} (信号日为缓存末日, 非2026-12-15当日行情; 入场日T+1不在缓存内, 冻结引擎T+1复核资格/有成交/非封涨停未核实)")
p("NOTE earnings: 冻结引擎无财报字段, 最近财报不亏=未核实, 未作剔除, 不得据此声称已过滤亏损股")

# ---------- 全宇宙逐级漏斗 (顺序剔除, 每级打印剩余与剔除) ----------
steps = [
    ("universe_all_syms", np.ones(N, bool)),
    ("main_board_prefix", main),
    ("traded_today", traded[t]),
    ("listed_ge_120d_nhist", nhist[t] >= 120),
    ("price_ge_3", Cf[t] >= 3),
    ("non_ST_PIT_isST_lt_0.5", ISST[t] < 0.5),
    ("no_abs_daily_gt25pct_in_60d_bad60_eq0", bad60[t] == 0),
    ("finite_r20_off60_amt20_gt0", np.isfinite(r20[t]) & np.isfinite(off60[t]) & (amt20[t] > 0)),
]
cur = np.ones(N, bool); prev = N
p("FUNNEL_BEGIN sequential, each row: remaining / removed_at_this_step")
for name, cond in steps:
    cur = cur & cond
    now = int(cur.sum())
    p(f"FUNNEL {name} remain={now} removed={prev-now}")
    prev = now
assert int(cur.sum()) == int(elig[t].sum()), "funnel elig mismatch"
p(f"FUNNEL elig_total remain={int(elig[t].sum())} (与引擎elig一致)")
# 分位三闸逐级 (在elig内)
cur2 = elig[t].copy(); prev = int(cur2.sum())
for name, cond in [("r20_pct_gt_0.6", Pr[t] > 0.6),
                   ("amt20_pct_le_0.2", Pa[t] <= 0.2),
                   ("off60_pct_le_0.2", Po[t] <= 0.2)]:
    cur2 = cur2 & cond
    now = int(cur2.sum())
    p(f"FUNNEL {name} remain={now} removed={prev-now}")
    prev = now
assert int(cur2.sum()) == int(mask[t].sum())
cand = np.where(mask[t])[0]
p(f"CANDIDATES mask_count={len(cand)} burst_gt20={int(len(cand) > 20)}")
p(f"BURST_RULE 3071: mask[T].sum()>20 则T+1不进槽; today_count={len(cand)} burst={len(cand)>20} enter_slot_per_3071={len(cand)<=20}")
lu_today = cand[luS[t, cand]]
p(f"LIMITUP_SEALED_SIGNAL_DAY luS_count_among_candidates={len(lu_today)} codes={[syms[i] for i in lu_today]} remain_after_removing_luS={len(cand)-len(lu_today)}")
p("NOTE luS冻结口径为入场日T+1复核; 上行为信号日标记, T+1是否封涨停未核实")

# 近几日候选数上下文 (同一mask)
p("RECENT_CAND_COUNTS " + " ".join(f"{days[i]}:{int(mask[i].sum())}" for i in range(max(0, T-10), T)))

# ---------- 候选名单 ----------
p("CANDIDATE_TABLE_BEGIN code price r20 r20_pct amt20 amt20_pct off60 off60_pct luS_signal_day reason")
for i in cand:
    p(f"CAND {syms[i]} price={Cf[t,i]:.2f} r20={r20[t,i]:+.4f} r20_pct={Pr[t,i]:.4f} "
      f"amt20={amt20[t,i]:.0f} amt20_pct={Pa[t,i]:.4f} off60={off60[t,i]:+.4f} off60_pct={Po[t,i]:.4f} "
      f"luS={int(luS[t,i])} reason=主板+非ST+价>=3+上市>=120日+近60日无|单日|>25%+r20分位>0.6+amt20分位<=0.2+off60分位<=0.2;财报未核实")
p("CANDIDATE_TABLE_END")
p(f"SUMMARY signal_day={days[t]} candidates={len(cand)} elig={int(elig[t].sum())} burst_gt20={int(len(cand)>20)} luS_among_candidates={len(lu_today)} earnings_verified=0 formal_pass=0")
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"WROTE {OUT}")
