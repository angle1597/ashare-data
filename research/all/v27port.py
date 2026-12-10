exec(open("cyqev.py").read().split("for hold in [5")[0])
S=E&(PR<0.10)&main[None,:]&low;S[:250]=False
for hold,sl,tp in [(10,0.08,0.20)]:
    eq=1.0;t=250;tr=[];peak=1;mdd=0;curve=[]
    while t<T-hold-1:
        c=np.where(S[t])[0]
        c=[i for i in c if np.isfinite(O[t+1,i]) and O[t+1,i]<C[t,i]*1.095]
        if not c: t+=1;continue
        i=min(c,key=lambda i:PR[t,i]);o=O[t+1,i];r=None
        for j in range(t+2,t+1+hold):
            if L[j,i]<=o*(1-sl): r=-sl;break
            if H[j,i]>=o*(1+tp): r=tp;break
        if r is None: r=C[j,i]/o-1
        r-=0.003;eq*=1+r;tr.append((days[t+1],syms[i][-6:],r));peak=max(peak,eq);mdd=min(mdd,eq/peak-1);t=j
    x=np.array([a[2] for a in tr]);yrs=(T-250)/242
    print(f'笔数{len(x)} 胜率{(x>0).mean()*100:.0f}% 每笔{x.mean()*100:.2f}% 总{(eq-1)*100:.0f}% 年化{(eq**(1/yrs)-1)*100:.0f}% 最大回撤{mdd*100:.0f}%')
    for y in['2024','2025','2026']:
        xy=[a[2] for a in tr if a[0][:4]==y];print(y,len(xy),f'{(np.prod(1+np.array(xy))-1)*100:.0f}%')
    # max losing streak
    s=m=0
    for v in x: s=s+1 if v<0 else 0;m=max(m,s)
    print('最长连亏',m)
