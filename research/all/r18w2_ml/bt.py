# 组合回测：周五版（持1/2周）与任意交易日版（固定3/5/10日，或得分跌出前N%卖）
import numpy as np,pandas as pd,json,sys
b=np.load('base.npz',allow_pickle=True)
Rc=b['Rc'].astype(float);C=b['C'];elig=b['elig'];buy=b['buy'];sealLD=b['sealLD'];days=np.array(b['days']);mret=np.nan_to_num(b['mret'])
T,N=Rc.shape; CL=np.cumsum(np.log1p(np.nan_to_num(Rc)),0)
fwd=lambda t,e:np.exp(CL[e]-CL[t])-1
def spear(a,b): return np.corrcoef(pd.Series(a).rank().values,pd.Series(b).rank().values)[0,1]
COSTS=[0.0025,0.005]; MODELS='ABC'
def stats(dates,eq):
    eq=np.asarray(eq,float); d=pd.to_datetime(dates); yrs=(d[-1]-d[0]).days/365.25
    cagr=eq[-1]**(1/yrs)-1; dd=(eq/np.maximum.accumulate(eq)-1).min()
    s=pd.Series(eq,index=d); yr={}
    for y in sorted(set(d.year)):
        prev=s[s.index.year<y]; base=prev.iloc[-1] if len(prev) else s.iloc[0]
        yr[str(y)]=round(s[s.index.year==y].iloc[-1]/base-1,4)
    def seg(a,z):
        ss=s[(s.index>=a)&(s.index<=z)]; prev=s[s.index<a]; base=prev.iloc[-1] if len(prev) else ss.iloc[0]
        return round(ss.iloc[-1]/base-1,4) if len(ss) else None
    return dict(start=str(d[0].date()),end=str(d[-1].date()),mult=round(eq[-1],3),cagr=round(cagr,4),mdd=round(dd,4),
                x5=round((1+cagr)**5,2),years=yr,neg_years=sum(v<0 for v in yr.values()),
                seg2023=seg('2023-01-01','2023-12-31'),seg2024_26=seg('2024-01-01','2026-12-31'))
out={}
# ---------------- 周五版 ----------------
import os
WF=os.environ.get('WF','scores_weekly.npz'); w=np.load(WF); wt=w['t'];we=w['e']
oos=[i for i in range(len(wt)) if np.isfinite(w['A'][i]).any() and we[i]>=0]
W0=oos[0]
ic={};hit={}
for m in MODELS:
    S=w[m]; ics=[];h30=[];h10p=[]
    for i in oos:
        t,e=wt[i],we[i]; idx=np.where(buy[t]&np.isfinite(S[i]))[0]; f=fwd(t,e)[idx]; s=S[i,idx]
        ics.append(spear(s,f))
        r=pd.Series(f).rank(ascending=False).values; top=np.argsort(-s)[:10]
        h30.append((r[top]<=30).mean()); h10p.append((r[top]<=0.1*len(f)).mean())
    ics=np.array(ics); ic[m]=dict(mean=round(ics.mean(),4),t=round(ics.mean()/ics.std()*np.sqrt(len(ics)),2),pos=round((ics>0).mean(),3),
        n=len(ics),top10_in_top30=round(np.mean(h30),4),top10_in_top10pct=round(np.mean(h10p),4),
        by_year={str(y):round(np.nanmean(ics[[days[wt[i]][:4]==str(y) for i in oos]]),4) for y in sorted(set(int(days[wt[i]][:4]) for i in oos))})
out['weekly_ic']=ic
def wsim(S,K,h,cost):
    # h个错开的子组合，每个每h周换仓；按周收盘记净值
    pts=[wt[i] for i in oos]+[we[oos[-1]]]
    tr=[dict(v=1.0/h,stk=None,t=None) for _ in range(h)]; eq=[1.0]; ntr=0
    for k,i in enumerate(oos):
        t=wt[i]
        for j,x in enumerate(tr):
            if (k-j)%h==0 or (k==0):
                if x['stk'] is not None: x['v']*=np.mean(1+fwd(x['t'],t)[x['stk']])*(1-cost); ntr+=len(x['stk'])
                if (k-j)%h==0:
                    idx=np.where(buy[t]&np.isfinite(S[i]))[0]; x['stk']=idx[np.argsort(-S[i,idx])[:K]]; x['t']=t
        e=we[i]; eq.append(sum(x['v']*(np.mean(1+fwd(x['t'],e)[x['stk']]) if x['stk'] is not None else 1) for x in tr))
    eq=np.array(eq); eq[-1]*= (1-cost)  # 期末平仓
    return pts,eq
res=[]
for m in MODELS:
    for K in [1,3,5,10]:
        for h in [1,2]:
            for c in COSTS:
                d,eq=wsim(w[m],K,h,c); st=stats(days[d],eq); res.append(dict(ver='周五',model=m,K=K,hold=f'{h}周',cost=c,**st))
