import numpy as np,pickle,collections,json
z=np.load('/tmp/r18w.npz');m=pickle.load(open('/tmp/r18w_meta.pkl','rb'))
W,WR,VAL,TOP,ind,LU,LUany,R=[z[k] for k in 'W WR VAL TOP ind LU LUany R'.split()]
bn,days=m['bn'],m['days'];K=len(W)-1  # drop partial last week
NB=len(bn);rng=np.random.default_rng(0)
yr=np.array([days[W[k]][:4] for k in range(len(W))])
out=collections.OrderedDict()
ks=[k for k in range(2,K) if TOP[k].sum()==30]   # signal weeks (week k ends at W[k]); need k+1<=K-1
ks=[k for k in ks if k+1<K]
# ---------- 1. concentration ----------
def stats(sel_ind):
  c=np.bincount(sel_ind,minlength=NB);return c.max(),(c>=2).sum(),(c**2).sum()/max(c.sum(),1)**2
obs=[];rnd=[]
for k in ks:
  pool=np.where(VAL[k]&(ind>=0))[0];top=np.where(TOP[k]&(ind>=0))[0];n=len(top)
  if n<10: continue
  obs.append(stats(ind[top])+(n,))
  rr=[stats(ind[rng.choice(pool,n,replace=False)]) for _ in range(200)]
  rnd.append(np.mean(rr,0))
obs=np.array(obs,float);rnd=np.array(rnd)
out['conc']=dict(weeks=len(obs),top30_with_ind=obs[:,3].mean(),max_obs=obs[:,0].mean(),max_rnd=rnd[:,0].mean(),
  n2_obs=obs[:,1].mean(),n2_rnd=rnd[:,1].mean(),hhi_obs=obs[:,2].mean(),hhi_rnd=rnd[:,2].mean(),
  frac_week_max_ge4_obs=(obs[:,0]>=4).mean())
# also share of top30 members in "hot" industries
# ---------- persistence: industry-week ----------
rows=[]  # k, industry, cnt_k, cnt_k1, size, base expected
for k in ks:
  vk=VAL[k]&(ind>=0);vk1=VAL[k+1]&(ind>=0)
  ck=np.bincount(ind[TOP[k]&(ind>=0)],minlength=NB);ck1=np.bincount(ind[TOP[k+1]&(ind>=0)],minlength=NB)
  sz1=np.bincount(ind[vk1],minlength=NB);n1=(TOP[k+1]&(ind>=0)).sum()
  for b in range(NB):
    if sz1[b]>0: rows.append((k,b,ck[b],ck1[b],sz1[b],n1*sz1[b]/vk1.sum()))
P=np.array(rows,float)
# per-industry baseline rate of >=1 next week (unconditional)
def persist(cond):
  r=dict(n=int(cond.sum()),p_ge1=(P[cond,3]>=1).mean(),p_ge2=(P[cond,3]>=2).mean(),mean_cnt=P[cond,3].mean(),exp_cnt_random=P[cond,5].mean())
  # industry-matched baseline: each industry's unconditional rate, weighted by events
  base1={b:(P[P[:,1]==b,3]>=1).mean() for b in range(NB) if (P[:,1]==b).any()}
  base2={b:(P[P[:,1]==b,3]>=2).mean() for b in range(NB) if (P[:,1]==b).any()}
  r['base_ge1_same_ind']=np.mean([base1[int(b)] for b in P[cond,1]]);r['base_ge2_same_ind']=np.mean([base2[int(b)] for b in P[cond,1]])
  return r
out['persist']={'本周>=2只':persist(P[:,2]>=2),'本周>=3只':persist(P[:,2]>=3),'本周恰1只':persist(P[:,2]==1),'本周0只':persist(P[:,2]==0),'全部':persist(P[:,2]>=0)}
for per,(a,b) in {'2021-23':('2021','2023'),'2024-26':('2024','2026')}.items():
  yy=np.array([yr[int(k)] for k in P[:,0]]);mk=(yy>=a)&(yy<=b)
  out['persist']['本周>=2只 '+per]=persist((P[:,2]>=2)&mk)
