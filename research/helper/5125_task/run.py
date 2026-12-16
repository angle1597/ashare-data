import csv, math, statistics
from collections import defaultdict, Counter
# 5125 2025的7月宽分布逐笔审计(续5120): 只审计 formal_pass=0
# 口径沿5120: 基线=剔双top(sh605169 idx706 + sz002871 idx712,均2025-08入场)后,
# 2025贡献按入场月归集, 贡献=cap_ent_excl2(tc)*(gross-tc) 精确可加分解(含复利路径权重,
# 非该月独立组合终值,月间不可连乘). 基准tc=0.5%(每笔往返总成本),另报0.25%/1%.
# 胜率主口径=贡献>0(已平仓等价gross>tc);另报gross>0胜率以区分成本线.
# 分布宽度: sd=样本标准差(ddof=1); 四分位=线性插值(type7); IQR=Q3-Q1.
# 集中度: topk份额(占该月/占2025), 达50/80/90%所需笔数, HHI=sum(逐笔占该月份额^2)
# (份额带符号,平方后正负同计), 有效笔数=1/HHI.
LEDGER="/home/hatch/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv"
rows=list(csv.DictReader(open(LEDGER)))
closed=[r for r in rows if r['status']=='closed']; openr=[r for r in rows if r['status']!='closed']
for i,r in enumerate(rows):
    r['idx']=i; r['gross']=float(r['gross_r']); r['cap']=float(r['cap_ent'])
    r['year']=int(r['entry_date'][:4]); r['month']=r['entry_date'][:7]
print(f"LEDGER rows={len(rows)} closed={len(closed)} open={len(openr)} open_entry_years={[r['year'] for r in openr]}")
print(f"ENTRY days={len(set(r['entry_date'] for r in rows))} codes={len(set(r['code'] for r in rows))} range={min(r['entry_date'] for r in rows)}..{max(r['exit_date'] for r in rows)}")
# 8槽链重建(同5110/5115/5120)
free=[(0.125,i) for i in range(8)]; chains=defaultdict(list); pending=[]; maxerr=0; unmatched=0
for idx,r in enumerate(rows):
    still=[]
    for ed,ca,slot in pending:
        (free.append((ca,slot)) if ed<=r['entry_date'] else still.append((ed,ca,slot)))
    pending=still
    j=min(range(len(free)),key=lambda k:abs(free[k][0]-r['cap'])); err=abs(free[j][0]-r['cap']); maxerr=max(maxerr,err)
    if err>1e-5: unmatched+=1
    slot=free.pop(j)[1]; r['slot']=slot; chains[slot].append(idx)
    if r['status']=='closed': pending.append((r['exit_date'],r['cap']*(1+r['gross']-0.005),slot))
print(f"CHAINS lens={[len(chains[i]) for i in sorted(chains)]} max_match_err={maxerr:.2e} unmatched={unmatched}")
assert unmatched==0

def run_path(tc, skip_idx=frozenset()):
    term=0.0; ci={}; capi={}; cy=defaultdict(float); cm25=defaultdict(float)
    for slot,idxs in chains.items():
        cap=0.125
        for idx in idxs:
            r=rows[idx]
            if idx in skip_idx: continue
            capi[idx]=cap
            if r['status']=='closed':
                c=cap*(r['gross']-tc); cap*=(1+r['gross']-tc)
            else:
                c=cap*r['gross']; cap*=(1+r['gross'])
            ci[idx]=c; cy[r['year']]+=c
            if r['year']==2025: cm25[r['month']]+=c
        term+=cap
    return term,ci,capi,dict(cy),dict(cm25)

def quantile(xs,q):
    s=sorted(xs); n=len(s)
    if n==1: return s[0]
    h=(n-1)*q; lo=int(math.floor(h)); hi=min(lo+1,n-1)
    return s[lo]+(s[hi]-s[lo])*(h-lo)

def dist(xs):
    return dict(n=len(xs),mean=statistics.mean(xs),median=statistics.median(xs),
                sd=statistics.stdev(xs) if len(xs)>1 else 0.0,
                q1=quantile(xs,0.25),q3=quantile(xs,0.75),
                iqr=quantile(xs,0.75)-quantile(xs,0.25),
                mn=min(xs),mx=max(xs),rng=max(xs)-min(xs))

def pearson(a,b):
    ma,mb=statistics.mean(a),statistics.mean(b)
    num=sum((x-ma)*(y-mb) for x,y in zip(a,b))
    den=math.sqrt(sum((x-ma)**2 for x in a)*sum((y-mb)**2 for y in b))
    return num/den if den else float('nan')