# 基准：主板等权（可买宇宙），同区间
bm=[1.0]
for i in oos: t,e=wt[i],we[i]; idx=np.where(buy[t])[0]; bm.append(bm[-1]*(1+np.mean(fwd(t,e)[idx])))
out['weekly_bench']=stats(days[[wt[i] for i in oos]+[we[oos[-1]]]],bm)
if os.environ.get('WEEKLY_ONLY'):
    pd.DataFrame(res).to_csv('bt_weekly'+WF[14:-4]+'.csv',index=False); json.dump(out,open('bt_summary'+WF[14:-4]+'.json','w'),ensure_ascii=False,indent=1,default=float); raise SystemExit
# ---------------- 任意交易日版 ----------------
dsc=np.load('scores_daily.npz')
D0=min(t for t in range(T) if np.isfinite(dsc['A'][t]).any())
ic={}
for m in MODELS:
    S=dsc[m]; ics=[]; h30=[]
    for t in range(D0,T-5):
        idx=np.where(buy[t]&np.isfinite(S[t]))[0]; f=fwd(t,t+5)[idx]; s=S[t,idx]
        ics.append(spear(s,f))
        r=pd.Series(f).rank(ascending=False).values; h30.append((r[np.argsort(-s)[:10]]<=30).mean())
    ics=np.array(ics); nov=ics[::5]
    ic[m]=dict(mean=round(ics.mean(),4),t_nonoverlap=round(nov.mean()/nov.std()*np.sqrt(len(nov)),2),pos=round((ics>0).mean(),3),n=len(ics),top10_in_top30_5d=round(np.mean(h30),4))
out['daily_ic']=ic
def rankpct(S):
    rp=np.full(S.shape,np.nan)
    for t in range(D0,T):
        idx=np.where(np.isfinite(S[t]))[0]
        if len(idx): rp[t,idx]=(pd.Series(-S[t,idx]).rank().values)/len(idx)
    return rp
def dsim(S,rp,K,rule,par):
    slots=[dict(v=np.array([1.0/K]*len(COSTS)),s=-1,t0=-1) for _ in range(K)]; eq=[];hold=[];ntr=0
    for t in range(D0,T):
        for x in slots:
            if x['s']>=0 and t>x['t0']:
                r=Rc[t,x['s']]; x['v']*=1+(0 if not np.isfinite(r) else r)
        for x in slots:
            if x['s']<0 or t<=x['t0']: continue
            s=x['s']
            if not elig[t,s] and not np.isfinite(C[t,s]): sell=True     # 退市/停牌无价：按最后价了结
            elif sealLD[t,s]: sell=False
            elif rule=='fix': sell=(t-x['t0'])>=par
            else: sell=not(np.isfinite(rp[t,s]) and rp[t,s]<=par)
            if sell: x['v']=x['v']*(1-np.array(COSTS)); hold.append(t-x['t0']); x['s']=-1; ntr+=1
        free=[x for x in slots if x['s']<0]
        if free and t<T-1:
            held={x['s'] for x in slots}
            idx=np.where(buy[t]&np.isfinite(S[t]))[0]; idx=idx[np.argsort(-S[t,idx])]
            cand=[s for s in idx[:K+len(held)+5] if s not in held]
            for x,s in zip(free,cand): x['s']=s; x['t0']=t
        eq.append(sum(x['v'] for x in slots))
    eq=np.array(eq)
    return eq,ntr,np.mean(hold) if hold else np.nan
dres=[]
for m in MODELS:
    S=dsc[m]; rp=rankpct(S)
    for K in [1,3,5,10]:
        for rule,par,lab in [('fix',3,'固定3日'),('fix',5,'固定5日'),('fix',10,'固定10日'),('rk',0.02,'跌出前2%卖'),('rk',0.05,'跌出前5%卖'),('rk',0.10,'跌出前10%卖'),('rk',0.20,'跌出前20%卖')]:
            eq,ntr,ah=dsim(S,rp,K,rule,par)
            for j,c in enumerate(COSTS):
                st=stats(days[D0:T],eq[:,j]); dres.append(dict(ver='任意日',model=m,K=K,hold=lab,cost=c,trades=ntr,avg_hold=round(ah,1),**st))
    print('daily',m,'done',flush=True)
bm=np.cumprod(1+mret[D0:T]); out['daily_bench']=stats(days[D0:T],bm)
pd.DataFrame(res).to_csv('bt_weekly.csv',index=False); pd.DataFrame(dres).to_csv('bt_daily.csv',index=False)
json.dump(out,open('bt_summary.json','w'),ensure_ascii=False,indent=1,default=float)
print(json.dumps(out,ensure_ascii=False,default=float)[:4000])
