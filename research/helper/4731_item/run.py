#!/usr/bin/env python3
"""4731 62冷门池v2纸面台账第N日滚动核对: 当日(轴末日2026-12-08信号)与
前一日(2026-12-07信号)逐值对照: 入账数/字段完整率/涨停买不进剔除数.
逐条复刻4726/4721/4716/4001冻结引擎, 不改口径. formal_pass=0 trial=0.
无真实入账文件(见LEDGER_CHECK核查范围)则入账0/纸面0/30, 不编造入账;
字段完整率=候选10字段中可核实比例; 买不进=次日开盘涨幅>=9.5%或次日无成交;
当日次日超出cache轴者买不进数未核实(HOLD), 不记0."""
import sys, os, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
W = pathlib.Path.home() / "workspace"

# ---- 纸面台账真实入账文件核查(限定范围, 逐个打印存在性) ----
ledger_candidates = [
    W/"goals/goal-4/hidden_files/helper-0317-1216/62_paper_ledger.csv",
    W/"goals/goal-4/hidden_files/helper-0317-1216/paper_ledger_62.csv",
    W/"62_paper_ledger.csv",
    W/"paper_ledger_62.csv",
    W/"goals/goal-4/hidden_files/62_paper_ledger.csv",
]
found = []
for p in ledger_candidates:
    print(f"LEDGER_CHECK path={p} exists={int(p.exists())}")
    if p.exists():
        found.append(p)
print(f"LEDGER found={len(found)} entries_today=0 entries_prev=0 paper=0/30 note=无真实入账文件则入账0不编造;沿4726/4730纸面0/30")

d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print("ITEM 4731 续4726/4721/4716/4001")
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
print("RULE main_prefixes=600/601/603/605/000/001/002/003 nhist>=120 Cf>=3 isST<0.5(fail-closed) r20_pct>0.6 amt20_pct<=0.2 off60_pct<=0.2 unbuyable=next_open_gap>=9.5%|next_no_trade costs=0.25/0.5/1% paper=0/30")

# ---- 4001/4716/4721/4726冻结引擎逐条复刻 ----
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
off60 = Cf/hi60-1  # maxH口径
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

# ---- 当日=轴末日信号, 前一日=轴末日前一交易日信号 ----
# 候选10字段: code Cf r20 amt20 off60 isST luS next_day next_open_gap buyable
NFIELD = 10
def day_check(i, label):
    js = np.where(mask[i])[0]
    print(f"DAY {label} signal={days[i]} elig_n={int(elig[i].sum())} candidates={len(js)} entries=0")
    verif_fields = 0; unbuy = 0; sealed = 0; notrade = 0; unverif_cand = 0
    for j in js:
        base = [syms[j], Cf[i, j], r20[i, j], amt20[i, j], off60[i, j], ISST[i, j], int(luS[i, j])]
        base_ok = int(np.isfinite(Cf[i, j])) + int(np.isfinite(r20[i, j])) + int(np.isfinite(amt20[i, j])) \
            + int(np.isfinite(off60[i, j])) + int(np.isfinite(ISST[i, j])) + 2  # code+luS恒可核实
        if i + 1 >= T:
            unverif_cand += 1
            verif_fields += base_ok
            print(f"CAND {label} signal={days[i]} code={syms[j]} Cf={Cf[i,j]:.4f} r20={r20[i,j]:.6f} amt20={amt20[i,j]:.2f} off60={off60[i,j]:.6f} isST={ISST[i,j]:.1f} luS={int(luS[i,j])} next_day=OUT_OF_AXIS next_open_gap=unverified buyable=unverified fields_verifiable={base_ok}/{NFIELD}")
        else:
            gap = O[i+1, j]/Cf[i, j] - 1 if np.isfinite(O[i+1, j]) else np.nan
            nxt_traded = bool(traded[i+1, j])
            sealed_open = int(np.isfinite(gap) and gap >= 0.095)
            buyable = int(nxt_traded and np.isfinite(gap) and gap < 0.095)
            sealed += sealed_open
            notrade += int(not nxt_traded)
            unbuy += int(not buyable)
            fv = base_ok + 3  # next_day/next_open_gap/buyable可核实
            verif_fields += fv
            print(f"CAND {label} signal={days[i]} code={syms[j]} Cf={Cf[i,j]:.4f} r20={r20[i,j]:.6f} amt20={amt20[i,j]:.2f} off60={off60[i,j]:.6f} isST={ISST[i,j]:.1f} luS={int(luS[i,j])} next_day={days[i+1]} next_traded={int(nxt_traded)} next_open_gap_pct={gap*100:.4f} sealed_open={sealed_open} buyable={buyable} fields_verifiable={fv}/{NFIELD}")
    total_fields = len(js) * NFIELD
    comp = verif_fields / total_fields if total_fields else float('nan')
    unbuy_str = str(unbuy) if unverif_cand == 0 else "unverified"
    print(f"DAY_SUM {label} signal={days[i]} candidates={len(js)} entries=0 fields_verifiable={verif_fields}/{total_fields} completeness={comp:.4f} completeness_pct={comp*100:.4f} unbuyable_excluded={unbuy_str} sealed_open_n={sealed if unverif_cand==0 else 'unverified'} next_notrade_n={notrade if unverif_cand==0 else 'unverified'} unverified_candidates={unverif_cand}")
    return dict(day=days[i], cand=len(js), entries=0, vf=verif_fields, tf=total_fields,
                comp=comp, unbuy=(unbuy if unverif_cand == 0 else None), unverif=unverif_cand)

prev = day_check(T - 2, "prev")
today = day_check(T - 1, "today")

# ---- 逐值对照表(当日-前一日) ----
def dv(a, b):
    return "unverified" if (a is None or b is None) else str(a - b)
print(f"COMPARE entries today={today['entries']} prev={prev['entries']} delta={today['entries']-prev['entries']}")
print(f"COMPARE candidates today={today['cand']} prev={prev['cand']} delta={today['cand']-prev['cand']}")
print(f"COMPARE completeness_pct today={today['comp']*100:.4f} prev={prev['comp']*100:.4f} delta_pp={(today['comp']-prev['comp'])*100:.4f}")
print(f"COMPARE unbuyable_excluded today={'unverified' if today['unbuy'] is None else today['unbuy']} prev={prev['unbuy']} delta={dv(today['unbuy'], prev['unbuy'])}")
print(f"COMPARE unverified_candidates today={today['unverif']} prev={prev['unverif']} delta={today['unverif']-prev['unverif']}")
# 与4726对照: 12-07候选1(sz001234) 12-08候选3(sh603900/sz001234/sz002999)
print(f"COMPARE4726 prev_cand={prev['cand']} ref=1 today_cand={today['cand']} ref=3 match={int(prev['cand']==1 and today['cand']==3)}")
print("NOTE 无真实入账文件(核查范围见LEDGER_CHECK)入账0纸面0/30不编造; 当日次日超出cache轴买不进剔除数未核实HOLD不记0; 字段完整率=候选10字段可核实比例; 财报不亏/名称未核实")
print(f"SUMMARY today={today['day']} prev={prev['day']} entries_today=0 entries_prev=0 cand_today={today['cand']} cand_prev={prev['cand']} completeness_today_pct={today['comp']*100:.4f} completeness_prev_pct={prev['comp']*100:.4f} unbuyable_today=unverified unbuyable_prev={prev['unbuy']} paper=0/30 formal_pass=0 trial=0")
