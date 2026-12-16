import csv, math, statistics
from collections import defaultdict, Counter
# 5130 2025-07宽分布的槽资本权重收窄审计(续5125): 只审计 formal_pass=0
# corr0.742定义(5125 output DIST_CAPENT行/run.py pearson): 2025-07入场18笔
#   Pearson(cap_ent_excl2, contrib), contrib=cap_ent_excl2*(gross-0.005), 基线剔双top.
# 贡献层: contrib_i=cap_i*net_i (net=gross-tc), 份额=contrib_i/sum(contrib)
# 等权层: eq_i=net_i (每笔等资本), 份额=eq_i/sum(eq); topk按各自层降序取,
#   另报固定集合交叉份额(贡献topk集合的等权份额/等权topk集合的贡献份额)拆重排 vs 加权.
# HHI=sum(带符号份额^2), 有效笔数=1/HHI (同5125). 放大倍数 w_i=cap_i/mean(cap_当月).
LEDGER="/home/hatch/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv"
rows=list(csv.DictReader(open(LEDGER)))
closed=[r for r in rows if r['status']=='closed']; openr=[r for r in rows if r['status']!='closed']
for i,r in enumerate(rows):
    r['idx']=i; r['gross']=float(r['gross_r']); r['cap']=float(r['cap_ent'])
    r['year']=int(r['entry_date'][:4]); r['month']=r['entry_date'][:7]
print(f"LEDGER rows={len(rows)} closed={len(closed)} open={len(openr)} open_entry_years={[r['year'] for r in openr]}")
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

def pearson(a,b):
    ma,mb=statistics.mean(a),statistics.mean(b)
    num=sum((x-ma)*(y-mb) for x,y in zip(a,b))
    den=math.sqrt(sum((x-ma)**2 for x in a)*sum((y-mb)**2 for y in b))
    return num/den if den else float('nan')
def ranks(xs):
    order=sorted(range(len(xs)),key=lambda i:xs[i]); rk=[0]*len(xs); i=0
    while i<len(order):
        j=i
        while j+1<len(order) and xs[order[j+1]]==xs[order[i]]: j+=1
        for k in range(i,j+1): rk[order[k]]=(i+j)/2+1
        i=j+1
    return rk
def spearman(a,b): return pearson(ranks(a),ranks(b))

_,ci_b,_,_,_=run_path(0.005)
aug=[r for r in rows if r['month']=='2025-08']
top1=max(aug,key=lambda r:ci_b[r['idx']])
_,ci_1,_,_,_=run_path(0.005,skip_idx=frozenset({top1['idx']}))
top2=max([r for r in aug if r['idx']!=top1['idx']],key=lambda r:ci_1[r['idx']])
skip2=frozenset({top1['idx'],top2['idx']})
term,ci,capi,cy,cm=run_path(0.005,skip_idx=skip2)
print(f"TOP1 idx={top1['idx']} code={top1['code']} TOP2 idx={top2['idx']} code={top2['code']}")
assert top1['code']=='sh605169' and top1['idx']==706 and top2['code']=='sz002871' and top2['idx']==712

def layers(month,tc=0.005,ci_=None,capi_=None):
    ci_=ci if ci_ is None else ci_; capi_=capi if capi_ is None else capi_
    tr=[r for r in rows if r['month']==month]
    for r in tr:
        r['_net']=r['gross']-tc; r['_c']=ci_[r['idx']]; r['_cap']=capi_[r['idx']]
    tot_c=sum(r['_c'] for r in tr); tot_e=sum(r['_net'] for r in tr)
    mean_cap=statistics.mean(r['_cap'] for r in tr)
    for r in tr:
        r['_sc']=r['_c']/tot_c; r['_se']=r['_net']/tot_e; r['_w']=r['_cap']/mean_cap
    by_c=sorted(tr,key=lambda r:-r['_c']); by_e=sorted(tr,key=lambda r:-r['_net'])
    for k,r in enumerate(by_c,1): r['_rkc']=k
    for k,r in enumerate(by_e,1): r['_rke']=k
    def conc(order,key,tot):
        vals=[r[key] for r in order]; shares=[v/tot for v in vals]
        hhi=sum(s*s for s in shares)
        return dict(top={k:sum(shares[:k]) for k in (1,3,5) if k<=len(vals)},
                    hhi=hhi,eff=1/hhi,need90=next((i+1 for i in range(len(shares)) if sum(shares[:i+1])>=0.9),None))
    cc=conc(by_c,'_c',tot_c); ce=conc(by_e,'_net',tot_e)
    return tr,by_c,by_e,tot_c,tot_e,mean_cap,cc,ce

