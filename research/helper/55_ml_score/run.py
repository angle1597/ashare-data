#!/usr/bin/env python3
"""55 ML score: LightGBM (installed 4.5.0 in local venv; fallback ridge) rolling
annual train prior-3y, purge label-end<Jan1(test year), target=fwd10 top-decile
among elig (signal T close, entry T+1 close, exit T+11 close; sealed-LU entry
excluded in portfolio). Features: helper-19 20 PIT price/vol/turnover (v2) +
A-item new data: ann 6 categories (04), LHB detail+inst seat (05, lag1),
margin RZYE (05, lag1), holder-num (05, notice-date PIT), fin_bs PIT.
Northbound=0 rows and HF-minute pilot (73 stocks) excluded -> UNVERIFIED.
Portfolio: Top10 equal-weight, non-overlapping 10d cohorts, 10 phases.
Run: ./venv/bin/python research/helper/55_ml_score/run.py > output.txt 2>&1
(venv: python3 -m venv --system-site-packages venv && venv/bin/pip install lightgbm==4.5.0 fastparquet)
"""
import json, os, glob, datetime as dt, gc
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw
try:
    import lightgbm as lgb; HAS_LGB=True
except Exception as ex:
    HAS_LGB=False; print("LGBM_UNAVAILABLE",ex)
