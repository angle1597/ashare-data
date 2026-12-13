"""1780 delist-pre60 share & terminal impact, 62 single-ticket engine (1765/1777 verbatim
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
for f in (f"{W}/data/cache_full5_v2.npz",f"{W}/bs_aligned_v2.npz",f"{W}/data/meta.csv"):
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

# ---------- delist list (355/337 calibre) ----------
sym_idx={s:i for i,s in enumerate(syms)}
rows=list(csv.DictReader(open(f"{W}/data/meta.csv",encoding="utf-8")))
def norm_code(c):  # sh.600000 -> sh600000 style as in syms (check both)
    return c.replace(".","")
meta={}
for r in rows: meta[norm_code(r["code"])]=r
print(f"META rows={len(rows)} sym_example={syms[:3]} meta_key_example={list(meta)[:3]} sym_in_meta={sum(s in meta for s in syms)}/{N}")
delist=np.zeros(N,bool); out_idx=np.full(N,-10**9,int); out_date=[""]*N
n_status0=n_main=n_ge2021=0
for s,i in sym_idx.items():
    r=meta.get(s)
    if not r or r["status"]!="0" or not r["outDate"]: continue
    n_status0+=1
    if not main[i]: continue
    n_main+=1
    if r["outDate"]<"2021-01-01": continue
    n_ge2021+=1; delist[i]=True; out_date[i]=r["outDate"]
    # first panel day >= outDate (355: outDate trading-day index)
    cand=[t for t,x in enumerate(days) if x>=r["outDate"]]
    out_idx[i]=cand[0] if cand else T  # after panel end
last_tr=np.full(N,-1,int)
for i in range(N):
    idx=np.where(traded[:,i])[0]
    if len(idx): last_tr[i]=idx[-1]
dl=np.where(delist)[0]
print(f"DELIST_FUNNEL meta_status0_out={n_status0} main={n_main} out>=2021-01-01={n_ge2021} in_panel={len(dl)} "
      f"with_trades={int((last_tr[dl]>=0).sum())} no_trades={int((last_tr[dl]<0).sum())} "
      f"out<=2026-11-30={int(sum(out_date[i]<='2026-11-30' for i in dl))} out>2026-11-30={int(sum(out_date[i]>'2026-11-30' for i in dl))} "
      f"out_after_panel={int((out_idx[dl]>=T).sum())}")
gap=[out_idx[i]-last_tr[i] for i in dl if last_tr[i]>=0 and out_idx[i]<T]
print(f"DELIST_GAP out_idx_minus_last_traded n={len(gap)} med={np.median(gap):.0f} p90={np.percentile(gap,90):.0f} min={min(gap)} max={max(gap)}")
print("DELIST_COVERAGE announcement-level verification NOT done; meta/Baostock calibre only, coverage UNVERIFIED (355/337/1603)")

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
    eq=np.zeros(e0-s0+1); ntr=att=blk=sub=nosub=skip=entries=hold_days=0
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
        hold_days+=1 if hold>=0 else 0
        v=(cash*P[t,hold]/P[ent,hold] if kind=="flat" else leftover+notional*P[t,hold]/P[ent,hold]) if hold>=0 else cash
        eq[t-s0]=v if kind=="flat" else v/float(param[0])
    open_factor=float(P[e0,hold]/P[ent,hold]) if hold>=0 else 1.0
    open_stock=int(hold)
    return eq,dict(ntr=ntr,att=att,blk=blk,sub=sub,nosub=nosub,skip=skip,entries=entries,
                   hold_days=hold_days,trades=trades,open_factor=open_factor,open_stock=open_stock)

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
mret_x,above_x,elig_x,mask_x=half_setup(~delist)  # ex-delist universe (lookahead)
cands_f=cold_cands(mask_f,elig_f,above_f); cands_x=cold_cands(mask_x,elig_x,above_x)
for nm,cd,el,mk,ab in [("base",cands_f,elig_f,mask_f,above_f),("exdelist",cands_x,elig_x,mask_x,above_x)]:
    sizes=[len(cd[t]) for t in range(s0,e0) if cd[t] is not None]
    print(f"FUNNEL {nm} elig_days_med={np.median(el[s0:e0].sum(1)):.0f} mask_days_med={np.median(mk[s0:e0].sum(1)):.0f} "
          f"gate_days={int(ab[s0:e0].sum())}/{e0-s0} cand_days={len(sizes)} pool_med={np.median(sizes):.0f} pool_total={sum(sizes)}")
eqw=np.cumprod(1+mret_f[s0:e0+1]); eqw_x=np.cumprod(1+mret_x[s0:e0+1])
def mdd1(v):
    ext=np.concatenate([[1.0],v]); return float((ext/np.maximum.accumulate(ext)-1).min())
print(f"EQW base terminal={eqw[-1]:.4f} mdd={mdd1(eqw):.4f} | exdelist terminal={eqw_x[-1]:.4f} mdd={mdd1(eqw_x):.4f} nweeks={len(GROUPS)}")
we=weekly_from(eqw[None,:])[0]

# ---------- pre60 shares by layer (base) ----------
tt=np.arange(s0,e0+1)[:,None]
pre60_out=delist[None,:]&((out_idx[None,:]-tt)>0)&((out_idx[None,:]-tt)<=60)
pre60_last=delist[None,:]&(last_tr[None,:]>=0)&((last_tr[None,:]-tt)>0)&((last_tr[None,:]-tt)<=60)
def layer(name,mask2d):
    tot=int(mask2d.sum()); ev=int((mask2d&delist[None,:]).sum())
    p_out=int((mask2d&pre60_out).sum()); p_last=int((mask2d&pre60_last).sum())
    print(f"LAYER {name} total={tot} ever_delist={ev} share={ev/max(tot,1):.6f} "
          f"pre60_out={p_out} share={p_out/max(tot,1):.6f} pre60_last={p_last} share={p_last/max(tot,1):.6f}")
    return tot,ev,p_out,p_last
win=slice(s0,e0+1)
layer("main_traded_stockdays",(main[None,:]&traded[win]))
layer("elig_stockdays",elig_f[win]); layer("mask_stockdays",mask_f[win])
cand_mask=np.zeros((e0-s0+1,N),bool)
for t in range(s0,e0):
    if cands_f[t] is not None: cand_mask[t-s0,cands_f[t]]=True
layer("candidate_stockdays_entryday",cand_mask)
# candidate signal-day (t-1) variant
cand_sig=np.zeros((e0-s0+1,N),bool)
for t in range(s0,e0):
    if cands_f[t] is not None: cand_sig[t-1-s0,cands_f[t]]=True
layer("candidate_stockdays_signalday",cand_sig)

# ---------- run cells ----------
CELLS=[("base_flat",cands_f,"flat",0.005),("base_lot_10000",cands_f,"real_lot",(10000.0,0.001)),
       ("base_lot_100000",cands_f,"real_lot",(100000.0,0.001)),
       ("exdelist_flat",cands_x,"flat",0.005),("exdelist_lot_10000",cands_x,"real_lot",(10000.0,0.001)),
       ("exdelist_lot_100000",cands_x,"real_lot",(100000.0,0.001))]
RES={}
for name,cands,kind,param in CELLS:
    curves=np.empty((NSEED,e0-s0+1)); sts=[]
    for k in range(NSEED):
        eq,st=run_one(k,cands,kind,param); curves[k]=eq; sts.append(st)
    fin=curves[:,-1].copy(); tiers={}
    if kind=="flat":
        for cost in (0.0025,0.005,0.01):
            tiers[cost]=np.array([np.prod([1+r-cost for _,_,_,r in st["trades"]],initial=1.0)*st["open_factor"] for st in sts])
        print(f"RECON {name} flat05_vs_curve_maxerr={np.abs(tiers[0.005]-fin).max():.2e}")
    ext=np.hstack([np.ones((NSEED,1)),curves]); mdd=(ext/np.maximum.accumulate(ext,1)-1).min(1)
    w=weekly_from(curves); t0=w.mean(1)/(w.std(1,ddof=1)/np.sqrt(w.shape[1]))
    dw=w-we[None,:]; te=dw.mean(1)/(dw.std(1,ddof=1)/np.sqrt(dw.shape[1]))
    segs,yrs=seg_year(curves)
    RES[name]=dict(fin=fin,tiers=tiers,mdd=mdd,sts=sts,curves=curves)
    print(f"CELL {name} TERM {q(fin)} frac_below1={(fin<1).mean():.4f} frac_ge2={(fin>=2).mean():.4f} "
          f"open_at_end={sum(st['open_stock']>=0 for st in sts)}")
    for cost in (0.0025,0.005,0.01):
        if kind=="flat": print(f"TIER {name} cost={cost} {q(tiers[cost])}")
    print(f"MDD {name} {q(mdd)}")
    print(f"SEG {name} 2021-23={segs[0]:.4f} 2024-26={segs[1]:.4f} "+" ".join(f"{2021+i}={y:.4f}" for i,y in enumerate(yrs)))
    print(f"WKT {name} vs0 med={np.median(t0):.3f} p10={np.percentile(t0,10):.3f} | vsEQWbase med={np.median(te):.3f} p10={np.percentile(te,10):.3f} nweeks={len(GROUPS)}")
    for f in ("ntr","entries","att","skip","hold_days"):
        v=np.array([st[f] for st in sts],float); print(f"TURN {name} {f} med={np.median(v):.0f} min={v.min():.0f} max={v.max():.0f}")
# anchors (1765, 30 seeds)
ANCH=[("base_flat_tier0025",np.median(RES['base_flat']['tiers'][0.0025]),2.9899),
      ("base_flat_tier005",np.median(RES['base_flat']['tiers'][0.005]),2.3442),
      ("base_flat_tier01",np.median(RES['base_flat']['tiers'][0.01]),1.4380),
      ("base_lot_10000",np.median(RES['base_lot_10000']['fin']),2.4260),
      ("base_lot_100000",np.median(RES['base_lot_100000']['fin']),2.7549),
      ("eqw",eqw[-1],1.3631)]
ok=True
for nm,v,must in ANCH:
    m=abs(v-must)<0.00005; ok&=m; print(f"ANCHOR {nm} med={v:.4f} must={must:.4f} match={m}")
print(f"ANCHOR_ALL match={ok}")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)

# ---------- entry-layer pre60 (base flat trades; lot entries may differ by skip) ----------
for cell in ("base_flat","base_lot_10000","base_lot_100000","exdelist_flat"):
    sts=RES[cell]["sts"]; alltr=[(k,)+tr for k,st in enumerate(sts) for tr in st["trades"]]
    tot=len(alltr); ev=[x for x in alltr if delist[x[1]]]
    p_out=[x for x in alltr if delist[x[1]] and 0<out_idx[x[1]]-x[2]<=60]
    p_last=[x for x in alltr if delist[x[1]] and last_tr[x[1]]>=0 and 0<last_tr[x[1]]-x[2]<=60]
    hold_ov=[x for x in alltr if delist[x[1]] and x[2]<=out_idx[x[1]]<=x[3]+60 and out_idx[x[1]]>x[2]]
    cross=[x for x in alltr if delist[x[1]] and x[2]<out_idx[x[1]]<=x[3]]
    per_seed_pre=[sum(1 for tr in st["trades"] if delist[tr[0]] and 0<out_idx[tr[0]]-tr[1]<=60) for st in sts]
    per_seed_ev=[sum(1 for tr in st["trades"] if delist[tr[0]]) for st in sts]
    uniq_ev=len(set(x[1] for x in ev))
    if ev:
        dist_out=[out_idx[x[1]]-x[2] for x in ev]; dist_last=[last_tr[x[1]]-x[2] for x in ev if last_tr[x[1]]>=0]
        print(f"ENTRY {cell} pooled_trades={tot} per_seed_med={np.median([len(st['trades']) for st in sts]):.0f} "
              f"ever_delist={len(ev)} share={len(ev)/tot:.6f} uniq_stocks={uniq_ev} per_seed_ever_med={np.median(per_seed_ev):.0f} "
              f"pre60_out={len(p_out)} share={len(p_out)/tot:.6f} pre60_last={len(p_last)} hold_overlap_pre60window={len(hold_ov)} cross_out={len(cross)} "
              f"per_seed_pre60_min/med/max={min(per_seed_pre)}/{np.median(per_seed_pre):.0f}/{max(per_seed_pre)} "
              f"dist_entry_to_out min={min(dist_out)} med={np.median(dist_out):.0f} dist_to_last min={min(dist_last)} med={np.median(dist_last):.0f} "
              f"ever_gross_mean={np.mean([x[4] for x in ev]):.4f} ever_gross_med={np.median([x[4] for x in ev]):.4f}")
        nearest=sorted(ev,key=lambda x:out_idx[x[1]]-x[2])[:5]
        for k,i,ent,ex,r in nearest:
            print(f"NEAREST {cell} seed={k} sym={syms[i]} entry={days[ent]} exit={days[ex]} gross={r:.4f} outDate={out_date[i]} dist_out={out_idx[i]-ent} last_traded={days[last_tr[i]] if last_tr[i]>=0 else 'none'} dist_last={last_tr[i]-ent}")
    else:
        print(f"ENTRY {cell} pooled_trades={tot} ever_delist=0 share=0.000000 pre60_out={len(p_out)} pre60_last={len(p_last)}")

# ---------- attribution removal (base flat, cash-flat no replacement) ----------
sts=RES["base_flat"]["sts"]
for label,pred in [("drop_pre60_out",lambda i,ent: delist[i] and 0<out_idx[i]-ent<=60),
                   ("drop_pre60_last",lambda i,ent: delist[i] and last_tr[i]>=0 and 0<last_tr[i]-ent<=60),
                   ("drop_ever_delist",lambda i,ent: bool(delist[i]))]:
    for cost in (0.0025,0.005,0.01):
        base=np.array([np.prod([1+r-cost for _,_,_,r in st["trades"]],initial=1.0)*st["open_factor"] for st in sts])
        adj=np.array([np.prod([1+r-cost for i,ent,_,r in st["trades"] if not pred(i,ent)],initial=1.0)*st["open_factor"] for st in sts])
        dropped=sum(1 for st in sts for i,ent,_,_ in st["trades"] if pred(i,ent))
        print(f"ATTRIB {label} cost={cost} dropped_pooled={dropped} base_med={np.median(base):.4f} adj_med={np.median(adj):.4f} "
              f"diff_med={np.median(adj)-np.median(base):+.4f} ratio_med={np.median(adj)/np.median(base):.4f} "
              f"paired_ratio {q(adj/base)}")

# ---------- base vs exdelist paired ----------
for b,x in [("base_flat","exdelist_flat"),("base_lot_10000","exdelist_lot_10000"),("base_lot_100000","exdelist_lot_100000")]:
    if b=="base_flat":
        for cost in (0.0025,0.005,0.01):
            bv,xv=RES[b]["tiers"][cost],RES[x]["tiers"][cost]
            print(f"PAIR exdelist_minus_base cost={cost} base_med={np.median(bv):.4f} ex_med={np.median(xv):.4f} "
                  f"diff_med={np.median(xv)-np.median(bv):+.4f} ratio_med={np.median(xv)/np.median(bv):.4f} paired_ratio {q(xv/bv)} frac_ex_gt={(xv>bv).mean():.4f}")
    bv,xv=RES[b]["fin"],RES[x]["fin"]
    print(f"PAIR {x}_minus_{b} base_med={np.median(bv):.4f} ex_med={np.median(xv):.4f} diff_med={np.median(xv)-np.median(bv):+.4f} "
          f"ratio_med={np.median(xv)/np.median(bv):.4f} paired_ratio {q(xv/bv)} frac_ex_gt={(xv>bv).mean():.4f}")
print(f"TRIALS param_search=0 cells=6 seeds_per_cell={NSEED} paths={6*NSEED} variants=base/exdelist-universe(lookahead)/attribution-drop")
print("NOTE1780 description only: delist list meta calibre, announcement coverage UNVERIFIED; ex-delist universe uses future "
      "delist status (lookahead, survivorship diagnostic, not tradable); attribution drop is cash-flat no-replacement, not a rerun; "
      "pre60=0<delist_idx-t<=60 trading days; no split-half, no passing verdict (292); slip0.1% assumed unverified; 2026=Jan-Nov")
print(f"ELAPSED s={time.time()-T_START:.1f}")
