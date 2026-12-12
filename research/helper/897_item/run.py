#!/usr/bin/env python3
"""897 892恐慌簇与冷门存量仓敞口对齐(纸面,只描述不立规则,trials=0).

对象:892的9个极端跌停日(>=100家,8/9在长度>=2恐慌簇内)当日冷门62版
存量仓敞口与剩余持有期构成.引擎逐字沿用869/864/858 cold_curves
(候选mask[t-1]、门above[t]同日收盘口径348错位已知、8槽持10日、
入场t收盘、离场日扣往返成本、30 seeds;锚终值2.5349/675笔/门关613).
记账沿869:share=收盘后占用槽市值/净值(0.5%成本列),occ=占用槽数;
另记每seed-日剩余持有期直方图(exd-t,桶<=0/1..10,计数与市值权重).
极端日敞口并列前一交易日收盘(承接当日涨跌的敞口)与当日收盘两口径.
极端日清单/跌停家数/簇位抄892 output(常量EXTREME,段号/段长/段内位
与本引擎关门段清单断言对账).零新参零搜索.
"""
import os, warnings, hashlib
warnings.filterwarnings('ignore')
import numpy as np
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for f in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    h = hashlib.sha256(open(f'{BASE}/{f}', 'rb').read()).hexdigest()
    print(f'MANIFEST897 {f} sha256={h}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL897 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
COSTS = np.array([0.0025, 0.005, 0.01])
print(f'WINDOW897 S={days[S]} E={days[E]} trading_days={E-S+1} analysis_days={E-S}')

# ---- 公共特征(869/858逐字) ----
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

# 892极端日常量:(日期,跌停家数,段号,段长,段内位,恐慌簇内位,簇长)
EXTREME = [
    ('2022-04-25', 720, 14, 22, 12, 3, 4),
    ('2022-04-26', 218, 14, 22, 13, 4, 4),
    ('2024-04-15', 258, 43, 13, 4, 1, 2),
    ('2024-04-16', 724, 43, 13, 5, 2, 2),
    ('2025-04-07', 2342, 58, 17, 7, 1, 2),
    ('2025-04-08', 130, 58, 17, 8, 2, 2),
    ('2026-07-13', 183, 75, 51, 38, 1, 1),
    ('2026-07-17', 209, 75, 51, 42, 1, 2),
    ('2026-07-20', 251, 75, 51, 43, 2, 2),
]
# 剩余持有期桶:0=<=0(到期未出:封跌停/停牌顺延),1..10=exd-t
NB = 11
def bucket(rem): return 0 if rem <= 0 else min(rem, 10)

# ---- 冷门62引擎(869逐字)+逐日剩余持有期记账 ----
def cold_track(nsim=30):
    cands = {}
    for t in range(S, E):
        if above[t]:
            idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
            if len(idx): cands[t] = idx
    fin = np.zeros((nsim, 3)); curves = []; ntrs = []
    occ = np.zeros((nsim, E-S)); share = np.zeros((nsim, E-S))
    nent = np.zeros((nsim, E-S)); nexit = np.zeros((nsim, E-S))
    remcnt = np.zeros((nsim, E-S, NB)); remw = np.zeros((nsim, E-S, NB))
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
                for j in held:
                    bk = bucket(exd[j]-t)
                    remcnt[k, t-S, bk] += 1
                    remw[k, t-S, bk] += v[j, 1]/eq[t-S, 1]
        fin[k] = eq[-1]; curves.append(eq); ntrs.append(ntr)
    return fin, np.array(curves), ntrs, occ, share, nent, nexit, remcnt, remw

fin, cur, ntr, occ, share, nent, nexit, remcnt, remw = cold_track()
med_curve = np.median(cur[:, :, 1], axis=0)
gate = above[S:E]
print(f'ANCHOR897 term_c0.250%={np.median(fin[:,0]):.4f} term_c0.500%={np.median(fin[:,1]):.4f} term_c1.000%={np.median(fin[:,2]):.4f} p10={np.percentile(fin[:,1],10):.4f} p90={np.percentile(fin[:,1],90):.4f} ntr_med={np.median(ntr):.0f} (869载3.1188/2.5349/1.6756,675笔)')
print(f'GATE897 analysis_days={E-S} open={int(gate.sum())} closed={int((~gate).sum())} share_closed_mean={share[:,~gate].mean():.4f} occ_closed_mean={occ[:,~gate].mean():.4f} share_open_mean={share[:,gate].mean():.4f} (869载613/1430,0.2628,2.1204)')
# 关门段清单与892对账
spells = []; i = 0
while i < len(gate):
    if not gate[i]:
        j = i
        while j+1 < len(gate) and not gate[j+1]: j += 1
        spells.append((i, j)); i = j+1
    else: i += 1
print(f'SPELLS897 n_closed_spells={len(spells)} total_closed_days={sum(b-a+1 for a,b in spells)} (869载78段/613日)')
logr = np.diff(np.log(cur[:, :, 1]), axis=1)  # logr[:,j]=S+j -> S+j+1

def rem_summary(cnt, w):
    """cnt/w: (...,NB) 池化. 返回总槽数与桶构成串."""
    c = cnt.reshape(-1, NB).sum(0); ww = w.reshape(-1, NB).sum(0)
    tot = c.sum()
    if tot == 0: return 0, 'none', 0.0
    parts = []
    for bk in range(NB):
        if c[bk] > 0:
            lab = '<=0' if bk == 0 else str(bk)
            parts.append(f'{lab}:{c[bk]:.0f}({c[bk]/tot:.4f},w{ww[bk]/ww.sum():.4f})')
    # 计数加权平均剩余(<=0按0计,下限口径)
    mean_rem = float((c[1:]*np.arange(1, NB)).sum()/tot)
    return int(tot), ' '.join(parts), mean_rem

rows = []
for (dt, dn, spell, slen, pos, runpos, runlen) in EXTREME:
    t = didx[dt]; ii = t - S
    a, bnd = spells[spell-1]
    ok = (bnd-a+1 == slen) and (ii-a+1 == pos) and (not gate[ii])
    assert ok, (dt, spell, days[S+a], days[S+bnd], ii-a+1)
    sp, sc = share[:, ii-1], share[:, ii]      # 前收/当日收盘敞口
    op, oc = occ[:, ii-1], occ[:, ii]
    tot_p, rem_p, mr_p = rem_summary(remcnt[:, ii-1], remw[:, ii-1])
    tot_c, rem_c, mr_c = rem_summary(remcnt[:, ii], remw[:, ii])
    lr = logr[:, ii-1]                          # 前收->当日收盘对数收益
    rows.append(dict(dt=dt, dn=dn, spell=spell, pos=pos, slen=slen,
                     runpos=runpos, runlen=runlen, ii=ii))
    print(f'EVENT897 date={dt} dn892={dn} spell={spell} pos={pos}/{slen} panic_run={runpos}/{runlen} gate_closed=True spell_match892=PASS')
    print(f'EXPO897 date={dt} share_prevclose_mean={sp.mean():.4f} med={np.median(sp):.4f} p10={np.percentile(sp,10):.4f} p90={np.percentile(sp,90):.4f} frac_zero={float((sp==0).mean()):.4f} occ_prev_mean={op.mean():.4f} frac_occ8={float((op==8).mean()):.4f}')
    print(f'EXPO897 date={dt} share_close_mean={sc.mean():.4f} med={np.median(sc):.4f} frac_zero={float((sc==0).mean()):.4f} occ_close_mean={oc.mean():.4f} exits_mean={nexit[:,ii].mean():.4f} entries_mean={nent[:,ii].mean():.4f} logret_day_med={np.median(lr):.4f} logret_day_mean={lr.mean():.4f}')
    print(f'REM897 date={dt} at_prevclose slots_seedpool={tot_p} mean_rem_floor0={mr_p:.4f} buckets[{rem_p}]')
    print(f'REM897 date={dt} at_close slots_seedpool={tot_c} mean_rem_floor0={mr_c:.4f} buckets[{rem_c}]')

def pool(idxs, lab):
    """idxs: 分析日下标列表; seed-日池化."""
    sp = share[:, [i-1 for i in idxs]]; sc = share[:, idxs]
    op = occ[:, [i-1 for i in idxs]]; oc = occ[:, idxs]
    lr = logr[:, [i-1 for i in idxs]]
    tot_p, rem_p, mr_p = rem_summary(remcnt[:, [i-1 for i in idxs]], remw[:, [i-1 for i in idxs]])
    tot_c, rem_c, mr_c = rem_summary(remcnt[:, idxs], remw[:, idxs])
    print(f'POOL897 {lab} days={len(idxs)} seed_days={sp.size} share_prev_mean={sp.mean():.4f} med={np.median(sp):.4f} p90={np.percentile(sp,90):.4f} frac_zero_prev={float((sp==0).mean()):.4f} occ_prev_mean={op.mean():.4f} share_close_mean={sc.mean():.4f} frac_zero_close={float((sc==0).mean()):.4f} occ_close_mean={oc.mean():.4f} logret_day_med={np.median(lr):.4f} mean={lr.mean():.4f}')
    print(f'POOLREM897 {lab} at_prevclose slots={tot_p} mean_rem_floor0={mr_p:.4f} buckets[{rem_p}]')
    print(f'POOLREM897 {lab} at_close slots={tot_c} mean_rem_floor0={mr_c:.4f} buckets[{rem_c}]')
    return sp, sc

all_ii = [r['ii'] for r in rows]
cluster_ii = [r['ii'] for r in rows if r['runlen'] >= 2]
iso_ii = [r['ii'] for r in rows if r['runlen'] == 1]
pool(all_ii, 'extreme9')
pool(cluster_ii, 'cluster8_run_ge2')
pool(iso_ii, 'isolated1_2026-07-13')
for spell in (14, 43, 58, 75):
    pool([r['ii'] for r in rows if r['spell'] == spell], f'spell{spell}')
# 对照描述(非检验):全部关门日/关门首3日/关门k>=10日,同为当日收盘share口径;
# 极端日prev口径另与"关门日的前收share"(即前一日收盘)对照
kday = np.zeros(E-S, dtype=int); k = 0
for i in range(E-S):
    k = k+1 if not gate[i] else 0; kday[i] = k
for lab, m in (('closed_all', ~gate), ('closed_k1-3', (kday >= 1) & (kday <= 3)),
               ('closed_k4-9', (kday >= 4) & (kday <= 9)), ('closed_k_ge10', kday >= 10),
               ('open_all', gate)):
    print(f'BENCH897 {lab} days={int(m.sum())} share_close_mean={share[:,m].mean():.4f} med={np.median(share[:,m]):.4f} frac_zero={float((share[:,m]==0).mean()):.4f} occ_mean={occ[:,m].mean():.4f}')
mprev = np.zeros(E-S, dtype=bool); mprev[1:] = ~gate[1:]  # 关门日(下标>=1),取其前收
idx_prev = np.where(mprev)[0]
print(f'BENCH897 closed_prevclose days={len(idx_prev)} share_prev_mean={share[:,idx_prev-1].mean():.4f} med={np.median(share[:,idx_prev-1]):.4f} frac_zero={float((share[:,idx_prev-1]==0).mean()):.4f} occ_prev_mean={occ[:,idx_prev-1].mean():.4f}')
# 极端日按k(=段内位)分组计数
for lab, cond in (('k_le3', lambda r: r['pos'] <= 3), ('k4-9', lambda r: 4 <= r['pos'] <= 9),
                  ('k_ge10', lambda r: r['pos'] >= 10)):
    sel = [r for r in rows if cond(r)]
    print(f'K897 {lab} n_extreme_days={len(sel)} dates={[r["dt"] for r in sel]}')
# P2辅助(869同口径)
dts = days[S:E+1]
i23 = max(i for i, x in enumerate(dts) if x <= '2023-12-29'); i24 = min(i for i, x in enumerate(dts) if x >= '2024-01-02')
yr = {}
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(dts) if x[:4] == str(y)]
    yr[y] = round(float(med_curve[idx[-1]]/(med_curve[idx[0]-1] if idx[0] > 0 else 1.0)-1), 4)
mdd = float((med_curve/np.maximum.accumulate(med_curve)-1).min())
print(f'LINE897 mdd_medcurve={mdd:.4f} seg21-23={med_curve[i23]/med_curve[0]:.4f} seg24-26={med_curve[-1]/med_curve[i24-1]:.4f} yr_ret={yr}')
print('TRIALS897 trials=0 零新参零参数搜索;纯描述统计,只描述不立规则;极端日清单/簇位抄892,敞口引擎沿869')
print('NOTE897 paper only;share=收盘后占用槽市值/净值(0.5%列),prevclose=前一交易日收盘口径(承接当日涨跌);剩余持有期=exd-t(<=0为到期封跌停/停牌顺延未出,均值按0计为下限);seed池化非独立;门above[t]同日收盘口径(348错位已知,lag1差未核实);滑点未核实;892跌停家数两源口径(872/878)本项未复算')
print('DONE897')
