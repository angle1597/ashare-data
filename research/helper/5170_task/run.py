# 5170 亏部最差2笔逐笔对照审计(续5165): 两余集最差2笔构成与剔后亏部残余, 只审计 formal_pass=0.
import csv, math, statistics
from collections import defaultdict
# 5165 剔厚尾后两余集亏部对照审计(续5160): 剔>=+5%尾后余集亏笔log构成与因子差来源, 只审计 formal_pass=0.
# 逐字复用5160/5155台账/8槽链/余集定义: 槽7余15笔=槽7-2023剔sz002835; 槽5余14笔=槽5-2024剔<=-10%四笔亏簇.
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
# ---- 断言对账5160: 剔>=+5%尾后余集 ----
r7x=[p for p in rest7 if net(p)<0.05]; r5x=[p for p in rest5 if p not in thick]
assert len(r7x)==14 and len(r5x)==10
assert abs(F(r7x)-0.7830)<5e-5 and abs(L(r7x)+0.2446)<5e-5
assert abs(F(r5x)-0.8534)<5e-5 and abs(L(r5x)+0.1586)<5e-5
assert abs((L(r5x)-L(r7x))-0.0860)<5e-5 and abs((L(rest5)-L(rest7))-0.4424)<5e-5
assert abs(L([p for p in w5 if net(p)<0.05])-0.0669)<5e-5 and abs(L([p for p in w7 if net(p)<0.05])-0.1413)<5e-5
print("ANCHOR5160 ex_ge5: rest7_rem14 factor=0.7830 log=-0.2446 | rest5_rem10 factor=0.8534 log=-0.1586 | log_diff_narrowed +0.4424->+0.0860 | thick4 log=+0.4126")
print("ANCHOR5155 rest7 factor=0.8283 win_log=+0.1975 | rest5 factor=1.2892 win_log=+0.4795 | log_diff=+0.4424 win_share=63.75% | thick4 log=+0.4126 factor=1.5107 abslog_share=58.52% | cost3 OK")

# ---- 5170 新增: 两余集亏部最差2笔逐笔对照 + 剔最差2笔后亏部残余 ----
# r7x=槽7余14(剔sh600785), r5x=槽5余10(剔厚4); 亏笔=net<=0(0.5%档), 最差按log升序.
parts={}
for tag,rem in [('REM7',r7x),('REM5',r5x)]:
    wins=sorted([p for p in rem if net(p)>0],key=lambda p:-lg(p))
    losses=sorted([p for p in rem if net(p)<=0],key=lambda p:lg(p))
    parts[tag]=(wins,losses)
w7x,l7x=parts['REM7']; w5x,l5x=parts['REM5']

# 断言对账5165关键数
assert len(r7x)==14 and len(r5x)==10 and len(l7x)==8 and len(l5x)==6 and len(w7x)==6 and len(w5x)==4
assert abs(F(r7x)-0.7830)<5e-5 and abs(F(r5x)-0.8534)<5e-5
assert abs(L(r7x)+0.2446)<5e-5 and abs(L(r5x)+0.1586)<5e-5
assert abs((L(r5x)-L(r7x))-0.0860)<5e-5
assert abs((L(l5x)-L(l7x))-0.1604)<5e-5 and abs((L(w5x)-L(w7x))+0.0744)<5e-5
assert abs(L(l7x)+0.3859)<5e-5 and abs(L(l5x)+0.2255)<5e-5
assert abs(L(w7x)-0.1413)<5e-5 and abs(L(w5x)-0.0669)<5e-5
_m7=L(l7x)/len(l7x); _m5=L(l5x)/len(l5x)
assert abs((len(l5x)-len(l7x))*_m7-0.0965)<5e-5 and abs(len(l5x)*(_m5-_m7)-0.0639)<5e-5
assert abs((len(l5x)-len(l7x))*_m7/(L(l5x)-L(l7x))-0.6015)<5e-5
assert abs(len(l5x)*(_m5-_m7)/(L(l5x)-L(l7x))-0.3985)<5e-5
assert abs(sum(abs(lg(p)) for p in l5x[:2])/abs(L(l5x))-0.7314)<5e-5
assert abs(sum(abs(lg(p)) for p in l7x[:2])/abs(L(l7x))-0.5012)<5e-5
assert [p['code'] for p in l7x[:2]]==['sz001212','sz000608']
assert [p['code'] for p in l5x[:2]]==['sz001324','sz002059']
print("ANCHOR5165 rem7_n=14 factor=0.7830 rem5_n=10 factor=0.8534 resid_log_diff=+0.0860 loss_diff=+0.1604(count60.15%+depth39.85%) win_resid_diff=-0.0744 worst2_share REM5=73.14% REM7=50.12% OK")

