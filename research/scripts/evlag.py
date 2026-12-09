exec(open('evbt2.py').read().split("h=T//2+125")[0])
h=T//2+125
for lag in [0,1,2]:
  for ty in ['buyback','zengchi']:
    x=[];ts=[]
    for t_,i,t in rows:
        t2=t+lag
        if t_!=ty or t<250 or t2>=T: continue
        with np.errstate(all='ignore'):
            if not C[t-1,i]/np.nanmax(H[t-250:t,i])-1<-0.3: continue
        r=sim(i,t2,0.2,0.08)
        if r: x.append(r[0]);ts.append(t2)
    x=np.array(x);ts=np.array(ts)
    print('lag',lag,ty,len(x),'%.2f%%'%(x.mean()*100),'前%.2f 后%.2f'%(x[ts<h].mean()*100,x[ts>=h].mean()*100))
