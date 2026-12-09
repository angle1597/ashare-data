exec(open('gdhs_regime.py').read().split("S0=S.copy()")[0])
inst=pd.read_pickle('cache/inst_res.pkl')
pv=set(zip(inst[inst.g=='私募'].rp,inst[inst.g=='私募'].code))
qf=set(zip(inst[(inst.g=='QFII外资')].rp,inst[(inst.g=='QFII外资')].code))
ev=pd.read_pickle('cache/events5.pkl');import collections
evd=collections.defaultdict(list)
for c,_,ts,k,_t in ev: evd[c].append(pd.Timestamp(ts,unit='ms').strftime('%Y-%m-%d'))
U=R[(R.q==0)&(R.n<1e4)&(R.chg<-10)&R.dv].copy()
hp=set(inst.rp)
U=U[U.rp.isin(hp)]
U['pv']=[(a,b) in pv for a,b in zip(U.rp,U.code)]
U['qf']=[(a,b) in qf for a,b in zip(U.rp,U.code)]
U['ev']=[any(days[max(t-60,0)]<=x<=days[t] for x in evd.get(c,[])) for c,t in zip(U.code,U.t0)]
U['rg']=[rel[t]>0 for t in U.t0]
def fw(r,hz):
    t,i=r.t0,r.i
    if t+hz>=T: return np.nan
    return C[t+hz,i]/O[t,i]-1-np.nanmean((C[t+hz]/O[t]-1)[main])
for hz in (60,120): U[f'r{hz}']=U.apply(lambda r:fw(r,hz),axis=1)
def sh(x,l): print(f'{l}: n={len(x)} 60日超额{x.r60.mean()*100:+.1f}% 120日超额{x.r120.mean()*100:+.1f}% 中位{x.r120.median()*100:+.1f}%')
sh(U,'冷门池(有机构数据期)')
for col,nm in (('pv','有私募'),('qf','有外资'),('ev','60日内回购/增持公告'),('rg','小盘风格开')):
    sh(U[U[col]],nm);sh(U[~U[col]],'无'+nm)
sh(U[U.rg&(U.pv|U.ev)],'风格开+私募或公告')
