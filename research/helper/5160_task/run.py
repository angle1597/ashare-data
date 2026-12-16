import csv, math, statistics
from collections import defaultdict
# 5160 槽5厚胜尾4笔与槽7胜尾逐笔对照审计(续5155): 两余集胜笔逐笔log构成, 只审计 formal_pass=0.
# 逐字复用5155台账/8槽链/余集定义: 槽7余15笔=槽7-2023剔sz002835; 槽5余14笔=槽5-2024剔<=-10%四笔亏簇.
# net=gross-tc(基准0.5%); log(1+net)逐笔可加; 胜笔=net>0(基准档); 厚胜尾=余14中net>=+5%四笔(5155 BUCKET行).
LEDGER="/home/hatch/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv"
rows=list(csv.DictReader(open(LEDGER)))
for i,r in enumerate(rows):
    r['idx']=i; r['gross']=float(r['gross_r']); r['cap']=float(r['cap_ent']); r['year']=int(r['entry_date'][:4]); r['month']=r['entry_date'][:7]
closed=[r for r in rows if r['status']=='closed']
print(f"LEDGER rows={len(rows)} closed={len(closed)} open={len(rows)-len(closed)} entry_min={min(r['entry_date'] for r in rows)} exit_max={max(r['exit_date'] for r in rows if r['exit_date'])}")
free=[(0.125,i) for i in range(8)]; chains=defaultdict(list); pending=[]; maxerr=0; unmatched=0
for r in rows:
    still=[]
    for ed,ca,slot in pending:
        (free.append((ca,slot)) if ed<=r['entry_date'] else still.append((ed,ca,slot)))
    pending=still
    j=min(range(len(free)),key=lambda k:abs(free[k][0]-r['cap'])); err=abs(free[j][0]-r['cap']); maxerr=max(maxerr,err)
    if err>1e-5: unmatched+=1
    slot=free.pop(j)[1]; r['slot']=slot; chains[slot].append(r['idx'])
    if r['status']=='closed': pending.append((r['exit_date'],r['cap']*(1+r['gross']-0.005),slot))
print(f"CHAINS lens={[len(chains[i]) for i in sorted(chains)]} max_match_err={maxerr:.2e} unmatched={unmatched}")
assert unmatched==0 and [len(chains[i]) for i in sorted(chains)]==[128,125,121,117,112,109,103,101]
def run_path(tc,skip_idx=frozenset()):
    term=0.0; ci={}; capi={}
    for slot,idxs in chains.items():
        cap=0.125
        for idx in idxs:
            r=rows[idx]
            if idx in skip_idx: continue
            capi[idx]=cap
            if r['status']=='closed': c=cap*(r['gross']-tc); cap*=(1+r['gross']-tc)
            else: c=cap*r['gross']; cap*=(1+r['gross'])
            ci[idx]=c
        term+=cap
    return term,ci,capi
_,ci_b,_=run_path(0.005)
aug=[r for r in rows if r['month']=='2025-08']
top1=max(aug,key=lambda r:ci_b[r['idx']])
_,ci_1,_=run_path(0.005,skip_idx=frozenset({top1['idx']}))
top2=max([r for r in aug if r['idx']!=top1['idx']],key=lambda r:ci_1[r['idx']])
skip2=frozenset({top1['idx'],top2['idx']})
term,ci,capi=run_path(0.005,skip_idx=skip2)
print(f"TOP1 idx={top1['idx']} code={top1['code']} TOP2 idx={top2['idx']} code={top2['code']} terminal={term:.6f} skip_slots={[rows[i]['slot'] for i in sorted(skip2)]}")
assert (top1['code'],top1['idx'],top2['code'],top2['idx'])==('sh605169',706,'sz002871',712) and abs(term-1.937584)<1e-6
def F(seg,tc=0.005):
    f=1.0
    for p in seg: f*=(1+p['gross']-tc)
    return f
