#!/usr/bin/env python3
"""5080 信号拥挤度:同日入选数量与次日收益(62 seed0台账审计,formal_pass=0)。
分箱1:cand_prev_day(信号日候选数,入场前一日) 1-2/3-4/5-6/7-9/10+。
分箱2:同entry_date已平仓入场笔数 1/2/3/4+(8槽约束下实际入场拥挤)。
次日收益=9年缓存复权收盘C[entry+1交易日]/C[entry]-1(毛,不扣成本;入场为T+1收盘买,
故为买后第1个交易日收益,T+1可执行口径下持有者实际承受);全程净均=台账net_r_05(0.5%成本,持10日)。
只审计已入选913笔,不重跑引擎、不补位;爆发日(cand>20)不进槽故台账内cand<=19、burst恒0,
拥挤极端段无样本,结论不可外推到爆发日。"""
import csv, hashlib, os, collections
import numpy as np
from datetime import date
HERE=os.path.dirname(os.path.abspath(__file__))
LED=os.path.join(HERE,"..","5062_task","ledger_62_seed0.csv")
P1=os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")
def sha(p):
 h=hashlib.sha256()
 with open(p,"rb") as f:
  for b in iter(lambda:f.read(1<<20),b""): h.update(b)
 return h.hexdigest()
print("SHA cache_full5_9y",sha(P1))
rows=list(csv.DictReader(open(LED)))
closed=[r for r in rows if r["status"]=="closed"]
print(f"funnel 台账{len(rows)} -> 已平仓{len(closed)} (未平仓{len(rows)-len(closed)}剔除)")
d=np.load(P1); C=d["C"].astype(float); days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
print(f"cache shape={C.shape} {days[0]}..{days[-1]}")
di={x:i for i,x in enumerate(days)}; si={s:i for i,s in enumerate(syms)}
ent_cnt=collections.Counter(r["entry_date"] for r in closed)
recs=[]; miss=0
for r in closed:
 t,j=di.get(r["entry_date"]),si.get(r["code"])
 if t is None or j is None or t+1>=len(days) or not np.isfinite(C[t,j]) or not np.isfinite(C[t+1,j]):
  miss+=1; continue
 recs.append(dict(code=r["code"],entry=r["entry_date"],cand=int(r["cand_prev_day"]),
  ecnt=ent_cnt[r["entry_date"]],nxt=C[t+1,j]/C[t,j]-1,net=float(r["net_r_05"]),
  yr=int(r["entry_date"][:4]),week=date.fromisoformat(r["entry_date"]).isocalendar()[:2]))
print(f"funnel 次日价匹配{len(recs)}/{len(closed)} 缺失{miss}")
assert miss==0 and len(recs)==913
cand=np.array([r["cand"] for r in recs],float); ec=np.array([r["ecnt"] for r in recs],float)
nxt=np.array([r["nxt"] for r in recs]); net=np.array([r["net"] for r in recs])
print(f"对账 net均{net.mean():.6f} net中位{np.median(net):.6f} 胜率{(net>0).mean():.4f} (5062:+0.009518/-0.000246/0.4984)")
print(f"全期 次日毛均{nxt.mean()*100:+.4f}% 中位{np.median(nxt)*100:+.4f}% 胜率{(nxt>0).mean()*100:.2f}% min{nxt.min()*100:.2f}% max{nxt.max()*100:.2f}%")
print(f"cand范围{int(cand.min())}..{int(cand.max())} 均{cand.mean():.2f}; 同日入场笔数分布(日) {sorted(collections.Counter(ent_cnt.values()).items())} 入场日{len(ent_cnt)}")
def spearman(x,y):
 def rank(a):
  o=np.argsort(a); r=np.empty(len(a),float); r[o]=np.arange(len(a))
  # average ties
  vals={}
  for i,v in enumerate(a): vals.setdefault(v,[]).append(i)
  for v,idx in vals.items(): r[idx]=np.mean([r[i] for i in idx])
  return r
 return np.corrcoef(rank(x),rank(y))[0,1]
for name,x in [("cand_prev_day",cand),("同日入场笔数",ec)]:
 for yn,y in [("次日毛",nxt),("全程净",net)]:
  print(f"相关 {name} vs {yn}: Pearson{np.corrcoef(x,y)[0,1]:+.4f} Spearman{spearman(x,y):+.4f}")
