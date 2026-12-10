exec(open('evreg.py').read().split("go('base'")[0])
import random;random.seed(1)
main=np.array([str(s)[-6:].startswith(('600','601','603','605','000','001','002','003')) for s in syms])
def test(name,cond,hold):
    x=[];b=[];ts=[]
    for t_,i,t in rows:
        if t_ not in('buyback','zengchi') or t<250: continue
        with np.errstate(all='ignore'):
            if not C[t-1,i]/np.nanmax(H[t-250:t,i])-1<-0.3: continue
            if not cond(t,i): continue
        r=sim(i,t,9,9,hold)
        if not r: continue
        # baseline: random main-board stocks same day passing same cond
        with np.errstate(all='ignore'):
            cand=[j for j in random.sample(range(N),300) if main[j] and np.isfinite(O[t,j]) and C[t-1,j]/np.nanmax(H[t-250:t,j])-1<-0.3 and cond(t,j)]
        rb=[sim(j,t,9,9,hold) for j in cand[:30]];rb=[q[0] for q in rb if q]
        if not rb: continue
        x.append(r[0]);b.append(np.mean(rb));ts.append(t)
    x=np.array(x);b=np.array(b);ts=np.array(ts);e=x-b
    yr=np.array([dstr[t][:4] for t in ts])
    print(f'{name} 持{hold} n{len(x)} 原始{x.mean()*100:.2f}% 胜{(x>0).mean()*100:.0f}% 超额{e.mean()*100:.2f}% t{e.mean()/e.std()*len(e)**.5:.2f} 胜基准{(e>0).mean()*100:.0f}% | '+' '.join(f'{y}:原{x[yr==y].mean()*100:+.1f}/超{e[yr==y].mean()*100:+.1f}(n{(yr==y).sum()})' for y in ['2024','2025','2026']))
c1=lambda t,i:C[t-1,i]/C[t-21,i]-1<-0.10
c2=lambda t,i:(C[t-1,i]/C[t-21,i]-1<-0.10) and idx[t-1]<im[t-1]
for hd in [5,10]:
    test('低位',lambda t,i:True,hd)
    test('低位+20日跌>10%',c1,hd)
    test('低位+20日跌>10%+指数<MA20',c2,hd)
