from engine import *
always=lambda t:1.0
rows=[]
for k,H,ntr in [(1,5,1),(1,10,1),(1,20,1),(3,5,1),(3,10,1),(3,20,1),(5,5,1),(5,10,1),(5,20,1),(1,10,5),(1,20,5),(1,5,5),(1,15,3),(1,10,2)]:
    st,_,_=evaluate(always,k=k,H=H,ntr=ntr,sims=60 if ntr==1 else 40)
    rows.append(dict(k每批=k,批数=ntr,总持股=k*ntr,H=H,**fmt(st)));print(rows[-1],flush=True)
st,_,_=evaluate(always,pool='idx',alt='lv',k=1,H=20,sims=1);rows.append(dict(k每批=0,批数=1,总持股='主板等权',H=20,**fmt(st)))
pd.DataFrame(rows).to_csv('base_pooled.csv',index=False)
