#!/usr/bin/env python3
"""869 冷门关门首3日敞口衰减逐段构成(纸面,不下单,只描述不立新规则不扫参数).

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
    print(f'MANIFEST869 {f} sha256={h}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL869 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())} 12-10/12-11=未核实(面板止12-08)')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
COSTS = np.array([0.0025, 0.005, 0.01])
print(f'WINDOW869 S={days[S]} E={days[E]} trading_days={E-S+1} analysis_days={E-S}')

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
gate = above[S:E]
print(f'ANCHOR869 term_c0.250%={np.median(fin[:,0]):.4f} term_c0.500%={np.median(fin[:,1]):.4f} term_c1.000%={np.median(fin[:,2]):.4f} p10={np.percentile(fin[:,1],10):.4f} p90={np.percentile(fin[:,1],90):.4f} ntr_med={np.median(ntr):.0f} (864载3.1188/2.5349/1.6756,675笔)')
print(f'GATE869 analysis_days={E-S} open={int(gate.sum())} closed={int((~gate).sum())} closed_frac={(~gate).mean():.4f} share_closed_mean={share[:,~gate].mean():.4f} occ_closed_mean={occ[:,~gate].mean():.4f} (864载613/1430,0.2628,2.1204)')
# 关门段清单(分析日下标 i: t=S+i)
spells=[]; i=0
while i < len(gate):
    if not gate[i]:
        j=i
        while j+1 < len(gate) and not gate[j+1]: j+=1
        spells.append((i,j)); i=j+1
    else: i+=1
print(f'SPELLS869 n_closed_spells={len(spells)} total_closed_days={sum(b-a+1 for a,b in spells)} (864载78段/613日)')
# 逐k衰减 k=1..10,>10
kday=np.zeros(E-S,dtype=int); k=0
for i in range(E-S):
    k=k+1 if not gate[i] else 0; kday[i]=k
for kk in list(range(1,11))+[11]:
    m=(kday==kk) if kk<=10 else (kday>10)
    if m.sum():
        print(f'DECAYK869 k={kk if kk<=10 else ">10"} days={int(m.sum())} occ_mean={occ[:,m].mean():.4f} share_mean={share[:,m].mean():.4f} share_med={np.median(share[:,m]):.4f} frac_occ_ge1={float((occ[:,m]>=1).mean()):.4f} frac_eq8={float((occ[:,m]==8).mean()):.4f}')
for lo,hi in ((1,3),(4,6),(7,9),(10,10**9)):
    m=(kday>=lo)&(kday<=hi)
    print(f'DECAY869 k={lo}-{hi if hi<10**8 else "inf"} days={int(m.sum())} occ_mean={occ[:,m].mean():.4f} share_mean={share[:,m].mean():.4f} (864载首3日168日/5.2548/0.6510)')
# 收益对齐: 分析日i(t=S+i)当日对数收益=logr[:,i-1](i>=1); i=0无收益记0并标注
logr=np.diff(np.log(cur[:,:,1]),axis=1)  # 30x1430, logr[:,j]=S+j->S+j+1
ret=np.zeros((30,E-S)); ret[:,1:]=logr[:,:E-S-1]
# 校验: 门关收益日口径864为above[S+1:E+1]共614日; 本项逐段按分析日归属,差一日平移,总量并列
ret_gate=above[S+1:E+1]
print(f'NAV869 closed864口径 ret_days={int((~ret_gate).sum())} sum_logret_med={np.median(logr[:,~ret_gate].sum(1)):.4f} open_med={np.median(logr[:,ret_gate].sum(1)):.4f} (864载614日/-1.3047/+2.2320)')
print(f'NAV869 closed逐段口径(分析日) days={int((~gate).sum())} sum_logret_med={np.median(ret[:,~gate].sum(1)):.4f} open_med={np.median(ret[:,gate].sum(1)):.4f} total_med={np.median(ret.sum(1)):.4f}')
rows=[]
for idx,(a,b) in enumerate(spells,1):
    L=b-a+1; seg=slice(a,b+1); f3=slice(a,min(a+3,b+1)); rest=slice(min(a+3,b+1),b+1)
    contrib=np.median(ret[:,seg].sum(1)); c_f3=np.median(ret[:,f3].sum(1))
    c_rest=np.median(ret[:,rest].sum(1)) if b-a>=3 else 0.0
    neg=np.median(np.where(ret[:,seg]<0,ret[:,seg],0).sum(1))
    rows.append(dict(idx=idx,a=a,b=b,L=L,start=days[S+a],end=days[S+b],
        share_f3=float(share[:,f3].mean()),occ_f3=float(occ[:,f3].mean()),
        share_all=float(share[:,seg].mean()),share_k1=float(share[:,a].mean()),
        contrib=float(contrib),c_f3=float(c_f3),c_rest=float(c_rest),neg=float(neg)))
contrib=np.array([r['contrib'] for r in rows]); neg=np.array([r['neg'] for r in rows])
sf3=np.array([r['share_f3'] for r in rows]); Ls=np.array([r['L'] for r in rows],dtype=float)
print(f'DIST869 contrib_per_spell n={len(rows)} sum_of_medians={contrib.sum():.4f} mean={contrib.mean():.4f} med={np.median(contrib):.4f} p10={np.percentile(contrib,10):.4f} p25={np.percentile(contrib,25):.4f} p75={np.percentile(contrib,75):.4f} p90={np.percentile(contrib,90):.4f} min={contrib.min():.4f} max={contrib.max():.4f} frac_neg={float((contrib<0).mean()):.4f} frac_pos={float((contrib>0).mean()):.4f}')
print(f'DIST869 negpart_per_spell sum_of_medians={neg.sum():.4f} med={np.median(neg):.4f} p10={np.percentile(neg,10):.4f} min={neg.min():.4f}')
srt=np.sort(contrib)  # 最负在前
for topn in (1,3,5,10,20):
    print(f'CONC869 worst{topn}_spells contrib_sum={srt[:topn].sum():.4f} share_of_all_spell_sum={srt[:topn].sum()/contrib.sum():.4f} share_of_neg_spells_sum={srt[:topn].sum()/contrib[contrib<0].sum():.4f}')
print(f'CONC869 neg_spells n={int((contrib<0).sum())} sum={contrib[contrib<0].sum():.4f} pos_spells n={int((contrib>0).sum())} sum={contrib[contrib>0].sum():.4f}')
# 首3日 vs 其余
cf3=np.array([r['c_f3'] for r in rows]); crest=np.array([r['c_rest'] for r in rows])
print(f'FIRST3_869 sum_of_medians_f3={cf3.sum():.4f} rest={crest.sum():.4f} f3_share_of_total={cf3.sum()/contrib.sum():.4f} spells_len_le3={int((Ls<=3).sum())} their_contrib_sum={contrib[Ls<=3].sum():.4f} spells_len_ge4={int((Ls>=4).sum())} f3_in_ge4={cf3[Ls>=4].sum():.4f} rest_in_ge4={crest[Ls>=4].sum():.4f}')
print(f'FIRST3_869 share_f3_dist mean={sf3.mean():.4f} med={np.median(sf3):.4f} p10={np.percentile(sf3,10):.4f} p90={np.percentile(sf3,90):.4f} min={sf3.min():.4f} max={sf3.max():.4f} frac_ge0.5={float((sf3>=0.5).mean()):.4f} frac_eq0={float((sf3==0).mean()):.4f}')
# 按段长桶
for lo,hi,lab in ((1,1,'1'),(2,2,'2'),(3,5,'3-5'),(6,9,'6-9'),(10,10**9,'>=10')):
    m=(Ls>=lo)&(Ls<=hi)
    if m.sum():
        print(f'BUCKET869 len={lab} n_spells={int(m.sum())} days={int(Ls[m].sum())} share_f3_mean={sf3[m].mean():.4f} contrib_sum={contrib[m].sum():.4f} contrib_per_spell_mean={contrib[m].mean():.4f} contrib_per_day={contrib[m].sum()/Ls[m].sum():.4f} frac_neg={float((contrib[m]<0).mean()):.4f}')
# 按年(段起始年)
for y in range(2021,2027):
    m=np.array([r['start'][:4]==str(y) for r in rows])
    if m.sum():
        print(f'YEAR869 start_year={y} n_spells={int(m.sum())} days={int(Ls[m].sum())} share_f3_mean={sf3[m].mean():.4f} contrib_sum={contrib[m].sum():.4f}')
# 相关(描述): 首3敞口/段长 vs 贡献
print(f'CORR869 pearson share_f3_vs_contrib={np.corrcoef(sf3,contrib)[0,1]:.4f} len_vs_contrib={np.corrcoef(Ls,contrib)[0,1]:.4f} share_f3_vs_contrib_per_day={np.corrcoef(sf3,contrib/Ls)[0,1]:.4f}')
# 最差10段明细
order=np.argsort(contrib)
for rank,ii in enumerate(order[:10],1):
    r=rows[ii]
    print(f'WORST869 rank={rank} spell={r["idx"]} {r["start"]}..{r["end"]} len={r["L"]} share_k1={r["share_k1"]:.4f} share_f3={r["share_f3"]:.4f} occ_f3={r["occ_f3"]:.4f} share_all={r["share_all"]:.4f} contrib_med={r["contrib"]:.4f} c_f3={r["c_f3"]:.4f} c_rest={r["c_rest"]:.4f} neg_med={r["neg"]:.4f}')
for rank,ii in enumerate(order[-3:][::-1],1):
    r=rows[ii]
    print(f'BEST869 rank={rank} spell={r["idx"]} {r["start"]}..{r["end"]} len={r["L"]} share_f3={r["share_f3"]:.4f} contrib_med={r["contrib"]:.4f} c_f3={r["c_f3"]:.4f} c_rest={r["c_rest"]:.4f}')
# P2辅助:两段/逐年/回撤(中位曲线,864同口径)
dts=days[S:E+1]
i23=max(i for i,x in enumerate(dts) if x<='2023-12-29'); i24=min(i for i,x in enumerate(dts) if x>='2024-01-02')
yr={}
for y in range(2021,2027):
    idx=[i for i,x in enumerate(dts) if x[:4]==str(y)]
    yr[y]=round(float(med_curve[idx[-1]]/(med_curve[idx[0]-1] if idx[0]>0 else 1.0)-1),4)
mdd=float((med_curve/np.maximum.accumulate(med_curve)-1).min())
print(f'LINE869 mdd_medcurve={mdd:.4f} seg21-23={med_curve[i23]/med_curve[0]:.4f} seg24-26={med_curve[-1]/med_curve[i24-1]:.4f} yr_ret={yr}')
print('TRIALS869 零新参零参数搜索;纯描述统计,不立新规则;逐段贡献=逐seed段内对数收益和取中位,段间求和为中位之和(非中位总和,口径差如实标注)')
print('NOTE869 paper only;门above[t]同日收盘口径(348错位已知,62定稿lag1差未核实);收益按分析日归属(当日收益=logr[i-1]),与864收益日口径差一日平移;存量仓收盘后占比0.5%列;seed池化非独立;滑点未核实')
print('DONE869')