def L(seg,tc=0.005): return math.log(F(seg,tc)) if seg else 0.0
def net(p,tc=0.005): return p['gross']-tc
def lg(p,tc=0.005): return math.log(1+net(p,tc))
prior={}
for code,idx,slot in [('sh603232',743,7),('sh603949',616,5)]:
    r=rows[idx]; assert r['code']==code and r['slot']==slot
    chain=chains[slot]; pos=chain.index(idx)
    prior[slot]=[rows[i] for i in chain[:pos] if i not in skip2]
    print(f"PRIOR focus={code} slot={slot} entry={r['entry_date']} prior_n={len(prior[slot])} prior_factor={F(prior[slot]):.4f} focus_cap={capi[idx]:.4f}")
seg7=[p for p in prior[7] if p['year']==2023]; seg5=[p for p in prior[5] if p['year']==2024]
hero=[p for p in seg7 if p['code']=='sz002835']; cluster=[p for p in seg5 if net(p)<=-0.10]
assert len(seg7)==16 and len(hero)==1 and hero[0]['idx']==302
assert len(seg5)==18 and [p['code'] for p in cluster]==['sh603838','sz002963','sz002983','sh603151']
rest7=[p for p in seg7 if p is not hero[0]]; rest5=[p for p in seg5 if p not in cluster]
assert len(rest7)==15 and len(rest5)==14
w7=sorted([p for p in rest7 if net(p)>0],key=lambda p:-lg(p))
w5=sorted([p for p in rest5 if net(p)>0],key=lambda p:-lg(p))
l7=[p for p in rest7 if net(p)<=0]; l5=[p for p in rest5 if net(p)<=0]
thick=[p for p in rest5 if net(p)>=0.05]  # 入场序, 同5155 BUCKET codes序
assert [p['code'] for p in thick]==['sh600319','sz002942','sh603898','sh603895']
assert [p['code'] for p in rest7 if net(p)>=0.05]==['sh600785']
# ---- 断言对账5155 ----
assert abs(F(rest7)-0.8283)<5e-5 and abs(F(rest5)-1.2892)<5e-5
assert abs(L(w7)-0.1975)<5e-5 and abs(L(w5)-0.4795)<5e-5
assert abs(L(l7)+0.3859)<5e-5 and abs(L(l5)+0.2255)<5e-5
assert abs((L(rest5)-L(rest7))-0.4424)<5e-5
assert abs((L(w5)-L(w7))/(L(rest5)-L(rest7))-0.6375)<5e-5
assert abs(L(thick)-0.4126)<5e-5 and abs(F(thick)-1.5107)<5e-5
assert abs(sum(abs(lg(p)) for p in thick)/sum(abs(lg(p)) for p in rest5)-0.5852)<5e-5
assert len(w7)==7 and len(w5)==8
for tc,term_x,f7,f5,nw7,nw5 in [(0.0025,2.565465,0.8604,1.3343,7,9),(0.005,1.937584,0.8283,1.2892,7,8),(0.01,1.104247,0.7675,1.2032,7,7)]:
    t_,_,_=run_path(tc,skip_idx=skip2)
    assert abs(t_-term_x)<1e-6 and abs(F(rest7,tc)-f7)<5e-5 and abs(F(rest5,tc)-f5)<5e-5
    assert sum(1 for p in rest7 if net(p,tc)>0)==nw7 and sum(1 for p in rest5 if net(p,tc)>0)==nw5
print("ANCHOR5155 rest7 factor=0.8283 win_log=+0.1975 | rest5 factor=1.2892 win_log=+0.4795 | log_diff=+0.4424 win_share=63.75% | thick4 log=+0.4126 factor=1.5107 abslog_share=58.52% | cost3 OK")