MONTHS=[f"2025-{m:02d}" for m in range(1,13)]
cnt=Counter(r['month'] for r in rows if r['year']==2025)
print(f"2025 entry trades by month={ {m:cnt.get(m,0) for m in MONTHS} } total={sum(cnt.values())}")

# 双top定位(同5120: 8月贡献最大笔,再剔后8月次大笔)
_,ci_b,_,_,_=run_path(0.005)
aug=[r for r in rows if r['month']=='2025-08']
top1=max(aug,key=lambda r:ci_b[r['idx']])
_,ci_1,_,_,_=run_path(0.005,skip_idx=frozenset({top1['idx']}))
top2=max([r for r in aug if r['idx']!=top1['idx']],key=lambda r:ci_1[r['idx']])
skip2=frozenset({top1['idx'],top2['idx']})
term,ci,capi,cy,cm=run_path(0.005,skip_idx=skip2)
print(f"TOP1 idx={top1['idx']} code={top1['code']} entry={top1['entry_date']} slot={top1['slot']} gross={top1['gross']:+.4%}")
print(f"TOP2 idx={top2['idx']} code={top2['code']} entry={top2['entry_date']} slot={top2['slot']} gross={top2['gross']:+.4%}")
order=sorted(MONTHS,key=lambda m:-cm.get(m,0.0))
top3m=order[:3]; top3_sum=sum(cm[m] for m in top3m)
print(f"RECONCILE excl2_2025={cy[2025]:+.6f} target5120=+0.738505 diff={cy[2025]-0.738505:+.6f}")
print(f"RECONCILE excl2_terminal={term:.6f} target5120=1.937584 diff={term-1.937584:+.6f}")
print(f"TOP3 months={top3m} contribs={[round(cm[m],6) for m in top3m]} sum={top3_sum:+.6f} share2025={top3_sum/cy[2025]:+.2%} target5120=85.98%")
pool=sorted([r for r in rows if r['month'] in top3m],key=lambda r:-ci[r['idx']])
pool_top3=sum(ci[r['idx']] for r in pool[:3]); pool_top10=sum(ci[r['idx']] for r in pool[:10])
print(f"POOL n={len(pool)} top3_contrib={pool_top3:+.6f} share2025={pool_top3/cy[2025]:+.2%} target5120=45.40% "
      f"top10_contrib={pool_top10:+.6f} share2025={pool_top10/cy[2025]:+.2%} target5120=75.92%")
# 断言对账5120
assert top1['code']=='sh605169' and top1['idx']==706 and top2['code']=='sz002871' and top2['idx']==712
assert top3m==['2025-10','2025-02','2025-07'], top3m
assert abs(cy[2025]-0.738505)<1e-6 and abs(term-1.937584)<1e-6
assert abs(cm['2025-10']-0.277482)<1e-6 and abs(cm['2025-02']-0.179261)<1e-6 and abs(cm['2025-07']-0.178235)<1e-6
assert abs(top3_sum-0.634978)<1e-6 and abs(top3_sum/cy[2025]-0.8598)<5e-5
assert len(pool)==42 and abs(pool_top3/cy[2025]-0.4540)<5e-5 and abs(pool_top10/cy[2025]-0.7592)<5e-5
assert cnt['2025-07']==18 and cnt['2025-10']==11 and cnt['2025-02']==13
print("ASSERT 对账5120: 双top/三月10-2-7/2025=+0.738505/终值1.937584/三月占85.98%/42笔top3占45.40% OK")

