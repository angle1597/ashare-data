from engine import *
always=lambda t:1.0
res=[]
for H in [5,7,10,12,15,20]:
    fins=[];s1=[];s2=[];dds=[]
    for o in range(0,H,max(1,H//5)):
        p,d,_=run(always,k=5,H=H,sims=100,t0=T0+o)
        st=stats(p,d);fins.append(st['终值中位']);s1.append(st['段1中位']);s2.append(st['段2中位']);dds.append(st['回撤中位'])
    print(H,'终值中位(各起点)',np.round(fins,2),'段1',np.round(np.array(s1)*100,0),'段2',np.round(np.array(s2)*100,0),'回撤',np.round(np.array(dds)*100,0),flush=True)