print("\n== 两余集胜笔逐笔降序(0.5%; 份额分母: 本余集win_log / 余集总log净额 / 余集sum|log|) ==")
for tag,rest,wins in [('REST7',rest7,w7),('REST5',rest5,w5)]:
    wl=L(wins); tot=L(rest); sabs=sum(abs(lg(p)) for p in rest)
    print(f"WINHEAD {tag} rest_n={len(rest)} win_n={len(wins)} rest_factor={F(rest):.4f} rest_log={tot:+.4f} win_log={wl:+.4f} loss_log={L([p for p in rest if net(p)<=0]):+.4f} sum_abslog={sabs:.4f} win_mean={statistics.mean([net(p) for p in wins]):+.4%} win_median={statistics.median([net(p) for p in wins]):+.4%}")
    cum=0.0
    for k,p in enumerate(wins,1):
        cum+=lg(p)
        print(f" WIN {tag} rank={k}/{len(wins)} code={p['code']} idx={p['idx']} entry={p['entry_date']} exit={p['exit_date']} gross={p['gross']:+.4%} net={net(p):+.4%} log={lg(p):+.4f} share_winlog={lg(p)/wl:.2%} cum_share_winlog={cum/wl:.2%} share_rest_log_net={lg(p)/tot:+.2%} share_sum_abslog={lg(p)/sabs:.2%} ge5pct={'Y' if net(p)>=0.05 else 'N'}")

print("\n== 厚胜尾与槽7胜尾构成对照 ==")
for tag,rest,wins,sub in [('REST5_thick4_ge5pct',rest5,w5,thick),
                          ('REST5_thin_win_0to5pct',rest5,w5,[p for p in w5 if net(p)<0.05]),
                          ('REST7_ge5pct_1',rest7,w7,[p for p in w7 if net(p)>=0.05]),
                          ('REST7_thin_win_0to5pct',rest7,w7,[p for p in w7 if net(p)<0.05])]:
    print(f"TAIL {tag} n={len(sub)} codes={[p['code'] for p in sub]} factor={F(sub):.4f} log={L(sub):+.4f} mean_net={statistics.mean([net(p) for p in sub]):+.4%} "
          f"share_winlog={L(sub)/L(wins):.2%} share_rest_log_net={L(sub)/L(rest):+.2%} share_sum_abslog={L(sub)/sum(abs(lg(p)) for p in rest):.2%} "
          f"log_over_abs_loss_log={L(sub)/abs(L([p for p in rest if net(p)<=0])):.4f}")
print(f"TAILDIF thick4_log_minus_rest7_allwin_log={L(thick)-L(w7):+.4f} thick4_log_over_rest7_win_log={L(thick)/L(w7):.4f} "
      f"thick4_mean_net={statistics.mean([net(p) for p in thick]):+.4%} rest7_win_mean={statistics.mean([net(p) for p in w7]):+.4%} "
      f"thick4_n=4 rest7_ge5_n=1 rest7_win_n=7 rest5_win_n=8")

print("\n== 胜笔log集中度(份额以本余集win_log为分母) ==")
for tag,wins in [('REST7',w7),('REST5',w5)]:
    shares=[lg(p)/L(wins) for p in wins]  # 已降序
    h=sum(s*s for s in shares)
    print(f"WINCONC {tag} win_n={len(wins)} win_log={L(wins):+.4f} top1={shares[0]:.2%}({wins[0]['code']}) top2={sum(shares[:2]):.2%} top4={sum(shares[:4]):.2%} "
          f"herfindahl={h:.4f} effective_n={1/h:.2f} equal_share_benchmark={1/len(wins):.2%} max_min_log_ratio={lg(wins[0])/lg(wins[-1]):.2f} "
          f"shares={[f'{s:.2%}' for s in shares]}")

print("\n== 剔厚尾/剔top胜笔后两余集因子对照(会计反事实, 其余gross不变) ==")
for tag,rest,wins in [('REST7',rest7,w7),('REST5',rest5,w5)]:
    for name,ex in [('ex_ge5pct_tail',[p for p in wins if net(p)>=0.05]),
                    ('ex_top1_win',wins[:1]),('ex_top2_win',wins[:2]),('ex_top4_win',wins[:4]),
                    ('ex_all_wins',wins)]:
        rem=[p for p in rest if p not in ex]
        print(f"EXTAIL {tag} {name} ex_n={len(ex)} ex_codes={[p['code'] for p in ex]} ex_log={L(ex):+.4f} "
              f"rem_n={len(rem)} rem_win={sum(1 for p in rem if net(p)>0)}/{len(rem)} rem_factor={F(rem):.4f} rem_log={L(rem):+.4f} "
              f"orig_factor={F(rest):.4f} orig_log={L(rest):+.4f}")
