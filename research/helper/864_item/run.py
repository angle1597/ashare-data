#!/usr/bin/env python3
"""864 冷门门开率与存量仓回撤构成(纸面,不下单,只描述不立新规则不扫参数).

对象:62版冷门D+门lag1,引擎逐字沿用858 cold_curves(候选mask[t-1]、
门above[t]同日收盘口径348错位已知、8槽持10日、入场t收盘、离场日扣
往返成本、30 seeds日中位曲线;终值锚2.5349/675笔/门开率0.5713/
最深回撤段2024-04-03->2024-08-23深度-0.1956门开率0.2784).
本项只加记账:逐seed逐日记录收盘后占用槽数、占用槽市值占净值比
(0.5%成本列)、存量仓剩余持有期(exd-t,顺延未出记<=0)、当日新开/离场笔数;
净值日对数收益按当日门状态 above[t] 分组求和(全窗+最深回撤段峰->谷).
分析日t=S..E-1(1430日,与858 DENSITY gate_open_frac口径一致);
净值收益日t=S+1..E共1430个,按above[t]分类.面板cache_full5_v2+
bs_aligned_v2(止2026-12-08).试次=0(零新参零搜索,纯描述).
"""
import os, warnings, hashlib
warnings.filterwarnings('ignore')
import numpy as np
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for f in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    h = hashlib.sha256(open(f'{BASE}/{f}', 'rb').read()).hexdigest()
    print(f'MANIFEST864 {f} sha256={h}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL864 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())} 12-10/12-11=未核实(面板止12-08)')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
COSTS = np.array([0.0025, 0.005, 0.01])
print(f'WINDOW864 S={days[S]} E={days[E]} trading_days={E-S+1} analysis_days={E-S}')

# ---- 公共特征(858逐字) ----
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0., R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2); off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(off60) <= 0.2) & (pct(amt20) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
ma20 = np.full(T, np.nan); _cs = np.cumsum(lvl)
ma20[19:] = (_cs[19:] - np.concatenate([[0], _cs[:-20]]))/20
above = lvl > ma20

# ---- 冷门62引擎(858逐字)+存量仓记账 ----
def cold_track(nsim=30):
    cands = {}
    for t in range(S, E):
        if above[t]:
            idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
            if len(idx): cands[t] = idx
    fin = np.zeros((nsim, 3)); curves = []; ntrs = []
    occ = np.zeros((nsim, E-S)); share = np.zeros((nsim, E-S))
    nent = np.zeros((nsim, E-S)); nexit = np.zeros((nsim, E-S))
    rem_closed = []; rem_open = []          # 槽-日剩余持有期(exd-t)
    remday_closed = []; remday_open = []    # 日均剩余(有仓日)
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, 3), 1/8); hold = [-1]*8
        ent = [0]*8; exd = [0]*8; eq = np.zeros((E-S+1, 3)); ntr = 0
        for t in range(S, E+1):
            nx = 0
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == E):
                    cap[j] *= (P[t, i]/P[ent[j], i]-COSTS); hold[j] = -1; ntr += 1; nx += 1
            ne = 0
            if t < E and t in cands:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    cl = [i for i in cands[t] if i not in set(h for h in hold if h >= 0)]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10; ne += 1
            v = cap.copy()
            for j in range(8):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-S] = v.sum(0)
            if t < E:
                held = [j for j in range(8) if hold[j] >= 0]
                occ[k, t-S] = len(held)
                share[k, t-S] = float(v[held, 1].sum()/eq[t-S, 1]) if held else 0.0
                nent[k, t-S] = ne; nexit[k, t-S] = nx
                rems = [exd[j]-t for j in held]
                (rem_open if above[t] else rem_closed).extend(rems)
                if rems:
                    (remday_open if above[t] else remday_closed).append(float(np.mean(rems)))
        fin[k] = eq[-1]; curves.append(eq); ntrs.append(ntr)
    return fin, np.array(curves), ntrs, occ, share, nent, nexit, rem_closed, rem_open, remday_closed, remday_open