print("\n== 两余集亏部最差2笔逐笔(台账字段, 0.5%) ==")
for tag,rem in [('REM7',r7x),('REM5',r5x)]:
    wins,losses=parts[tag]; sabs=sum(abs(lg(p)) for p in rem); cum=0.0
    for k,p in enumerate(losses[:2],1):
        cum+=lg(p)
        print(f" WORST2 {tag} rank_worst={k}/{len(losses)} code={p['code']} idx={p['idx']} seq={p['seq']} slot={p['slot']} "
              f"entry={p['entry_date']} exit={p['exit_date']} hold_days={p['hold_days']} defer_days={p['defer_days']} "
              f"gross={p['gross']:+.4%} net={net(p):+.4%} net_r_05_ledger={float(p['net_r_05']):+.4%} log={lg(p):+.4f} "
              f"cap_ent={p['cap']:.4f} burst_signal_day={p['burst_signal_day']} cand_prev_day={p['cand_prev_day']} status={p['status']} "
              f"share_abs_loss_log={abs(lg(p))/abs(L(losses)):.2%} cum_share_abs_loss_log={abs(cum)/abs(L(losses)):.2%} "
              f"share_sum_abslog={abs(lg(p))/sabs:.2%} share_abs_rem_log={abs(lg(p))/abs(L(rem)):.2%}")
    w2=losses[:2]
    print(f" WORST2HEAD {tag} loss_n={len(losses)} loss_log={L(losses):+.4f} worst2_log={L(w2):+.4f} worst2_factor={F(w2):.4f} "
          f"worst2_share_abs_loss_log={abs(L(w2))/abs(L(losses)):.2%} worst2_mean_net={statistics.mean([net(p) for p in w2]):+.4%} "
          f"worst2_mean_log={L(w2)/2:+.4f} codes={[p['code'] for p in w2]}")

print("\n== 最差1笔 vs 第2笔集中度 ==")
for tag,rem in [('REM7',r7x),('REM5',r5x)]:
    wins,losses=parts[tag]; a,b=losses[0],losses[1]; w2=losses[:2]
    print(f" CONC12 {tag} worst1={a['code']} net={net(a):+.4%} log={lg(a):+.4f} share_abs_loss={abs(lg(a))/abs(L(losses)):.2%} | "
          f"worst2nd={b['code']} net={net(b):+.4%} log={lg(b):+.4f} share_abs_loss={abs(lg(b))/abs(L(losses)):.2%} | "
          f"share_gap_pp={(abs(lg(a))-abs(lg(b)))/abs(L(losses)):.2%} log_ratio_1_over_2={abs(lg(a))/abs(lg(b)):.4f} "
          f"net_gap_pp={net(b)-net(a):+.4%} worst1_share_of_worst2={abs(lg(a))/abs(L(w2)):.2%} "
          f"second_share_of_worst2={abs(lg(b))/abs(L(w2)):.2%} worst2_cum_share={abs(L(w2))/abs(L(losses)):.2%} "
          f"third={losses[2]['code']} third_net={net(losses[2]):+.4%} third_share={abs(lg(losses[2]))/abs(L(losses)):.2%} "
          f"gap_2nd_to_3rd_pp={(abs(lg(b))-abs(lg(losses[2])))/abs(L(losses)):.2%}")
print(f" CONCCMP worst1_share REM5={abs(lg(l5x[0]))/abs(L(l5x)):.2%} REM7={abs(lg(l7x[0]))/abs(L(l7x)):.2%} "
      f"diff_pp={abs(lg(l5x[0]))/abs(L(l5x))-abs(lg(l7x[0]))/abs(L(l7x)):+.2%} | "
      f"second_share REM5={abs(lg(l5x[1]))/abs(L(l5x)):.2%} REM7={abs(lg(l7x[1]))/abs(L(l7x)):.2%} "
      f"diff_pp={abs(lg(l5x[1]))/abs(L(l5x))-abs(lg(l7x[1]))/abs(L(l7x)):+.2%} | "
      f"worst2_share REM5={abs(L(l5x[:2]))/abs(L(l5x)):.2%} REM7={abs(L(l7x[:2]))/abs(L(l7x)):.2%} "
      f"diff_pp={abs(L(l5x[:2]))/abs(L(l5x))-abs(L(l7x[:2]))/abs(L(l7x)):+.2%} | "
      f"worst2_log REM5={L(l5x[:2]):+.4f} REM7={L(l7x[:2]):+.4f} diff={L(l5x[:2])-L(l7x[:2]):+.4f}")

