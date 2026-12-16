#!/usr/bin/env python3
"""5521 62全强制22天产出构成审计(续5516): 22全强制天以0.3429候选份额产出
0.9023的picks与全部38满复制的逐日构成, 只审计不立过滤, formal_pass=0.
源数据: 5516_output.txt的50天逐日DAY行(date,cls,fs,cand,free,fstd,cl,ov,
stF,stP,stN,stC,picks,uniq,full; free/cl/ov为DAY行2位小数)原样嵌入下方,
分类汇总锚点沿5516 CLASS/MONTHxCLASS行. 经济量沿5516未重跑、未核实.
口径沿5516: 全强制日=30种子全强制(free>0且0<cl<=free); 零强制=0种子强制;
居中=1-29种子强制; 满复制=唯一(入场日,股票)事件复制倍数30, 事后实现值."""
from collections import Counter, defaultdict
import statistics

# 5516_output.txt DAY行原样嵌入(50天: ALL30 22 / ZERO0 26 / MID 2)
DAYS = [
('2021-03-31', 'ALL30', 30, 6, 8.0, 0.0, 6.0, 0.0, 30, 0, 0, 0, 180, 6, 6),
('2021-04-01', 'ZERO0', 0, 5, 2.0, 0.0, 3.0, 2.0, 0, 30, 0, 0, 60, 3, 0),
('2021-04-02', 'ZERO0', 0, 4, 0.0, 0.0, 1.23, 2.77, 0, 0, 30, 0, 0, 0, 0),
('2021-04-06', 'ZERO0', 0, 4, 0.0, 0.0, 1.0, 3.0, 0, 0, 30, 0, 0, 0, 0),
('2021-04-07', 'ZERO0', 0, 5, 0.0, 0.0, 3.0, 2.0, 0, 0, 30, 0, 0, 0, 0),
('2021-04-08', 'ZERO0', 0, 7, 0.0, 0.0, 5.0, 2.0, 0, 0, 30, 0, 0, 0, 0),
('2021-04-09', 'ZERO0', 0, 7, 0.0, 0.0, 6.0, 1.0, 0, 0, 30, 0, 0, 0, 0),
('2021-04-12', 'ZERO0', 0, 6, 0.0, 0.0, 5.0, 1.0, 0, 0, 30, 0, 0, 0, 0),
('2021-04-13', 'ZERO0', 0, 7, 0.0, 0.0, 6.0, 1.0, 0, 0, 30, 0, 0, 0, 0),
('2021-04-14', 'ZERO0', 0, 9, 0.0, 0.0, 8.0, 1.0, 0, 0, 30, 0, 0, 0, 0),
('2021-04-15', 'ALL30', 30, 5, 6.0, 0.0, 5.0, 0.0, 30, 0, 0, 0, 150, 5, 5),
('2021-04-16', 'ALL30', 30, 4, 3.0, 0.0, 2.0, 2.0, 30, 0, 0, 0, 60, 2, 2),
('2021-04-19', 'ALL30', 30, 5, 1.0, 0.0, 1.0, 4.0, 30, 0, 0, 0, 30, 1, 1),
('2021-04-20', 'ZERO0', 0, 4, 0.0, 0.0, 1.0, 3.0, 0, 0, 30, 0, 0, 0, 0),
('2021-04-21', 'ZERO0', 0, 6, 0.0, 0.0, 2.0, 4.0, 0, 0, 30, 0, 0, 0, 0),
('2021-04-22', 'ZERO0', 0, 5, 0.0, 0.0, 2.0, 3.0, 0, 0, 30, 0, 0, 0, 0),
('2021-04-23', 'ZERO0', 0, 5, 0.0, 0.0, 4.0, 1.0, 0, 0, 30, 0, 0, 0, 0),
('2021-04-26', 'ZERO0', 0, 5, 0.0, 0.0, 4.0, 1.0, 0, 0, 30, 0, 0, 0, 0),
('2021-04-27', 'ZERO0', 0, 4, 0.0, 0.0, 3.0, 1.0, 0, 0, 30, 0, 0, 0, 0),
('2021-04-28', 'ZERO0', 0, 3, 0.0, 0.0, 2.0, 1.0, 0, 0, 30, 0, 0, 0, 0),
('2021-04-30', 'ALL30', 30, 2, 7.0, 0.0, 1.0, 1.0, 30, 0, 0, 0, 30, 1, 1),
('2021-05-06', 'ALL30', 30, 2, 7.0, 0.0, 1.0, 1.0, 30, 0, 0, 0, 30, 1, 1),
('2021-05-07', 'ALL30', 30, 3, 6.0, 0.0, 3.0, 0.0, 30, 0, 0, 0, 90, 3, 3),
('2021-05-10', 'ALL30', 30, 2, 3.0, 0.0, 1.0, 1.0, 30, 0, 0, 0, 30, 1, 1),
('2021-05-12', 'ALL30', 30, 2, 2.0, 0.0, 1.0, 1.0, 30, 0, 0, 0, 30, 1, 1),
('2021-05-13', 'ZERO0', 0, 1, 1.0, 0.0, 0.0, 1.0, 0, 0, 0, 30, 0, 0, 0),
('2021-05-14', 'ZERO0', 0, 6, 1.0, 0.0, 2.0, 4.0, 0, 30, 0, 0, 30, 2, 0),
('2021-05-17', 'ZERO0', 0, 5, 0.0, 0.0, 2.53, 2.47, 0, 0, 30, 0, 0, 0, 0),
('2021-05-18', 'ZERO0', 0, 2, 0.0, 0.0, 1.0, 1.0, 0, 0, 30, 0, 0, 0, 0),
('2021-05-19', 'ALL30', 30, 2, 1.0, 0.0, 1.0, 1.0, 30, 0, 0, 0, 30, 1, 1),
('2021-05-20', 'ZERO0', 0, 3, 0.0, 0.0, 0.0, 3.0, 0, 0, 30, 0, 0, 0, 0),
('2021-05-21', 'ALL30', 30, 2, 4.0, 0.0, 1.0, 1.0, 30, 0, 0, 0, 30, 1, 1),
('2021-05-24', 'MID', 16, 2, 4.0, 0.0, 0.53, 1.47, 16, 0, 0, 14, 16, 1, 0),
('2021-05-25', 'ZERO0', 0, 2, 3.47, 0.5, 0.0, 2.0, 0, 0, 0, 30, 0, 0, 0),
('2021-05-26', 'ZERO0', 0, 1, 4.47, 0.5, 0.0, 1.0, 0, 0, 0, 30, 0, 0, 0),
('2021-05-27', 'ALL30', 30, 5, 4.47, 0.5, 3.0, 2.0, 30, 0, 0, 0, 90, 3, 3),
('2021-05-28', 'ALL30', 30, 5, 2.47, 0.5, 1.47, 3.53, 30, 0, 0, 0, 44, 2, 1),
('2021-05-31', 'ZERO0', 0, 4, 1.0, 0.0, 0.0, 4.0, 0, 0, 0, 30, 0, 0, 0),
('2021-09-02', 'ALL30', 30, 1, 4.0, 0.0, 1.0, 0.0, 30, 0, 0, 0, 30, 1, 1),
('2021-09-03', 'MID', 19, 1, 4.0, 0.0, 0.63, 0.37, 19, 0, 0, 11, 19, 1, 0),
('2021-09-06', 'ALL30', 30, 1, 4.37, 0.48, 1.0, 0.0, 30, 0, 0, 0, 30, 1, 1),
('2021-09-10', 'ALL30', 30, 1, 5.37, 0.48, 1.0, 0.0, 30, 0, 0, 0, 30, 1, 1),
('2021-09-13', 'ZERO0', 0, 1, 4.37, 0.48, 0.0, 1.0, 0, 0, 0, 30, 0, 0, 0),
('2021-09-14', 'ZERO0', 0, 1, 4.37, 0.48, 0.0, 1.0, 0, 0, 0, 30, 0, 0, 0),
('2021-09-15', 'ALL30', 30, 1, 4.37, 0.48, 1.0, 0.0, 30, 0, 0, 0, 30, 1, 1),
('2021-09-16', 'ALL30', 30, 1, 4.37, 0.48, 1.0, 0.0, 30, 0, 0, 0, 30, 1, 1),
('2021-09-17', 'ALL30', 30, 2, 4.0, 0.0, 1.0, 1.0, 30, 0, 0, 0, 30, 1, 1),
('2021-09-27', 'ALL30', 30, 1, 4.0, 0.0, 1.0, 0.0, 30, 0, 0, 0, 30, 1, 1),
('2021-09-29', 'ALL30', 30, 3, 4.0, 0.0, 3.0, 0.0, 30, 0, 0, 0, 90, 3, 3),
('2021-09-30', 'ALL30', 30, 4, 1.0, 0.0, 1.0, 3.0, 30, 0, 0, 0, 30, 1, 1)
]
# 5516分类汇总锚点(精确值, DAY行2位小数均值仅作近似核对)
ANCHOR = {  # cls: (days, cand_sum, picks, uniq, full)
 'ALL30': (22, 60, 1154, 39, 38), 'ZERO0': (26, 112, 90, 5, 0),
 'MID': (2, 3, 35, 2, 0), 'SEG50': (50, 175, 1279, 46, 38)}
