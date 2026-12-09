exec(open('inst2.py').read().split("out=[]")[0])
# max consecutive limit-up in window
lim=np.zeros_like(C,bool);lim[1:]=(C[1:]/C[:-1]-1>0.095)&(C[1:]>=H[1:]*0.999)
run=np.zeros_like(C);
for t in range(1,T): run[t]=np.where(lim[t],run[t-1]+1,0)
out=[]
for rp,sub in df[df.g=='私募'].groupby('rp'):
    dl=sub.dl.iloc[0];t0=next(i for i,x in enumerate(days) if x>dl)
    mx=run[max(0,t0-250):t0].max(0)
    base={}
    for hz in(60,120):
        te=min(T-1,t0+hz)
        if te-t0<hz*0.8: continue
        r=C[te]/O[t0]-1;base[hz]=(np.nanmean(r[main]),np.nanmean((np.nanmax(H[t0:te+1],0)/O[t0]-1>=0.5)[main]))
    for inst,s in sub.groupby('inst'):
        codes=[c for c in set(s.code) if main[c2i[c]]]
        star=[c for c in codes if mx[c2i[c]]>=5]
        if not star: continue
        for c in set(codes)-set(star):
            i=c2i[c]
            if not np.isfinite(O[t0,i]): continue
            rec=dict(rp=rp,inst=inst,code=c,chg=s[s.code==c].chg.iloc[0])
            for hz,(br,bp) in base.items():
                te=min(T-1,t0+hz);rec[f'r{hz}']=C[te,i]/O[t0,i]-1-br;rec[f'p{hz}']=np.nanmax(H[t0:te+1,i])/O[t0,i]-1>=0.5;rec[f'bp{hz}']=bp
            out.append(rec)
R=pd.DataFrame(out);print(len(R),R.inst.nunique())
for hz in(60,120):
    y=R[R[f'r{hz}'].notna()];print(hz,len(y),f"超额{y[f'r{hz}'].mean()*100:+.1f}% 中位{y[f'r{hz}'].median()*100:+.1f}% 涨50%概率{y[f'p{hz}'].mean()*100:.1f}% 基准{y[f'bp{hz}'].mean()*100:.1f}%")
for k,x in R.groupby('chg'):
    y=x[x.r120.notna()];print(k,len(y),f"120超额{y.r120.mean()*100:+.1f}% 中位{y.r120.median()*100:+.1f}% 涨50%{y.p120.mean()*100:.0f}% 基准{y.bp120.mean()*100:.0f}%")
