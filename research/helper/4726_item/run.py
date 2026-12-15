#!/usr/bin/env python3
"""4726 62近20日候选封涨停luS可执行性标记(续4721): 近20齐全日候选20只次中
信号日封涨停只次/占比与次日(T+1)开盘可买标记, 只记录不入账纸面0/30.
逐条复刻4721/4716/4001冻结引擎, 不改口径. formal_pass=0 trial=0, 不作买信号.
次日开盘涨幅=O[t+1]/Cf[t]-1; >=9.5%记封涨停开盘买不进; 次日无成交/停牌亦买不进;
信号日为cache轴末日(2026-12-08)者次日超出轴, 标未核实."""
import sys, os, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
W = pathlib.Path.home() / "workspace"

d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print("ITEM 4726 续4721/4716/4001")
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
print("RULE main_prefixes=600/601/603/605/000/001/002/003 nhist>=120 Cf>=3 isST<0.5 r20_pct>0.6 amt20_pct<=0.2 off60_pct<=0.2 luS_R>=0.095 sealed_open_gap>=9.5% costs=0.25/0.5/1% paper=0/30")

# ---- 4001/3071/4716/4721冻结引擎逐条复刻 ----
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1  # maxH口径(4712纠正)
nhist = np.cumsum(traded, 0)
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

# ---- 近20齐全日候选逐只次 luS + 次日开盘可买标记 ----
idx20 = list(range(T-20, T))
print(f"SERIES20 range={days[idx20[0]]}..{days[idx20[-1]]} ndays={len(idx20)}")
rows = []
for i in idx20:
    for j in np.where(mask[i])[0]:
        sig_lu = int(luS[i, j])
        if i + 1 >= T:
            print(f"CAND signal={days[i]} code={syms[j]} luS={sig_lu} next_day=OUT_OF_AXIS next_open_gap=unverified sealed_open=unverified buyable=unverified")
            rows.append((days[i], syms[j], sig_lu, None, None, None))
        else:
            gap = O[i+1, j]/Cf[i, j] - 1 if np.isfinite(O[i+1, j]) else np.nan
            nxt_traded = bool(traded[i+1, j])
            sealed_open = int(np.isfinite(gap) and gap >= 0.095)
            buyable = int(nxt_traded and np.isfinite(gap) and gap < 0.095)
            print(f"CAND signal={days[i]} code={syms[j]} luS={sig_lu} next_day={days[i+1]} next_traded={int(nxt_traded)} next_open_gap={gap:.6f} next_open_gap_pct={gap*100:.4f} sealed_open={sealed_open} buyable={buyable}")
            rows.append((days[i], syms[j], sig_lu, gap, sealed_open, buyable))

total = len(rows)
lu_n = sum(r[2] for r in rows)
verif = [r for r in rows if r[5] is not None]
unverif = total - len(verif)
buy_n = sum(r[5] for r in verif)
sealed_n = sum(r[4] for r in verif)
print(f"TOTAL candidates={total} luS_n={lu_n} luS_share={lu_n/total:.4f} luS_share_pct={lu_n/total*100:.4f}")
print(f"NEXTDAY verifiable={len(verif)} unverified={unverif} buyable={buy_n} unbuyable={len(verif)-buy_n} sealed_open_n={sealed_n} buyable_share_of_verifiable={buy_n/len(verif):.4f} buyable_share_pct={buy_n/len(verif)*100:.4f}")
# 交叉: 信号日luS x 次日可买 (仅可核实)
for lu in (1, 0):
    sub = [r for r in verif if r[2] == lu]
    print(f"CROSS luS={lu} verifiable={len(sub)} buyable={sum(r[5] for r in sub)} unbuyable={len(sub)-sum(r[5] for r in sub)} sealed_open={sum(r[4] for r in sub)}")
# 与4721对照
print(f"COMPARE4721 cand_total={total} ref=20 luS_1201_ref=2 luS_1203_ref=1 luS_total={lu_n} ref=3 match={int(total==20 and lu_n==3)}")
print("NOTE 只记录不入账; 12-08候选次日超出cache轴未核实; 财报不亏未核实(4001无财报字段); 名称未核实")
print(f"SUMMARY series20={days[idx20[0]]}..{days[idx20[-1]]} candidates={total} luS_n={lu_n} luS_share_pct={lu_n/total*100:.4f} verifiable={len(verif)} buyable={buy_n} unbuyable={len(verif)-buy_n} sealed_open_n={sealed_n} unverified={unverif} paper=0/30 formal_pass=0 trial=0")
