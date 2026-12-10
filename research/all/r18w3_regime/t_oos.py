# 滚动样本外：前两年选规则（候选=全部状态条件×不利时0/50%持股 + 波动目标 + 固定50%），下一年检验
from engine import *
from rules import *
import sys,pickle
k=int(sys.argv[1]);H=int(sys.argv[2]);ntr=int(sys.argv[3]);ALT=sys.argv[4] if len(sys.argv)>4 else "idx"
C={}
for name in COND:
    for wun in ([0.0,0.5] if name!='全时持股' else [0.0]): C[f'{name}|{wun}']=mk(name,1,wun)
for tgt in [0.15,0.2,0.25]: C[f'波动目标{int(tgt*100)}%']=voltarget(tgt)
C['固定50%']=lambda t:0.5
PATHS={}
for nm,r in C.items():
    st,p,D=evaluate(r,k=k,H=H,ntr=ntr,sims=30,alt=ALT);PATHS[nm]=p
py=np.array([d[:4] for d in D])
def win(p,y0,y1):
    ix=np.where((py>=y0)&(py<=y1))[0];a=max(ix[0]-1,0);return p[ix[-1]]/p[a]
def dd(p,y0,y1):
    ix=np.where((py>=y0)&(py<=y1))[0];q=p[max(ix[0]-1,0):ix[-1]+1];return (q/np.maximum.accumulate(q,0)-1).min(0)
out=[];oos={'收益最大':[],'收益/回撤最大':[],'全时持股':[]}
for Y in [2023,2024,2025,2026]:
    tr=(str(Y-2),str(Y-1));res={}
    for nm,p in PATHS.items():
        g=np.median(win(p,*tr));d=np.median(dd(p,*tr));res[nm]=(g,d)
    b1=max(res,key=lambda n:res[n][0]);b2=max(res,key=lambda n:(res[n][0]-1)/abs(res[n][1]))
    for lab,b in [('收益最大',b1),('收益/回撤最大',b2),('全时持股','全时持股|0.0')]:
        tst=win(PATHS[b],str(Y),str(Y));oos[lab].append(tst)
        out.append(dict(检验年=Y,选法=lab,所选规则=b,训练期收益=f'{(res[b][0]-1)*100:+.1f}',训练期回撤=f'{res[b][1]*100:.1f}',检验年收益中位=f'{(np.median(tst)-1)*100:+.1f}',检验年回撤中位=f'{np.median(dd(PATHS[b],str(Y),str(Y)))*100:.1f}'))
        print(out[-1],flush=True)
for lab,v in oos.items():
    tot=np.prod(np.array(v),0);print(lab,'2023-26样本外累计 中位',round(np.median(tot),2),'p10',round(np.percentile(tot,10),2),'p90',round(np.percentile(tot,90),2))
    out.append(dict(检验年='2023-26累计',选法=lab,检验年收益中位=f'{np.median(tot):.2f}倍',所选规则=f'p10 {np.percentile(tot,10):.2f} p90 {np.percentile(tot,90):.2f}'))
pd.DataFrame(out).to_csv(f'oos_k{k}_H{H}_n{ntr}_{ALT}.csv',index=False)
# 全样本各候选
rows=[]
for nm,p in PATHS.items():
    st=stats(p,D);rows.append(dict(规则=nm,**fmt(st)))
pd.DataFrame(rows).to_csv(f'cands_k{k}_H{H}_n{ntr}_{ALT}.csv',index=False)
