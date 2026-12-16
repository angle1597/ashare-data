#!/usr/bin/env python3
"""5526 62全强制top5天集中构成审计(续5521): top5天占全强制picks 0.5199与
15/22单事件天的逐日构成, 只审计不立过滤, formal_pass=0.
源数据: 5521自带的5516逐日DAY行中22个ALL30(全强制)行原样嵌入
(date,cand,free,fstd,cl,ov,picks,uniq,full; free/cl/ov为DAY行2位小数);
集中段50天锚点沿5521(cand175/picks1279/uniq46/full38, 全强制60/1154/39/38).
经济量沿5521/5516未重跑、未核实. 口径沿5521: 全强制日=30种子全强制
(free>0且0<cl<=free,全取); 满复制=唯一(入场日,股票)事件复制倍数30,事后值;
top5=22天按picks降序前5(同分按日期升序, 边界无并列见断言);
单事件日=uniq==1; 中间2天=multi-event但非top5(04-16/05-28)."""
from collections import Counter
import statistics
from datetime import date

# 5521 DAY行中的22个ALL30行原样嵌入(字段精简, 值不变)
A = [
('2021-03-31',6,8.0,0.0,6.0,0.0,180,6,6),('2021-04-15',5,6.0,0.0,5.0,0.0,150,5,5),
('2021-04-16',4,3.0,0.0,2.0,2.0,60,2,2),('2021-04-19',5,1.0,0.0,1.0,4.0,30,1,1),
('2021-04-30',2,7.0,0.0,1.0,1.0,30,1,1),('2021-05-06',2,7.0,0.0,1.0,1.0,30,1,1),
('2021-05-07',3,6.0,0.0,3.0,0.0,90,3,3),('2021-05-10',2,3.0,0.0,1.0,1.0,30,1,1),
('2021-05-12',2,2.0,0.0,1.0,1.0,30,1,1),('2021-05-19',2,1.0,0.0,1.0,1.0,30,1,1),
('2021-05-21',2,4.0,0.0,1.0,1.0,30,1,1),('2021-05-27',5,4.47,0.5,3.0,2.0,90,3,3),
('2021-05-28',5,2.47,0.5,1.47,3.53,44,2,1),('2021-09-02',1,4.0,0.0,1.0,0.0,30,1,1),
('2021-09-06',1,4.37,0.48,1.0,0.0,30,1,1),('2021-09-10',1,5.37,0.48,1.0,0.0,30,1,1),
('2021-09-15',1,4.37,0.48,1.0,0.0,30,1,1),('2021-09-16',1,4.37,0.48,1.0,0.0,30,1,1),
('2021-09-17',2,4.0,0.0,1.0,1.0,30,1,1),('2021-09-27',1,4.0,0.0,1.0,0.0,30,1,1),
('2021-09-29',3,4.0,0.0,3.0,0.0,90,3,3),('2021-09-30',4,1.0,0.0,1.0,3.0,30,1,1)]
SEG = dict(cand=175, picks=1279, uniq=46, full=38)   # 集中段50天锚点(沿5521)
D,CAND,FREE,FSTD,CL,OV,PK,UQ,FU = range(9)
def s(rows,i): return sum(r[i] for r in rows)
def mean(rows,i): return s(rows,i)/len(rows)

# --- 复现5521锚点与题目数字 ---
assert len(A)==22 and (s(A,CAND),s(A,PK),s(A,UQ),s(A,FU))==(60,1154,39,38)
ranked = sorted(A, key=lambda r:(-r[PK], r[D]))
top5, rest17 = ranked[:5], ranked[5:]
single = [r for r in A if r[UQ]==1]
multi  = [r for r in A if r[UQ]>1]
mid2   = [r for r in multi if r not in top5]
assert [r[D] for r in top5]==['2021-03-31','2021-04-15','2021-05-07','2021-05-27','2021-09-29']
assert s(top5,PK)==600 and round(600/1154,4)==0.5199          # 题目数字1
assert len(single)==15 and round(15/22,4)==0.6818              # 题目数字2
assert ranked[4][PK]==90 and ranked[5][PK]==60                 # top5边界无并列,集合唯一
assert Counter(r[PK] for r in A)=={30:15,44:1,60:1,90:3,150:1,180:1}
assert all(r[PK]==30 for r in single) and len(multi)==7 and len(mid2)==2
print(f"TITLE-CHECK top5_picks=600/1154={600/1154:.4f} (of_SEG 600/1279={600/1279:.4f}) "
      f"single_days=15/22={15/22:.4f} boundary rank5_picks=90 rank6_picks=60(no_tie) CHECK_OK")

