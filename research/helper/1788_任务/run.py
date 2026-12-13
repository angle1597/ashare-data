"""1788 bear segments 2022 & 2024Q1, 62 single-ticket + equal-weight only;
other lines NOT run here (cited unverified in report). Engine 1765/1777/1780 verbatim.
1780orig:  delist-pre60 share & terminal impact, 62 single-ticket engine (1765/1777 verbatim
gate/mask/elig/rng(k,t)/K=1/hold10), 30 seeds k=0..29, anchors must match 1765.
Delist calibre per 355/337: meta.csv status=0 & outDate non-empty, main-board prefix,
outDate>=2021-01-01 (announcement-level coverage UNVERIFIED). Secondary: last traded
day in panel. Pre60: 0 < delist_idx - t <= 60 trading days (entry/candidate/stock-day t).
Variants: (A) base incl-delist; (B) ex-delist universe rerun: 176 names removed from
gate/mask/elig (half_setup mask) -- LOOKAHEAD diagnostic, not tradable;
(C) attribution: drop pre60 / ever-delisted closed trades from base flat paths
(cash-flat, no replacement). 0 parameter search. Description only, no passing verdict.
Data ends 2026-11-30."""
import os, time, warnings, csv, hashlib
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
T_START=time.time(); NSEED=30
W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); RAW=bs["close_bs"].astype(float); AMTBS=bs["amt"].astype(float)
T,N=C.shape
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
s0=days.index("2021-01-04"); e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
dts=days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1} nseed={NSEED}")

# ---------- shared features (1765/1777 verbatim) ----------
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
amt_raw=rsum(np.where(traded&np.isfinite(AMTBS)&(AMTBS>0),AMTBS/100.0,0.0),20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
base_elig=traded&(nhist>=120)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&main&(~ISST)
elig_b=base_elig&np.isfinite(RAW)&(RAW>=3)&(amt_raw>0)
def pct_within(x,elig):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
    return Pp
P=np.cumprod(1+Rc,axis=0)
def half_setup(half_mask):
    hm=np.ones(N,bool) if half_mask is None else half_mask
    m=main&hm&traded&~bad&(np.arange(T)[:,None]>0)
    mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
    lvl=np.cumprod(1+mret); ma=pd.Series(lvl).rolling(20).mean().values
    above=lvl>ma; elig=elig_b&hm
    mask=elig&(pct_within(r20,elig)>0.6)&(pct_within(amt_raw,elig)<=0.2)&(pct_within(off60,elig)<=0.2)
    return mret,above,elig,mask
def cold_cands(mask_,elig_,above_):
    cands=[None]*T
    for t in range(s0,e0):
        if not above_[t-1]: continue
        idx=np.where(mask_[t-1]&traded[t]&elig_[t])[0]
        if len(idx): cands[t]=idx
    return cands
def buy_fees(notional,day):
    tr=0.00002 if day<"2022-04-29" else 0.00001
    return max(5.0,notional*0.00025)+notional*tr
def sell_fees(sn,day):
    stamp=0.001 if day<"2023-08-28" else 0.0005
    tr=0.00002 if day<"2022-04-29" else 0.00001
    return max(5.0,sn*0.00025)+sn*(stamp+tr)
def run_one(k,cands,kind,param,Hd=10):
    cash=1.0 if kind=="flat" else float(param[0]); slip=0.0 if kind=="flat" else float(param[1])
    hold=-1; ent=0; exd=0; pend=-1; notional=leftover=buyfee=0.0
    eq=np.zeros(e0-s0+1); holdmask=np.zeros(e0-s0+1,bool); ntr=att=blk=sub=nosub=skip=entries=hold_days=0
    trades=[]  # (stock, entry_t, exit_t, gross_r) closed only
    def try_buy(i,t):
        nonlocal skip,hold,ent,exd,notional,leftover,buyfee,entries
        if kind=="flat":
            hold=i; ent=t; exd=t+Hd; entries+=1; return True
        px=RAW[t,i]
        if not (np.isfinite(px) and px>0): skip+=1; return False
        sh=int(cash//(100*px*(1+slip)))
        while sh>0 and sh*100*px*(1+slip)+buy_fees(sh*100*px*(1+slip),days[t])>cash: sh-=1
        if sh==0: skip+=1; return False
        notional=sh*100*px; buyfee=buy_fees(notional*(1+slip),days[t])
        leftover=cash-notional*(1+slip)-buyfee
        hold=i; ent=t; exd=t+Hd; entries+=1; return True
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1
            trades.append((int(hold),int(ent),int(t),float(r)))
            if kind=="flat": cash*=(1+r-param)
            else:
                sn=notional*(1+r)*(1-slip); cash=leftover+sn-sell_fees(sn,days[t])
            hold=-1; ntr+=1
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                i=pend; pend=-1; try_buy(i,t)
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl)
                att+=1; i=cl[0]
                if luS[t,i]:
                    blk+=1; rest=[x for x in cl[1:] if not luS[t,x]]
                    if rest: pend=rest[0]; sub+=1
                    else: nosub+=1
                else: try_buy(i,t)
        hold_days+=1 if hold>=0 else 0; holdmask[t-s0]=hold>=0
        v=(cash*P[t,hold]/P[ent,hold] if kind=="flat" else leftover+notional*P[t,hold]/P[ent,hold]) if hold>=0 else cash
        eq[t-s0]=v if kind=="flat" else v/float(param[0])
    open_factor=float(P[e0,hold]/P[ent,hold]) if hold>=0 else 1.0
    open_stock=int(hold)
    return eq,dict(ntr=ntr,att=att,blk=blk,sub=sub,nosub=nosub,skip=skip,entries=entries,
                   hold_days=hold_days,holdmask=holdmask,trades=trades,open_factor=open_factor,open_stock=open_stock)

wk=pd.Series(dts).str[:4]+"-"+pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS=list(wk.groupby(wk).indices.values())
def weekly_from(curves):
    ext=np.hstack([np.ones((len(curves),1)),curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
def seg_year(cur):
    segs=[]; yrs=[]
    for y0,y1 in [(2021,2023),(2024,2026)]:
        idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
        base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:,idx[-1]]/base)))
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
        base=cur[:,idx[0]-1] if idx[0]>0 else np.ones(len(cur))
        yrs.append(float(np.median(cur[:,idx[-1]]/base)))
    return segs,yrs