fin, cur, ntr, occ, share, nent, nexit, rem_c, rem_o, remday_c, remday_o = cold_track()
med_curve = np.median(cur[:, :, 1], axis=0)
gate = above[S:E]                      # 分析日门状态(1430)
n_open, n_closed = int(gate.sum()), int((~gate).sum())
print(f'ANCHOR864 term_c0.250%={np.median(fin[:,0]):.4f} term_c0.500%={np.median(fin[:,1]):.4f} '
      f'term_c1.000%={np.median(fin[:,2]):.4f} p10_c0.500%={np.percentile(fin[:,1],10):.4f} '
      f'p90_c0.500%={np.percentile(fin[:,1],90):.4f} ntr_med={np.median(ntr):.0f} (858载3.1188/2.5349/1.6756,675笔)')
print(f'GATE864 analysis_days={E-S} open={n_open} closed={n_closed} open_frac={gate.mean():.4f} closed_frac={1-gate.mean():.4f} (858载0.5713)')
# 门关/开连续段
def spells(flag):
    out = []; i = 0
    while i < len(flag):
        if flag[i]:
            j = i
            while j+1 < len(flag) and flag[j+1]: j += 1
            out.append(j-i+1); i = j+1
        else: i += 1
    return np.array(out, dtype=float)
sp_c, sp_o = spells(~gate), spells(gate)
for nm, sp in (('closed', sp_c), ('open', sp_o)):
    print(f'SPELL864 {nm} n_spells={len(sp)} len_mean={sp.mean():.2f} len_med={np.median(sp):.0f} '
          f'len_p90={np.percentile(sp,90):.0f} len_max={sp.max():.0f} spells_ge10={int((sp>=10).sum())} days_in_ge10={int(sp[sp>=10].sum())}')
# 存量仓:seed-日池化 + 逐seed均值中位
for nm, m in (('closed', ~gate), ('open', gate)):
    o, sh = occ[:, m], share[:, m]
    print(f'STOCK864 {nm} seed_days={o.size} occ_slots_mean={o.mean():.4f} occ_slots_med={np.median(o):.0f} '
          f'seedmean_occ_med={np.median(o.mean(1)):.4f} share_mean={sh.mean():.4f} share_med={np.median(sh):.4f} '
          f'seedmean_share_med={np.median(sh.mean(1)):.4f} cash_mean={1-sh.mean():.4f} '
          f'frac_days_occ_ge1={float((o>=1).mean()):.4f} frac_ge4={float((o>=4).mean()):.4f} frac_eq8={float((o==8).mean()):.4f} '
          f'frac_eq0={float((o==0).mean()):.4f}')
    print(f'FLOW864 {nm} entries_per_day={nent[:,m].mean():.4f} exits_per_day={nexit[:,m].mean():.4f} '
          f'exits_total_medseed={np.median(nexit[:,m].sum(1)):.0f}')
for nm, rem, remday in (('closed', rem_c, remday_c), ('open', rem_o, remday_o)):
    r = np.array(rem, dtype=float)
    hist = {int(v): round(float((r == v).mean()), 4) for v in range(0, 11)}
    print(f'REMAIN864 {nm} slot_days={len(r)} mean={r.mean():.4f} med={np.median(r):.0f} p10={np.percentile(r,10):.0f} '
          f'p90={np.percentile(r,90):.0f} frac_le3={float((r<=3).mean()):.4f} frac_ge8={float((r>=8).mean()):.4f} '
          f'frac_le0_overdue={float((r<=0).mean()):.4f} daymean_remain_mean={np.mean(remday):.4f} hist0_10={hist}')

# 门关后第k日存量仓衰减(描述:k=连续关门天数,1=关门首日)
kday = np.zeros(E-S, dtype=int); k = 0
for i in range(E-S):
    k = k+1 if not gate[i] else 0; kday[i] = k
for lo, hi in ((1,3),(4,6),(7,9),(10,10**9)):
    m = (kday >= lo) & (kday <= hi)
    if m.sum():
        print(f'DECAY864 closed_k={lo}-{hi if hi<10**8 else "inf"} days={int(m.sum())} '
              f'occ_slots_mean={occ[:,m].mean():.4f} share_mean={share[:,m].mean():.4f} '
              f'frac_occ_ge1={float((occ[:,m]>=1).mean()):.4f}')

