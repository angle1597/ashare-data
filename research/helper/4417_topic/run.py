#!/usr/bin/env python3
"""4417 复权与分红处理核对. Local only, seed fixed.
Panel cache_full5_v2 (C, 粗复权) vs bs_aligned_v2 close_bs (raw-like) vs data-3y.
No readable adj-factor/dividend/preclose field: daily_bs.parquet has preclose/pctChg
in footer schema but no parquet engine locally -> 未核实.
"""
import numpy as np, os, collections, csv, hashlib
HOME=os.path.expanduser("~")
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as fh:
        for b in iter(lambda:fh.read(1<<20),b''): h.update(b)
    return h.hexdigest()[:16]
P_PANEL=f"{HOME}/workspace/18w-work/data/cache_full5_v2.npz"
P_BS=f"{HOME}/workspace/18w-work/bs_aligned_v2.npz"
P_RAW=f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
print("SHA panel",sha(P_PANEL),"bs",sha(P_BS))
z=np.load(P_PANEL); b=np.load(P_BS)
days=list(z['days']); syms=list(z['syms']); C=z['C'].astype(float); O=z['O'].astype(float)
V=z['V'].astype(float); cb=b['close_bs'].astype(float); isST=b['isST']
T,N=C.shape
print(f"PANEL {T}x{N} {days[0]}..{days[-1]} fields={list(z.files)} bs_fields={list(b.files)}")
print("FIELDS readable: panel OHLCV only; bs isST/amt/close_bs; NO adj_factor/dividend/送转/preclose readable")
print("daily_bs.parquet footer schema has preclose/pctChg but no pyarrow/fastparquet/duckdb locally -> 未核实")

f=C/cb
fin=np.isfinite(f)
print(f"f=C/close_bs finite_cells={int(fin.sum())} f==1(+-0.1%) frac={np.mean(np.abs(f[fin]-1)<0.001):.4f} "
      f"f quantiles={np.round(np.quantile(f[fin],[0,.01,.05,.5,.99,1]),4)}")
# per-stock f stats
rows=[]
for j in range(N):
    idx=np.where(np.isfinite(f[:,j]) & np.isfinite(C[:,j]) & (V[:,j]>0))[0]
    if len(idx)<10: continue
    fv=f[idx,j]; ratio=fv[1:]/fv[:-1]
    steps=np.where(ratio>1.001)[0]
    rows.append(dict(j=j,sym=syms[j],n=len(idx),fmin=float(fv.min()),flast=float(fv[-1]),
        nstep=len(steps),step_dates=[days[idx[i+1]] for i in steps],
        step_ratios=[float(ratio[i]) for i in steps],
        viol=int((ratio<0.999).sum()),idx=idx))
adj=[r for r in rows if r['fmin']<0.99]; plain=[r for r in rows if r['fmin']>=0.99]
allratios=np.array([x for r in adj for x in r['step_ratios']])
months=collections.Counter(d[5:7] for r in adj for d in r['step_dates'])
print(f"STOCKS with>=10 traded days={len(rows)} adjusted(fmin<0.99)={len(adj)} plain(f~1)={len(plain)}")
print(f"f_last==1 frac={np.mean([abs(r['flast']-1)<0.001 for r in rows]):.4f} monotonic_violations={sum(r['viol'] for r in rows)}")
print(f"STEPS total={len(allratios)} min={allratios.min():.4f} median={np.median(allratios):.4f} max={allratios.max():.4f} "
      f"small_steps_0.1-3%(cash-div-like)={int(((allratios>1.001)&(allratios<1.03)).sum())} "
      f"steps>20%={int((allratios>1.20).sum())} steps>50%={int((allratios>1.50).sum())}")
print("STEP months",sorted(months.items()))
for s in ['sh600000','sh601398','sh600519','sz000858']:
    r=[x for x in rows if x['sym']==s][0]
    print(f"KNOWN_DIV_PAYER {s} fmin={r['fmin']:.6f} nstep={r['nstep']} (cash div not adjusted if f==1)")
# tick granularity by year
for y in range(2020,2027):
    m=np.array([d.startswith(str(y)) for d in days]); c=C[m]; mm=np.isfinite(c)
    print(f"TICK {y} nontick_frac={np.mean(np.abs(c[mm]*100-np.round(c[mm]*100))>1e-6):.4f} cells={int(mm.sum())}")
