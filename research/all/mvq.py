exec(open('turn_bt.py').read().split("S=R[(R.q==0)")[0])
for q in range(5):
    for lab,cond in (('户数<1万&降>10%',(R.n<1e4)&(R.chg<-10)),('降>10%(不限户数)',R.chg<-10),('不限',R.chg>-1e9)):
        x=R[(R.q==q)&cond];show(x,f'市值五分位{q} {lab}')
x=R[(R.q<=1)&(R.n<1e4)&(R.chg<-10)];show(x,'最小40%+<1万+降>10%')
for y,xx in x.groupby('y'):show(xx,'   '+y)
x=R[(R.q==0)&(R.n<1e4)&(R.chg<-10)]
for y,xx in x.groupby('y'):show(xx,'  最小20% '+y)
# 池内按市值排序：每期取最小的前k只
for k in (2,5,10):
    s=R[(R.n<1e4)&(R.chg<-10)].sort_values('mv').groupby('rp').head(k);show(s,f'全主板每期最小市值前{k}(户数<1万降>10%)')