FOCUS=['2025-07','2025-10','2025-02']  # 7月为主,10/2月对照
summary={}
for m in FOCUS:
    tr=sorted([r for r in rows if r['month']==m],key=lambda r:-ci[r['idx']])
    cs=[ci[r['idx']] for r in tr]; gs=[r['gross'] for r in tr]; caps=[capi[r['idx']] for r in tr]
    pos=[c for c in cs if c>0]; neg=[c for c in cs if c<0]
    dc, dg, dcap = dist(cs), dist(gs), dist(caps)
    shares=[c/cm[m] for c in cs]; hhi=sum(s*s for s in shares)
    cum=[]; s=0.0
    for c in cs: s+=c; cum.append(s/cm[m])
    need={t: next((k+1 for k,v in enumerate(cum) if v>=t), None) for t in (0.5,0.8,0.9)}
    summary[m]=dict(tr=tr,cs=cs,gs=gs,dc=dc,dg=dg,dcap=dcap,hhi=hhi,need=need,cum=cum)
    print(f"\n== MONTH {m} n={len(tr)} contrib={cm[m]:+.6f} share2025={cm[m]/cy[2025]:+.2%} ==")
    print(f"WIN {m} contrib_pos={len(pos)}/{len(tr)}={len(pos)/len(tr):.2%} pos_sum={sum(pos):+.4f} "
          f"neg={len(neg)}/{len(tr)} neg_sum={sum(neg):+.4f} gross_pos={sum(1 for g in gs if g>0)}/{len(tr)}={sum(1 for g in gs if g>0)/len(tr):.2%} "
          f"gross_gt_0.5pct={sum(1 for g in gs if g>0.005)}/{len(tr)} avg_pos_contrib={statistics.mean(pos) if pos else 0:+.4f} "
          f"avg_neg_contrib={statistics.mean(neg) if neg else 0:+.4f} payoff_ratio={abs(statistics.mean(pos)/statistics.mean(neg)) if pos and neg else float('nan'):.2f}")
    print(f"GROSS_BANDS {m} ge20pct={sum(1 for g in gs if g>=0.20)} ge10pct={sum(1 for g in gs if g>=0.10)} "
          f"ge5pct={sum(1 for g in gs if g>=0.05)} 0to5pct={sum(1 for g in gs if 0<g<0.05)} le0={sum(1 for g in gs if g<=0)} "
          f"le_minus5pct={sum(1 for g in gs if g<=-0.05)}")
    print(f"DIST_GROSS {m} mean={dg['mean']:+.4%} median={dg['median']:+.4%} sd_sample={dg['sd']:.4%} "
          f"Q1={dg['q1']:+.4%} Q3={dg['q3']:+.4%} IQR={dg['iqr']:.4%} min={dg['mn']:+.4%} max={dg['mx']:+.4%} range={dg['rng']:.4%}")
    print(f"DIST_CONTRIB {m} mean={dc['mean']:+.6f} median={dc['median']:+.6f} sd_sample={dc['sd']:.6f} "
          f"Q1={dc['q1']:+.6f} Q3={dc['q3']:+.6f} IQR={dc['iqr']:.6f} min={dc['mn']:+.6f} max={dc['mx']:+.6f} range={dc['rng']:.6f} "
          f"cv_sd_over_mean={dc['sd']/dc['mean']:.3f}")
    print(f"DIST_CAPENT {m} mean={dcap['mean']:.4f} median={dcap['median']:.4f} sd_sample={dcap['sd']:.4f} "
          f"Q1={dcap['q1']:.4f} Q3={dcap['q3']:.4f} IQR={dcap['iqr']:.4f} min={dcap['mn']:.4f} max={dcap['mx']:.4f} "
          f"corr_gross_contrib={pearson(gs,cs):.4f} corr_cap_contrib={pearson(caps,cs):.4f}")
    for k in (1,2,3,5):
        if k<=len(tr):
            ssum=sum(cs[:k])
            print(f"CONC {m} top{k} codes={[r['code'] for r in tr[:k]]} contrib={ssum:+.4f} share_month={ssum/cm[m]:+.2%} "
                  f"share2025={ssum/cy[2025]:+.2%} residual_after_top{k}={cm[m]-ssum:+.4f} residual_share_month={(cm[m]-ssum)/cm[m]:+.2%}")
    print(f"CONC {m} HHI={hhi:.4f} eff_n={1/hhi:.2f} need50={need[0.5]} need80={need[0.8]} need90={need[0.9]} "
          f"bottom3_sum={sum(cs[-3:]):+.4f} worst={tr[-1]['code']} {cs[-1]:+.4f} gross={tr[-1]['gross']:+.4%}")
    codes=Counter(r['code'] for r in tr)
    print(f"UNIQUE {m} codes={len(codes)}/{len(tr)} repeats={ {c:n for c,n in codes.items() if n>1} } "
          f"entry_days={len(set(r['entry_date'] for r in tr))} slots_used={len(set(r['slot'] for r in tr))} "
          f"top4_cap_share={sum(caps[:4])/sum(caps):.2%} top4_caps={[round(c,4) for c in caps[:4]]} "
          f"gross_mean_over_median={dg['mean']/dg['median'] if dg['median'] else float('nan'):.2f}")
    cumv=0.0
    for k,r in enumerate(tr,1):
        cumv+=ci[r['idx']]
        print(f"TRADE {m} rank={k} idx={r['idx']} code={r['code']} entry={r['entry_date']} exit={r['exit_date']} slot={r['slot']} "
              f"gross={r['gross']:+.4%} cap_ent_excl2={capi[r['idx']]:.4f} contrib={ci[r['idx']]:+.6f} "
              f"share_month={ci[r['idx']]/cm[m]:+.2%} share2025={ci[r['idx']]/cy[2025]:+.2%} cum_share_month={cumv/cm[m]:+.2%}")