# 净值日对数收益按门分组(逐seed求和后取中位;收益日t=S+1..E按above[t])
ret_gate = above[S+1:E+1]
logr = np.diff(np.log(cur[:, :, 1]), axis=1)          # 30 x 1430
for nm, m in (('closed', ~ret_gate), ('open', ret_gate)):
    s = logr[:, m].sum(1); neg = np.where(logr[:, m] < 0, logr[:, m], 0).sum(1)
    pos = np.where(logr[:, m] > 0, logr[:, m], 0).sum(1)
    print(f'NAV864 {nm} ret_days={int(m.sum())} sum_logret_med={np.median(s):.4f} mean_daily_bps_med={np.median(s/m.sum())*1e4:.2f} '
          f'neg_logret_med={np.median(neg):.4f} pos_logret_med={np.median(pos):.4f} '
          f'frac_neg_days_med={np.median((logr[:,m]<0).mean(1)):.4f}')
tot = logr.sum(1); neg_tot = np.where(logr < 0, logr, 0).sum(1)
neg_c = np.where(logr[:, ~ret_gate] < 0, logr[:, ~ret_gate], 0).sum(1)
print(f'NAV864 total sum_logret_med={np.median(tot):.4f} closed_share_of_neg_med={np.median(neg_c/neg_tot):.4f} '
      f'closed_day_share={(~ret_gate).mean():.4f}')
# 最深回撤段(中位曲线,858同定义)峰->谷分解
def episodes(curve):
    eps = []; peak_i = 0; peak_v = curve[0]; trough_i = 0; trough_v = curve[0]
    for t in range(1, len(curve)):
        if curve[t] >= peak_v:
            if trough_v < peak_v: eps.append((peak_i, trough_i, t, trough_v/peak_v-1))
            peak_i, peak_v, trough_i, trough_v = t, curve[t], t, curve[t]
        elif curve[t] < trough_v:
            trough_i, trough_v = t, curve[t]
    if trough_v < peak_v: eps.append((peak_i, trough_i, None, trough_v/peak_v-1))
    return sorted(eps, key=lambda z: z[3])
eps = episodes(med_curve)
print(f'EPS864 n_episodes={len(eps)} depths_top3={[round(float(e[3]),4) for e in eps[:3]]} (858载45段,-0.1956/-0.1566/-0.1229)')
for rank, (pk, tr, rec, depth) in enumerate(eps[:3], 1):
    a, b_ = S+pk, S+tr
    seg_gate = above[a+1:b_+1]                       # 峰后至谷的收益日门状态
    seg_logr = logr[:, pk:tr]                        # 与收益日一一对应
    sc = seg_logr[:, ~seg_gate].sum(1); so = seg_logr[:, seg_gate].sum(1)
    occ_seg_c = occ[:, pk:tr][:, ~above[a:b_]] if (~above[a:b_]).any() else np.zeros((30,1))
    sh_seg_c = share[:, pk:tr][:, ~above[a:b_]] if (~above[a:b_]).any() else np.zeros((30,1))
    print(f'EP864 rank={rank} peak={days[a]} trough={days[b_]} depth_medcurve={depth:.4f} peak_to_trough_days={tr-pk} '
          f'gate_open_frac_ep_incl={above[a:b_+1].mean():.4f} ret_days_closed={int((~seg_gate).sum())} ret_days_open={int(seg_gate.sum())} '
          f'sum_logret_closed_med={np.median(sc):.4f} sum_logret_open_med={np.median(so):.4f} '
          f'closed_occ_slots_mean={occ_seg_c.mean():.4f} closed_share_mean={sh_seg_c.mean():.4f}')
# 两段/逐年/周t(中位曲线,858同口径,供P2表)
dts = days[S:E+1]
i23 = max(i for i, x in enumerate(dts) if x <= '2023-12-29')
i24 = min(i for i, x in enumerate(dts) if x >= '2024-01-02')
yr = {}
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(dts) if x[:4] == str(y)]
    yr[y] = round(float(med_curve[idx[-1]]/(med_curve[idx[0]-1] if idx[0] > 0 else 1.0)-1), 4)
mdd = float((med_curve/np.maximum.accumulate(med_curve)-1).min())
print(f'LINE864 mdd_medcurve_c0.500%={mdd:.4f} seg21-23={med_curve[i23]/med_curve[0]:.4f} seg24-26={med_curve[-1]/med_curve[i24-1]:.4f} yr_ret={yr}')
print('TRIALS864 零新参零参数搜索;纯描述统计,不立新规则')
print('NOTE864 paper only;门above[t]同日收盘口径(348错位已知,62定稿lag1执行口径与引擎差未核实);'
      '存量仓为收盘后占用槽市值占比(0.5%列),剩余持有期为计划exd-t未计顺延实际;seed-日池化非独立样本;滑点未核实')
print('DONE864')