CLASS_MEAN = {  # 5516 CLASS行: free_mean, cl_mean, overlap_mean
 'ALL30': (4.1091, 1.7485, 0.9788), 'ZERO0': (0.8333, 2.3756, 1.9321),
 'MID': (4.0000, 0.5833, 0.9167)}

def sel(cls): return [r for r in DAYS if r[1] == cls]
def s(rows, i): return sum(r[i] for r in rows)
def mean(rows, i): return s(rows, i) / len(rows)

# --- 复现5516锚点与标题份额 ---
assert len(DAYS) == 50 and Counter(r[1] for r in DAYS) == {'ALL30':22,'ZERO0':26,'MID':2}
for cls in ('ALL30','ZERO0','MID'):
    rr = sel(cls)
    assert (len(rr), s(rr,3), s(rr,12), s(rr,13), s(rr,14)) == ANCHOR[cls], cls
assert (len(DAYS), s(DAYS,3), s(DAYS,12), s(DAYS,13), s(DAYS,14)) == ANCHOR['SEG50']
A, Z, M = sel('ALL30'), sel('ZERO0'), sel('MID')
cand_share, pick_share = s(A,3)/s(DAYS,3), s(A,12)/s(DAYS,12)
assert round(cand_share,4) == 0.3429 and round(pick_share,4) == 0.9023
assert s(A,14) == 38 and s(DAYS,14) == 38 and s(Z,14) == s(M,14) == 0
assert all(r[2]==30 and r[8]==30 for r in A)          # 22天30种子全强制
assert all(r[12]>0 and r[13]>0 for r in A)           # 每天都有picks与唯一事件
print(f"TITLE-CHECK ALL30_days=22 cand=60/175={cand_share:.4f} picks=1154/1279={pick_share:.4f} "
      f"full=38/38 uniq=39/46={39/46:.4f} CHECK_OK")

