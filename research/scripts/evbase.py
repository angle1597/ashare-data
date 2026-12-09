exec(open('evbt2.py').read().split("h=T//2+125")[0])
import random;random.seed(0)
main=np.array([str(s)[-6:].startswith(('600','601','603','605','000','001','002','003')) for s in syms])
bc={}
def base(t):
    if t in bc: return bc[t]
    with np.errstate(all='ignore'):
        lw=main&(C[t-1]/np.nanmax(H[t-250:t],0)-1<-0.3)&np.isfinite(O[t])
    idx=np.where(lw)[0];idx=random.sample(list(idx),min(60,len(idx)))
    rr=[sim(i,t,0.2,0.08) for i in idx];rr=[r[0] for r in rr if r]
    hh=[r for r in [sim(i,t,0.2,0.08) for i in idx] if r and np.isfinite(r[1])]
    bc[t]=(np.mean(rr),np.mean([r[1] for r in hh]));return bc[t]
for ty in ['buyback','zengchi','jili','chongzu']:
    ex=[];hb=[];hs=[];ts=[]
    for t_,i,t in rows:
        if t_!=ty or t<250: continue
        with np.errstate(all='ignore'):
            if not C[t-1,i]/np.nanmax(H[t-250:t,i])-1<-0.3: continue
        r=sim(i,t,0.2,0.08)
        if not r: continue
        b=base(t);ex.append(r[0]-b[0]);ts.append(t)
        if np.isfinite(r[1]): hs.append(r[1]);hb.append(b[1])
    ex=np.array(ex);ts=np.array(ts);h=T//2+125
    print(ty,'n',len(ex),'超额%.2f%%'%(ex.mean()*100),'t%.2f'%(ex.mean()/ex.std()*len(ex)**.5),'前%.2f 后%.2f'%(ex[ts<h].mean()*100,ex[ts>=h].mean()*100),'+50%%命中 %.2f%% vs 同日低位随机 %.2f%%'%(np.mean(hs)*100,np.mean(hb)*100))