# data-3y overlap ratio
import pandas as pd
raw=pd.read_csv(P_RAW,usecols=['date','symbol','close'])
piv=raw.pivot_table(index='date',columns='symbol',values='close')
cd=[d for d in days if d in piv.index]; cs=[s for s in syms if s in piv.columns]
di={d:i for i,d in enumerate(days)}; si={s:i for i,s in enumerate(syms)}
P=C[np.ix_([di[d] for d in cd],[si[s] for s in cs])]
Rr=piv.loc[cd,cs].to_numpy(float); ratio=P/Rr; mm=np.isfinite(ratio)
print(f"DATA3Y overlap {cd[0]}..{cd[-1]} cells={int(mm.sum())} ratio==1 frac={np.mean(np.abs(ratio[mm]-1)<1e-9):.6f} "
      f"(data-3y local segment = same series as panel, NOT independent raw)")
# return jumps / gaps, by f group
R=C[1:]/C[:-1]-1; G=O[1:]/C[:-1]-1
traded=np.isfinite(R)&(V[1:]>0)&(V[:-1]>0)
adj_mask=np.zeros(N,bool); adj_mask[[r['j'] for r in adj]]=True
for name,mask in [('ALL',np.ones(N,bool)),('ADJ',adj_mask),('PLAIN_f1',~adj_mask)]:
    m=traded&mask[None,:]
    print(f"JUMP {name} cells={int(m.sum())} ret<-10.5%={int((R[m]<-0.105).sum())} ret>10.5%={int((R[m]>0.105).sum())} "
          f"open_gap<-10.5%={int((G[m]<-0.105).sum())} ret_in[-10.5,-9.5)%={int(((R[m]>=-0.105)&(R[m]<-0.095)).sum())} "
          f"ret_in[9.5,10.5)%={int(((R[m]>=0.095)&(R[m]<0.105)).sum())}")
# June seasonality for PLAIN stocks (cash-div ex-date drag proxy)
mons=np.array([d[5:7] for d in days[1:]])
for mo in ['05','06','07','11']:
    m=traded&(~adj_mask)[None,:]&(mons==mo)[:,None]
    print(f"SEASON PLAIN month={mo} n={int(m.sum())} mean_ret%={np.mean(R[m])*100:.4f} mean_open_gap%={np.nanmean(G[m])*100:.4f} "
          f"gap_in[-4,-1)%_frac={np.mean((G[m]>=-0.04)&(G[m]<-0.01)):.4f}")
# delisted identity
meta={}
with open(f"{HOME}/workspace/18w-work/data/meta.csv") as fh:
    for row in csv.DictReader(fh): meta[row['code'].replace('.','')]=row
def is_delisted(sym): 
    r=meta.get(sym); return bool(r and r['status']=='0' and r['outDate'])
print(f"POOL adjusted delisted={sum(is_delisted(r['sym']) for r in adj)}/{len(adj)} plain delisted={sum(is_delisted(r['sym']) for r in plain)}/{len(plain)}")
# ---- sample 15 adjusted (含送转 evidence) + 15 plain control, seed 4417
rng=np.random.default_rng(4417)
pool_adj=sorted([r for r in adj if r['n']>=1000],key=lambda r:r['sym'])
pool_plain=sorted([r for r in plain if r['n']>=1000],key=lambda r:r['sym'])
print(f"POOL n>=1000 traded: adj={len(pool_adj)} plain={len(pool_plain)}")
samp=[pool_adj[i] for i in rng.choice(len(pool_adj),15,replace=False)]
ctrl=[pool_plain[i] for i in rng.choice(len(pool_plain),15,replace=False)]
print("SAMPLE15",[r['sym'] for r in samp])
print("CONTROL15",[r['sym'] for r in ctrl])
def cum_stats(r):
    idx=r['idx']; j=r['j']
    # start: first traded >=2021-01-04
    s=idx[idx>=days.index('2021-01-04')][0]; e=idx[-1]
    cum_adj=C[e,j]/C[s,j]-1; cum_raw=cb[e,j]/cb[s,j]-1
    ident=(1+cum_adj)/(1+cum_raw)  # should = f_e/f_s
    return s,e,cum_adj,cum_raw,ident,f[e,j]/f[s,j]
