"""624 cold-pool capital capacity at 5%/10% participation caps. Candidate/panel construction copied verbatim from 619/run.py lines 1-65 (9y panel elig/mask, gate above[s], s=t-1, buy t close skip sealed LU/suspended, sell +10d close defer sealed LD/suspended <=60d, gate-open events only). Amount is panel-implied: AMT=Cf*V in 619 units; yuan estimate = AMT*100 assuming V in lots (hands, cf 18w-work/20_cost_split.py note) and Cf=adjusted close, NOT official amount/VWAP -> unverified. No impact function assumed; caps are participation limits only. Paper only."""
import os, hashlib, time, datetime as _dt
import numpy as np, pandas as pd
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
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
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
exit_idx=np.full((T,N),T-1,dtype=int); ok_exit=traded&~dnS
for t in range(T-11,-1,-1):
    e=t+10; ex=np.full(N,e); bad_e=~ok_exit[e]
    for k in range(e+1,min(e+61,T)):
        fix=bad_e&ok_exit[k]; ex=np.where(fix,k,ex); bad_e=bad_e&~ok_exit[k]
        if not bad_e.any(): break
    exit_idx[t]=ex
cand_cold=np.zeros_like(mask)
cand_cold[1:]=mask[:-1]&traded[1:]&~luS[1:]
ev_cold=[np.array([]) for _ in range(T)]
for t in range(1,T-1):
    idx=np.where(cand_cold[t])[0]
    if len(idx): ev_cold[t]=P[exit_idx[t,idx],idx]/P[t,idx]-1.0
gate_open_entry=np.zeros(T,bool); gate_open_entry[1:]=above[:-1]

# ---- 624 capacity analysis ----
import datetime as _dt
ev_t=[]; ev_i=[]; ev_gross=[]
for t in range(1,T-1):
    if gate_open_entry[t] and len(ev_cold[t]):
        idx=np.where(cand_cold[t])[0]; assert len(idx)==len(ev_cold[t])
        ev_t.extend([t]*len(idx)); ev_i.extend(idx.tolist()); ev_gross.extend(ev_cold[t].tolist())
ev_t=np.array(ev_t); ev_i=np.array(ev_i); ev_gross=np.array(ev_gross); ev_net=ev_gross-0.005
years=np.array([int(days[t][:4]) for t in ev_t])
wk=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in ev_t])
# yuan estimate = AMT*100 (V in lots assumed, Cf adjusted close; unverified, see docstring)
amt_sig=AMT[ev_t-1,ev_i]*100.0        # signal day s=t-1, ex-ante known
amt_entry=AMT[ev_t,ev_i]*100.0        # entry day t, ex-post reference only
amt20_sig=amt20[ev_t-1,ev_i]*100.0    # 20d mean incl signal day, ex-ante
ex_t=exit_idx[ev_t,ev_i]
amt_exit=AMT[ex_t,ev_i]*100.0         # exit day, ex-post sell-side reference
assert len(ev_net)==7923, len(ev_net)
print(f"REPRO n={len(ev_net)} entry_days={len(np.unique(ev_t))} weeks={len(np.unique(wk))} net_mean={ev_net.mean()*100:+.3f}% net_med={np.median(ev_net)*100:+.3f}% win={(ev_net>0).mean()*100:.1f}% entry_range={days[ev_t.min()]}..{days[ev_t.max()]} (619/593 ref n=7923 mean~+0.104% med~-0.230%)")
print("AMOUNT_DEF yuan_est=AMT*100=Cf*V*100, V assumed lots(hands), Cf adjusted close not raw/VWAP, official amount field absent -> UNVERIFIED; ranking/percentiles unaffected by x100, yuan levels conditional on unit assumption")
def qw(x):  # quantiles in wan yuan
    qs=[.05,.10,.25,.50,.75,.90,.95]
    return " ".join(f"p{int(q*100)}={np.quantile(x,q)/1e4:.1f}" for q in qs)+f" mean={x.mean()/1e4:.1f} min={x.min()/1e4:.2f} max={x.max()/1e4:.1f}"
for lab,x in [("amt_sig",amt_sig),("amt_entry",amt_entry),("amt20_sig",amt20_sig),("amt_exit",amt_exit)]:
    print(f"AMT_WAN {lab} {qw(x)}")
print(f"AMT_RATIO entry/sig median={np.median(amt_entry/amt_sig):.3f} p10={np.quantile(amt_entry/amt_sig,.1):.3f} p90={np.quantile(amt_entry/amt_sig,.9):.3f}; sig/amt20_sig median={np.median(amt_sig/amt20_sig):.3f}")
def cluster_t(sel):
    x=ev_net[sel]; w=wk[sel]; m=x.mean(); resid=x-m
    S=pd.Series(resid).groupby(w).sum().values; G=len(S)
    se=np.sqrt((G/(G-1))*np.sum(S**2)/len(x)**2)
    return m,se,m/se,G
for lab,sel in [("all",np.ones(len(ev_net),bool)),("2021-23",(years>=2021)&(years<=2023)),("2024-26",years>=2024)]:
    m,se,tt,G=cluster_t(sel)
    print(f"SEG {lab} n={int(sel.sum())} weeks={G} net_mean@0.5%={m*100:+.3f}% mean@0.25%={(m+0.0025)*100:+.3f}% mean@1%={(m-0.005)*100:+.3f}% week_cluster_se={se*100:.3f}% week_cluster_t={tt:+.3f}")
