import numpy as np, pandas as pd
df=pd.read_pickle('cache/big50.pkl'); z=np.load('cache/full.npz',allow_pickle=True); days=z['days']; syms=z['syms']
df['hit']=df.gain>=0.5
# episodes
h=df[df.hit].sort_values(['j','t']); ep=(h.groupby('j').t.diff()!=1).cumsum(); h['ep']=ep
e=h.groupby('ep').first()
print('episodes',len(e),'stocks',e.j.nunique())
print('first-day of episode features (median):'); print(e[['ret_t','r5','r20','r60','lu20','vr','amt20','px','dhi','dlo']].median().round(3))
print('share lu_t at episode start',e.lu_t.mean().round(2))
# buyable universe
b=df[(df.ret_t<0.095)]
print('buyable base', b.hit.mean().round(4), 'mean r10', b.r10.mean().round(4))
def lift(col,bins):
    g=b.groupby(pd.cut(b[col],bins),observed=True).agg(n=('hit','size'),hit=('hit','mean'),r10=('r10','mean'))
    g['lift']=g.hit/b.hit.mean(); print('\n',col); print(g.round(4))
lift('lu20',[-1,0,1,2,3,20]); lift('r20',[-1,-.1,0,.1,.3,.6,5]); lift('vr',[0,.8,1.2,2,3,50]); lift('amt20',[0,.5,1,3,10,1000]); lift('px',[0,5,10,20,50,5000]); lift('dhi',[-1,-.5,-.3,-.1,-.01,.01]); lift('ret_t',[-1,-.03,0,.03,.06,.095])
