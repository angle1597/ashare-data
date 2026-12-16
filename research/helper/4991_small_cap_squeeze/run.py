import numpy as np, os, datetime, collections, math
BASE=os.path.expanduser("~/workspace/18w-work")
z=np.load(f"{BASE}/data/cache_full5_v2.npz",allow_pickle=True)
b=np.load(f"{BASE}/bs_aligned_v2.npz",allow_pickle=True)
O,C,H,L,V,DAYS,SYMS=z['O'],z['C'],z['H'],z['L'],z['V'],list(z['days']),list(z['syms'])
ISST,AMT=b['isST'],b['amt'].astype(float)
assert list(b['days'])==DAYS and list(b['syms'])==SYMS
T,N=C.shape
START=DAYS.index("2021-01-04")
def sealed_up(i,j):
    pc=C[i-1,j]
    return np.isfinite(O[i,j]) and np.isfinite(pc) and pc>0 and O[i,j]/pc-1>=0.098 and H[i,j]<=L[i,j]*1.001
def sealed_dn(i,j):
    pc=C[i-1,j]
    return np.isfinite(C[i,j]) and np.isfinite(pc) and pc>0 and C[i,j]/pc-1<=-0.098 and H[i,j]<=L[i,j]*1.001
def make_trade(t,j,hold):
    """signal t, entry t+1 open, exit close entry+hold-1, defer sealed limit-down. returns dict or reason"""
    e=t+1; x=e+hold-1
    if x>=T: return None,"exit_beyond_panel"
    if not (np.isfinite(O[e,j]) and O[e,j]>0): return None,"entry_no_open"
    if sealed_up(e,j): return None,"entry_sealed_up"
    defer=0
    while x<T and sealed_dn(x,j) and defer<10:
        x+=1; defer+=1
    if x>=T: return None,"exit_unresolved"
    if not (np.isfinite(C[x,j]) and C[x,j]>0):
        # delist/suspension: last finite close at/after e..x
        col=C[e:x+1,j]; fin=np.where(np.isfinite(col))[0]
        if len(fin)==0: return None,"exit_no_close"
        x=e+fin[-1]
        if x==e: return None,"exit_same_day_delist"
        return dict(t=t,e=e,x=x,j=j,gross=C[x,j]/O[e,j]-1,defer=defer,delist_exit=1),None
    return dict(t=t,e=e,x=x,j=j,gross=C[x,j]/O[e,j]-1,defer=defer,delist_exit=0),None
def eligible(t,j):
    return np.isfinite(C[t,j]) and C[t,j]>=3 and np.isfinite(AMT[t,j]) and not ISST[t,j] and not ISST[t+1,j]
def basket(trades,cost,seed):
    rng=np.random.default_rng(seed)
    tr=sorted(trades,key=lambda d:(d['e'],rng.random()))
    eq=1.0; last=-1; picked=[]; curve=[1.0]
    for d in tr:
        if d['e']>last:
            net=d['gross']-cost; eq*=1+net; picked.append(net); curve.append(eq); last=d['x']
    return eq,picked,curve
def weekly_t(trades,cost=0.005):
    wk=collections.defaultdict(list)
    for d in trades:
        y,w,_=datetime.date.fromisoformat(DAYS[d['e']]).isocalendar()
        wk[(y,w)].append(d['gross']-cost)
    m=np.array([np.mean(v) for v in wk.values()])
    if len(m)<3 or m.std(ddof=1)==0: return len(m),float('nan')
    return len(m),float(m.mean()/(m.std(ddof=1)/math.sqrt(len(m))))
