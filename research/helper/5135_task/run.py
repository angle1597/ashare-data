import csv, math, statistics
from collections import defaultdict
# 5135 贡献层收窄10/2月对照审计(续5130): 两月等权vs贡献层集中度差与7月并列, 只审计 formal_pass=0
# 口径沿5130: 基线剔双top(sh605169 idx706, sz002871 idx712), 8槽链重建;
# contrib=cap_ent_excl2*(gross-tc), 等权eq=gross-tc(会计反事实,非路径重算);
# 份额带符号, HHI=sum(份额^2), 有效=1/HHI, w=cap/当月mean(cap).
LEDGER="/home/hatch/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv"
rows=list(csv.DictReader(open(LEDGER)))
closed=[r for r in rows if r['status']=='closed']; openr=[r for r in rows if r['status']!='closed']
for i,r in enumerate(rows):
    r['idx']=i; r['gross']=float(r['gross_r']); r['cap']=float(r['cap_ent'])
    r['year']=int(r['entry_date'][:4]); r['month']=r['entry_date'][:7]
print(f"LEDGER rows={len(rows)} closed={len(closed)} open={len(openr)} open_entry_years={[r['year'] for r in openr]} "
      f"entry_min={min(r['entry_date'] for r in rows)} exit_max={max(r['exit_date'] for r in rows if r['exit_date'])}")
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
assert unmatched==0 and [len(chains[i]) for i in sorted(chains)]==[128,125,121,117,112,109,103,101]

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
print(f"TOP1 idx={top1['idx']} code={top1['code']} TOP2 idx={top2['idx']} code={top2['code']} terminal={term:.6f}")
assert top1['code']=='sh605169' and top1['idx']==706 and top2['code']=='sz002871' and top2['idx']==712
assert abs(term-1.937584)<1e-6

def layers(month,tc=0.005,ci_=None,capi_=None):
    ci_=ci if ci_ is None else ci_; capi_=capi if capi_ is None else capi_
    tr=[dict(r) for r in rows if r['month']==month]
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
    return tr,by_c,by_e,tot_c,tot_e,mean_cap,conc(by_c,'_c',tot_c),conc(by_e,'_net',tot_e)

# --- 断言对账5130关键数字 (三月) ---
# (n, contrib, win, c_top1,c_top3,c_top5,c_hhi,c_eff, e_top1,e_top3,e_top5,e_hhi,e_eff, corr_cap_contrib, corr_cap_net)
EXP={
 '2025-07':(18,0.178235,13,0.2813,0.6230,0.8544,0.1736,5.76,0.2507,0.5507,0.7543,0.1487,6.73,0.7420,0.2858),
 '2025-10':(11,0.277482,None,0.5598,0.9004,0.9813,0.3993,2.50,0.4471,0.8898,1.0036,0.3535,2.83,0.1927,-0.0231),
 '2025-02':(13,0.179261,None,0.5762,0.9399,1.0860,0.4210,2.38,0.4457,0.9082,1.0892,0.3350,2.99,0.5449,-0.0167),
}
for m,exp in EXP.items():
    t,bc,be,tc_,te_,mc,cc,ce=layers(m)
    win=sum(1 for r in t if r['_c']>0)
    corr=pearson([r['_cap'] for r in t],[r['_c'] for r in t])
    corrn=pearson([r['_cap'] for r in t],[r['_net'] for r in t])
    print(f"REPRO {m} n={len(t)} contrib={tc_:+.6f} win={win}/{len(t)} "
          f"contrib_top1={cc['top'][1]:+.2%} top3={cc['top'][3]:+.2%} top5={cc['top'][5]:+.2%} HHI={cc['hhi']:.4f} eff={cc['eff']:.2f} need90={cc['need90']} | "
          f"equal_top1={ce['top'][1]:+.2%} top3={ce['top'][3]:+.2%} top5={ce['top'][5]:+.2%} HHI={ce['hhi']:.4f} eff={ce['eff']:.2f} need90={ce['need90']} | "
          f"corr_cap_contrib={corr:.4f} corr_cap_net={corrn:.4f}")
    assert len(t)==exp[0] and abs(tc_-exp[1])<1e-6
    if exp[2] is not None: assert win==exp[2]
    for got,want in [(cc['top'][1],exp[3]),(cc['top'][3],exp[4]),(cc['top'][5],exp[5]),(cc['hhi'],exp[6]),
                     (ce['top'][1],exp[8]),(ce['top'][3],exp[9]),(ce['top'][5],exp[10]),(ce['hhi'],exp[11]),
                     (corr,exp[13]),(corrn,exp[14])]:
        assert abs(got-want)<5e-5,(m,got,want)
    assert abs(cc['eff']-exp[7])<0.01 and abs(ce['eff']-exp[12])<0.01