for y in range(2018,2027):
    sel=years==y
    if sel.sum():
        m,se,tt,G=cluster_t(sel)
        print(f"YEAR {y} n={int(sel.sum())} weeks={G} net_mean={m*100:+.3f}% week_cluster_t={tt:+.3f} amt_sig_med_wan={np.median(amt_sig[sel])/1e4:.1f} amt_sig_p10_wan={np.quantile(amt_sig[sel],.1)/1e4:.1f}")
print("\n=== single-ticket cap = rate x amount (wan yuan), signal-day primary ===")
for rate in (0.05,0.10):
    for lab,x in [("sig",amt_sig),("entry",amt_entry),("amt20_sig",amt20_sig),("exit",amt_exit)]:
        print(f"CAP rate={rate*100:.0f}% base={lab} {qw(rate*x)}")
print("\n=== over-limit share: order=capital/slots vs rate x amount ===")
for rate in (0.05,0.10):
    for cap in (1e5,1e6,1e7):
        for slots in (1,8):
            order=cap/slots
            print(f"OVER rate={rate*100:.0f}% capital_wan={cap/1e4:.0f} slots={slots} order_wan={order/1e4:.2f} "
                  f"over_sig={(order>rate*amt_sig).mean()*100:.2f}% over_entry={(order>rate*amt_entry).mean()*100:.2f}% "
                  f"over_amt20sig={(order>rate*amt20_sig).mean()*100:.2f}% over_exit_sell={(order>rate*amt_exit).mean()*100:.2f}% "
                  f"participation_sig_med={np.median(order/amt_sig)*100:.3f}% p90={np.quantile(order/amt_sig,.9)*100:.3f}% p99={np.quantile(order/amt_sig,.99)*100:.3f}%")
print("\n=== implied max capital per event (slots x rate x amt_sig, wan yuan) ===")
for rate in (0.05,0.10):
    for slots in (1,8):
        print(f"MAXCAP rate={rate*100:.0f}% slots={slots} {qw(slots*rate*amt_sig)}")
# per entry-day portfolio capacity
day_rows=[]
for t in np.unique(ev_t):
    a=amt_sig[ev_t==t]; a_sorted=np.sort(a)
    row=dict(t=t,n=len(a),sum=a.sum(),mn=a.min(),med=np.median(a))
    if len(a)>=8: row['eq8_best']=8*a_sorted[-8]  # 8 most liquid, equal weight, weakest of the 8 binds (x rate later)
    day_rows.append(row)
nd=np.array([r['n'] for r in day_rows],float)
print(f"\nCAND_PER_DAY days={len(day_rows)} mean={nd.mean():.2f} median={np.median(nd):.1f} p10={np.quantile(nd,.1):.1f} p90={np.quantile(nd,.9):.1f} min={nd.min():.0f} max={nd.max():.0f} days_n>=8={(nd>=8).mean()*100:.1f}%")
for rate in (0.05,0.10):
    c_sum=np.array([rate*r['sum'] for r in day_rows])
    c_eq=np.array([rate*r['n']*r['mn'] for r in day_rows])
    c_eq8=np.array([rate*r['eq8_best'] for r in day_rows if 'eq8_best' in r])
    for lab,c in [("sum_all_unequal",c_sum),("eq_all_weakest_binds",c_eq),("eq8_most_liquid_upper",c_eq8)]:
        print(f"DAYCAP rate={rate*100:.0f}% {lab} days={len(c)} wan {qw(c)} "
              f"share_days_ge_10wan={(c>=1e5).mean()*100:.2f}% ge_100wan={(c>=1e6).mean()*100:.2f}% ge_1000wan={(c>=1e7).mean()*100:.2f}%")
    # mechanical rolling-10d: deploy 1/10 AUM per day into that day's cohort -> AUM cap = 10 x daily cohort cap
    for lab,c in [("roll10x_sum_all",10*c_sum),("roll10x_eq_all",10*c_eq),("roll10x_eq8_best",10*c_eq8)]:
        print(f"ROLLCAP rate={rate*100:.0f}% {lab} wan {qw(c)} share_days_ge_1000wan={(c>=1e7).mean()*100:.2f}% (mechanical x10, overlap/same-stock stacking/sell-side unverified)")
print("\n=== era capacity (signal-day base) ===")
for lab,sel in [("2018-20",years<=2020),("2021-23",(years>=2021)&(years<=2023)),("2024-26",years>=2024),("2025",years==2025),("2026",years==2026)]:
    a=amt_sig[sel]
    print(f"ERA {lab} n={int(sel.sum())} amt_sig_wan {qw(a)} cap5_med_wan={np.median(0.05*a)/1e4:.2f} "
          f"over_1000wan_8slots_5%={(1e7/8>0.05*a).mean()*100:.2f}% over_1000wan_8slots_10%={(1e7/8>0.10*a).mean()*100:.2f}% "
          f"over_100wan_1slot_5%={(1e6>0.05*a).mean()*100:.2f}% over_100wan_8slots_5%={(1e6/8>0.05*a).mean()*100:.2f}%")
print("\nTRIALS 1 frozen candidate rule (619 caliber); capacity grid = 2 rates x 3 capitals x 2 slot counts x 4 amount bases, all reported, 0 parameter sets selected, 0 filters derived")
print("NOTE participation cap is an assumed limit, not an impact estimate: no impact/slippage function assumed or fitted, fills at cap unverified; buy-side signal-day base is ex-ante, entry/exit bases ex-post; equal-all day capacity binds on weakest candidate, eq8-best is a most-liquid selection upper bound, sum-all assumes unequal sizing up to each cap; rolling x10 assumes 1/10 AUM deployed daily over 10d hold with no same-stock stacking and ignores sell-side caps; amount yuan levels unverified (Cf*V*100); survivorship/delisted unverified; overlapping events not a portfolio, no terminal/drawdown. Paper only, no candidate.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")