def q(v): return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} min={np.min(v):.4f} max={np.max(v):.4f}"


mret_f,above_f,elig_f,mask_f=half_setup(None)
cands_f=cold_cands(mask_f,elig_f,above_f)
sizes=[len(cands_f[t]) for t in range(s0,e0) if cands_f[t] is not None]
print(f"FUNNEL elig_days_med={np.median(elig_f[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask_f[s0:e0].sum(1)):.0f} gate_days={int(above_f[s0:e0].sum())}/{e0-s0} cand_days={len(sizes)} pool_med={np.median(sizes):.0f} pool_total={sum(sizes)}")
eqw=np.cumprod(1+mret_f[s0:e0+1])
def mdd1(v):
    ext=np.concatenate([[1.0],v]); return float((ext/np.maximum.accumulate(ext)-1).min())
print(f"EQW terminal={eqw[-1]:.4f} mdd={mdd1(eqw):.4f} nweeks={len(GROUPS)}")
we=weekly_from(eqw[None,:])[0]

SEGS=[("2022","2022-01-01","2022-12-31"),("2024Q1","2024-01-01","2024-03-31"),
      ("2021-23","2021-01-01","2023-12-31"),("2024-26","2024-01-01","2026-11-30")]
def seg_idx(a,b): return [i for i,x in enumerate(dts) if a<=x<=b]
def seg_stats(curves,idx):
    # factor vs close day before segment; intra-seg MDD incl start point; trough vs pre-seg peak
    base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves))
    fac=curves[:,idx[-1]]/base
    rel=np.hstack([np.ones((len(curves),1)),curves[:,idx]/base[:,None]])
    intra=(rel/np.maximum.accumulate(rel,1)-1).min(1)
    prepeak=np.maximum.accumulate(np.hstack([np.ones((len(curves),1)),curves[:,:idx[0]]]),1)[:,-1] if idx[0]>0 else np.ones(len(curves))
    trough=curves[:,idx].min(1)/prepeak-1
    peak_in=rel.max(1)-1
    return fac,intra,trough,peak_in
for nm,a,b in SEGS:
    idx=seg_idx(a,b)
    gate=int(above_f[s0+idx[0]:s0+idx[-1]+1].sum()); cand=sum(1 for i in idx if cands_f[s0+i] is not None)
    ef,ei,et,ep=seg_stats(eqw[None,:],idx)
    print(f"SEGDEF {nm} {dts[idx[0]]}..{dts[idx[-1]]} ndays={len(idx)} gate_open_days={gate} cand_days={cand}")
    print(f"BEAR eqw seg={nm} factor={ef[0]:.4f} intra_mdd={ei[0]:.4f} trough_vs_prepeak={et[0]:.4f} peak_in_seg={ep[0]:.4f}")

CELLS=[("flat0025","flat",0.0025),("flat005","flat",0.005),("flat01","flat",0.01),
       ("lot_10000","real_lot",(10000.0,0.001)),("lot_100000","real_lot",(100000.0,0.001))]