print("ASSERT 对账5130三月: 7月18笔+0.178235胜13/18 top3差+7.23pp有效5.76vs6.73 corr0.7420; "
      "10月11笔+0.277482 top1/3/5贡献55.98/90.04/98.13等权44.71/88.98/100.36有效2.50vs2.83 corr0.1927; "
      "2月13笔+0.179261 top1/3/5贡献57.62/93.99/108.60等权44.57/90.82/108.92有效2.38vs2.99 corr0.5449 OK")

# --- 三月并列: 集中度差 / 固定集合 / corr ---
for m in ('2025-07','2025-10','2025-02'):
    t,bc,be,tc_,te_,mc,cc,ce=layers(m)
    print(f"\n== LAYERS {m} n={len(t)} contrib_tot={tc_:+.6f} eq_net_sum={te_:+.4%} win={sum(1 for r in t if r['_c']>0)}/{len(t)} "
          f"mean_cap={mc:.4f} median_cap={statistics.median(r['_cap'] for r in t):.4f} "
          f"cap_min={min(r['_cap'] for r in t):.4f} cap_max={max(r['_cap'] for r in t):.4f} "
          f"cap_max/min={max(r['_cap'] for r in t)/min(r['_cap'] for r in t):.2f} cap_cv={statistics.stdev([r['_cap'] for r in t])/mc:.3f} ==")
    for name,x in (('contrib',cc),('equal',ce)):
        print(f"CONC {m} {name} top1={x['top'][1]:+.2%} top3={x['top'][3]:+.2%} top5={x['top'][5]:+.2%} "
              f"HHI={x['hhi']:.4f} eff_n={x['eff']:.2f} need90={x['need90']}")
    print(f"DIFF {m} contrib-minus-equal top1={cc['top'][1]-ce['top'][1]:+.2%}pp top3={cc['top'][3]-ce['top'][3]:+.2%}pp "
          f"top5={cc['top'][5]-ce['top'][5]:+.2%}pp HHI={cc['hhi']-ce['hhi']:+.4f} eff_n={cc['eff']-ce['eff']:+.2f} "
          f"eff_ratio={cc['eff']/ce['eff']:.3f} need90 {cc['need90']}vs{ce['need90']}")
    for k in (1,3,5):
        set_c,set_e=bc[:k],be[:k]
        # 分解: 净差 = 加权(贡献topk集合 eq->contrib) + 重排(eq_topk份额-贡献集合eq份额取负)
        w_eff=sum(r['_sc'] for r in set_c)-sum(r['_se'] for r in set_c)
        r_eff=sum(r['_se'] for r in set_c)-sum(r['_se'] for r in set_e)
        print(f"FIXEDSET {m} k={k} net_diff={cc['top'][k]-ce['top'][k]:+.2%}pp = weighting{w_eff:+.2%}pp + reorder{r_eff:+.2%}pp | "
              f"contrib_top{k} eq_share={sum(r['_se'] for r in set_c):+.2%}->contrib_share={sum(r['_sc'] for r in set_c):+.2%} codes={[r['code'] for r in set_c]} | "
              f"equal_top{k} eq_share={sum(r['_se'] for r in set_e):+.2%}->contrib_share={sum(r['_sc'] for r in set_e):+.2%} codes={[r['code'] for r in set_e]} "
              f"overlap={len(set(r['idx'] for r in set_c)&set(r['idx'] for r in set_e))}/{k}")
    print(f"CORR {m} pearson_cap_contrib={pearson([r['_cap'] for r in t],[r['_c'] for r in t]):.4f} "
          f"pearson_cap_net={pearson([r['_cap'] for r in t],[r['_net'] for r in t]):.4f} "
          f"pearson_net_contrib={pearson([r['_net'] for r in t],[r['_c'] for r in t]):.4f} "
          f"spearman_cap_contrib={spearman([r['_cap'] for r in t],[r['_c'] for r in t]):.4f} "
          f"spearman_cap_net={spearman([r['_cap'] for r in t],[r['_net'] for r in t]):.4f}")

