exec(open('sqz.py').read().split("A=[];B=[];base=[]")[0])
SQ=np.load('cache/sqF.npy')
v60=np.full_like(V,np.nan)
for t in range(60,Tn): v60[t]=np.nanmean(V[t-60:t],0)
rows=[]
idx=np.where(main)[0]
for i in idx:
    lastb=-99
    for t in np.where(SQ[:,i])[0]:
        if t-lastb<40: continue
        top=HM[t,i];bot=LM[t,i]
        for k in range(t+1,min(t+11,Tn-1)):
            if C[k,i]>top and V[k,i]>=2*va[k,i]:
                lastb=t
                lo=np.nanmin(L[max(k-250,0):k,i]);hi=np.nanmax(H[max(k-250,0):k,i])
                pos=(C[k,i]-lo)/(hi-lo+1e-9)
                shrink=np.nanmean(V[t-9:t+1,i])/v60[t,i] if v60[t,i]>0 else np.nan
                lu=lim(k,i)
                # entry A: next open (if not limit open)
                if O[k+1,i]<C[k,i]*1.095:
                    rows.append(['A',i,k+1,pos,shrink,lu]+fwd(i,k+1))
                # entry R: retest within 10 days: low<=top*1.02, close never < top*0.97, buy next open
                for m in range(k+1,min(k+11,Tn-1)):
                    if C[m,i]<top*0.97: break
                    if L[m,i]<=top*1.02:
                        rows.append(['R',i,m+1,pos,shrink,lu]+fwd(i,m+1));break
                break
E=pd.DataFrame(rows,columns=['e','i','t','pos','shr','lu','y','r20','r60','h50','lb2'])
def s(g,nm):
    if len(g)<30: print(f'{nm}: n={len(g)} 样本太少');return
    yr=g.groupby('y').r20.mean().mul(100).round(1)
    print(f"{nm}: n={len(g)} 20日{g.r20.mean()*100:+.1f}% 中位{g.r20.median()*100:+.1f}% 60日{g.r60.mean()*100:+.1f}% 涨50%占{g.h50.mean()*100:.1f}% 正年份{(yr>0).sum()}/{len(yr)}",dict(yr))
for e in 'AR':
    g=E[E.e==e];print('====',{'A':'突破次日买','R':'回踩不破再买'}[e])
    s(g,'全部')
    s(g[g.lu],'突破日涨停');s(g[~g.lu],'突破日未涨停')
    s(g[g.shr<0.6],'突破前缩量(<0.6)');s(g[g.shr>=1],'突破前未缩量')
    s(g[g.pos<0.3],'低位(年内区间<30%)');s(g[g.pos>0.7],'高位(>70%)')
    s(g[(g.shr<0.6)&(g.pos<0.3)],'低位+缩量')
    s(g[(g.shr<0.6)&(g.pos<0.3)&g.lu],'低位+缩量+涨停')
E.to_pickle('cache/sqz2.pkl')
