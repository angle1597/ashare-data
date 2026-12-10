from engine import *
from rules import *
import sys
H=int(sys.argv[1]);ntr=int(sys.argv[2]);k=int(sys.argv[3])
rows=[]
for name in COND:
    for wun in ([0.0,0.5] if name!='全时持股' else [0.0]):
        st,_,_=evaluate(mk(name,1,wun),k=k,H=H,ntr=ntr,sims=30)
        rows.append(dict(规则=name,不利时持股=wun,**fmt(st)));print(rows[-1],flush=True)
for tgt in [0.15,0.20,0.25]:
    st,_,_=evaluate(voltarget(tgt),k=k,H=H,ntr=ntr,sims=30);rows.append(dict(规则=f'波动目标{int(tgt*100)}%',不利时持股='-',**fmt(st)));print(rows[-1],flush=True)
for pw in [0.5,1.0]:
    st,_,_=evaluate(lambda t,pw=pw:pw,k=k,H=H,ntr=ntr,sims=30,panic=True);rows.append(dict(规则=f'恐慌日加仓(平时{pw})',不利时持股='-',**fmt(st)));print(rows[-1],flush=True)
pd.DataFrame(rows).to_csv(f'rules_H{H}_n{ntr}_k{k}.csv',index=False)
