import numpy as np,json
z=np.load('cache/xsq.npz',allow_pickle=True);O,C,H,V=z['O'],z['C'],z['H'],z['V'];L=np.load('cache/xsq_L.npy')
T,N=C.shape;COST=0.003
pc=np.vstack([np.full((1,N),np.nan),C[:-1]]);chg=C/pc-1;gap=O/pc-1
lu=chg>=0.095
def roll(a,w,fn):
    o=np.full_like(a,np.nan)
    for i in range(w-1,T): o[i]=fn(a[i-w+1:i+1],axis=0)
    return o
hi60=roll(H,60,np.nanmax);lo60=roll(L,60,np.nanmin);pos60=(C-lo60)/(hi60-lo60)
ma20=roll(C,20,np.nanmean);ma60=roll(C,60,np.nanmean)
R={}
def stats(name,ev):
    a=np.array(ev)
    if len(a)<30: print(name,'样本不足',len(a));return
    byd={}
    for d,r,b in a: byd.setdefault(int(d),[]).append(r-b)
    x=np.array([np.mean(v) for v in byd.values()]);s=a[np.argsort(a[:,0])];h=len(s)//2
    res=dict(n=len(a),days=len(x),avg=round(a[:,1].mean()*100,2),excess=round((a[:,1]-a[:,2]).mean()*100,2),win=round((a[:,1]>0).mean()*100,1),
             t=round(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))),2) if len(x)>2 else 0,h1=round((s[:h,1]-s[:h,2]).mean()*100,2),h2=round((s[h:,1]-s[h:,2]).mean()*100,2))
    print(name,res);R[name]=res
def ev_open_to(mask_buy_day, sell_px_fn):
    ev=[]
    for i in range(70,T-3):
        m=mask_buy_day(i)
        if not m.any(): continue
        e=O[i];x=sell_px_fn(i)
        ok=m&np.isfinite(e)&np.isfinite(x)&(gap[i]<0.095)
        bench=np.nanmean(sell_px_fn(i)/O[i]-1)
        for j in np.where(ok)[0]: ev.append((i,x[j]/e[j]-1-COST,bench))
    return ev
avg_px=lambda k:(O[k]+H[k]+L[k]+C[k])/4
# G1 首板低开（HiRenyi/EasyQuant，聚宽年化38.9%）
first=lambda i: lu[i-1]&~lu[i-2]&(pos60[i-1]<0.5)
for lab,f in [('次日开盘卖',lambda i:O[i+1]),('次日均价卖',lambda i:avg_px(i+1)),('次日收盘卖',lambda i:C[i+1])]:
    stats('G1 首板低开-3~-4%，'+lab,ev_open_to(lambda i: first(i)&(gap[i]<=-0.03)&(gap[i]>=-0.04),f))
stats('G1b 首板低开任意(<0)，次日均价卖',ev_open_to(lambda i: first(i)&(gap[i]<0),lambda i:avg_px(i+1)))
# G2 反包（quantjuzi，实盘280笔+0.90%）：T-2涨停，T-1断板，T日开盘买，T+1均价卖
fb=lambda i: lu[i-2]&~lu[i-1]
stats('G2 断板次日开盘买，再次日均价卖（基准）',ev_open_to(lambda i: fb(i),lambda i:avg_px(i+1)))
stats('G2a 断板日收跌>3% 且在MA20上方',ev_open_to(lambda i: fb(i)&(chg[i-1]<-0.03)&(C[i-1]>ma20[i-1]),lambda i:avg_px(i+1)))
stats('G2b 断板日缩量(<涨停日0.8倍)',ev_open_to(lambda i: fb(i)&(V[i-1]<0.8*V[i-2]),lambda i:avg_px(i+1)))
stats('G2c 断板+当日低开',ev_open_to(lambda i: fb(i)&(gap[i]<0),lambda i:avg_px(i+1)))
stats('G2d 断板+当日高开0~3%',ev_open_to(lambda i: fb(i)&(gap[i]>=0)&(gap[i]<0.03),lambda i:avg_px(i+1)))
# G4 连板接力（a-share-limit-up-ml 基线）：昨日涨停，今开盘买，次日开盘卖
stats('G4 昨日涨停开盘买，次日开盘卖',ev_open_to(lambda i: lu[i-1],lambda i:O[i+1]))
stats('G4b 昨日2连板开盘买，次日开盘卖',ev_open_to(lambda i: lu[i-1]&lu[i-2],lambda i:O[i+1]))
# G3 cbzhang86 方案G（去掉题材热度）：缩量偏离+20日反转+波动收敛+低波，每日Top5，T+1开盘买，持有3日收盘卖
la=np.log(V);ld=la-roll(la,60,np.nanmean)
r1=chg;v20=roll(r1,20,np.nanstd);vd=v20-roll(v20,60,np.nanmean)
m20=np.full_like(C,np.nan);m20[20:]=C[20:]/C[:-20]-1
def rk(a):
    o=np.full_like(a,np.nan)
    for i in range(T):
        x=a[i];g=np.isfinite(x)
        if g.sum()>50: o[i,g]=np.argsort(np.argsort(x[g]))/(g.sum()-1)
    return o
score=0.14*rk(-ld)+0.10*rk(-m20)+0.07*rk(-vd)+0.06*rk(-v20)
for hold in (1,3,5):
    ev=[]
    for i in range(130,T-hold-1):
        s=score[i].copy();s[lu[i]|~np.isfinite(C[i])|(chg[i]>0.07)]=np.nan
        if np.isfinite(s).sum()<100: continue
        top=np.argsort(np.where(np.isfinite(s),-s,np.inf))[:5]
        e=O[i+1];x=C[i+hold];b=np.nanmean(x/e-1)
        for j in top:
            if np.isfinite(e[j]) and np.isfinite(x[j]) and gap[i+1,j]<0.095: ev.append((i,x[j]/e[j]-1-COST,b))
    stats(f'G3 方案G去题材 Top5 持有{hold}日',ev)
json.dump(R,open('gh_results.json','w'),ensure_ascii=False,indent=1)