# 对称对照: 余5剔厚4 vs 余7剔其>=5%一笔; 及两边同剔top4胜笔后的log差
r5x=[p for p in rest5 if p not in thick]; r7x=[p for p in rest7 if net(p)<0.05]
r5t4=[p for p in rest5 if p not in w5[:4]]; r7t4=[p for p in rest7 if p not in w7[:4]]
print(f"EXTAILDIFF ex_ge5_tail: rest5_rem_log={L(r5x):+.4f} rest7_rem_log={L(r7x):+.4f} diff={L(r5x)-L(r7x):+.4f} (orig diff={L(rest5)-L(rest7):+.4f})")
print(f"EXTAILDIFF ex_top4_wins_symmetric: rest5_rem_log={L(r5t4):+.4f} rest7_rem_log={L(r7t4):+.4f} diff={L(r5t4)-L(r7t4):+.4f}")

print("\n== 成本三档: 胜笔集合/log变化(胜笔与>=+5%均按该档net重判; 厚4为0.5%固定集合另列) ==")
base={tag:set(p['code'] for p in wins) for tag,wins in [('REST7',w7),('REST5',w5)]}
for tc in (0.0025,0.005,0.01):
    t_,_,_=run_path(tc,skip_idx=skip2)
    for tag,rest in [('REST7',rest7),('REST5',rest5)]:
        wins=[p for p in rest if net(p,tc)>0]; ge5=[p for p in rest if net(p,tc)>=0.05]
        codes=set(p['code'] for p in wins)
        print(f"COSTWIN tc={tc:.2%} {tag} terminal={t_:.6f} rest_factor={F(rest,tc):.4f} rest_log={L(rest,tc):+.4f} win_n={len(wins)}/{len(rest)} "
              f"win_log={L(wins,tc):+.4f} loss_log={L([p for p in rest if net(p,tc)<=0],tc):+.4f} ge5_n={len(ge5)} ge5_codes={[p['code'] for p in ge5]} ge5_log={L(ge5,tc):+.4f} "
              f"win_codes_sorted_by_log={[p['code'] for p in sorted(wins,key=lambda p:-lg(p,tc))]} "
              f"vs_base0.5pct_added={sorted(codes-base[tag])} dropped={sorted(base[tag]-codes)}")
    print(f"COSTWIN tc={tc:.2%} thick4_fixed_set log={L(thick,tc):+.4f} factor={F(thick,tc):.4f} nets={[f'{net(p,tc):+.4%}' for p in thick]} "
          f"rest7_ge5_fixed_sh600785 net={net([p for p in rest7 if p['code']=='sh600785'][0],tc):+.4%} log={lg([p for p in rest7 if p['code']=='sh600785'][0],tc):+.4f} "
          f"log_diff_rest5_minus_rest7={L(rest5,tc)-L(rest7,tc):+.4f} win_log_diff={L([p for p in rest5 if net(p,tc)>0],tc)-L([p for p in rest7 if net(p,tc)>0],tc):+.4f} "
          f"win_share_of_logdiff={(L([p for p in rest5 if net(p,tc)>0],tc)-L([p for p in rest7 if net(p,tc)>0],tc))/(L(rest5,tc)-L(rest7,tc)):.2%}")
# 临界笔: gross接近成本档的胜负翻转笔
for tag,rest in [('REST7',rest7),('REST5',rest5)]:
    near=sorted(rest,key=lambda p:abs(p['gross']-0.005))[:3]
    for p in near:
        print(f"NEARCOST {tag} code={p['code']} entry={p['entry_date']} gross={p['gross']:+.4%} net@0.25%={net(p,0.0025):+.4%} net@0.5%={net(p):+.4%} net@1%={net(p,0.01):+.4%}")

print("NOTE 厚胜尾/>=+5%为事后分桶(5155定义), 含选择偏差; 剔尾为会计反事实非路径重算; share_rest_log_net在余7为负分母仅作量级参照")
print("NOTE 只seed0两余集胜笔(7/8笔); 集中度为描述性构成, 不作显著性推断, 不立规则, 不扫阈值")
print("formal_pass=0")