def evaluate(trades,hold,label,control_pool):
    print(f"\n== {label} hold={hold} events={len(trades)} deferrals={sum(d['defer'] for d in trades)} delist_exit={sum(d['delist_exit'] for d in trades)}")
    if not trades: print("NO_TRADES"); return None
    gross=np.array([d['gross'] for d in trades])
    for cost in (0.0025,0.005,0.01):
        nets=gross-cost
        terms=np.array([basket(trades,cost,s)[0] for s in range(30)])
        print(f"cost={cost:.4f} mean={nets.mean():.6f} median={np.median(nets):.6f} win={(nets>0).mean():.4f} hit50={(nets>=0.5).mean():.4f} basket_med={np.median(terms):.4f} basket_p10={np.percentile(terms,10):.4f} basket_p90={np.percentile(terms,90):.4f}")
    terms=np.array([basket(trades,0.005,s)[0] for s in range(30)])
    seg={}
    for name,lo,hi in [("2021-2023",2021,2023),("2024-2026",2024,2026)]:
        sub=[d for d in trades if lo<=int(DAYS[d['e']][:4])<=hi]
        st=np.array([basket(sub,0.005,s)[0] for s in range(30)]) if sub else np.array([np.nan])
        seg[name]=float(np.median(st)); nw,wt=weekly_t(sub)
        print(f"seg {name} n={len(sub)} basket_med={seg[name]:.4f} weeks={nw} weekly_t={wt:.3f}")
    nw,wt=weekly_t(trades); print(f"weekly weeks={nw} weekly_t={wt:.3f}")
    # control: same entry-date counts, random eligible
    bydate=collections.Counter(d['e'] for d in trades)
    ctrl_terms=[]
    for s in range(1000,1030):
        rng=np.random.default_rng(s); ctr=[]
        for e,cnt in sorted(bydate.items()):
            pool=control_pool.get(e,[])
            if not pool: continue
            for _ in range(cnt):
                j=pool[rng.integers(len(pool))]
                d,why=make_trade(e-1,j,hold)
                if d: ctr.append(d)
        ctrl_terms.append(basket(ctr,0.005,s)[0] if ctr else np.nan)
    ctrl_med=float(np.nanmedian(ctrl_terms)); incr=float(np.median(terms)-ctrl_med)
    print(f"control basket_med={ctrl_med:.4f} increment={incr:.4f}")
    # resample: 30 seed baskets x17 bootstrap of picked nets
    rng=np.random.default_rng(7); boots=[]
    for s in range(30):
        _,picked,_=basket(trades,0.005,s)
        if not picked: continue
        p=np.array(picked)
        for _ in range(17):
            boots.append(np.prod(1+rng.choice(p,size=len(p),replace=True)))
    rp10=float(np.percentile(boots,10)) if boots else float('nan')
    print(f"resample_n={len(boots)} resample_p10={rp10:.4f} picked_seed0={len(basket(trades,0.005,0)[1])}")
    _,_,curve=basket(trades,0.005,0); curve=np.array(curve)
    dd=float(np.min(curve/np.maximum.accumulate(curve)-1))
    print(f"maxdd_seed0={dd:.4f}")
    lines=[np.median(terms)>1.44, seg["2021-2023"]>1 and seg["2024-2026"]>1,
           np.percentile(terms,10)>1.0, incr>0.2, rp10>1.0]
    print(f"five_lines median>1.44={lines[0]} segs>1={lines[1]} p10>1={lines[2]} incr>0.2={lines[3]} resamp_p10>1={lines[4]} => {sum(lines)}/5")
    return dict(lines=lines,terms=terms)
def control_pools():
    pools={}
    for t in range(START,T-1):
        ok=np.isfinite(C[t])&(C[t]>=3)&np.isfinite(AMT[t])&(~ISST[t])&(~ISST[t+1])&np.isfinite(O[t+1])
        pools[t+1]=list(np.where(ok)[0])
    return pools

print("4991 small_cap_squeeze")
print(f"panel {DAYS[0]}..{DAYS[-1]} {T}x{N} signal_start={DAYS[START]}")
# operationalization (this item, frozen): amt bottom30% cross-section among eligible;
# squeeze: range20=(maxH-minL)/meanC t-19..t <=0.15 AND range20 < range prior20 t-39..t-20;
# breakout: C[t] > max H[t-60..t-1]
from numpy.lib.stride_tricks import sliding_window_view
def roll_max(a,w):
    out=np.full_like(a,np.nan); out[w-1:]=np.nanmax(sliding_window_view(a,w,axis=0),axis=2); return out
def roll_min(a,w):
    out=np.full_like(a,np.nan); out[w-1:]=np.nanmin(sliding_window_view(a,w,axis=0),axis=2); return out
def roll_mean(a,w):
    out=np.full_like(a,np.nan); out[w-1:]=np.nanmean(sliding_window_view(a,w,axis=0),axis=2); return out
rng20=(roll_max(H,20)-roll_min(L,20))/roll_mean(C,20)
prior_rng=np.full((T,N),np.nan); prior_rng[20:]=rng20[:-20]
hi60=np.full((T,N),np.nan); hi60[60:]=roll_max(H,60)[:-60]  # max H[t-60..t-1]
elig=np.zeros((T,N),bool)
elig[:-1]=np.isfinite(C[:-1])&(C[:-1]>=3)&np.isfinite(AMT[:-1])&(~ISST[:-1])&(~ISST[1:])
lowamt=np.zeros((T,N),bool)
for t in range(START,T-1):
    idx=np.where(elig[t])[0]
    if len(idx)==0: continue
    thr=np.percentile(AMT[t,idx],30)
    lowamt[t,idx[AMT[t,idx]<=thr]]=True
squeeze=np.isfinite(rng20)&(rng20<=0.15)&np.isfinite(prior_rng)&(rng20<prior_rng)
breakout=np.isfinite(hi60)&np.isfinite(C)&(C>hi60)
for name,m in [("eligible",elig),("lowamt30",lowamt),("squeeze",squeeze),("breakout60",breakout)]:
    mm=m.copy(); mm[:START]=False; mm[T-1:]=False
    print(f"funnel {name}={int(mm.sum())}")
mask=elig&lowamt&squeeze&breakout; mask[:START]=False; mask[T-1:]=False
print(f"funnel all_signal={int(mask.sum())}")
pools=control_pools(); hold=10
trades=[]; reasons=collections.Counter()
ts,js=np.where(mask)
for t,j in zip(ts,js):
    d,why=make_trade(int(t),int(j),hold)
    if d: trades.append(d)
    else: reasons[why]+=1
print(f"hold10 funnel trades={len(trades)} excluded={dict(reasons)}")
res=evaluate(trades,hold,"A判定",pools)
if res and all(res['lines']):
    for parity in (0,1):
        sub=[d for d in trades if int(SYMS[d['j']][-1])%2==parity]
        evaluate(sub,hold,f"split_half_parity{parity}",pools)
else:
    print("five lines not all pass -> no split-half, formal_pass=0")
print("trials=1 (单一操作化定义,未扫阈值)")