# --- 复现5125 2025-07 ---
tr,by_c,by_e,tot_c,tot_e,mean_cap,cc,ce=layers('2025-07')
caps=[r['_cap'] for r in tr]; cs=[r['_c'] for r in tr]; nets=[r['_net'] for r in tr]; gs=[r['gross'] for r in tr]
win=sum(1 for c in cs if c>0); corr_cap=pearson(caps,cs)
print(f"\nREPRO 2025-07 n={len(tr)} contrib={tot_c:+.6f} win={win}/{len(tr)}={win/len(tr):.2%} "
      f"top1={cc['top'][1]:.2%} top3={cc['top'][3]:.2%} top5={cc['top'][5]:.2%} HHI={cc['hhi']:.4f} eff_n={cc['eff']:.2f} "
      f"corr_cap_contrib={corr_cap:.4f} corr_gross_contrib={pearson(gs,cs):.4f}")
assert len(tr)==18 and win==13 and abs(win/len(tr)-0.7222)<5e-5
assert abs(tot_c-0.178235)<1e-6 and abs(cc['top'][3]-0.6230)<5e-5 and abs(cc['eff']-5.76)<0.01
assert abs(corr_cap-0.7420)<5e-5, corr_cap
print("ASSERT 复现5125: 18笔/胜率72.22%/top3占62.30%/有效5.76/corr(cap,contrib)=0.7420 OK")

# --- 贡献层 vs 等权层 (三月) ---
for m in ('2025-07','2025-10','2025-02'):
    t,bc,be,tc_,te_,mc,ccc,cee=layers(m)
    print(f"\n== LAYERS {m} n={len(t)} contrib_tot={tc_:+.6f} eq_net_sum={te_:+.4%} mean_cap={mc:.4f} "
          f"median_cap={statistics.median(r['_cap'] for r in t):.4f} cap_min={min(r['_cap'] for r in t):.4f} cap_max={max(r['_cap'] for r in t):.4f} "
          f"cap_max/min={max(r['_cap'] for r in t)/min(r['_cap'] for r in t):.2f} cap_cv={statistics.stdev([r['_cap'] for r in t])/mc:.3f} ==")
    for name,x in (('contrib',ccc),('equal',cee)):
        print(f"CONC {m} {name} top1={x['top'][1]:+.2%} top3={x['top'][3]:+.2%} top5={x['top'][5]:+.2%} "
              f"HHI={x['hhi']:.4f} eff_n={x['eff']:.2f} need90={x['need90']}")
    print(f"DIFF {m} contrib-minus-equal top1={ccc['top'][1]-cee['top'][1]:+.2%}pp top3={ccc['top'][3]-cee['top'][3]:+.2%}pp "
          f"top5={ccc['top'][5]-cee['top'][5]:+.2%}pp HHI={ccc['hhi']-cee['hhi']:+.4f} eff_n={ccc['eff']-cee['eff']:+.2f} "
          f"eff_ratio={ccc['eff']/cee['eff']:.3f}")
    for k in (1,3,5):
        set_c=bc[:k]; set_e=be[:k]
        print(f"FIXEDSET {m} k={k} contrib_top{k}_set_eq_share={sum(r['_se'] for r in set_c):+.2%} "
              f"->contrib_share={sum(r['_sc'] for r in set_c):+.2%} codes={[r['code'] for r in set_c]} | "
              f"equal_top{k}_set_eq_share={sum(r['_se'] for r in set_e):+.2%} ->contrib_share={sum(r['_sc'] for r in set_e):+.2%} "
              f"codes={[r['code'] for r in set_e]} overlap={len(set(r['idx'] for r in set_c)&set(r['idx'] for r in set_e))}/{k}")
    print(f"CORR {m} pearson_cap_contrib={pearson([r['_cap'] for r in t],[r['_c'] for r in t]):.4f} "
          f"pearson_cap_net={pearson([r['_cap'] for r in t],[r['_net'] for r in t]):.4f} "
          f"pearson_net_contrib={pearson([r['_net'] for r in t],[r['_c'] for r in t]):.4f} "
          f"spearman_cap_contrib={spearman([r['_cap'] for r in t],[r['_c'] for r in t]):.4f} "
          f"spearman_cap_net={spearman([r['_cap'] for r in t],[r['_net'] for r in t]):.4f}")