W=os.path.expanduser("~/workspace/18w-work"); OUT=os.path.dirname(os.path.abspath(__file__))
D05=os.path.expanduser("~/workspace/helper05_work/data")
ANN=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]; T,N=C.shape
code6=[s[-6:] for s in syms]; cidx={c:i for i,c in enumerate(code6)}; didx={x:i for i,x in enumerate(days)}
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True); ISST=bs["isST"].astype(bool)
turn=np.load(f"{W}/turn_aligned_v2.npz",allow_pickle=True)["turn"].astype(float)
print(f"DATA v2 T={T} N={N} {days[0]}..{days[-1]} lgbm={HAS_LGB}")
main=np.array([s[:3] in ("600","601","603","605","000","001","002","003") for s in code6])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"): hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
s=days.index(next(x for x in days if x>="2021-01-04")); e=max(i for i,x in enumerate(days) if x<="2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} {e-s+1} days elig_cells={int(elig[s:e+1].sum())}")
def pct(x,el):
    P_=np.full_like(x,np.nan,dtype=np.float32)
    for t in range(T):
        idx=np.where(el[t]&np.isfinite(x[t]))[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
# ---- helper-19 20 features ----
def ret_w(w):
    x=np.full_like(C,np.nan); x[w:]=Cf[w:]/Cf[:-w]-1; return x
def ma_ratio(w):
    cs=np.cumsum(np.where(np.isfinite(Cf),Cf,0),0); ma=cs.copy(); ma[w:]=(cs[w:]-cs[:-w])/w; ma[:w]/=np.arange(1,w+1)[:,None]
    return Cf/ma-1
vol20=np.full_like(C,np.nan); cs1,cs2=np.cumsum(Rc,0),np.cumsum(Rc**2,0)
mu=(cs1[20:]-cs1[:-20])/20; vol20[20:]=np.sqrt(np.maximum((cs2[20:]-cs2[:-20])/20-mu**2,0))
amt5=rsum(AMT,5)/5; hi250=np.full_like(C,np.nan); lo250=np.full_like(C,np.nan)
with np.errstate(all="ignore"):
    hi250[249:]=np.nanmax(sw(Hf,250,axis=0),axis=2); lo250[249:]=np.nanmin(sw(Lf,250,axis=0),axis=2)
amp=np.where(traded,(Hf-Lf)/np.maximum(Cf,1e-9),np.nan); amp5=rsum(np.nan_to_num(amp),5)/5
turn20=rsum(np.nan_to_num(turn),20)/20
gap=np.full_like(C,np.nan); gap[1:]=O[1:]/Cf[:-1]-1
FEATS={"r1":R.copy(),"r5":ret_w(5),"r10":ret_w(10),"r20":r20,"r60":ret_w(60),"vol20":vol20,
 "amt20":amt20,"amt5_20":amt5/np.maximum(amt20,1e-9),"off60":off60,"off250":Cf/hi250-1,
 "pos250":(Cf-lo250)/np.maximum(hi250-lo250,1e-9),"ma20r":ma_ratio(20),"ma60r":ma_ratio(60),
 "up14":rsum((Rc>0).astype(float),14)/14,"lu20":rsum(luS.astype(float),20),"dn20":rsum(dnS.astype(float),20),
 "amp5":amp5,"turn20":turn20,"gap":gap,"logprice":np.log(np.maximum(Cf,1e-9))}
# ---- A-item new features ----
def event_mat(df,datecol,codecol,valcol=None):
    M=np.zeros((T,N),dtype=np.float32); n_in=0
    dd=pd.to_datetime(df[datecol]).dt.strftime("%Y-%m-%d")
    ti=dd.map(didx); ci=df[codecol].astype(str).str[-6:].map(cidx)
    ok=ti.notna()&ci.notna(); ti=ti[ok].astype(int).values; ci=ci[ok].astype(int).values
    v=np.ones(len(ti),dtype=np.float32) if valcol is None else df.loc[ok,valcol].astype(float).fillna(0).values.astype(np.float32)
    np.add.at(M,(ti,ci),v); return M,int(ok.sum()),len(df)
def roll_lag(M,w,lag=1):
    X=rsum(M,w); 
    if lag: X=np.vstack([np.zeros((lag,N),dtype=X.dtype),X[:-lag]])
    return X.astype(np.float32)
ann=pd.concat([pd.read_parquet(f,columns=["code","signal_date","category"]) for f in sorted(glob.glob(f"{ANN}/classified/ann_classified_20??.parquet"))],ignore_index=True)
for cat in ["ctrl_change","earn_up","buyback","increase","contract","restructure"]:
    M,ni,nr=event_mat(ann[ann.category==cat],"signal_date","code")
    FEATS[f"ann_{cat}_20"]=(roll_lag(M,20,0)>0).astype(float)  # signal_date known by that close
    print(f"ANN {cat} rows={nr} in_panel={ni}")
lhb=pd.concat([pd.read_parquet(f,columns=["TRADE_DATE","SECURITY_CODE","BILLBOARD_NET_AMT"]) for f in sorted(glob.glob(f"{D05}/lhb_20*.parquet"))],ignore_index=True)
M,ni,nr=event_mat(lhb,"TRADE_DATE","SECURITY_CODE"); FEATS["lhb_cnt20"]=roll_lag(M,20,1)
Mn,_,_=event_mat(lhb,"TRADE_DATE","SECURITY_CODE","BILLBOARD_NET_AMT")
FEATS["lhb_net20_amt"]=roll_lag(Mn,20,1)/np.maximum(amt20*20,1e-9)
print(f"LHB rows={nr} in_panel={ni}")
seat=pd.concat([pd.read_parquet(f,columns=["TRADE_DATE","SECURITY_CODE","OPERATEDEPT_NAME","NET"]) for f in sorted(glob.glob(f"{D05}/lhbseat_20*.parquet"))],ignore_index=True)
inst=seat[seat.OPERATEDEPT_NAME.astype(str).str.contains("机构专用",na=False)]
Mi,ni2,nr2=event_mat(inst,"TRADE_DATE","SECURITY_CODE","NET")
FEATS["lhb_instnet20_amt"]=roll_lag(Mi,20,1)/np.maximum(amt20*20,1e-9)
print(f"LHBSEAT inst_rows={nr2} in_panel={ni2} total_seat={len(seat)}")
mar=pd.concat([pd.read_parquet(f,columns=["DATE","SCODE","RZYE"]) for f in sorted(glob.glob(f"{D05}/margin_20*.parquet"))],ignore_index=True)
RZ=np.full((T,N),np.nan)
dd=pd.to_datetime(mar.DATE).dt.strftime("%Y-%m-%d"); ti=dd.map(didx); ci=mar.SCODE.astype(str).str[-6:].map(cidx)
ok=ti.notna()&ci.notna(); RZ[ti[ok].astype(int),ci[ok].astype(int)]=mar.loc[ok,"RZYE"].astype(float).values
print(f"MARGIN rows={len(mar)} in_panel={int(ok.sum())} stocks_with={int(np.isfinite(RZ).any(0).sum())}")
RZf=RZ.copy()
for t in range(1,T): RZf[t]=np.where(np.isfinite(RZf[t]),RZf[t],RZf[t-1])
FEATS["is_margin"]=np.isfinite(RZf).astype(float)
rz_chg=np.full_like(C,np.nan); rz_chg[5:]=RZf[5:]/np.maximum(RZf[:-5],1)-1
FEATS["margin_rz_chg5"]=np.vstack([np.full((1,N),np.nan),rz_chg[:-1]])  # lag1 publication
FEATS["margin_rz_amt20"]=np.vstack([np.full((1,N),np.nan),(RZf/np.maximum(amt20,1e-9))[:-1]])
hold=pd.concat([pd.read_parquet(f,columns=["SECURITY_CODE","HOLDER_NUM_RATIO","HOLD_NOTICE_DATE"]) for f in sorted(glob.glob(f"{D05}/holdernum_20*.parquet"))],ignore_index=True)
HR=np.full((T,N),np.nan); hold["d"]=pd.to_datetime(hold.HOLD_NOTICE_DATE).dt.strftime("%Y-%m-%d")
for code,g in hold.dropna(subset=["d"]).sort_values("d").groupby(hold.SECURITY_CODE.astype(str).str[-6:]):
    if code not in cidx: continue
    # usable strictly after notice date: first trading day > notice
    pos=np.searchsorted(days,g.d.values,side="right")
    for p,v in zip(pos,g.HOLDER_NUM_RATIO.values):
        if p<T and np.isfinite(v): HR[p,cidx[code]]=v
HRf=HR.copy()
for t in range(1,T): HRf[t]=np.where(np.isfinite(HRf[t]),HRf[t],HRf[t-1])
FEATS["holder_ratio_chg"]=HRf/100.0
print(f"HOLDERS rows={len(hold)} stocks_with={int(np.isfinite(HRf).any(0).sum())}")
fin=pd.read_parquet(f"{W}/data/fin_bs.parquet"); fin["c6"]=fin.code.astype(str).str[-6:]
for _k in ["roeAvg","npMargin","epsTTM","liqaShare"]: fin[_k]=pd.to_numeric(fin[_k],errors="coerce")
finmats={k:np.full((T,N),np.nan) for k in ["roeAvg","npMargin","epsTTM","liqaShare"]}
for code,g in fin.sort_values("pubDate").groupby("c6"):
    if code not in cidx: continue
    pos=np.searchsorted(days,pd.to_datetime(g.pubDate).dt.strftime("%Y-%m-%d").values,side="right")
    for k in finmats:
        for p,v in zip(pos,g[k].values):
            if p<T and np.isfinite(v): finmats[k][p,cidx[code]]=v
for k,M in finmats.items():
    for t in range(1,T): M[t]=np.where(np.isfinite(M[t]),M[t],M[t-1])
FEATS["fin_roe"]=finmats["roeAvg"]; FEATS["fin_npmargin"]=finmats["npMargin"]; FEATS["fin_eps"]=finmats["epsTTM"]
FEATS["mktcap_proxy"]=np.log(np.maximum(Cf*finmats["liqaShare"],1e-9))
print(f"FIN rows={len(fin)} stocks_with_roe={int(np.isfinite(finmats['roeAvg']).any(0).sum())}")
fnames=list(FEATS); print(f"FEATURES {len(fnames)} {fnames}")
# percentile-center continuous; keep sparse binary/count raw-ish (also pct is fine & robust)
del ann,lhb,seat,inst,mar,hold,fin,RZ,RZf,HR,HRf,finmats,O,H,L,V,turn,bs; gc.collect()
FP=np.empty((T,N,len(fnames)),dtype=np.float32)
for _j,_k in enumerate(fnames):
    FP[:,:,_j]=pct(FEATS.pop(_k),elig)-np.float32(0.5)
del FEATS; gc.collect()
print(f"FP shape={FP.shape} nan_share_elig={float(np.isnan(FP[elig]).mean()):.4f}")
fwd=np.full_like(C,np.nan); fwd[:-11]=P[11:]/P[1:-10]-1
assert abs(fwd[100,0]-(P[111,0]/P[101,0]-1))<1e-12
# label top-decile among elig per day
lab=np.full((T,N),np.nan,dtype=np.float32)
for t in range(T):
    idx=np.where(elig[t]&np.isfinite(fwd[t]))[0]
    if len(idx)<300: continue
    thr=np.quantile(fwd[t,idx],0.9); lab[t,idx]=(fwd[t,idx]>=thr)
def train_predict(model,feat_idx):
    score=np.full((T,N),np.nan,dtype=np.float32); imp=np.zeros(len(feat_idx))
    for y in range(2022,2027):
        te=[t for t in range(T) if days[t][:4]==str(y)]
        tr=[t for t in range(60,te[0]-11) if days[t]>=f"{y-3}-01-01" and days[t]<f"{y}-01-01" and t%5==0]
        Xs,ys,yr=[],[],[]
        for t in tr:
            idx=np.where(elig[t]&np.isfinite(lab[t]))[0]
            if len(idx): Xs.append(FP[t,idx][:,feat_idx]); ys.append(lab[t,idx]); yr.append(np.clip(fwd[t,idx],-0.3,0.3))
        X=np.vstack(Xs); yv=np.concatenate(ys); rv=np.concatenate(yr)
        if model=="lgbm" and HAS_LGB:
            mdl=lgb.train(dict(objective="binary",learning_rate=0.03,num_leaves=31,min_data_in_leaf=200,
                bagging_fraction=0.8,bagging_freq=1,feature_fraction=0.8,lambda_l2=5.0,seed=0,num_threads=2,verbose=-1),
                lgb.Dataset(X,label=yv),num_boost_round=300)
            fi=mdl.feature_importance().astype(float); imp+=fi/max(fi.sum(),1)
            pred=lambda Z,m=mdl: m.predict(Z)
        else:
            Xf=np.nan_to_num(X); beta=np.linalg.solve(Xf.T@Xf+100*np.eye(X.shape[1]),Xf.T@(rv-rv.mean()))
            imp+=np.abs(beta)/max(np.abs(beta).sum(),1e-9); pred=lambda Z,b=beta: np.nan_to_num(Z)@b
        for t in te:
            idx=np.where(elig[t])[0]; score[t,idx]=pred(FP[t,idx][:,feat_idx])
        print(f"TRAIN {model} feats={len(feat_idx)}->{y} ntrain={len(yv)} ndays={len(tr)} pos_rate={yv.mean():.4f}")
    top=[(fnames[feat_idx[i]],round(float(imp[i]/5),4)) for i in np.argsort(-imp)[:10]]
    print(f"IMPORTANCE {model} feats={len(feat_idx)} top10={top}")
    return score
all_idx=list(range(len(fnames))); price_idx=list(range(20))
scores={}
scores["lgbm_all"]=train_predict("lgbm",all_idx)
scores["ridge_all"]=train_predict("ridge",all_idx)
scores["lgbm_price"]=train_predict("lgbm",price_idx)
# diagnostics + portfolio
def diag(name,score):
    ics=[]; by={}
    top_hit=[]; top_fwd=[]; bot_fwd=[]; dec=[[] for _ in range(10)]
    for t in range(s,e+1):
        if days[t][:4]=="2021": continue
        idx=np.where(elig[t]&np.isfinite(score[t])&np.isfinite(fwd[t])&np.isfinite(lab[t]))[0]
        if len(idx)<300: continue
        ic=stats.spearmanr(score[t,idx],fwd[t,idx]).statistic; ics.append(ic); by.setdefault(days[t][:4],[]).append(ic)
        o=idx[np.argsort(-score[t,idx])]; top=o[:10]; bot=o[-10:]
        top_hit.append(lab[t,top].mean()); top_fwd.append(fwd[t,top].mean()); bot_fwd.append(fwd[t,bot].mean())
        for q in range(10):
            seg=o[q*len(o)//10:(q+1)*len(o)//10]; dec[q].append(fwd[t,seg].mean())
    print(f"IC {name} ndays={len(ics)} meanIC={np.mean(ics):.4f} ic_std={np.std(ics,ddof=1):.4f} "
          f"top10_hit_topdecile={np.mean(top_hit):.4f} top10_fwd10={np.mean(top_fwd):.4f} bot10_fwd10={np.mean(bot_fwd):.4f} "
          f"by_year={ {k:round(float(np.mean(v)),4) for k,v in by.items()} }")
    print(f"DECILE {name} top_to_bottom_fwd10={[round(float(np.mean(x)),4) for x in dec]}")
    return float(np.mean(ics))
def portfolio(score,K=10,Hd=10,cost=0.005,start="2022-01-01",end="2026-11-30",random_seed=None):
    """10 phases (offset 0..9 in signal-day grid), non-overlap cohorts."""
    s0=days.index(next(x for x in days if x>=start)); e0=max(i for i,x in enumerate(days) if x<=end)
    finals=[]; curves=[]; ntr=[]; cohort=[]
    for ph in range(10):
        cap=1.0; curve=np.ones(e0-s0+1); last=s0; n=0
        t=s0+ph
        while t+1+Hd<=e0+5 and t<=e0:
            ent=t+1
            if ent>e0: break
            idx=np.where(elig[t]&np.isfinite(score[t])&traded[ent]&~luS[ent])[0]
            if len(idx)>=K:
                if random_seed is None: pick=idx[np.argsort(-score[t,idx])[:K]]
                else:
                    rng=np.random.default_rng(random_seed*100+ph*1000+t); pick=rng.choice(idx,K,replace=False)
                rs=[]
                for i in pick:
                    ex=min(ent+Hd,e0)
                    while ex<e0 and (not traded[ex,i] or dnS[ex,i]): ex+=1
                    rs.append(P[ex,i]/P[ent,i]-1)
                r=float(np.mean(rs))-cost; cap*=1+r; n+=len(pick); cohort.append((days[t],r))
                # step curve at exit approx
                curve[min(ent+Hd,e0)-s0:]=cap
            t+=Hd
        finals.append(cap); curves.append(curve); ntr.append(n)
    finals=np.array(finals); curves=np.array(curves)
    med_curve=np.median(curves,axis=0); pk=np.maximum.accumulate(med_curve); mdd=float((med_curve/pk-1).min())
    return dict(finals=finals,med=float(np.median(finals)),p10=float(np.percentile(finals,10)),
                p90=float(np.percentile(finals,90)),mdd_medcurve=mdd,ntr_med=int(np.median(ntr)),
                curves=curves,s0=s0,e0=e0,cohort=cohort)
def summ(name,score,K=10,Hd=10,full=True):
    out={}
    for cost in ((0.0025,0.005,0.01) if full else (0.005,)):
        o=portfolio(score,K,Hd,cost); out[cost]=o
        print(f"PORT {name} K={K} H={Hd} cost={cost} med={o['med']:.4f} p10={o['p10']:.4f} p90={o['p90']:.4f} "
              f"mdd_medcurve={o['mdd_medcurve']:.4f} ntr_med={o['ntr_med']} finals={[round(float(x),3) for x in o['finals']]}")
    if not full: return out
    for seg,kw in [("2022-23",dict(end="2023-12-29")),("2024-26",dict(start="2024-01-02"))]:
        o=portfolio(score,K,Hd,0.005,**kw); print(f"SEG {name} {seg} med={o['med']:.4f} p10={o['p10']:.4f} mdd={o['mdd_medcurve']:.4f}")
    for y in range(2022,2027):
        o=portfolio(score,K,Hd,0.005,start=f"{y}-01-01",end=f"{y}-12-31")
        print(f"YEAR {name} {y} med={o['med']:.4f} p10={o['p10']:.4f}")
    # rolling OOS = annual retrain already; yearly above is OOS. weekly t med curve vs bench
    o=out[0.005]; cur=np.median(o["curves"],axis=0); dd=days[o["s0"]:o["e0"]+1]
    lr=np.diff(np.log(np.maximum(cur,1e-9))); wk={}; wkb={}
    for i,dstr in enumerate(dd[1:]):
        key=dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key]=wk.get(key,0)+lr[i]
        wkb[key]=wkb.get(key,0)+mret[o["s0"]+1+i]
    keys=sorted(wk); a=np.array([wk[k] for k in keys]); b=np.array([wkb[k] for k in keys])
    tstat,pv=stats.ttest_rel(a,b)
    print(f"WEEKLY {name} nweeks={len(keys)} mean_excess={np.mean(a-b):.5f} t={tstat:.2f} p={pv:.4f}")
    # breakeven cost scan
    for cost in (0.0,0.015,0.02,0.03):
        o2=portfolio(score,K,Hd,cost); print(f"COSTSCAN {name} cost={cost} med={o2['med']:.4f}")
    # concentration: cohort log returns by month (all phases pooled, overlapping phases noted)
    coh=pd.DataFrame(o["cohort"],columns=["d","r"]); coh["m"]=coh.d.str[:7]; coh["lr"]=np.log1p(coh.r)
    mm=coh.groupby("m").lr.mean().sort_values(ascending=False)
    tot=mm.sum(); top3=mm.head(3).sum()
    print(f"CONC {name} top3months={list(mm.head(3).index)} share_of_log={top3/tot if tot!=0 else np.nan:.4f} "
          f"ex_top3_med_approx={np.exp(tot-top3):.4f} worst_month={mm.index[-1]} {mm.iloc[-1]:.4f}")
    return out
res={}
for name in ["lgbm_all","ridge_all","lgbm_price"]:
    diag(name,scores[name]); res[name]=summ(name,scores[name],full=(name=="lgbm_all"))
# controls
lv=np.cumprod(1+mret[days.index(next(x for x in days if x>='2022-01-01')):e+1]); pk=np.maximum.accumulate(lv)
print(f"BENCH mainEW 2022-2026 fin={lv[-1]:.4f} mdd={(lv/pk-1).min():.4f}")
rand_meds=[]
for sd in range(30):
    o=portfolio(scores["lgbm_all"],10,10,0.005,random_seed=sd); rand_meds.append(o["med"])
print(f"RANDOM top10 same-phases 30seeds med_of_med={np.median(rand_meds):.4f} p10={np.percentile(rand_meds,10):.4f} p90={np.percentile(rand_meds,90):.4f}")
# variants (counted)
for K,Hd in [(5,10),(20,10),(10,5),(10,20)]:
    o=portfolio(scores["lgbm_all"],K,Hd,0.005); print(f"VAR lgbm_all K={K} H={Hd} med={o['med']:.4f} p10={o['p10']:.4f} mdd={o['mdd_medcurve']:.4f}")
# capacity: amt20 of top10 picks
amts=[]
for t in range(s,e+1):
    if days[t][:4]=="2021": continue
    idx=np.where(elig[t]&np.isfinite(scores["lgbm_all"][t]))[0]
    if len(idx)>=10: amts.extend(amt20[t,idx[np.argsort(-scores["lgbm_all"][t,idx])[:10]]].tolist())
amts=np.array(amts)
for cap in (100000,500000,2000000):
    per=cap/10; print(f"CAPACITY cap={cap} per_name={per} share_picks_amt20_lt_100x_per={(amts<100*per).mean():.4f} amt20_med={np.median(amts):.0f} amt20_p10={np.percentile(amts,10):.0f}")
# regime split cohorts lgbm
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values
for nm,cond in [("bench_above_ma20",lvl>ma20),("bench_below_ma20",lvl<=ma20)]:
    rs=[]
    for t in range(s,e-11):
        if days[t][:4]=="2021" or not cond[t]: continue
        idx=np.where(elig[t]&np.isfinite(scores["lgbm_all"][t])&np.isfinite(fwd[t]))[0]
        if len(idx)>=10: rs.append(fwd[t,idx[np.argsort(-scores["lgbm_all"][t,idx])[:10]]].mean()-0.005)
    print(f"REGIME {nm} ndays={len(rs)} top10_fwd10_net_mean={np.mean(rs):.4f}")
# trades sample: phase0 cohorts lgbm_all
rows=[]; t=days.index(next(x for x in days if x>="2022-01-01"))
while t+11<=e:
    idx=np.where(elig[t]&np.isfinite(scores["lgbm_all"][t])&traded[t+1]&~luS[t+1])[0]
    pick=idx[np.argsort(-scores["lgbm_all"][t,idx])[:10]]
    for i in pick: rows.append(dict(signal=days[t],entry=days[t+1],exit=days[min(t+11,e)],code=code6[i],
        score=float(scores["lgbm_all"][t,i]),r=float(P[min(t+11,e),i]/P[t+1,i]-1)))
    t+=10
pd.DataFrame(rows).to_csv(f"{OUT}/trades.csv",index=False)
print(f"TRADES phase0 n={len(rows)} mean_r={np.mean([r['r'] for r in rows]):.4f} win={np.mean([r['r']>0 for r in rows]):.4f}")
best=sorted(rows,key=lambda x:-x["r"])[:10]; worst=sorted(rows,key=lambda x:x["r"])[:10]
print("BEST10",[(r["signal"],r["code"],round(r["r"],4)) for r in best])
print("WORST10",[(r["signal"],r["code"],round(r["r"],4)) for r in worst])
print("SHRINK ridge/lgbm_price portfolio only 0.5pct (full P2 grid on lgbm_all) due timeout/OOM; features/segments unchanged")
print("TRIALS main=3 models(lgbm_all,ridge_all,lgbm_price) + var4(K5,K20,H5,H20) + costscan4x3 + random30seeds(control) ; hyperparams fixed pre-run, no tuning search. Background ~15000 prior configs (LESSONS).")
print("UNVERIFIED northbound(0 rows) HF-minute-pilot(73 stocks,excluded) ann earn_up title-undercount fin pubDate PIT assumed holder notice PIT assumed margin/LHB lag1 assumed")
json.dump({k:dict(med=v[0.005]["med"],p10=v[0.005]["p10"]) for k,v in res.items()},open(f"{OUT}/results.json","w"),indent=1)