# day-level equal weight (avoid crowded days weighting more)
byday=collections.defaultdict(list)
for r in recs: byday[r["entry"]].append(r)
dc=np.array([v[0]["cand"] for v in byday.values()],float); de=np.array([len(v) for v in byday.values()],float)
dn=np.array([np.mean([r["nxt"] for r in v]) for v in byday.values()]); dnet=np.array([np.mean([r["net"] for r in v]) for v in byday.values()])
for name,x in [("cand(日级)",dc),("同日入场笔数(日级)",de)]:
 for yn,y in [("次日毛日均",dn),("全程净日均",dnet)]:
  print(f"相关 {name} vs {yn}: Pearson{np.corrcoef(x,y)[0,1]:+.4f} Spearman{spearman(x,y):+.4f} (n日={len(x)})")
def welch(a,b):
 return (a.mean()-b.mean())/np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
def table(title,bins,key):
 print(f"\n== {title} ==")
 print("| 档 | 笔数 | 占比 | 入场日数 | 次日毛均 | 次日中位 | 次日胜率 | 全程净均 | 全程净中位 | 全程胜率 | 净和 |")
 print("|---|---|---|---|---|---|---|---|---|---|---|")
 for lab,lo,hi in bins:
  idx=[i for i,r in enumerate(recs) if lo<=r[key]<=hi]
  a,b=nxt[idx],net[idx]; nd=len(set(recs[i]["entry"] for i in idx))
  print(f"| {lab} | {len(idx)} | {len(idx)/len(recs)*100:.2f}% | {nd} | {a.mean()*100:+.4f}% | {np.median(a)*100:+.4f}% | {(a>0).mean()*100:.2f}% | {b.mean()*100:+.4f}% | {np.median(b)*100:+.4f}% | {(b>0).mean()*100:.2f}% | {b.sum():+.4f} |")
 print(f"| 全期 | {len(recs)} | 100% | {len(ent_cnt)} | {nxt.mean()*100:+.4f}% | {np.median(nxt)*100:+.4f}% | {(nxt>0).mean()*100:.2f}% | {net.mean()*100:+.4f}% | {np.median(net)*100:+.4f}% | {(net>0).mean()*100:.2f}% | {net.sum():+.4f} |")
table("分箱1 cand_prev_day",[("1-2",1,2),("3-4",3,4),("5-6",5,6),("7-9",7,9),("10+",10,999)],"cand")
table("分箱2 同日入场笔数",[("1",1,1),("2",2,2),("3",3,3),("4+",4,999)],"ecnt")
# high vs low contrasts + segments
for lab,mask in [("cand>=10 vs <=4",None),("cand>=7 vs <=4",None),("同日>=3 vs =1",None),("同日>=2 vs =1",None)]:
 if "cand>=10" in lab: hi,lo=cand>=10,cand<=4
 elif "cand>=7" in lab: hi,lo=cand>=7,cand<=4
 elif ">=3" in lab: hi,lo=ec>=3,ec==1
 else: hi,lo=ec>=2,ec==1
 print(f"对比 {lab}: n_hi{hi.sum()} n_lo{lo.sum()} 次日差{(nxt[hi].mean()-nxt[lo].mean())*100:+.4f}pp Welch t{welch(nxt[hi],nxt[lo]):+.2f} | 全程净差{(net[hi].mean()-net[lo].mean())*100:+.4f}pp t{welch(net[hi],net[lo]):+.2f} (重叠持仓/同日相关,仅描述)")
for seg,m in [("2021-23",np.array([r["yr"]<=2023 for r in recs])),("2024-26",np.array([r["yr"]>=2024 for r in recs]))]:
 print(f"分段 {seg}: n{m.sum()} 次日毛均{nxt[m].mean()*100:+.4f}% 全程净均{net[m].mean()*100:+.4f}% cand均{cand[m].mean():.2f} 同日入场均{ec[m].mean():.2f} | cand>=7次日{nxt[m&(cand>=7)].mean()*100:+.4f}% (n{(m&(cand>=7)).sum()}) cand<=4次日{nxt[m&(cand<=4)].mean()*100:+.4f}% (n{(m&(cand<=4)).sum()}) | 同日>=2次日{nxt[m&(ec>=2)].mean()*100:+.4f}% (n{(m&(ec>=2)).sum()}) 同日=1次日{nxt[m&(ec==1)].mean()*100:+.4f}% (n{(m&(ec==1)).sum()})")
# weekly t overall next-day (entry ISO week)
wk=collections.defaultdict(list)
for r in recs: wk[r["week"]].append(r["nxt"])
ws=np.array([np.mean(v) for v in wk.values()])
print(f"次日收益入场周等权: {len(ws)}周 周均{ws.mean()*100:+.4f}% t{ws.mean()/(ws.std(ddof=1)/np.sqrt(len(ws))):+.2f} (重叠/同日相关,仅描述)")
print("formal_pass=0 DONE")
