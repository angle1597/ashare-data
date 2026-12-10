exec(open('bkflow_bt.py').read().split("strat={")[0])
import collections
# contemporaneous correlation flow vs price over 20d
cc=[];res=collections.defaultdict(list);resy=collections.defaultdict(lambda:collections.defaultdict(list))
for t in starts:
    f=F20[t];p=P20[t];fr=fwd(t);ok=np.isfinite(f)&np.isfinite(p)&np.isfinite(fr)
    f,p,fr=f[ok],p[ok],fr[ok]
    cc.append(np.corrcoef(np.argsort(np.argsort(f)),np.argsort(np.argsort(p)))[0,1])
    fq=np.digitize(f,np.quantile(f,[1/3,2/3]));pq=np.digitize(p,np.quantile(p,[1/3,2/3]))
    ex=fr-fr.mean()
    for a in range(3):
        for b in range(3):
            m=(fq==a)&(pq==b)
            if m.sum(): res[(a,b)].append(ex[m].mean()); resy[(a,b)][dates[t][:4]].append(ex[m].mean())
print('同期20日 资金排名与涨跌排名相关系数 均值',round(np.mean(cc),2))
lab=['流出多','中间','流入多'];plab=['跌多','中间','涨多']
for a in range(3):
    for b in range(3):
        v=np.array(res[(a,b)]);yy=resy[(a,b)]
        pos=sum(1 for y in yy if np.mean(yy[y])>0)
        print(f"{lab[a]}+{plab[b]}: 期数{len(v)} 下20日超额均{v.mean()*100:+.2f}% 胜率{(v>0).mean()*100:.0f}% 正年份{pos}/{len(yy)}")
