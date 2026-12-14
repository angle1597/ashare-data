#!/usr/bin/env python3
"""3055 冷门池v2 每日纸面候选生成干跑 (paper only, 不下单).
复用3037 run.py引擎与数据延伸段: cache_full5_v2.npz + bs_aligned_v2.npz 至2026-12-08,
gap_sina.csv + gap_20261214.csv 延伸至2026-12-14; isST延伸段为2026-12-08 carry-forward代理, 未核实.
定义(版本D lag1, 冻结): 主板前缀600/601/603/605/000/001/002/003, 上市>=120日, 价>=3,
非ST(isST<0.5), 近60日无|单日收益|>25%(bad60窗口61含当日, 同3037), 有成交, r20/off60有限, amt20>0;
候选 = r20分位>0.6 & amt20分位<=0.2 & off60分位<=0.2 (合格池截面(rank+0.5)/n, 合格<300日跳过).
T日(最新交易日)收盘信号 -> 次日T+1收盘纸面买入清单(届时复核资格/有成交/非封涨停), 8槽等权口径,
候选>8时原策略随机抽8(干跑不抽, 全列); 持10个交易日收盘卖. 本项只生成清单, 不下单, 不做收益判定.
formal_pass=0 (干跑项; 策略门槛判定见3037, 未过).
"""
import numpy as np, csv

W='/home/hatch/workspace'
d=np.load(f'{W}/18w-work/data/cache_full5_v2.npz',allow_pickle=True)
bs=np.load(f'{W}/18w-work/bs_aligned_v2.npz',allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float).copy()
idx={s:i for i,s in enumerate(syms)}
ext={}
for fn in [f'{W}/data-3y/gap_sina.csv', f'{W}/data-3y/gap_20261214.csv']:
    with open(fn) as f:
        for r in csv.DictReader(f):
            if r['date']>'2026-12-08' and r['symbol'] in idx:
                ext.setdefault(r['date'],{})[r['symbol']]=r
ext_days=sorted(ext)
for ed in ext_days:
    rows=[np.full(len(syms),np.nan) for _ in range(5)]
    for s,r in ext[ed].items():
        i=idx[s]
        rows[0][i]=float(r['open']); rows[1][i]=float(r['close']); rows[2][i]=float(r['high'])
        rows[3][i]=float(r['low']); rows[4][i]=float(r['volume_shares'])/100.0
    O=np.vstack([O,rows[0]]); C=np.vstack([C,rows[1]]); H=np.vstack([H,rows[2]])
    L=np.vstack([L,rows[3]]); V=np.vstack([V,rows[4]])
    ISST=np.vstack([ISST,ISST[-1]])  # proxy carry-forward, unverified
    days.append(ed)
T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} ext_days={ext_days} ext_rows={[len(ext[e]) for e in ext_days]}")
print("NOTE isST extension(2026-12-09起)=carry-forward proxy UNVERIFIED 未核实; amt20=C*V口径同3037")

main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25
Hf=np.where(np.isfinite(H),H,Cf)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); P[t,ii]=(o+0.5)/len(ii)
    return P
p_r20,p_amt,p_off=pct(r20),pct(amt20),pct(off60)
mask=elig&(p_r20>0.6)&(p_amt<=0.2)&(p_off<=0.2)

t=T-1
print(f"\nLATEST signal_day={days[t]} (T日收盘信号, 次日T+1收盘纸面买入, 不下单)")
stages=[
 ("宇宙", np.ones(N,bool)),
 ("主板前缀", main),
 ("上市>=120日(累计有成交日)", nhist[t]>=120),
 ("价>=3", Cf[t]>=3),
 ("非ST代理(isST<0.5,延伸段未核实)", ISST[t]<0.5),
 ("近60无|单日收益|>25%", bad60[t]==0),
 ("当日有成交且r20/off60有限且amt20>0", traded[t]&np.isfinite(r20[t])&np.isfinite(off60[t])&(amt20[t]>0)),
]
cur=np.ones(N,bool)
for name,m in stages:
    cur=cur&m
    print(f"FUNNEL {name}: {int(cur.sum())}")
assert int(cur.sum())==int(elig[t].sum()), (int(cur.sum()),int(elig[t].sum()))
print(f"FUNNEL 合格池elig(与引擎一致): {int(elig[t].sum())}")
c1=elig[t]&(p_r20[t]>0.6); c2=elig[t]&(p_amt[t]<=0.2); c3=elig[t]&(p_off[t]<=0.2)
print(f"COND r20分位>0.6: {int(c1.sum())} | amt20分位<=0.2: {int(c2.sum())} | off60分位<=0.2: {int(c3.sum())}")
cand=np.where(mask[t])[0]
print(f"FUNNEL 三条件交集=候选: {len(cand)}")
print("\nCANDIDATES code close r20 r20_pct amt20_pct off60 off60_pct isST_proxy")
for i in cand:
    print(f"CAND {syms[i]} close={Cf[t,i]:.2f} r20={r20[t,i]:+.4f} r20_pct={p_r20[t,i]:.4f} "
          f"amt20_pct={p_amt[t,i]:.4f} off60={off60[t,i]:+.4f} off60_pct={p_off[t,i]:.4f} isST={ISST[t,i]:.0f}(代理未核实)")
print(f"\nPAPER_LIST 次日T+1收盘纸面买入候选数={len(cand)} (届时复核: 仍合格/有成交/非封涨停; 8槽等权, "
      f"候选>8原策略随机抽8, 干跑不抽不下单; 持10个交易日收盘卖, 封跌停/停牌顺延)")
print("\nLAST10 signal_day elig cand")
for tt in range(T-10,T):
    print(f"LAST10 {days[tt]} elig={int(elig[tt].sum())} cand={int(mask[tt].sum())}"
          + (" (isST代理未核实)" if days[tt]>='2026-12-09' else ""))
cn10=[int(mask[tt].sum()) for tt in range(T-10,T)]
print(f"LAST10 cand序列={cn10} 合计={sum(cn10)} 均值={np.mean(cn10):.2f} 零候选日={sum(c==0 for c in cn10)}/10")
print("TRIALS configs=1 frozen definition (D lag1) dry-run only; no threshold scan, no return claim")
print("formal_pass=0")