RES={}
for name,kind,param in CELLS:
    curves=np.empty((NSEED,e0-s0+1)); sts=[]
    for k in range(NSEED):
        eq,st=run_one(k,cands_f,kind,param); curves[k]=eq; sts.append(st)
    fin=curves[:,-1]
    ext=np.hstack([np.ones((NSEED,1)),curves]); mdd=(ext/np.maximum.accumulate(ext,1)-1).min(1)
    w=weekly_from(curves); t0=w.mean(1)/(w.std(1,ddof=1)/np.sqrt(w.shape[1]))
    dw=w-we[None,:]; te=dw.mean(1)/(dw.std(1,ddof=1)/np.sqrt(dw.shape[1]))
    segs,yrs=seg_year(curves); RES[name]=dict(fin=fin,curves=curves,sts=sts)
    print(f"CELL {name} TERM {q(fin)} frac_below1={(fin<1).mean():.4f} MDD {q(mdd)}")
    print(f"SEG {name} 2021-23={segs[0]:.4f} 2024-26={segs[1]:.4f} "+" ".join(f"{2021+i}={y:.4f}" for i,y in enumerate(yrs)))
    print(f"WKT {name} vs0 med={np.median(t0):.3f} p10={np.percentile(t0,10):.3f} | vsEQW med={np.median(te):.3f} p10={np.percentile(te,10):.3f} nweeks={len(GROUPS)}")
    for nm,a,b in SEGS:
        idx=seg_idx(a,b); fac,intra,trough,peak=seg_stats(curves,idx)
        ef,ei,et,_=seg_stats(eqw[None,:],idx)
        holdshare=np.array([st["holdmask"][idx].mean() for st in sts])
        entries=np.array([sum(1 for _,ent,_,_ in st["trades"] if a<=days[ent]<=b) for st in sts],float)
        closed=np.array([sum(1 for _,_,ex,_ in st["trades"] if a<=days[ex]<=b) for st in sts],float)
        overlap=np.array([sum(1 for _,ent,ex,_ in st["trades"] if days[ent]<=b and days[ex]>=a) for st in sts],float)
        # daily paired diff t within segment (curve log-ret minus eqw log-ret), per seed
        cb=curves[:,idx[0]-1:idx[0]] if idx[0]>0 else np.ones((len(curves),1))
        eb=np.array([eqw[idx[0]-1]]) if idx[0]>0 else np.ones(1)
        lr=np.diff(np.log(np.hstack([cb,curves[:,idx]])),axis=1)
        er=np.diff(np.log(np.concatenate([eb,eqw[idx]])))
        dd=lr-er[None,:]; dt=dd.mean(1)/(dd.std(1,ddof=1)/np.sqrt(dd.shape[1]))
        print(f"BEAR {name} seg={nm} factor {q(fac)} frac_lt1={(fac<1).mean():.4f} frac_gt_eqw={(fac>ef[0]).mean():.4f} "
              f"ratio_vs_eqw_med={np.median(fac)/ef[0]:.4f} intra_mdd {q(intra)} trough_vs_prepeak {q(trough)} peak_in_seg_med={np.median(peak):.4f} "
              f"hold_share {q(holdshare)} entries_med={np.median(entries):.0f} closed_med={np.median(closed):.0f} overlap_med={np.median(overlap):.0f} "
              f"daily_diff_t_vs_eqw med={np.median(dt):.3f} p10={np.percentile(dt,10):.3f} p90={np.percentile(dt,90):.3f}")
ANCH=[("flat0025",np.median(RES['flat0025']['fin']),2.9899),("flat005",np.median(RES['flat005']['fin']),2.3442),
      ("flat01",np.median(RES['flat01']['fin']),1.4380),("lot_10000",np.median(RES['lot_10000']['fin']),2.4260),
      ("lot_100000",np.median(RES['lot_100000']['fin']),2.7549),("eqw",eqw[-1],1.3631)]
ok=True
for nm,v,must in ANCH:
    m=abs(v-must)<0.00005; ok&=m; print(f"ANCHOR {nm} med={v:.4f} must={must:.4f} match={m}")
print(f"ANCHOR_ALL match={ok}")
if not ok: raise SystemExit(1)
print(f"TRIALS param_search=0 cells=5 seeds_per_cell={NSEED} paths={5*NSEED} segments=2022,2024Q1(+2021-23/2024-26 context)")
print("NOTE1788 description only, bear segments defined by calendar (2022 full year, 2024Q1) ex post; segment factor vs prior close, "
      "intra_mdd from segment start, trough vs pre-segment peak; eqw=no-cost main-board daily equal weight incl ST/low-price (1710 calibre), "
      "not PIT-filtered; other lines (W4/panic/cold8 etc) NOT run here, any citation unverified; no split-half, no passing verdict (292); "
      "slip0.1% assumed unverified; delist coverage unverified; data ends 2026-11-30")
print(f"ELAPSED s={time.time()-T_START:.1f}")