# --- 三分构成: top5 / 中间2天(多事件非top5) / 单事件15天 ---
for lab,rr in [('TOP5',top5),('MID2',mid2),('SINGLE15',single),('MULTI7',multi),('REST17',rest17)]:
    print(f"GROUP {lab} days={len(rr)}/22({len(rr)/22:.4f}) cand={s(rr,CAND)}({s(rr,CAND)/60:.4f}) "
          f"picks={s(rr,PK)}({s(rr,PK)/1154:.4f},of_SEG={s(rr,PK)/1279:.4f}) "
          f"uniq={s(rr,UQ)}({s(rr,UQ)/39:.4f}) full={s(rr,FU)}({s(rr,FU)/38:.4f}) "
          f"picks_per_day={mean(rr,PK):.4f} cand_per_day={mean(rr,CAND):.4f} "
          f"uniq_per_cand={s(rr,UQ)/s(rr,CAND):.4f} picks_per_cand={s(rr,PK)/s(rr,CAND):.4f} "
          f"picks_per_uniq={s(rr,PK)/s(rr,UQ):.4f} free~{mean(rr,FREE):.4f} cl~{mean(rr,CL):.4f} "
          f"ov~{mean(rr,OV):.4f} slack_free-cl~{mean(rr,FREE)-mean(rr,CL):+.4f}")
assert (s(top5,PK),s(mid2,PK),s(single,PK))==(600,104,450)
assert (s(top5,CAND),s(mid2,CAND),s(single,CAND))==(22,9,29)
assert (s(top5,UQ),s(mid2,UQ),s(single,UQ))==(20,4,15)
assert (s(top5,FU),s(mid2,FU),s(single,FU))==(20,3,15)
print("ACCOUNTING days 5+2+15=22 cand 22+9+29=60 picks 600+104+450=1154 "
      "uniq 20+4+15=39 full 20+3+15=38 CHECK_OK")

# --- 集中机制恒等式: picks=30*uniq 仅05-28例外(-16) ---
dev = [(r[D], r[PK]-30*r[UQ]) for r in A if r[PK]!=30*r[UQ]]
assert dev==[('2021-05-28',-16)]
print(f"IDENTITY picks=30*uniq on 21/22 days; sole deviation {dev} "
      f"(nonfull uniq mult=14,沿5521); top5 picks_share={600/1154:.4f} vs uniq_share={20/39:.4f} "
      f"diff={600/1154-20/39:+.4f} (05-28的-16在分母侧抬高top5份额)")
assert all(r[CL]==r[UQ] for r in top5) and all(r[CL]==1.0 for r in single)
print(f"CL-EQ-UNIQ top5 cl==uniq 5/5 (cl { [int(r[CL]) for r in top5] }); "
      f"single cl==1 15/15, ov==cand-1 15/15: "
      f"{all(abs(r[OV]-(r[CAND]-1))<1e-9 for r in single)}")

# --- top5逐日(排名序)与累计 ---
cum=0
for i,r in enumerate(top5,1):
    cum+=r[PK]
    print(f"TOP5 #{i} {r[D]} cand={r[CAND]} free={r[FREE]:.2f} cl={r[CL]:.2f} ov={r[OV]:.2f} "
          f"slack={r[FREE]-r[CL]:+.2f} picks={r[PK]}(share={r[PK]/1154:.4f},cum={cum}={cum/1154:.4f}) "
          f"uniq={r[UQ]} full={r[FU]} picks_per_cand={r[PK]/r[CAND]:.4f} uniq_per_cand={r[UQ]/r[CAND]:.4f}")