# --- 10/2月逐笔放大/缩小 + 组 + 恒等式 + corr构成 + 剔大槽 + 四象限 (7月对照组行同口径) ---
for m in ('2025-10','2025-02','2025-07'):
    t,bc,be,tc_,te_,mc,cc,ce=layers(m)
    print(f"\n== {m} per-trade (by contrib rank; w=cap/mean_cap, mean_cap={mc:.4f}) ==")
    for r in bc:
        print(f"TRADE {m} rank_c={r['_rkc']} rank_eq={r['_rke']} idx={r['idx']} code={r['code']} entry={r['entry_date']} slot={r['slot']} "
              f"gross={r['gross']:+.4%} net={r['_net']:+.4%} cap={r['_cap']:.4f} w={r['_w']:.3f} contrib={r['_c']:+.6f} "
              f"share_contrib={r['_sc']:+.2%} share_equal={r['_se']:+.2%} delta_pp={r['_sc']-r['_se']:+.2%}")
    amp=[r for r in t if r['_w']>1]; shr=[r for r in t if r['_w']<=1]
    for name,grp in (('amplified_w>1',amp),('shrunk_w<=1',shr)):
        print(f"GROUP {m} {name} n={len(grp)} codes={[r['code'] for r in sorted(grp,key=lambda r:-r['_w'])]} "
              f"w_range={min(r['_w'] for r in grp):.3f}..{max(r['_w'] for r in grp):.3f} "
              f"share_contrib={sum(r['_sc'] for r in grp):+.2%} share_equal={sum(r['_se'] for r in grp):+.2%} "
              f"delta_pp={sum(r['_sc']-r['_se'] for r in grp):+.2%} win={sum(1 for r in grp if r['_c']>0)}/{len(grp)} "
              f"mean_net={statistics.mean(r['_net'] for r in grp):+.4%} median_net={statistics.median(r['_net'] for r in grp):+.4%}")
    pos=[r for r in t if r['_net']>0]; neg=[r for r in t if r['_net']<=0]
    for name,grp in (('net_pos',pos),('net_nonpos',neg)):
        if grp:
            print(f"GROUP {m} {name} n={len(grp)} share_contrib={sum(r['_sc'] for r in grp):+.2%} share_equal={sum(r['_se'] for r in grp):+.2%} "
                  f"delta_pp={sum(r['_sc']-r['_se'] for r in grp):+.2%} mean_w={statistics.mean(r['_w'] for r in grp):.3f} "
                  f"cap_weighted_net={sum(r['_c'] for r in grp)/sum(r['_cap'] for r in grp):+.4%} eq_mean_net={statistics.mean(r['_net'] for r in grp):+.4%}")
    den=sum(r['_w']*r['_net'] for r in t)
    print(f"IDENTITY {m} sum_w_net={den:+.6f} sum_net={te_:+.6f} ratio={den/te_:.4f} "
          f"max_share_recon_err={max(abs(r['_w']*r['_net']/den-r['_sc']) for r in t):.2e} "
          f"cap_weighted_mean_net={tc_/sum(r['_cap'] for r in t):+.4%} eq_mean_net={statistics.mean(r['_net'] for r in t):+.4%}")
    # corr构成
    caps=[r['_cap'] for r in t]; cs=[r['_c'] for r in t]; nets=[r['_net'] for r in t]
    corr=pearson(caps,cs); n=len(t)
    mc_,mcc=statistics.mean(caps),statistics.mean(cs); sc_,scc=statistics.stdev(caps),statistics.stdev(cs)
    term_of=lambda r: ((r['_cap']-mc_)/sc_)*((r['_c']-mcc)/scc)/(n-1)
    terms=sorted(t,key=lambda r:-term_of(r))
    print(f"CORRDECOMP {m} corr={corr:.4f}")
    cum=0.0
    for r in terms:
        cum+=term_of(r); loo=[x for x in t if x['idx']!=r['idx']]
        print(f"CORRTERM {m} code={r['code']} idx={r['idx']} cap={r['_cap']:.4f} w={r['_w']:.3f} contrib={r['_c']:+.6f} net={r['_net']:+.4%} "
              f"term={term_of(r):+.4f} cum={cum:+.4f} loo_corr={pearson([x['_cap'] for x in loo],[x['_c'] for x in loo]):.4f}")
    for k in (1,2,3):
        s=sum(term_of(r) for r in terms[:k])
        print(f"CORRTERM_TOP{k} {m} sum={s:+.4f} share_of_corr={(s/corr if corr else float('nan')):+.2%} codes={[r['code'] for r in terms[:k]]}")
    negt=[r for r in terms if term_of(r)<0]
    print(f"CORRTERM {m} negative_n={len(negt)} negative_sum={sum(term_of(r) for r in negt):+.4f} "
          f"positive_sum={sum(term_of(r) for r in terms if term_of(r)>=0):+.4f}")
    for k in (1,2,3):
        drop=sorted(t,key=lambda r:-r['_cap'])[:k]; keep=[r for r in t if r not in drop]
        print(f"DROP_MAXCAP {m} k={k} codes={[r['code'] for r in drop]} "
              f"corr_cap_contrib_rest={pearson([r['_cap'] for r in keep],[r['_c'] for r in keep]):.4f} "
              f"corr_cap_net_rest={pearson([r['_cap'] for r in keep],[r['_net'] for r in keep]):.4f}")
    mean_net=statistics.mean(nets)
    for name,cond in (('cap>mean&net>mean',lambda r:r['_cap']>mc_ and r['_net']>mean_net),
                      ('cap>mean&net<=mean',lambda r:r['_cap']>mc_ and r['_net']<=mean_net),
                      ('cap<=mean&net>mean',lambda r:r['_cap']<=mc_ and r['_net']>mean_net),
                      ('cap<=mean&net<=mean',lambda r:r['_cap']<=mc_ and r['_net']<=mean_net)):
        grp=[r for r in t if cond(r)]
        print(f"QUAD {m} {name} n={len(grp)} codes={[r['code'] for r in grp]} "
              f"share_contrib={sum(r['_sc'] for r in grp):+.2%} share_equal={sum(r['_se'] for r in grp):+.2%} "
              f"delta_pp={sum(r['_sc']-r['_se'] for r in grp):+.2%}")

