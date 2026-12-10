import numpy as np,json,sys,pickle
from entries import *
ENT={}
ENT['A首个涨停次日收盘买']=pick(sig_a(20),1,20)
sb=sig_b(30)
ENT['B五日涨幅前30当日收盘买']=pick(sb,0,5)
ENT['C稳涨股次日收盘买']=pick(sig_c(),1,20)
# robustness entries
ENT['A·回看10日首板']=pick(sig_a(10),1,10)
ENT['A·回看60日首板']=pick(sig_a(60),1,60)
ENT['B·前20']=pick(sig_b(20),0,5)
ENT['B·前50']=pick(sig_b(50),0,5)
ENT['B·次日收盘买']=pick(sb,1,5)
ENT['C·60日涨≥25%']=pick(sig_c(0.25),1,20)
ENT['C·60日涨≥35%']=pick(sig_c(0.35),1,20)
res={}
for en,lst in ENT.items():
  p=build(lst);res[en]={}
  for rn,(w,cap) in rules(p).items():
    z=evaluate(p,rn,w,cap);res[en][rn]=summ(z)
    if en[0] in 'ABC' and en[1]!='·': pickle.dump(z,open(f'/tmp/z_{en[0]}_{rn}.pkl','wb'))
  print(en,len(lst),flush=True)
json.dump(res,open('results.json','w'),ensure_ascii=False,indent=1,default=float)