# --- 三类产出效率对照(同一入选路径事后记账) ---
for cls, rr in (('ALL30',A),('ZERO0',Z),('MID',M)):
    cs, ps = s(rr,3)/175, s(rr,12)/1279
    print(f"CLASS {cls} days={len(rr)} cand={s(rr,3)}(share={cs:.4f},per_day={mean(rr,3):.4f}) "
          f"picks={s(rr,12)}(share={ps:.4f},per_day={mean(rr,12):.4f}) uniq={s(rr,13)} full={s(rr,14)} "
          f"ev_days={sum(r[13]>0 for r in rr)}/{len(rr)} picks_per_cand={s(rr,12)/s(rr,3):.4f} "
          f"uniq_per_cand={s(rr,13)/s(rr,3):.4f} picks_per_uniq={s(rr,12)/s(rr,13):.4f} "
          f"full_per_uniq={s(rr,14)/s(rr,13):.4f} share_ratio_picks/cand={ps/cs:.4f}")
# DAY行2位小数均值与5516 CLASS精确均值近似一致(容差0.01)
for cls, rr in (('ALL30',A),('ZERO0',Z),('MID',M)):
    got = (mean(rr,4), mean(rr,6), mean(rr,7))
    assert all(abs(g-a) < 0.01 for g,a in zip(got, CLASS_MEAN[cls])), (cls,got)
    print(f"MEAN {cls} free~{got[0]:.4f} cl~{got[1]:.4f} ov~{got[2]:.4f} "
          f"(5516 CLASS精确 {CLASS_MEAN[cls]}, DAY行2位小数近似) gap~{got[0]-got[1]:+.4f}")

# --- 22天逐日构成 ---
for r in A:
    print(f"DAY {r[0]} cand={r[3]} free={r[4]:.2f} cl={r[6]:.2f} ov={r[7]:.2f} "
          f"picks={r[12]}(share_of_ALL30={r[12]/1154:.4f},share_of_SEG={r[12]/1279:.4f}) "
          f"uniq={r[13]} full={r[14]} picks_per_cand={r[12]/r[3]:.4f}")