# stock-level: per non-top30 member of hot industry, P(in top30 next week)
# ---------- 2. switch groups ----------
G=collections.defaultdict(list)  # rows: (ret, inTop next, year, k)
first_lu_window=20
for k in ks:
  t=W[k];a=W[k-1];t1=W[k+1]
  ck=np.bincount(ind[TOP[k]&(ind>=0)],minlength=NB);hot=np.where(ck>=2)[0]
  f=C1=None
  # forward: buy at close t, sell close t1; eligible = VAL[k+1] (buyable at t: not limit-up close, >=3, history, no >25% day in fwd week)
  el=VAL[k+1].copy()
  fr=WR[k+1];nt=TOP[k+1]
  wr=WR[k]
  okw=np.isfinite(wr)&el
  def add(name,mask):
    for i in np.where(mask)[0]: G[name].append((fr[i],nt[i],yr[k],k))
  # rank within industry by this week's return (among stocks with finite wr, main)
  hotmask=np.isin(ind,hot)&(ind>=0)
  A=np.zeros_like(el);B=np.zeros_like(el)
  for b in hot:
    mem_=np.where((ind==b)&np.isfinite(wr)&VAL[k])[0]  # members tradable this week
    if len(mem_)<6: continue
    o=mem_[np.argsort(-wr[mem_])]
    B[o[1:10]]=True; A[o[len(o)//2:]]=True
  add('A 热门行业补涨(本周后半)',A&okw)
  add('B 热门行业次强(行业第2-10)',B&okw&~LU[t])
  add('B2 次强且非本周前30',B&okw&~LU[t]&~TOP[k])
  # C: first limit-up in this week (no limit-up in prior 20 trading days before week), industry not hot, not limit-up close at t
  luwk=LUany[a+1:t+1].any(0);prior=LUany[max(0,a+1-first_lu_window):a+1].any(0)
  Cm=luwk&~prior&~hotmask&(ind>=0)&okw
  add('C 非热门行业·新出首个涨停',Cm)
  add('C2 同上但限热门行业',luwk&~prior&hotmask&okw)
  add('D 全市场随机(全部可买股)',okw)
  add('D2 有行业可买股',okw&(ind>=0))
  add('E 参照:本周前30再拿1周',TOP[k]&okw)
  add('E2 参照:热门行业里的前30',TOP[k]&okw&hotmask)
def summ(rows):
  a=np.array([r[0] for r in rows],float);nt=np.array([r[1] for r in rows],float);y=np.array([r[2] for r in rows]);kk=np.array([r[3] for r in rows])
  def s(mk):
    x=a[mk]
    if len(x)<20: return None
    wk=np.array([x[kk[mk]==q].mean() for q in np.unique(kk[mk])])
    return dict(n=int(len(x)),weeks=int(len(wk)),mean=x.mean()*100,med=np.median(x)*100,win=(x>0).mean()*100,top30=nt[mk].mean()*100,
      net=(x.mean()-0.0025)*100,wk_mean=wk.mean()*100,wk_win=(wk>0).mean()*100)
  r={'全部':s(np.ones(len(a),bool)),'2021-23':s((y>='2021')&(y<='2023')),'2024-26':s(y>='2024')}
  for yy in sorted(set(y)): r[yy]=s(y==yy)
  return r
out['groups']={g:summ(v) for g,v in G.items()}
# excess vs D per week (paired)
Dk={};[Dk.setdefault(r[3],[]).append(r[0]) for r in G['D 全市场随机(全部可买股)']];Dm={k:np.mean(v) for k,v in Dk.items()}
ex={}
for g,v in G.items():
  byk=collections.defaultdict(list);[byk[r[3]].append(r[0]) for r in v]
  e=np.array([np.mean(x)-Dm[k] for k,x in byk.items()]);yy=np.array([yr[k] for k in byk])
  ex[g]=dict(wk=len(e),mean_ex=e.mean()*100,t=e.mean()/e.std()*np.sqrt(len(e)),pos_wk=(e>0).mean()*100,
    yrs={y:round(e[yy==y].mean()*100,2) for y in sorted(set(yy))})
out['excess_vs_D']=ex
# ---------- 3. rotation curve ----------
HOTW=np.zeros((len(W),NB),int)
for k in range(1,K): HOTW[k]=np.bincount(ind[TOP[k]&(ind>=0)],minlength=NB)
curve={}
for thr in (2,3):
  E=HOTW>=thr;base=E[1:K].mean(0)  # per industry base rate
  res=[]
  for L in range(1,13):
    hits=[];bs=[]
    for k in range(1,K-L):
      for b in np.where(E[k])[0]: hits.append(E[k+L,b]);bs.append(base[b])
    res.append((L,len(hits),np.mean(hits)*100,np.mean(bs)*100))
  curve[thr]=res
  # fresh explosion: no explosion in prior 4 weeks
  res2=[]
  for L in range(1,9):
    hits=[];bs=[]
    for k in range(5,K-L):
      for b in np.where(E[k]&~E[k-4:k].any(0))[0]: hits.append(E[k+L,b]);bs.append(base[b])
    res2.append((L,len(hits),np.mean(hits)*100,np.mean(bs)*100))
  curve[f'{thr}_fresh']=res2
out['curve']=curve
# weeks since last explosion -> P(explode this week)
gap=collections.defaultdict(lambda:[0,0]);E=HOTW>=2
for b in range(NB):
  last=None
  for k in range(1,K):
    if last is not None:
      g=min(k-last,13);gap[g][0]+=1;gap[g][1]+=E[k,b]
    if E[k,b]: last=k
out['gap']={g:(v[0],v[1]/v[0]*100) for g,v in sorted(gap.items())}
# which industries explode most
cnt=(HOTW[1:K]>=2).sum(0);out['top_ind']=[(bn[b],int(cnt[b])) for b in np.argsort(-cnt)[:12]]
json.dump(out,open('results.json','w'),ensure_ascii=False,indent=1,default=float)
print(json.dumps({k:out[k] for k in ['conc','persist','excess_vs_D','top_ind','gap']},ensure_ascii=False,default=lambda x:round(float(x),3)))
for g,v in out['groups'].items(): print(g,{p:(None if s is None else {kk:round(vv,2) for kk,vv in s.items()}) for p,s in v.items() if p in('全部','2021-23','2024-26')})
for thr,v in curve.items(): print(thr,[(L,n,round(p,1),round(b,1)) for L,n,p,b in v])