print("sym delisted nstep fmin steps cum_adj% cum_raw% cum_adj_net0.5% ident_ratio f_e/f_s resid")
samp_cum=[]
for r in samp:
    s,e,ca,cr,ident,fr=cum_stats(r); samp_cum.append((ca,cr))
    print(f"{r['sym']} {int(is_delisted(r['sym']))} {r['nstep']} {r['fmin']:.4f} "
          f"{','.join(d+':'+format(x,'.3f') for d,x in zip(r['step_dates'],r['step_ratios']))} "
          f"{ca*100:.2f} {cr*100:.2f} {((1+ca)*0.995-1)*100:.2f} {ident:.4f} {fr:.4f} {ident-fr:.2e}")
ctrl_cum=[]
for r in ctrl:
    s,e,ca,cr,ident,fr=cum_stats(r); ctrl_cum.append((ca,cr))
print(f"SAMPLE cum_adj median%={np.median([x[0] for x in samp_cum])*100:.2f} cum_raw median%={np.median([x[1] for x in samp_cum])*100:.2f}")
print(f"CONTROL cum_adj median%={np.median([x[0] for x in ctrl_cum])*100:.2f} cum_raw median%={np.median([x[1] for x in ctrl_cum])*100:.2f} "
      f"max|adj-raw|={max(abs(a-b) for a,b in ctrl_cum):.2e}")
# identity residuals: non-step days panel ret vs raw ret (sample)
maxres=0.0; step_res=[]
for r in samp:
    j=r['j']; idx=r['idx']
    pa=C[idx[1:],j]/C[idx[:-1],j]-1; ra=cb[idx[1:],j]/cb[idx[:-1],j]-1
    fr=f[idx[1:],j]/f[idx[:-1],j]
    nonstep=np.abs(fr-1)<0.001
    if nonstep.any(): maxres=max(maxres,float(np.max(np.abs(pa[nonstep]-ra[nonstep]))))
    step_res.extend(np.abs((1+pa[~nonstep])/(1+ra[~nonstep])-fr[~nonstep]).tolist())
print(f"IDENTITY sample nonstep max|ret_adj-ret_raw|={maxres:.2e} step-day max|(1+ra_adj)/(1+ra_raw)-f_ratio|={max(step_res) if step_res else float('nan'):.2e} n_step_days={len(step_res)}")
# limit days in sample
lim=sum(int((np.abs(C[r['idx'][1:],r['j']]/C[r['idx'][:-1],r['j']]-1)>=0.095).sum()) for r in samp)
print(f"SAMPLE limit-like days |ret|>=9.5% total={lim} (close-to-close accounting, T+1 executability not tested)")
# weekly EW adj vs raw, sample & control; Friday-to-Friday ffill; cost 0.5% round-trip on cum only
from datetime import datetime
wd=np.array([datetime.strptime(d,'%Y-%m-%d').weekday() for d in days])
fri=[i for i in range(T) if wd[i]==4 and '2021-01-04'<=days[i]<='2026-11-30']
def weekly(series_list):
    # series_list: list of price columns (ffill)
    cols=[]
    for col in series_list:
        x=col.copy()
        for t in range(1,T):
            if not np.isfinite(x[t]): x[t]=x[t-1]
        cols.append(x[fri])
    M=np.array(cols).T  # weeks x stocks
    W=M[1:]/M[:-1]-1
    return np.nanmean(W,axis=1)
for name,group in [('SAMPLE',samp),('CONTROL',ctrl)]:
    wa=weekly([C[:,r['j']] for r in group]); wr=weekly([cb[:,r['j']] for r in group])
    diff=wa-wr; half=len(diff)//2
    def tstat(x): return float(np.mean(x)/(np.std(x,ddof=1)/np.sqrt(len(x)))) if np.std(x,ddof=1)>0 else float('nan')
    print(f"WEEKLY {name} weeks={len(diff)} cum_adj={np.prod(1+wa):.4f} cum_raw={np.prod(1+wr):.4f} "
          f"cum_adj_net0.5%={np.prod(1+wa)*0.995:.4f} mean_diff_bp/week={np.mean(diff)*1e4:.2f} "
          f"t_diff={tstat(diff):.3f} t_half1={tstat(diff[:half]):.3f} t_half2={tstat(diff[half:]):.3f} "
          f"nonzero_diff_weeks={int((np.abs(diff)>1e-6).sum())}")
print("formal_pass=0")