print("\n== 剔最差2笔后亏部残余与余集残余(会计反事实, 0.5%) ==")
resid={}
for tag,rem in [('REM7',r7x),('REM5',r5x)]:
    wins,losses=parts[tag]; ex=losses[:2]; rl=losses[2:]; rem2=[p for p in rem if p not in ex]
    resid[tag]=(rem2,rl)
    sabs2=sum(abs(lg(p)) for p in rem2)
    print(f" RESID {tag} ex_worst2_codes={[p['code'] for p in ex]} ex_log={L(ex):+.4f} | "
          f"loss_resid_n={len(rl)} loss_resid_log={L(rl):+.4f} loss_resid_factor={F(rl):.4f} "
          f"loss_resid_mean_net={statistics.mean([net(p) for p in rl]):+.4%} loss_resid_median_net={statistics.median([net(p) for p in rl]):+.4%} "
          f"loss_resid_mean_log={L(rl)/len(rl):+.4f} loss_resid_worst={rl[0]['code']} loss_resid_worst_net={net(rl[0]):+.4%} "
          f"loss_resid_worst_share={abs(lg(rl[0]))/abs(L(rl)):.2%} | "
          f"rem_resid_n={len(rem2)} win_n={len(wins)} win_log={L(wins):+.4f} rem_resid_factor={F(rem2):.4f} rem_resid_log={L(rem2):+.4f} "
          f"orig_factor={F(rem):.4f} orig_log={L(rem):+.4f} sum_abslog_resid={sabs2:.4f} "
          f"loss_resid_share_sum_abslog={abs(L(rl))/sabs2:.2%} cover_abs_loss_resid={L(wins)/abs(L(rl)):.4f}")
    for k,p in enumerate(rl,1):
        print(f"  RESIDLOSS {tag} rank={k}/{len(rl)} code={p['code']} idx={p['idx']} slot={p['slot']} entry={p['entry_date']} exit={p['exit_date']} "
              f"gross={p['gross']:+.4%} net={net(p):+.4%} log={lg(p):+.4f} share_abs_loss_resid={abs(lg(p))/abs(L(rl)):.2%} "
              f"bucket={'<=-5pct' if net(p)<=-0.05 else ('-5to-2pct' if net(p)<=-0.02 else '-2to0pct')}")
    for name,sub in [('le-5pct',[p for p in rl if net(p)<=-0.05]),
                     ('-5to-2pct',[p for p in rl if -0.05<net(p)<=-0.02]),
                     ('-2to0pct',[p for p in rl if -0.02<net(p)<=0])]:
        if sub:
            print(f"  RESIDBUCKET {tag} {name} n={len(sub)} codes={[p['code'] for p in sub]} log={L(sub):+.4f} "
                  f"share_abs_loss_resid={abs(L(sub))/abs(L(rl)):.2%} mean_net={statistics.mean([net(p) for p in sub]):+.4%}")
        else:
            print(f"  RESIDBUCKET {tag} {name} n=0 codes=[] log=+0.0000 share_abs_loss_resid=0.00%")
    shares=[abs(lg(p))/abs(L(rl)) for p in rl]; h=sum(s*s for s in shares)
    print(f"  RESIDCONC {tag} loss_resid_n={len(rl)} worst1_share={shares[0]:.2%} worst2_share={sum(shares[:2]):.2%} "
          f"herfindahl={h:.4f} effective_n={1/h:.2f} equal_share_benchmark={1/len(rl):.2%}")

print("\n== 剔最差2笔后差值重算构成(REM5-REM7) ==")
rem7r,rl7=resid['REM7']; rem5r,rl5=resid['REM5']
dtot0=L(r5x)-L(r7x); dwin0=L(w5x)-L(w7x); dloss0=L(l5x)-L(l7x)
dtot=L(rem5r)-L(rem7r); dwin=L(w5x)-L(w7x); dloss=L(rl5)-L(rl7)
assert abs(dwin+dloss-dtot)<1e-12 and abs(dwin-dwin0)<1e-12
print(f" RESIDDECOMP before: total_diff={dtot0:+.4f} = win_diff {dwin0:+.4f} + loss_diff {dloss0:+.4f} | "
      f"after_ex_worst2_both: total_diff={dtot:+.4f} = win_diff {dwin:+.4f} (unchanged) + loss_resid_diff {dloss:+.4f} "
      f"(REM5 {L(rl5):+.4f} - REM7 {L(rl7):+.4f}) | total_diff_change={dtot-dtot0:+.4f} loss_diff_change={dloss-dloss0:+.4f}")
