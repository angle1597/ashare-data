import numpy as np
src=open('etf_mom.py').read().split('res=[]')[0]
for W in [30,60]:
  exec(src.replace('ma=px.rolling(60)',f'ma=px.rolling({W})'))
  for L in [60,80]:
    for K in [2,3]:
      for f in ['none','ma','abs']:
        A=[];D=[];S=[];H1=[];H2=[]
        for off in range(0,20,4):
            st=R.index[R.index>='2019-07-01'][off]
            s=run(L,5,K,20,f,start=str(st.date())); a=stats(s); A.append(a[0]);D.append(a[1]);S.append(a[2])
            h=len(s)//2; H1.append(stats(s.iloc[:h])[0]); H2.append(stats(s.iloc[h:])[0])
        print(f"MA{W} L{L} K{K} {f}: ann {np.median(A):.1f}({min(A):.1f}~{max(A):.1f}) dd {np.median(D):.1f} sh {np.median(S):.2f} H1/H2 {np.median(H1):.1f}/{np.median(H2):.1f}")
