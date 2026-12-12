"""633 delisted/survivorship audit of 9y panel (626/612 caliber). Paper only, no new rule."""
import os, json, hashlib, time, collections, datetime as dt, warnings
import numpy as np
t0=time.time(); W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz", f"{W}/delisted.json")
for f in FILES: print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False); O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]; T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL633 T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
last=np.where(traded.any(0), T-1-np.argmax(traded[::-1],axis=0), -1)
DL=json.load(open(FILES[2])); sidx={s:i for i,s in enumerate(syms)}
in_panel=[s for s in DL if s in sidx]; not_panel=[s for s in DL if s not in sidx]
past=[s for s in in_panel if DL[s]<=days[-1]]; future=[s for s in in_panel if DL[s]>days[-1]]
print(f"DELIST633 delisted_json={len(DL)} in_panel={len(in_panel)} not_in_panel={len(not_panel)} in_panel_date_le_panel_end={len(past)} in_panel_date_gt_panel_end={len(future)}")
early=[i for i in range(N) if 0<=last[i]<T-60]
early_nodl=[i for i in early if syms[i] not in DL]
print(f"EARLY633 last_trade_before_Tminus60={len(early)} of_which_not_in_delisted_json={len(early_nodl)} sample={[(syms[i],days[last[i]]) for i in early_nodl[:10]]}")
print(f"EARLY633 never_traded={int((last<0).sum())} traded_on_last_day={int((last==T-1).sum())} last_trade_in_final_60d={int(((last>=T-60)&(last<T-1)).sum())}")
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
rows=[]
for s in past:
    i=sidx[s]; li=int(last[i])
    if li<0: continue
    lo=max(0,li-59); seg=slice(lo,li+1)
    gap=(dt.date.fromisoformat(DL[s])-dt.date.fromisoformat(days[li])).days
    after=C[li+1:,i]; fin_after=after[np.isfinite(after)]
    rows.append(dict(s=s,li=li,gap=gap,last_close=float(Cf[li,i]),
        ret60=float(Cf[li,i]/Cf[max(0,li-60),i]-1), st_share=float(ISST[seg,i].mean()),
        lt3_share=float((Cf[seg,i]<3).mean()), dn=int(dnS[seg,i].sum()),
        traded60=int(traded[seg,i].sum()), after_days=T-1-li,
        after_finite=len(fin_after), after_const=bool(len(fin_after) and np.allclose(fin_after,C[li,i])),
        after_v0=bool((np.nan_to_num(V[li+1:,i])==0).all())))
print(f"LAST60_633 n={len(rows)} gap_delistdate_minus_lasttrade_cal_days median={np.median([r['gap'] for r in rows]):.0f} p10={np.quantile([r['gap'] for r in rows],.1):.0f} p90={np.quantile([r['gap'] for r in rows],.9):.0f} min={min(r['gap'] for r in rows)} max={max(r['gap'] for r in rows)} neg={sum(r['gap']<0 for r in rows)}")
print(f"LAST60_633 last_close median={np.median([r['last_close'] for r in rows]):.3f} lt3={sum(r['last_close']<3 for r in rows)}/{len(rows)} ret_last60 median={np.median([r['ret60'] for r in rows])*100:+.2f}% p10={np.quantile([r['ret60'] for r in rows],.1)*100:+.2f}% p90={np.quantile([r['ret60'] for r in rows],.9)*100:+.2f}%")
print(f"LAST60_633 isST_share_last60 median={np.median([r['st_share'] for r in rows])*100:.1f}% any_ST={sum(r['st_share']>0 for r in rows)} price_lt3_share_median={np.median([r['lt3_share'] for r in rows])*100:.1f}% sealed_dn_days_last60 median={np.median([r['dn'] for r in rows]):.0f} max={max(r['dn'] for r in rows)} traded_days_last60 median={np.median([r['traded60'] for r in rows]):.0f}")
never=[syms[i] for i in range(N) if last[i]<0]
print(f"NEVER633 never_traded_in_panel={len(never)} in_delisted_json={sum(s in DL for s in never)} sample={never[:10]} (identity/reason unverified)")
print(f"AFTER633 after_last_trade_C_constant_at_last_close={sum(r['after_const'] for r in rows)}/{sum(1 for r in rows if r['after_finite']>0)} with_finite_C_after; C_all_nan_after={sum(1 for r in rows if r['after_days']>0 and r['after_finite']==0)}; V_zero_or_nan_all_after={sum(r['after_v0'] for r in rows)}/{len(rows)}")
byyr=collections.Counter(DL[s][:4] for s in past); print(f"DELIST633 by_delist_year={dict(sorted(byyr.items()))}")
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2)
P=np.cumprod(1+Rc,axis=0)
exit_idx=np.full((T,N),T-1,dtype=int); ok_exit=traded&~dnS
for t in range(T-11,-1,-1):
    e=t+10; ex=np.full(N,e); bad_e=~ok_exit[e]
    for k in range(e+1,min(e+61,T)):
        fix=bad_e&ok_exit[k]; ex=np.where(fix,k,ex); bad_e=bad_e&~ok_exit[k]
        if not bad_e.any(): break
    exit_idx[t]=ex
cand=np.zeros_like(mask); cand[1:]=mask[:-1]&traded[1:]&~luS[1:]
past_idx=np.array([sidx[s] for s in past],dtype=int)
dist=last[None,:]-np.arange(T)[:,None]
for W_ in (10,60):
    sel=cand[:,past_idx]&(dist[:,past_idx]>=0)&(dist[:,past_idx]<=W_)
    tt,ii=np.where(sel)
    beyond=sum(1 for t,j in zip(tt,ii) if exit_idx[t,past_idx[j]]>last[past_idx[j]])
    print(f"COLD633 cand_entries_past_delisted_within_{W_}d_of_last_trade n={len(tt)} stocks={len(set(ii.tolist()))} exit_beyond_last_trade={beyond}")
elig_last60=int(sum(elig[max(0,int(last[i])-59):int(last[i])+1,i].sum() for i in past_idx if last[i]>=0))
print(f"COLD633 elig_stock_days_in_last60_of_past_delisted={elig_last60} cand_total_all_no_gate={int(cand.sum())} cand_past_delisted_all={int(cand[:,past_idx].sum())}")
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
def ew(excl):
    mm=m_.copy()
    if excl is not None: mm[:,excl]=False
    mr=np.array([Rc[t,mm[t]].mean() if mm[t].any() else 0 for t in range(T)])
    return float(np.cumprod(1+mr)[-1])
print(f"EW633 main_EW_terminal_incl_delisted={ew(None):.4f} lookahead_excl_past_delisted={ew(past_idx):.4f} diff_pp={(ew(past_idx)-ew(None))*100:+.2f} (descriptive bias size, excl uses future info)")
print("TRIALS 1 audit, 0 new rules/params; cold construction verbatim 626 for exposure counts only")
print("NOTE delisted.json provenance/completeness vs exchange lists unverified; delist date may be removal date after last trade (gap above); post-last-trade value (third-board/liquidation) not in panel, price frozen at last close in cache/Cf so a held position exiting after last trade would book frozen price, no extra crash; 49 never-traded symbols unexplained (unverified).")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