print(f"TOP5-INNER top2={330}/600={330/600:.4f} three_90s=270/600={270/600:.4f} "
      f"months={dict(sorted(Counter(r[D][5:7] for r in top5).items()))} "
      f"ov_sum~{s(top5,OV):.2f} (仅05-27 ov=2,其余4天ov=0) "
      f"dates_span={(date(2021,9,29)-date(2021,3,31)).days}d")
gaps=[(date.fromisoformat(b[D])-date.fromisoformat(a[D])).days
      for a,b in zip(sorted(top5),sorted(top5)[1:])]
print(f"TOP5-GAPS calendar_days_between={gaps}")

# --- 单事件15天逐日(日期序)与构成 ---
for r in single:
    print(f"SINGLE {r[D]} cand={r[CAND]} free={r[FREE]:.2f} cl={r[CL]:.2f} ov={r[OV]:.2f} "
          f"slack={r[FREE]-r[CL]:+.2f} picks=30(share={30/1154:.4f}) uniq=1 full=1 "
          f"picks_per_cand={30/r[CAND]:.4f}")
print(f"SINGLE-BREAKDOWN cand_dist={sorted(Counter(r[CAND] for r in single).items())} "
      f"months={dict(sorted(Counter(r[D][5:7] for r in single).items()))} "
      f"cand1_days=6(all Sep) cand2_days=7 cand4-5_days=2 "
      f"free_range={min(r[FREE] for r in single):.2f}..{max(r[FREE] for r in single):.2f} "
      f"free<=1_days={sum(r[FREE]<=1 for r in single)} ov_sum~{s(single,OV):.2f}")
assert Counter(r[CAND] for r in single)=={1:6,2:7,4:1,5:1}
assert Counter(r[D][5:7] for r in single)=={'04':2,'05':5,'09':8}

# --- 中间2天逐日 ---
for r in sorted(mid2):
    print(f"MID2 {r[D]} cand={r[CAND]} free={r[FREE]:.2f} cl={r[CL]:.2f} ov={r[OV]:.2f} "
          f"picks={r[PK]}(share={r[PK]/1154:.4f}) uniq={r[UQ]} full={r[FU]} "
          f"picks_per_uniq={r[PK]/r[UQ]:.4f} picks_per_cand={r[PK]/r[CAND]:.4f}")

# --- 逐月三分交叉(天数/picks) ---
for mo in ('03','04','05','09'):
    cells=[]
    for lab,rr in [('top5',top5),('mid2',mid2),('single',single)]:
        mm=[r for r in rr if r[D][5:7]==mo]; cells.append(f"{lab}={len(mm)}d/{s(mm,PK)}p")
    allm=[r for r in A if r[D][5:7]==mo]
    print(f"MONTHxGROUP 2021-{mo} ALL30={len(allm)}d/{s(allm,PK)}p " + " ".join(cells))

# --- 集中度补充: Lorenz/Gini/剔除敏感性(纯记账, 非反事实策略) ---
pk=sorted(r[PK] for r in A); n=len(pk)
gini=(2*sum((i+1)*p for i,p in enumerate(pk)))/(n*sum(pk))-(n+1)/n
hhi=sum((p/1154)**2 for p in pk)
print(f"CONCENTRATION mean={statistics.mean(pk):.4f} median={statistics.median(pk):.4f} "
      f"gini={gini:.4f} hhi={hhi:.4f} effective_days={1/hhi:.4f} "
      f"bottom15_share={450/1154:.4f} top5/bottom15_picks_ratio={600/450:.4f}")
for lab,rr in [('ex_top1',ranked[1:]),('ex_top2',ranked[2:]),('ex_top5',rest17)]:
    print(f"EXCLUSION-ACCOUNTING {lab} days={len(rr)} picks={s(rr,PK)} "
          f"mean_per_day={mean(rr,PK):.4f} median={statistics.median([r[PK] for r in rr]):.4f} "
          f"uniq={s(rr,UQ)} full={s(rr,FU)}")
print("TRIALS: 0 new parameter sets (descriptive top5/single-day concentration audit, "
      "no selection/filter/threshold scan); cumulative historical trials unverified")
print("formal_pass=0 (top5 concentration composition audit only, no filter, "
      "freeze unchanged, no pass report)")