# --- 7月逐笔放大/缩小 ---
tr,by_c,by_e,tot_c,tot_e,mean_cap,cc,ce=layers('2025-07')
print(f"\n== JULY per-trade (by contrib rank; w=cap/mean_cap, mean_cap={mean_cap:.4f}) ==")
for r in by_c:
    print(f"TRADE rank_c={r['_rkc']} rank_eq={r['_rke']} idx={r['idx']} code={r['code']} entry={r['entry_date']} slot={r['slot']} "
          f"gross={r['gross']:+.4%} net={r['_net']:+.4%} cap={r['_cap']:.4f} w={r['_w']:.3f} contrib={r['_c']:+.6f} "
          f"share_contrib={r['_sc']:+.2%} share_equal={r['_se']:+.2%} delta_pp={r['_sc']-r['_se']:+.2%}")
amp=[r for r in tr if r['_w']>1]; shr=[r for r in tr if r['_w']<=1]
for name,grp in (('amplified_w>1',amp),('shrunk_w<=1',shr)):
    print(f"GROUP {name} n={len(grp)} codes={[r['code'] for r in sorted(grp,key=lambda r:-r['_w'])]} "
          f"w_range={min(r['_w'] for r in grp):.3f}..{max(r['_w'] for r in grp):.3f} "
          f"share_contrib={sum(r['_sc'] for r in grp):+.2%} share_equal={sum(r['_se'] for r in grp):+.2%} "
          f"delta_pp={sum(r['_sc']-r['_se'] for r in grp):+.2%} win={sum(1 for r in grp if r['_c']>0)}/{len(grp)} "
          f"mean_net={statistics.mean(r['_net'] for r in grp):+.4%} median_net={statistics.median(r['_net'] for r in grp):+.4%}")
pos=[r for r in tr if r['_net']>0]; neg=[r for r in tr if r['_net']<=0]
for name,grp in (('net_pos',pos),('net_nonpos',neg)):
    print(f"GROUP {name} n={len(grp)} share_contrib={sum(r['_sc'] for r in grp):+.2%} share_equal={sum(r['_se'] for r in grp):+.2%} "
          f"delta_pp={sum(r['_sc']-r['_se'] for r in grp):+.2%} mean_w={statistics.mean(r['_w'] for r in grp):.3f} "
          f"cap_weighted_net={sum(r['_c'] for r in grp)/sum(r['_cap'] for r in grp):+.4%} eq_mean_net={statistics.mean(r['_net'] for r in grp):+.4%}")
# 份额差的恒等式核对: share_c = w_i*net_i / sum(w*net); 归一化因子
den=sum(r['_w']*r['_net'] for r in tr)
print(f"IDENTITY sum_w_net={den:+.6f} sum_net={tot_e:+.6f} ratio={den/tot_e:.4f} "
      f"max_share_recon_err={max(abs(r['_w']*r['_net']/den-r['_sc']) for r in tr):.2e} "
      f"cap_weighted_mean_net_all={tot_c/sum(caps):+.4%} eq_mean_net_all={statistics.mean(nets):+.4%}")

# --- corr0.742构成: Pearson逐笔项 zx*zy/(n-1), LOO, 机械恒等式提示 ---
n=len(tr); mc_,mcc=statistics.mean(caps),statistics.mean(cs)
sc_,scc=statistics.stdev(caps),statistics.stdev(cs)
terms=sorted(tr,key=lambda r:-((r['_cap']-mc_)/sc_)*((r['_c']-mcc)/scc)/(n-1))
print(f"\n== CORR decomposition 2025-07 corr={corr_cap:.4f} (term_i=zx*zy/(n-1), sum=corr) ==")
cum=0.0
for r in terms:
    t=((r['_cap']-mc_)/sc_)*((r['_c']-mcc)/scc)/(n-1); cum+=t
    loo=[x for x in tr if x['idx']!=r['idx']]
    print(f"CORRTERM code={r['code']} idx={r['idx']} cap={r['_cap']:.4f} contrib={r['_c']:+.6f} net={r['_net']:+.4%} "
          f"term={t:+.4f} cum={cum:+.4f} loo_corr={pearson([x['_cap'] for x in loo],[x['_c'] for x in loo]):.4f}")
for k in (1,2,3,4,5):
    print(f"CORRTERM_TOP{k} sum={sum(((r['_cap']-mc_)/sc_)*((r['_c']-mcc)/scc)/(n-1) for r in terms[:k]):+.4f} "
          f"share_of_corr={sum(((r['_cap']-mc_)/sc_)*((r['_c']-mcc)/scc)/(n-1) for r in terms[:k])/corr_cap:+.2%} codes={[r['code'] for r in terms[:k]]}")