print(f" RESIDDECOMP factor_resid REM5={F(rem5r):.4f} REM7={F(rem7r):.4f} factor_ratio={F(rem5r)/F(rem7r):.4f} "
      f"shares_of_net_diff win={dwin/dtot:+.2%} loss_resid={dloss/dtot:+.2%} (异号抵消, 仅作分解量级)")
# 残余亏差再分解: 笔数 vs 深度 (REM7残余均log基准, 同5165口径)
mr7=L(rl7)/len(rl7); mr5=L(rl5)/len(rl5)
ce=(len(rl5)-len(rl7))*mr7; de=len(rl5)*(mr5-mr7)
assert abs(ce+de-dloss)<1e-12
print(f" RESIDLOSSDECOMP loss_resid_n REM5={len(rl5)} REM7={len(rl7)} diff={len(rl5)-len(rl7):+d} "
      f"mean_loss_resid_log REM5={mr5:+.4f} REM7={mr7:+.4f} mean_loss_resid_net REM5={statistics.mean([net(p) for p in rl5]):+.4%} "
      f"REM7={statistics.mean([net(p) for p in rl7]):+.4%} median_loss_resid_net REM5={statistics.median([net(p) for p in rl5]):+.4%} "
      f"REM7={statistics.median([net(p) for p in rl7]):+.4%}")
print(f" RESIDLOSSDECOMP loss_resid_diff={dloss:+.4f} = count_effect {ce:+.4f} ((n5-n7)*mean7) + depth_effect {de:+.4f} (n5*(mean5-mean7)) "
      f"count_share={ce/dloss:.2%} depth_share={de/dloss:.2%} | before count_share=60.15% depth_share=39.85%")
# 最差2笔本身对原亏差的贡献
dw2=L(l5x[:2])-L(l7x[:2])
assert abs(dw2+dloss-dloss0)<1e-12
print(f" WORST2CONTRIB orig_loss_diff={dloss0:+.4f} = worst2_diff {dw2:+.4f} (REM5 {L(l5x[:2]):+.4f} - REM7 {L(l7x[:2]):+.4f}, "
      f"share={dw2/dloss0:.2%}) + loss_resid_diff {dloss:+.4f} (share={dloss/dloss0:.2%})")
# 单边剔除对照
print(f" ONESIDE ex_REM7_worst2_only: total_diff={L(r5x)-L(rem7r):+.4f} (REM5 orig {L(r5x):+.4f} - REM7 resid {L(rem7r):+.4f}) | "
      f"ex_REM5_worst2_only: total_diff={L(rem5r)-L(r7x):+.4f} (REM5 resid {L(rem5r):+.4f} - REM7 orig {L(r7x):+.4f})")

print("\n== 成本三档: 剔最差2笔固定集(0.5%定义) ==")
for tc in (0.0025,0.005,0.01):
    t_,_,_=run_path(tc,skip_idx=skip2)
    line=f"COSTRESID tc={tc:.2%} terminal={t_:.6f}"; dd={}
    for tag,rem2 in [('REM7',rem7r),('REM5',rem5r)]:
        wins=[p for p in rem2 if net(p,tc)>0]; losses=[p for p in rem2 if net(p,tc)<=0]
        dd[tag]=(L(wins,tc),L(losses,tc),L(rem2,tc))
        line+=(f" | {tag}resid factor={F(rem2,tc):.4f} log={L(rem2,tc):+.4f} win={len(wins)}/{len(rem2)} win_log={L(wins,tc):+.4f} "
               f"loss_n={len(losses)} loss_log={L(losses,tc):+.4f}")
    line+=(f" | log_diff={dd['REM5'][2]-dd['REM7'][2]:+.4f} win_diff={dd['REM5'][0]-dd['REM7'][0]:+.4f} loss_diff={dd['REM5'][1]-dd['REM7'][1]:+.4f}")
    print(line)

print("NOTE 最差2笔/剔除均事后选定, 含选择偏差; 剔除为会计反事实非路径重算; 定义不对称沿5165(余集剔最好1 vs 剔最差4, 再剔>=+5%尾槽7剔1笔/槽5剔4笔)")
print("NOTE 只seed0两余集; 构成/集中度为描述性审计, 不作显著性推断, 不立过滤, 不扫阈值")
print("formal_pass=0")
