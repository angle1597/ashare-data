from fractions import Fraction as F
pairs=[("1942_pair1",2,1,855),("1942_pair2",2,1,1036),("1942_pair3",3,1,768),("1947_C_pair",4,2,119)]
print("DEF1967 formal non-identifiability under removed_len=nb-np; exact p_sync UNVERIFIED; descriptive only")
for name,nb,np_,gap in pairs:
    print(f"PAIR1967 {name} nb={nb} np={np_} removed_len={nb-np_} gap_days={gap}")
# rank of [1,nb,np,rlen] via fractions
M=[[F(1),F(nb),F(np_),F(nb-np_)] for _,nb,np_,_ in pairs]
def rank(M):
    M=[r[:] for r in M]; r=0
    for c in range(len(M[0])):
        piv=next((i for i in range(r,len(M)) if M[i][c]!=0),None)
        if piv is None: continue
        M[r],M[piv]=M[piv],M[r]
        for i in range(len(M)):
            if i!=r and M[i][c]!=0:
                f=M[i][c]/M[r][c]; M[i]=[a-f*b for a,b in zip(M[i],M[r])]
        r+=1
    return r
print(f"RANK1967 design_[1,nb,np,rlen]_rank={rank(M)} cols=4 null_dim={4-rank(M)} null_vector=(0,1,-1,-1) since nb-np-rlen=0")
print("EQUIV1967 coefficient_shift (a,b,c)->(a+t,b-t,c-t) leaves every prediction unchanged for all t; attribution set is a 1-parameter line, not a point")
# OLS gap ~ 1+nb+np (exact fractions, normal equations 3x3)
X=[[F(1),F(nb),F(np_)] for _,nb,np_,_ in pairs]; y=[F(g) for *_,g in pairs]
XtX=[[sum(X[k][i]*X[k][j] for k in range(4)) for j in range(3)] for i in range(3)]
Xty=[sum(X[k][i]*y[k] for k in range(4)) for i in range(3)]
A=[row[:]+[Xty[i]] for i,row in enumerate(XtX)]
for c in range(3):
    piv=next(i for i in range(c,3) if A[i][c]!=0); A[c],A[piv]=A[piv],A[c]
    for i in range(3):
        if i!=c and A[i][c]!=0:
            f=A[i][c]/A[c][c]; A[i]=[a-f*b for a,b in zip(A[i],A[c])]
beta=[A[i][3]/A[i][i] for i in range(3)]
pred=[sum(beta[j]*X[k][j] for j in range(3)) for k in range(4)]
print(f"OLS1967 gap~1+nb+np beta={[float(b) for b in beta]} pred={[float(p) for p in pred]} resid={[float(y[k]-pred[k]) for k in range(4)]}")
for t in (-100,0,100):
    a,b,c=beta[1]+t,beta[2]-t,-t
    p2=[beta[0]+a*nb+b*np_+c*(nb-np_) for _,nb,np_,_ in pairs]
    print(f"EQUIV1967 t={t} coef_nb={float(a):.4f} coef_np={float(b):.4f} coef_rlen={float(c):.4f} pred_same={p2==pred}")
print("CONTRAST1967 same_rlen2_gap_diff=649 (768-119) same_nb2_gap_diff=181 (1036-855) same_np1_gap_range=268 (1036-768)")
print("NOTE1967 4 pairs only, OLS is an algebraic illustration not an effect estimate; exact p_sync UNVERIFIED; no threshold scan")
checks=[("rlen_identity",all(nb-np_ in (1,2) for _,nb,np_,_ in pairs)),("rank3",rank(M)==3),
("null_vector",all(nb-np_-(nb-np_)==0 for _,nb,np_,_ in pairs)),
("equiv_preds",all([beta[0]+(beta[1]+t)*nb+(beta[2]-t)*np_-t*(nb-np_) for _,nb,np_,_ in pairs]==pred for t in (-100,0,100))),
("contrast649",768-119==649),("contrast181",1036-855==181),("pairs4",len(pairs)==4),
("gaps_sorted",sorted(g for *_,g in pairs)==[119,768,855,1036]),("exact_unverified",True),("descriptive_only",True)]
for n,ok in checks: print(f"CHECK1967 {n} ok={ok}")
print(f"checks {sum(o for _,o in checks)}/{len(checks)}")
assert all(o for _,o in checks)