# --- 成本三档: 三月两层 ---
print("\n== COST tiers layers (2025-10/2025-02 focus, 2025-07对照) ==")
for tc in (0.0025,0.005,0.01):
    t_,cix,capix,cyx,cmx=run_path(tc,skip_idx=skip2)
    for m in ('2025-10','2025-02','2025-07'):
        t,bc,be,tc2,te2,mc2,cc,ce=layers(m,tc=tc,ci_=cix,capi_=capix)
        print(f"COST tc={tc:.2%} {m} terminal={t_:.6f} y2025={cyx[2025]:+.6f} month_contrib={tc2:+.6f} win={sum(1 for r in t if r['_c']>0)}/{len(t)} "
              f"contrib_top1={cc['top'][1]:+.2%} top3={cc['top'][3]:+.2%} top5={cc['top'][5]:+.2%} HHI={cc['hhi']:.4f} eff={cc['eff']:.2f} | "
              f"equal_top1={ce['top'][1]:+.2%} top3={ce['top'][3]:+.2%} top5={ce['top'][5]:+.2%} HHI={ce['hhi']:.4f} eff={ce['eff']:.2f} | "
              f"diff_top1={cc['top'][1]-ce['top'][1]:+.2%}pp diff_top3={cc['top'][3]-ce['top'][3]:+.2%}pp diff_top5={cc['top'][5]-ce['top'][5]:+.2%}pp "
              f"diff_HHI={cc['hhi']-ce['hhi']:+.4f} diff_eff={cc['eff']-ce['eff']:+.2f} "
              f"corr_cap_contrib={pearson([r['_cap'] for r in t],[r['_c'] for r in t]):.4f} "
              f"corr_cap_net={pearson([r['_cap'] for r in t],[r['_net'] for r in t]):.4f}")

print(f"\nYEAR base_excl2 terminal={term:.6f} by_year={ {y:round(cy[y],4) for y in sorted(cy)} } "
      f"seg2021-23={sum(cy[y] for y in (2021,2022,2023)):+.4f} seg2024-26={sum(cy[y] for y in (2024,2025,2026)):+.4f}")
print("NOTE contrib=cap*net恒等式,corr(cap,contrib)含机械成分;10/2月corr(cap,net)近0时corr(cap,contrib)仍正,不可读作槽资本对齐收益")
print("NOTE 等权层为会计反事实(每笔等资本),非路径重算;份额带符号,top5可>100%(负尾);月份事后按贡献选出含选择偏差")
print("NOTE 只seed0;11/13/18笔小样本,集中度差只作描述不作显著性推断,不立规则")
print("formal_pass=0")
