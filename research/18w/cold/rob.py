# 第4步：稳健性——参数±一档、分段、分年、回撤、基准、卡死持仓检查
import core,numpy as np,pandas as pd,json,sys
F=core.load();days=F['days']
EN=sys.argv[1] if len(sys.argv)>1 else 'all';LAG=int(sys.argv[2]) if len(sys.argv)>2 else 0
out={}
def go(tag,m,**kw):
    p=dict(K=5,Hd=10,entry=EN,lag=LAG,nsim=100,seed=4);p.update(kw)
    o=core.run(F,m,**p);a=core.summ(o,0);b=core.summ(o,1)
    r=dict(ntr=a['ntr'],med25=round(a['med'],2),med50=round(b['med'],2),p10_50=round(b['p10'],2),p90_50=round(b['p90'],2),cagr50=round(b['cagr'],3),mdd50=round(b['mdd_med'],3))
    out[tag]=r;print(tag,r,flush=True);return o
# 参数邻域
for a in (.3,.4,.5): go(f'r20前{int(a*100)}%',core.cand_mask(F,a=a))
for b in (.15,.2,.25): go(f'成交额≤{int(b*100)}%',core.cand_mask(F,b=b))
for c in (.15,.2,.25): go(f'距60高≤{int(c*100)}%',core.cand_mask(F,c=c))
m=core.cand_mask(F)
for K in (3,5,8): go(f'K={K}',m,K=K)
for H in (5,10,15,20): go(f'H={H}',m,Hd=H)
# 主口径：曲线、分年、分段
o=go('主口径',m,nsim=200,curve=True)
cur=o['curves'][:,:,1];s,e=o['s'],o['e'];d=np.array(days[s:e+1])
yrs={}
for y in range(2021,2027):
    idx=np.where([x[:4]==str(y) for x in d])[0];i0=max(idx[0]-1,0);i1=idx[-1]
    r=cur[:,i1]/cur[:,i0]-1 if y>2021 else cur[:,i1]-1
    yrs[y]=dict(med=round(float(np.median(r)),3),p10=round(float(np.percentile(r,10)),3),p90=round(float(np.percentile(r,90)),3),neg_share=round(float((r<0).mean()),2))
out['分年(0.5%成本,200次)']=yrs;print(yrs)
# 基准：主板等权
lv=np.cumprod(1+F['mret'][s+1:e+1]);out['基准主板等权终值']=round(float(lv[-1]),2)
pk=np.maximum.accumulate(lv);out['基准最大回撤']=round(float((lv/pk-1).min()),3)
by={};prev=1.0
for y in range(2021,2027):
    idx=np.where([x[:4]==str(y) for x in d[1:]])[0];v=lv[idx[-1]];by[y]=round(float(v/prev-1),3);prev=v
out['基准分年']=by;print('基准',out['基准主板等权终值'],out['基准最大回撤'],by)
for seg,kw in (('2021-23',dict(end='2023-12-29')),('2024-26',dict(start='2024-01-02'))): go('分段'+seg,m,**kw)
# 交易层面（第1次模拟的成交明细）
tl=pd.DataFrame(o['trades'],columns=['t0','t1','i','r']);tl['hd']=tl.t1-tl.t0
out['交易']=dict(n=len(tl),mean=round(tl.r.mean()-0.005,4),med=round(tl.r.median()-0.005,4),win=round(((tl.r-0.005)>0).mean(),3),
   avg_hold=round(tl.hd.mean(),1),hold_gt15=int((tl.hd>15).sum()),max_hold=int(tl.hd.max()),worst=round(tl.r.min(),3),best=round(tl.r.max(),3))
print(out['交易'])
json.dump(out,open(f'rob_{EN}_lag{LAG}.json','w'),ensure_ascii=False,indent=1)