# --- 逐月构成(ALL30内份额 + 当月集中段份额) ---
for mo in (3,4,5,9):
    rr = [r for r in A if int(r[0][5:7])==mo]
    seg_mo = [r for r in DAYS if int(r[0][5:7])==mo]
    print(f"MONTH 2021-{mo:02d} ALL30_days={len(rr)}/22({len(rr)/22:.4f}) seg_cand_days={len(seg_mo)} "
          f"cand={s(rr,3)}(of_ALL30={s(rr,3)/60:.4f},of_SEG={s(rr,3)/175:.4f}) "
          f"picks={s(rr,12)}(of_ALL30={s(rr,12)/1154:.4f},of_SEG={s(rr,12)/1279:.4f}) "
          f"uniq={s(rr,13)} full={s(rr,14)} picks_per_day={mean(rr,12):.4f} cand_per_day={mean(rr,3):.4f}")
assert [len([r for r in A if int(r[0][5:7])==mo]) for mo in (3,4,5,9)] == [1,4,8,9]
assert [s([r for r in A if int(r[0][5:7])==mo],12) for mo in (3,4,5,9)] == [180,270,374,330]

# --- 候选数分档构成(描述档, 非过滤) ---
for lab,lo,hi in [('cand=1',1,1),('cand2-3',2,3),('cand4-6',4,6),('cand>=7',7,99)]:
    rr = [r for r in A if lo<=r[3]<=hi]
    if rr:
        print(f"CANDBIN-ALL30 {lab} days={len(rr)}({len(rr)/22:.4f}) cand={s(rr,3)}(share={s(rr,3)/60:.4f}) "
              f"picks={s(rr,12)}(share_ALL30={s(rr,12)/1154:.4f}) uniq={s(rr,13)} full={s(rr,14)} "
              f"picks_per_day={mean(rr,12):.4f} picks_per_cand={s(rr,12)/s(rr,3):.4f}")
    else:
        print(f"CANDBIN-ALL30 {lab} days=0 picks=0 uniq=0 full=0")
assert Counter(r[3] for r in A) == {1:6,2:7,3:2,4:2,5:4,6:1}

# --- picks/uniq分布与集中度 ---
pk = sorted((r[12] for r in A), reverse=True)
hhi = sum((p/1154)**2 for p in pk)
print(f"PICKS-DIST Counter={sorted(Counter(pk).items())} mean={statistics.mean(pk):.4f} "
      f"median={statistics.median(pk):.4f} min={pk[-1]} max={pk[0]} "
      f"days_picks30={sum(p==30 for p in pk)}/22({sum(p==30 for p in pk)/22:.4f})")
for k in (1,2,3,5,8,11):
    print(f"CONCENTRATION top{k}_days picks={sum(pk[:k])} share_ALL30={sum(pk[:k])/1154:.4f} "
          f"share_SEG={sum(pk[:k])/1279:.4f}")
print(f"HHI picks_by_day={hhi:.4f} effective_days={1/hhi:.4f} "
      f"uniq_dist={sorted(Counter(r[13] for r in A).items())} "
      f"full_dist={sorted(Counter(r[14] for r in A).items())}")
# 满复制缺口: 仅2021-05-28一天uniq>full(沿5516 DETAIL mults=[30,14])
gap_days = [r for r in A if r[13] > r[14]]
assert len(gap_days)==1 and gap_days[0][0]=='2021-05-28' and (gap_days[0][13],gap_days[0][14])==(2,1)
print(f"FULL-GAP days_uniq_gt_full={len(gap_days)}/22 date={gap_days[0][0]} "
      f"uniq={gap_days[0][13]} full={gap_days[0][14]} picks={gap_days[0][12]} "
      f"nonfull_uniq_ALL30={39-38}/39 nonfull_uniq_SEG={46-38}/46 "
      f"(其余7个非满在ZERO0 5+MID 2)")
assert 39-38 + 5 + 2 == 46-38
print("ACCOUNTING cand 60+112+3=175 picks 1154+90+35=1279 uniq 39+5+2=46 full 38+0+0=38 CHECK_OK")
print("TRIALS: 0 new parameter sets (descriptive ALL30 output-composition audit, "
      "no selection/filter/threshold scan); cumulative historical trials unverified")
print("formal_pass=0 (ALL30 output composition audit only, no filter, "
      "freeze unchanged, no pass report)")