neg_terms=[r for r in terms if ((r['_cap']-mc_)/sc_)*((r['_c']-mcc)/scc)<0]
print(f"CORRTERM negative_n={len(neg_terms)} negative_sum={sum(((r['_cap']-mc_)/sc_)*((r['_c']-mcc)/scc)/(n-1) for r in neg_terms):+.4f} "
      f"positive_sum={sum(((r['_cap']-mc_)/sc_)*((r['_c']-mcc)/scc)/(n-1) for r in terms if ((r['_cap']-mc_)/sc_)*((r['_c']-mcc)/scc)>=0):+.4f}")
# 去掉最大cap笔/前2大cap笔后的corr与集中度(会计剔除,非路径重算)
for k in (1,2,3):
    drop=sorted(tr,key=lambda r:-r['_cap'])[:k]; keep=[r for r in tr if r not in drop]
    print(f"DROP_MAXCAP k={k} codes={[r['code'] for r in drop]} corr_cap_contrib_rest={pearson([r['_cap'] for r in keep],[r['_c'] for r in keep]):.4f} "
          f"corr_cap_net_rest={pearson([r['_cap'] for r in keep],[r['_net'] for r in keep]):.4f}")
# cap与net的四象限(相对均值)
for name,cond in (('cap>mean&net>mean',lambda r:r['_cap']>mc_ and r['_net']>statistics.mean(nets)),
                  ('cap>mean&net<=mean',lambda r:r['_cap']>mc_ and r['_net']<=statistics.mean(nets)),
                  ('cap<=mean&net>mean',lambda r:r['_cap']<=mc_ and r['_net']>statistics.mean(nets)),
                  ('cap<=mean&net<=mean',lambda r:r['_cap']<=mc_ and r['_net']<=statistics.mean(nets))):
    grp=[r for r in tr if cond(r)]
    print(f"QUAD {name} n={len(grp)} codes={[r['code'] for r in grp]} share_contrib={sum(r['_sc'] for r in grp):+.2%} share_equal={sum(r['_se'] for r in grp):+.2%}")

# --- 成本三档: 7月两层集中度 ---
print("\n== COST tiers 2025-07 layers ==")
for tc in (0.0025,0.005,0.01):
    t_,cix,capix,cyx,cmx=run_path(tc,skip_idx=skip2)
    t,bc,be,tc2,te2,mc2,ccc,cee=layers('2025-07',tc=tc,ci_=cix,capi_=capix)
    print(f"COST tc={tc:.2%} terminal={t_:.6f} y2025={cyx[2025]:+.6f} jul_contrib={tc2:+.6f} win={sum(1 for r in t if r['_c']>0)}/{len(t)} "
          f"contrib_top1={ccc['top'][1]:+.2%} top3={ccc['top'][3]:+.2%} top5={ccc['top'][5]:+.2%} HHI={ccc['hhi']:.4f} eff={ccc['eff']:.2f} | "
          f"equal_top1={cee['top'][1]:+.2%} top3={cee['top'][3]:+.2%} top5={cee['top'][5]:+.2%} HHI={cee['hhi']:.4f} eff={cee['eff']:.2f} | "
          f"diff_top3={ccc['top'][3]-cee['top'][3]:+.2%}pp diff_eff={ccc['eff']-cee['eff']:+.2f} "
          f"corr_cap_contrib={pearson([r['_cap'] for r in t],[r['_c'] for r in t]):.4f}")

print(f"\nYEAR base_excl2 terminal={term:.6f} by_year={ {y:round(cy[y],4) for y in sorted(cy)} } "
      f"seg2021-23={sum(cy[y] for y in (2021,2022,2023)):+.4f} seg2024-26={sum(cy[y] for y in (2024,2025,2026)):+.4f}")
print("NOTE contrib=cap*net为恒等式,corr(cap,contrib)含机械成分:cap离散越大,即使cap与net无关也会抬高;须与corr(cap,net)对照读")
print("NOTE 等权层为会计反事实(每笔等资本),非路径重算:真实等权需重跑槽位占用/复利,本项未做;份额带符号,负笔份额为负")
print("NOTE 只seed0;18笔小样本,corr/HHI只作描述不作显著性推断;月份事后选出含选择偏差")
print("formal_pass=0")
