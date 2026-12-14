#!/usr/bin/env python3
"""3059 纸面候选干跑近30日回放 (paper only, 不下单).
复用3055 run.py引擎与数据延伸段 verbatim 至 mask: cache_full5_v2.npz +
bs_aligned_v2.npz 至2026-12-08, gap_sina.csv + gap_20261214.csv 延伸至
2026-12-14; isST延伸段(2026-12-09起)为2026-12-08 carry-forward代理, 未核实.
定义(版本D lag1, 冻结, 同3055/3037): 主板前缀600/601/603/605/000/001/002/003,
上市>=120日, 价>=3, 非ST(isST<0.5), 近60日无|单日收益|>25%, 有成交,
r20/off60有限, amt20>0; 候选=r20分位>0.6 & amt20分位<=0.2 & off60分位<=0.2
(合格池截面(rank+0.5)/n, 合格<300日跳过).
回放: 最近30个次日可观测的信号日(次日<=2026-12-14), 逐日候选数/
次日可买率/封涨停率; 最新日2026-12-14次日未到, 单列pending不计入率.
次日可买 = elig[t+1] 且非封涨停 luS[t+1]; luS口径同3037/3051引擎:
traded & R>=0.095 & Cf>=Hf*0.999. 不可买分拆: 封涨停(luS) /
不合格且非封涨停(~elig & ~luS, 含无成交). 本项只回放可执行性,
不下单、不做收益判定. formal_pass=0.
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
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999)  # 封涨停, 同3037/3051引擎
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

# sanity: 与3055 output.txt 对齐 (近10日序列 + 最新日候选)
cn10=[int(mask[tt].sum()) for tt in range(T-10,T)]
assert cn10==[5,2,3,0,1,3,0,1,2,2], cn10
assert [syms[i] for i in np.where(mask[T-1])[0]]==['sh603380','sz001234']
print(f"CHECK vs3055 last10_cand={cn10} latest={days[T-1]} cand={[syms[i] for i in np.where(mask[T-1])[0]]} OK")

# 回放: 最近30个次日可观测信号日 t=T-31..T-2, 次日 t+1<=T-1
sig=list(range(T-31,T-1))
assert len(sig)==30 and sig[-1]+1==T-1
print(f"\nREPLAY signal_days={days[sig[0]]}..{days[sig[-1]]} n_days=30 next_days={days[sig[0]+1]}..{days[T-1]}")
print("DEF buyable_next = elig[t+1] & ~luS[t+1]; sealed_next = luS[t+1] (traded&R>=0.095&Cf>=Hf*0.999); "
      "inelig_nonsealed = ~elig[t+1] & ~luS[t+1]; notrade_next subset of inelig")
print("DAY signal next elig cand buyable sealed inelig_nonsealed notrade buyable_rate sealed_rate codes_status(B=buyable,S=sealed,I=inelig)")
rows=[]
for t in sig:
    cand=np.where(mask[t])[0]; n=len(cand)
    sealed=np.array([bool(luS[t+1,i]) for i in cand])
    buy=np.array([bool(elig[t+1,i] and not luS[t+1,i]) for i in cand])
    inel=np.array([bool((not elig[t+1,i]) and not luS[t+1,i]) for i in cand])
    notrade=np.array([bool(not traded[t+1,i]) for i in cand])
    assert buy.sum()+sealed.sum()+inel.sum()==n
    codes=",".join(f"{syms[i]}:{'B' if b else 'S' if s else 'I'}"
                   for i,b,s in zip(cand,buy,sealed)) or "-"
    br=f"{buy.mean():.4f}" if n else "NA"
    sr=f"{sealed.mean():.4f}" if n else "NA"
    proxy=" (isST代理未核实)" if days[t]>='2026-12-09' or days[t+1]>='2026-12-09' else ""
    print(f"DAY {days[t]} {days[t+1]} elig={int(elig[t].sum())} cand={n} buyable={int(buy.sum())} "
          f"sealed={int(sealed.sum())} inelig_nonsealed={int(inel.sum())} notrade={int(notrade.sum())} "
          f"buyable_rate={br} sealed_rate={sr} {codes}{proxy}")
    rows.append((t,n,int(buy.sum()),int(sealed.sum()),int(inel.sum()),int(notrade.sum())))

def agg(label,sel):
    r=[x for x in rows if sel(x[0])]
    n=sum(x[1] for x in r); b=sum(x[2] for x in r); s=sum(x[3] for x in r)
    i_=sum(x[4] for x in r); nt=sum(x[5] for x in r)
    cn=[x[1] for x in r]
    print(f"AGG {label} days={len(r)} cand_total={n} cand_mean={np.mean(cn):.4f} cand_median={np.median(cn):.1f} "
          f"cand_min={min(cn)} cand_max={max(cn)} zero_days={sum(c==0 for c in cn)}/{len(r)} "
          f"buyable={b} buyable_rate={b/n if n else float('nan'):.4f} sealed={s} sealed_rate={s/n if n else float('nan'):.4f} "
          f"inelig_nonsealed={i_} inelig_rate={i_/n if n else float('nan'):.4f} notrade={nt} "
          f"elig_mean={np.mean([elig[x[0]].sum() for x in r]):.1f}")
    return n,b,s,i_,nt,cn

print()
n,b,s,i_,nt,cn=agg("ALL30",lambda t: True)
agg("next<=2026-12-08_isST真值段",lambda t: days[t+1]<='2026-12-08')
agg("next>=2026-12-09_isST代理未核实段",lambda t: days[t+1]>='2026-12-09')
print(f"CAND_SEQ {cn}")
# 候选>8日 (8槽截断相关, 只描述)
print(f"DAYS cand>8: {[(days[t],c) for t,c,_,_,_,_ in rows if c>8]} cand==8: {[(days[t],c) for t,c,_,_,_,_ in rows if c==8]}")
# 最新日 pending
t=T-1; cand=np.where(mask[t])[0]
print(f"PENDING signal={days[t]} elig={int(elig[t].sum())} cand={len(cand)} codes={[syms[i] for i in cand]} "
      f"next_day未到 buyable/sealed=NA (isST代理未核实, 不计入30日率)")
from collections import Counter
allc=[syms[i] for t in sig for i in np.where(mask[t])[0]]
print(f"UNIQUE cand_days={len(allc)} unique_codes={len(set(allc))} repeat_top={Counter(allc).most_common(3)}")
for t in sig:
    for i in np.where(mask[t])[0]:
        if luS[t+1,i]:
            print(f"SEALED_DETAIL signal={days[t]} next={days[t+1]} code={syms[i]} R_next={R[t+1,i]:+.4f} close_next={Cf[t+1,i]:.2f} high_next={Hf[t+1,i]:.2f}")
print("TRIALS configs=1 frozen definition (D lag1, 同3055) replay only; no threshold scan, no return claim")
print("formal_pass=0")