# 三月对照速览(一行一月,便于report引用)
print("\n== COMPARE 7月 vs 10月 vs 2月 (基准0.5%) ==")
for m in FOCUS:
    s=summary[m]; tr=s['tr']; cs=s['cs']
    print(f"COMPARE {m} n={len(tr)} contrib={cm[m]:+.4f} share2025={cm[m]/cy[2025]:+.2%} "
          f"win={sum(1 for c in cs if c>0)}/{len(tr)}={sum(1 for c in cs if c>0)/len(tr):.2%} "
          f"top1_share={cs[0]/cm[m]:+.2%} top3_share={sum(cs[:3])/cm[m]:+.2%} top5_share={sum(cs[:5])/cm[m]:+.2%} "
          f"HHI={s['hhi']:.4f} eff_n={1/s['hhi']:.2f} need50/80/90={s['need'][0.5]}/{s['need'][0.8]}/{s['need'][0.9]} "
          f"gross_median={s['dg']['median']:+.2%} gross_sd={s['dg']['sd']:.2%} gross_IQR={s['dg']['iqr']:.2%} "
          f"gross_min={s['dg']['mn']:+.2%} gross_max={s['dg']['mx']:+.2%} "
          f"contrib_median={s['dc']['median']:+.4f} contrib_sd={s['dc']['sd']:.4f} contrib_IQR={s['dc']['iqr']:.4f}")

# 7月在42笔池中的位置
jul_in_pool=[(k+1,r['code'],ci[r['idx']]) for k,r in enumerate(pool) if r['month']=='2025-07']
print(f"\nJUL_IN_POOL ranks={jul_in_pool}")
print(f"JUL_IN_POOL top10_count={sum(1 for k,_,_ in jul_in_pool if k<=10)} top5_count={sum(1 for k,_,_ in jul_in_pool if k<=5)} "
      f"jul_sum={cm['2025-07']:+.6f} jul_share_pool={cm['2025-07']/top3_sum:+.2%}")

# 成本三档: 三月贡献/胜率/top份额(路径随tc滚动,非简单扣费)
print("\n== 成本三档 (剔双top基线) ==")
for tc in (0.0025,0.005,0.01):
    t,cix,_,cyx,cmx=run_path(tc,skip_idx=skip2)
    print(f"COST tc={tc:.2%} terminal={t:.6f} y2025={cyx[2025]:+.6f} top3_sum={sum(cmx[m] for m in top3m):+.6f} "
          f"top3_share2025={sum(cmx[m] for m in top3m)/cyx[2025]:+.2%}")
    for m in FOCUS:
        tr=sorted([r for r in rows if r['month']==m],key=lambda r:-cix[r['idx']])
        cs=[cix[r['idx']] for r in tr]
        print(f"COSTMONTH tc={tc:.2%} {m} n={len(tr)} contrib={cmx[m]:+.6f} share2025={cmx[m]/cyx[2025]:+.2%} "
              f"win={sum(1 for c in cs if c>0)}/{len(tr)} top1_share={cs[0]/cmx[m]:+.2%} top3_share={sum(cs[:3])/cmx[m]:+.2%} "
              f"median_contrib={statistics.median(cs):+.6f} median_gross={statistics.median(r['gross'] for r in tr):+.4%}")

# 逐年/两段(基线,对账5120)
print(f"\nYEAR base_excl2 terminal={term:.6f} by_year={ {y:round(cy[y],4) for y in sorted(cy)} } "
      f"seg2021-23={sum(cy[y] for y in (2021,2022,2023)):+.4f} seg2024-26={sum(cy[y] for y in (2024,2025,2026)):+.4f} "
      f"y2025_share_profit={cy[2025]/(term-1):+.2%} top3_share_profit={top3_sum/(term-1):+.2%}")
for label,ys in (("2021-23",[2021,2022,2023]),("2024-26",[2024,2025,2026])):
    print(f"SEG closed {label}={sum(1 for r in closed if r['year'] in ys)}")

print("\nNOTE 贡献含入场时槽资本权重与复利路径,gross高不必然贡献高;逐月贡献非独立月收益,不可连乘")
print("NOTE 胜率=贡献>0(等价gross>0.5%成本线,三月均为已平仓);gross>0胜率另列;小样本(11/13/18笔)胜率/sd/IQR只作描述,不作显著性推断")
print("NOTE 未平仓3笔均2026入场不扣退出成本(沿5120);只seed0一本台账,30种子逐月分布未实测,未核实")
print("formal_pass=0")
