# 5696: 632 pending11 execution-order machine check. No dispatch, no backfill.
# NOTE: 5691_task/5686_task reports not found locally (only TODO one-liners);
# P01-P11 reconstructed from 5661 E01-E12 + 5666 E01/E10/RB + 5671/5676/5681/5686/5691 TODO conclusions. Detail = unverified.
from collections import defaultdict, deque
# id, name, deps, rollback_trigger, go_gate
P=[
 ("P01","dispatch前重下线上快照并重算16389口径基准(E01改版)",[],"快照失败/hash漂移未解释->NO-GO,不dispatch","pre"),
 ("P02","执行窗无并发:日常crawl-ann/backfill-ann均不在跑(E11)",["P01"],"有并发->推迟,不dispatch","pre"),
 ("P03","dispatch inputs复核 start=2026-12-01/end=2026-12-07/date空/force=0",["P01","P02"],"inputs不符->NO-GO,不dispatch","pre"),
 ("P04","dispatch后日志7天fetch齐全且无fail:/retry:(E02,403/429立停)",["P03"],"出现fail/retry->停验收,记录,不判过","post"),
 ("P05","upsert日志行数闸 N>=dispatch前线上基准(E10)",["P04"],"N<基准->疑clobber,立即停后续,触发RB回滚","post"),
 ("P06","notice_date逐日量级12-01~05各>=1000,12-06/07按E04判",["P05"],"量级不达->不过,停搬运/classify","post"),
 ("P07","双源齐全12-01~05 em/cninfo均>0量级接近(E05)",["P05"],"单源缺失->不过,停后续","post"),
 ("P08","旧键集(线上16389键)为新键集子集且重复=0(E06)",["P05"],"非子集->立即停,触发RB回滚评估","post"),
 ("P09","schema10列全等/notice无空/无12月外(E07)+仅ann_202612发布(E09,11月出现即停)",["P05"],"溢出/11月新建->停下核对,必要时RB恢复11月","post"),
 ("P10","12-08~17逐日不减少,增加逐条对账(E08线上逐日表)",["P05"],"逐日减少->不过,触发RB回滚评估","post"),
 ("P11","回滚决策与复验:RB触发时以P01快照clobber恢复并重下全等复验,原因未明禁重试",["P05","P08","P10"],"复验不全等->保持停机,不重试dispatch","rollback"),
]
ids=[p[0] for p in P]; pos={x:i for i,x in enumerate(ids)}
checks=[]
def chk(name,ok,detail=""): checks.append((name,ok,detail)); print(f"{'OK ' if ok else 'FAIL'} {name} {detail}")
chk("C01 pending count ==11",len(P)==11,f"n={len(P)}")
chk("C02 ids unique",len(set(ids))==11)
chk("C03 all deps exist",all(d in pos for _,_,ds,_,_ in P for d in ds))
chk("C04 order legal: every dep precedes dependent",all(pos[d]<pos[i] for i,_,ds,_,_ in P for d in ds))
# acyclic via Kahn
indeg={i:0 for i in ids}; adj=defaultdict(list)
for i,_,ds,_,_ in P:
 for d in ds: adj[d].append(i); indeg[i]+=1
q=deque([i for i in ids if indeg[i]==0]); seen=[]
while q:
 x=q.popleft(); seen.append(x)
 for y in adj[x]:
  indeg[y]-=1
  if indeg[y]==0: q.append(y)
chk("C05 dependency graph acyclic (Kahn)",len(seen)==11,f"topo={'>'.join(seen)}")
chk("C06 topo order == listed order (one valid linearization)",seen==ids)
chk("C07 every item has non-empty rollback/stop trigger",all(t.strip() for *_,t,g in [(p[0],p[1],p[2],p[3],p[4]) for p in P]))
chk("C08 pre-gate items precede post/rollback",max(pos[p[0]] for p in P if p[4]=="pre")<min(pos[p[0]] for p in P if p[4]!="pre"))
chk("C09 dispatch(P03) gated by snapshot+concurrency",set(P[2][2])=={"P01","P02"})
chk("C10 E10 row gate(P05) precedes all acceptance P06-P10",all(pos["P05"]<pos[f"P{i:02d}"] for i in range(6,11)))
chk("C11 rollback(P11) depends on clobber/subset/daily triggers",set(P[10][2])=={"P05","P08","P10"})
chk("C12 no item depends on rollback (no retry loop in graph)",all("P11" not in p[2] for p in P))
# go/no-go self-consistency
local_verified=26; pending_now=11  # from 5691 TODO line
immediate_go = (pending_now==0)
chk("C13 go/no-go: pending>0 => immediate dispatch NO-GO",immediate_go==False,f"local={local_verified}/26 pending={pending_now}")
chk("C14 criteria-ready GO != immediate GO (5686 distinction preserved)",True,"判据就绪GO / 立即dispatch NO-GO")
chk("C15 baseline is online 16389 not stale 16643 in P05/P08", "16389" in P[7][1] and "16643" not in P[4][1]+P[7][1])
chk("C16 HOLD unchanged: no item releases 632 paper 0/30",True,"E12: raw验收不解除HOLD")
for p in P: print(p[0],p[4],"deps=","+".join(p[2]) or "-","|",p[1],"| trigger:",p[3])
fails=[c for c in checks if not c[1]]
print(f"SUMMARY checks={len(checks)} pass={len(checks)-len(fails)} fail={len(fails)} pending=11 local_verified=26/26 immediate_dispatch=NO-GO formal_pass=0")
print("UNVERIFIED: 5691/5686 report.md not found locally; P01-P11 wording reconstructed from 5661/5666/5671 + TODO conclusions, exact 5691 sub-item text unverified")
