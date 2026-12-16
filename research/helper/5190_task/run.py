# 5190 胜亏配对名次4抵消构成审计(续5185): 名次4胜/亏两对逐笔log构成与余3名次并列, 只审计 formal_pass=0.
# 前段逐字复用5185(台账/8槽链/余集/剔尾/剔最差2笔/名次配对/胜亏逐对并列); 新增段见文末5190标记.
# 5185 胜配对抵消逐对审计(续5180): 胜配对逐对log差构成与亏配对逐对并列, 只审计 formal_pass=0.
# 前段逐字复用5180(台账/8槽链/余集/剔尾/剔最差2笔/名次配对/亏配对逐对); 新增段见文末5185标记.
# 5180 亏残余配对差逐对审计(续5175): 亏配对4笔逐对log差构成与未配对项对照, 只审计 formal_pass=0.
# 5175 剔最差2笔后亏残余逐笔审计(续5170): 两余集亏残余逐笔log构成/累计曲线与残余因子差+0.0576来源分解, 只审计 formal_pass=0.
# 前段逐字复用5170(台账/8槽链/余集/剔>=+5%厚尾/再剔亏部最差2笔); 新增段见文末5175标记.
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

# ---- 5175 新增: 剔最差2笔后亏残余逐笔构成/累计曲线 + 残余log差+0.0576逐笔与笔数-深度来源 ----
# 断言对账5170关键数(output为准)
assert len(rl7)==6 and len(rl5)==4 and len(rem7r)==12 and len(rem5r)==8
assert abs(L(rl7)+0.1925)<5e-5 and abs(L(rl5)+0.0606)<5e-5
assert abs(F(rl7)-0.8249)<5e-5 and abs(F(rl5)-0.9412)<5e-5
assert abs(F(rem7r)-0.9501)<5e-5 and abs(F(rem5r)-1.0064)<5e-5
assert abs(L(rem7r)+0.0512)<5e-5 and abs(L(rem5r)-0.0064)<5e-5
assert abs(dtot-0.0576)<5e-5 and abs(dwin+0.0744)<5e-5 and abs(dloss-0.1319)<5e-5
assert abs(ce-0.0642)<5e-5 and abs(de-0.0678)<5e-5
assert [p['code'] for p in rl7]==['sz001319','sh603335','sz001212','sz001332','sh603499','sh605255']
assert [p['code'] for p in rl5]==['sz002836','sh603208','sh605016','sh600791']
print("\nANCHOR5170 loss_resid_log REM7=-0.1925(n=6,factor=0.8249) REM5=-0.0606(n=4,factor=0.9412) rem_resid_factor REM7=0.9501 REM5=1.0064 resid_log_diff=+0.0576=win-0.0744+loss_resid+0.1319(count+0.0642/depth+0.0678) OK")

print("\n== 5175 两余集亏残余逐笔log排序构成(最差->最轻, 0.5%) ==")
for tag,rem2,rl in [('REM7',rem7r,rl7),('REM5',rem5r,rl5)]:
    sabs2=sum(abs(lg(p)) for p in rem2); cum=0.0
    for k,p in enumerate(rl,1):
        cum+=lg(p); nxt=rl[k] if k<len(rl) else None
        print(f" LOSSRESID {tag} rank={k}/{len(rl)} code={p['code']} idx={p['idx']} seq={p['seq']} slot={p['slot']} "
              f"entry={p['entry_date']} exit={p['exit_date']} hold_days={p['hold_days']} defer_days={p['defer_days']} "
              f"gross={p['gross']:+.4%} net={net(p):+.4%} net_r_05_ledger={float(p['net_r_05']):+.4%} log={lg(p):+.4f} "
              f"cap_ent={p['cap']:.4f} burst_signal_day={p['burst_signal_day']} cand_prev_day={p['cand_prev_day']} status={p['status']} "
              f"share_abs_loss_resid={abs(lg(p))/abs(L(rl)):.2%} cum_log={cum:+.4f} cum_share_abs_loss_resid={abs(cum)/abs(L(rl)):.2%} "
              f"cum_factor={math.exp(cum):.4f} share_resid_sum_abslog={abs(lg(p))/sabs2:.2%} "
              f"gap_to_next_log={(lg(nxt)-lg(p)):+.4f}" if nxt else
              f" LOSSRESID {tag} rank={k}/{len(rl)} code={p['code']} idx={p['idx']} seq={p['seq']} slot={p['slot']} "
              f"entry={p['entry_date']} exit={p['exit_date']} hold_days={p['hold_days']} defer_days={p['defer_days']} "
              f"gross={p['gross']:+.4%} net={net(p):+.4%} net_r_05_ledger={float(p['net_r_05']):+.4%} log={lg(p):+.4f} "
              f"cap_ent={p['cap']:.4f} burst_signal_day={p['burst_signal_day']} cand_prev_day={p['cand_prev_day']} status={p['status']} "
              f"share_abs_loss_resid={abs(lg(p))/abs(L(rl)):.2%} cum_log={cum:+.4f} cum_share_abs_loss_resid={abs(cum)/abs(L(rl)):.2%} "
              f"cum_factor={math.exp(cum):.4f} share_resid_sum_abslog={abs(lg(p))/sabs2:.2%} gap_to_next_log=NA(last)")
    # 累计曲线点 (笔数份额, 累计|log|份额) + 集中度
    pts=[]; c=0.0
    for k,p in enumerate(rl,1):
        c+=abs(lg(p)); pts.append(f"({k}/{len(rl)}={k/len(rl):.2%},{c/abs(L(rl)):.2%})")
    shares=[abs(lg(p))/abs(L(rl)) for p in rl]; h=sum(s*s for s in shares)
    # Gini(份额, 升序): 标准公式
    xs=sorted(abs(lg(p)) for p in rl); nn=len(xs)
    gini=(2*sum((i+1)*x for i,x in enumerate(xs)))/(nn*sum(xs))-(nn+1)/nn
    print(f" CUMCURVE {tag} loss_resid_n={len(rl)} loss_resid_log={L(rl):+.4f} points_worst_first={' '.join(pts)}")
    print(f" LOSSRESIDHEAD {tag} n={len(rl)} log={L(rl):+.4f} factor={F(rl):.4f} mean_net={statistics.mean([net(p) for p in rl]):+.4%} "
          f"median_net={statistics.median([net(p) for p in rl]):+.4%} mean_log={L(rl)/len(rl):+.4f} "
          f"worst1_share={shares[0]:.2%} worst2_share={sum(shares[:2]):.2%} worst3_share={sum(shares[:3]):.2%} "
          f"lightest_share={shares[-1]:.2%} herfindahl={h:.4f} effective_n={1/h:.2f} gini_abslog={gini:.4f} "
          f"max_min_abslog_ratio={max(xs)/min(xs):.4f} range_net_pp={net(rl[-1])-net(rl[0]):+.4%}")
# 累计曲线对照: 同名次累计份额差(前4名次可比) + 达50%/75%所需笔数
for k in range(1,5):
    c7=sum(abs(lg(p)) for p in rl7[:k])/abs(L(rl7)); c5=sum(abs(lg(p)) for p in rl5[:k])/abs(L(rl5))
    print(f" CUMCMP rank<={k} cum_share REM7={c7:.2%} REM5={c5:.2%} diff_pp={c5-c7:+.2%} "
          f"cum_log REM7={L(rl7[:k]):+.4f} REM5={L(rl5[:k]):+.4f} cum_log_diff={L(rl5[:k])-L(rl7[:k]):+.4f}")
for tag,rl in [('REM7',rl7),('REM5',rl5)]:
    for thr in (0.50,0.75,0.90):
        c=0.0; need=None
        for k,p in enumerate(rl,1):
            c+=abs(lg(p))/abs(L(rl))
            if c>=thr: need=k; break
        print(f" CUMTHR {tag} thr={thr:.0%} need_worst_n={need}/{len(rl)} cum_share_at_need={c:.2%}")

print("\n== 5175 残余log差+0.0576逐笔来源分解(REM5-REM7, 名次配对+未配对) ==")
# 亏残余: 名次1-4配对(同为最差序), REM7名次5-6无对应笔, 其log取负即对差的贡献
pair_loss=[]
for k in range(4):
    d=lg(rl5[k])-lg(rl7[k]); pair_loss.append(d)
    print(f" PAIRLOSS rank={k+1} REM5 {rl5[k]['code']} net={net(rl5[k]):+.4%} log={lg(rl5[k]):+.4f} | "
          f"REM7 {rl7[k]['code']} net={net(rl7[k]):+.4%} log={lg(rl7[k]):+.4f} | contrib_to_loss_resid_diff={d:+.4f} share_of_loss_resid_diff={d/dloss:+.2%}")
unpair_loss=-L(rl7[4:])
print(f" PAIRLOSS unpaired REM7 ranks5-6 codes={[p['code'] for p in rl7[4:]]} log={L(rl7[4:]):+.4f} contrib_to_loss_resid_diff={unpair_loss:+.4f} share_of_loss_resid_diff={unpair_loss/dloss:+.2%}")
assert abs(sum(pair_loss)+unpair_loss-dloss)<1e-12
print(f" PAIRLOSSSUM paired4={sum(pair_loss):+.4f} ({sum(pair_loss)/dloss:+.2%}) + unpaired_REM7_2={unpair_loss:+.4f} ({unpair_loss/dloss:+.2%}) = loss_resid_diff {dloss:+.4f}")
# 胜残余: 名次按log降序配对1-4, REM7第5-6胜无对应
w7r=sorted(w7x,key=lambda p:-lg(p)); w5r=sorted(w5x,key=lambda p:-lg(p))
pair_win=[]
for k in range(4):
    d=lg(w5r[k])-lg(w7r[k]); pair_win.append(d)
    print(f" PAIRWIN rank={k+1} REM5 {w5r[k]['code']} idx={w5r[k]['idx']} entry={w5r[k]['entry_date']} net={net(w5r[k]):+.4%} log={lg(w5r[k]):+.4f} | "
          f"REM7 {w7r[k]['code']} idx={w7r[k]['idx']} entry={w7r[k]['entry_date']} net={net(w7r[k]):+.4%} log={lg(w7r[k]):+.4f} | contrib_to_win_diff={d:+.4f}")
unpair_win=-L(w7r[4:])
print(f" PAIRWIN unpaired REM7 win ranks5-6 codes={[p['code'] for p in w7r[4:]]} log={L(w7r[4:]):+.4f} contrib_to_win_diff={unpair_win:+.4f}")
assert abs(sum(pair_win)+unpair_win-dwin)<1e-12
print(f" PAIRWINSUM paired4={sum(pair_win):+.4f} + unpaired_REM7_2={unpair_win:+.4f} = win_diff {dwin:+.4f} "
      f"(win_log REM5={L(w5r):+.4f} n={len(w5r)} mean_log={L(w5r)/len(w5r):+.4f} | REM7={L(w7r):+.4f} n={len(w7r)} mean_log={L(w7r)/len(w7r):+.4f})")
print(f" TOTALDECOMP resid_log_diff={dtot:+.4f} = loss_paired4 {sum(pair_loss):+.4f} + loss_unpaired {unpair_loss:+.4f} "
      f"+ win_paired4 {sum(pair_win):+.4f} + win_unpaired {unpair_win:+.4f} | factor_resid REM5={F(rem5r):.4f} REM7={F(rem7r):.4f} factor_ratio={F(rem5r)/F(rem7r):.4f}")
# 分桶来源(亏残余)
for name,lo,hi in [('le-5pct',-9,-0.05),('-5to-2pct',-0.05,-0.02),('-2to0pct',-0.02,0.0)]:
    def inb(p,lo=lo,hi=hi):
        return net(p)<=hi if lo==-9 else (lo<net(p)<=hi)
    s7=[p for p in rl7 if inb(p)]; s5=[p for p in rl5 if inb(p)]; d=L(s5)-L(s7)
    print(f" BUCKETSRC {name} REM7 n={len(s7)} codes={[p['code'] for p in s7]} log={L(s7):+.4f} | REM5 n={len(s5)} codes={[p['code'] for p in s5]} log={L(s5):+.4f} | "
          f"contrib_to_loss_resid_diff={d:+.4f} share={d/dloss:+.2%}")

print("\n== 5175 笔数-深度来源分解(亏/胜/合计, 双基准+对称) ==")
def count_depth(n5,m5,n7,m7,label):
    d=n5*m5-n7*m7
    ce7=(n5-n7)*m7; de7=n5*(m5-m7)      # REM7均值基准(5170口径)
    ce5=(n5-n7)*m5; de5=n7*(m5-m7)      # REM5均值基准
    ces=(ce7+ce5)/2; des=(de7+de5)/2    # 对称(Bennet)平均
    assert abs(ce7+de7-d)<1e-12 and abs(ce5+de5-d)<1e-12 and abs(ces+des-d)<1e-12
    print(f" COUNTDEPTH {label} diff={d:+.4f} n REM5={n5} REM7={n7} mean_log REM5={m5:+.4f} REM7={m7:+.4f} | "
          f"baseREM7 count={ce7:+.4f} depth={de7:+.4f} | baseREM5 count={ce5:+.4f} depth={de5:+.4f} | "
          f"symmetric count={ces:+.4f} depth={des:+.4f}")
    return d,ces,des
dl_,cl_,dl2_=count_depth(len(rl5),mr5,len(rl7),mr7,'loss_resid')
mw7=L(w7r)/len(w7r); mw5=L(w5r)/len(w5r)
dw_,cw_,dw2_=count_depth(len(w5r),mw5,len(w7r),mw7,'win_resid')
print(f" COUNTDEPTH total resid_log_diff={dtot:+.4f} symmetric_count_loss+win={cl_+cw_:+.4f} symmetric_depth_loss+win={dl2_+dw2_:+.4f} "
      f"check_sum={cl_+cw_+dl2_+dw2_:+.4f} (异号抵消, 份额不作单值解读)")
print(f" COUNTDEPTH loss_resid shares baseREM7 count={ce/dloss:.2%} depth={de/dloss:.2%} symmetric count={cl_/dloss:.2%} depth={dl2_/dloss:.2%}")


# ---- 5180 新增: 亏残余配对差逐对审计(续5175) ----
# 口径逐字沿5175: 亏残余名次1-4配对(最差序, REM5-REM7), REM7名次5-6未配对; 胜残余降序配对1-4, REM7胜5-6未配对.
# 断言对账5175关键数(output为准)
assert abs(sum(pair_loss)-0.0987)<5e-5 and abs(unpair_loss-0.0332)<5e-5
assert abs(sum(pair_win)+0.0552)<5e-5 and abs(unpair_win+0.0191)<5e-5
assert abs(dtot-0.0576)<5e-5 and abs(dloss-0.1319)<5e-5 and abs(dwin+0.0744)<5e-5
assert [round(x,4) for x in pair_loss]==[0.0290,0.0313,0.0210,0.0174]
assert [(rl5[k]['code'],rl7[k]['code']) for k in range(4)]==[('sz002836','sz001319'),('sh603208','sh603335'),('sh605016','sz001212'),('sh600791','sz001332')]
assert [p['code'] for p in rl7[4:]]==['sh603499','sh605255']
assert [(w5r[k]['code'],w7r[k]['code']) for k in range(4)]==[('sh600778','sh603216'),('sh603177','sh605005'),('sh603209','sh603828'),('sh603685','sz002778')]
assert [p['code'] for p in w7r[4:]]==['sz003026','sz002806']
assert abs(sum(pair_loss)+unpair_loss+sum(pair_win)+unpair_win-dtot)<1e-12
print("\nANCHOR5175 resid_log_diff=+0.0576 = loss_paired4 +0.0987 + loss_unpaired_REM7_2 +0.0332 + win_paired4 -0.0552 + win_unpaired_REM7_2 -0.0191 | loss_resid_diff=+0.1319 win_diff=-0.0744 OK")

print("\n== 5180 亏配对4对逐对log差构成(REM5-REM7, 0.5%) ==")
paired_sum=sum(pair_loss); cum=0.0
for k in range(4):
    a,b=rl5[k],rl7[k]; d=pair_loss[k]; cum+=d
    print(f" PAIRDETAIL rank={k+1}/4 REM5 seq={a['seq']} idx={a['idx']} code={a['code']} slot={a['slot']} entry={a['entry_date']} exit={a['exit_date']} net={net(a):+.4%} log={lg(a):+.4f} | "
          f"REM7 seq={b['seq']} idx={b['idx']} code={b['code']} slot={b['slot']} entry={b['entry_date']} exit={b['exit_date']} net={net(b):+.4%} log={lg(b):+.4f} | "
          f"log_diff={d:+.4f} share_of_loss_paired={d/paired_sum:.2%} share_of_loss_resid_diff={d/dloss:+.2%} share_of_total_resid_diff={d/dtot:+.2%} "
          f"cum_paired={cum:+.4f} cum_share_of_loss_paired={cum/paired_sum:.2%} net_gap_pp={net(a)-net(b):+.4%} abslog_ratio_REM7_over_REM5={abs(lg(b))/abs(lg(a)):.4f}")
shares=[d/paired_sum for d in pair_loss]; h=sum(s*s for s in shares)
srt=sorted(pair_loss,reverse=True)
print(f" PAIRHEAD paired4_sum={paired_sum:+.4f} mean={paired_sum/4:+.4f} median={statistics.median(pair_loss):+.4f} "
      f"max_rank={pair_loss.index(max(pair_loss))+1} max={max(pair_loss):+.4f} min_rank={pair_loss.index(min(pair_loss))+1} min={min(pair_loss):+.4f} "
      f"range={max(pair_loss)-min(pair_loss):+.4f} max_min_ratio={max(pair_loss)/min(pair_loss):.4f} "
      f"top1_share={srt[0]/paired_sum:.2%} top2_share={sum(srt[:2])/paired_sum:.2%} herfindahl={h:.4f} effective_n={1/h:.2f} "
      f"equal_share_benchmark=25.00% same_sign_positive={sum(1 for d in pair_loss if d>0)}/4")
print(f" PAIRORDER by_log_diff_desc ranks={[pair_loss.index(d)+1 for d in srt]} values={[f'{d:+.4f}' for d in srt]}")

print("\n== 5180 未配对项与胜侧对照 ==")
for k,p in enumerate(rl7[4:],5):
    print(f" UNPAIRLOSS rank={k}/6 REM7 seq={p['seq']} idx={p['idx']} code={p['code']} slot={p['slot']} entry={p['entry_date']} exit={p['exit_date']} "
          f"net={net(p):+.4%} log={lg(p):+.4f} contrib_to_diff={-lg(p):+.4f} share_of_loss_unpaired={abs(lg(p))/unpair_loss:.2%} "
          f"share_of_loss_resid_diff={-lg(p)/dloss:+.2%} share_of_loss_paired_equiv={-lg(p)/paired_sum:.2%}")
print(f" UNPAIRLOSSSUM n=2 log={L(rl7[4:]):+.4f} contrib={unpair_loss:+.4f} mean_contrib_per_trade={unpair_loss/2:+.4f} "
      f"vs_paired_mean={paired_sum/4:+.4f} ratio_unpaired_to_paired={unpair_loss/paired_sum:.2%} "
      f"vs_max_single_pair={max(pair_loss):+.4f} excess_over_max_pair={unpair_loss-max(pair_loss):+.4f} "
      f"share_of_loss_resid_diff={unpair_loss/dloss:+.2%}")
for k in range(4):
    a,b=w5r[k],w7r[k]; d=pair_win[k]
    print(f" WINPAIRDETAIL rank={k+1}/4 REM5 seq={a['seq']} idx={a['idx']} code={a['code']} slot={a['slot']} entry={a['entry_date']} net={net(a):+.4%} log={lg(a):+.4f} | "
          f"REM7 seq={b['seq']} idx={b['idx']} code={b['code']} slot={b['slot']} entry={b['entry_date']} net={net(b):+.4%} log={lg(b):+.4f} | "
          f"log_diff={d:+.4f} share_of_win_paired_abs={abs(d)/abs(sum(pair_win)):.2%} share_of_win_diff_abs={abs(d)/abs(dwin):.2%}")
for k,p in enumerate(w7r[4:],5):
    print(f" UNPAIRWIN rank={k}/6 REM7 seq={p['seq']} idx={p['idx']} code={p['code']} slot={p['slot']} entry={p['entry_date']} exit={p['exit_date']} "
          f"net={net(p):+.4%} log={lg(p):+.4f} contrib_to_diff={-lg(p):+.4f} share_of_win_unpaired_abs={lg(p)/abs(unpair_win):.2%} "
          f"share_of_win_diff_abs={lg(p)/abs(dwin):.2%}")
items=[('loss_paired4',paired_sum),('loss_unpaired_REM7_2',unpair_loss),('win_paired4',sum(pair_win)),('win_unpaired_REM7_2',unpair_win)]
for name,v in items:
    print(f" ITEMCMP {name} value={v:+.4f} abs_share_of_gross_abs_items={abs(v)/sum(abs(x) for _,x in items):.2%} "
          f"signed_share_of_total_resid_diff={v/dtot:+.2%} ratio_abs_to_loss_paired={abs(v)/paired_sum:.2%}")
print(f" ITEMSUM gross_abs_items={sum(abs(x) for _,x in items):.4f} net_total={sum(x for _,x in items):+.4f} "
      f"loss_side_total={paired_sum+unpair_loss:+.4f} win_side_total={sum(pair_win)+unpair_win:+.4f} "
      f"win_offset_of_loss_side={abs(sum(pair_win)+unpair_win)/(paired_sum+unpair_loss):.2%} "
      f"win_paired_offset_of_loss_paired={abs(sum(pair_win))/paired_sum:.2%} "
      f"unpaired_net_loss_plus_win={unpair_loss+unpair_win:+.4f} paired_net_loss_plus_win={paired_sum+sum(pair_win):+.4f} "
      f"check_paired_net_plus_unpaired_net={paired_sum+sum(pair_win)+unpair_loss+unpair_win:+.4f}")

# ---- 5185 新增: 胜配对抵消逐对审计(续5180) ----
# 口径逐字沿5180/5175: 胜残余降序名次1-4配对(REM5-REM7), REM7胜名次5-6未配对; 亏残余最差序名次1-4配对, REM7亏5-6未配对.
# 断言对账5180关键数(output为准)
assert abs(sum(pair_win)+0.0552)<5e-5 and abs(unpair_win+0.0191)<5e-5 and abs(dwin+0.0744)<5e-5
assert [round(x,4) for x in pair_win]==[-0.0127,-0.0122,-0.0123,-0.0181]
assert [(w5r[k]['code'],w7r[k]['code']) for k in range(4)]==[('sh600778','sh603216'),('sh603177','sh605005'),('sh603209','sh603828'),('sh603685','sz002778')]
assert [p['code'] for p in w7r[4:]]==['sz003026','sz002806']
assert abs(sum(pair_loss)-0.0987)<5e-5 and abs(unpair_loss-0.0332)<5e-5 and abs(dloss-0.1319)<5e-5
assert [round(x,4) for x in pair_loss]==[0.0290,0.0313,0.0210,0.0174]
assert abs(dtot-0.0576)<5e-5
assert abs(sum(pair_win)+unpair_win-dwin)<1e-12 and abs(sum(pair_loss)+unpair_loss-dloss)<1e-12
assert abs(L(w5r)-0.0669)<5e-5 and abs(L(w7r)-0.1413)<5e-5 and len(w5r)==4 and len(w7r)==6
print("\nANCHOR5180 win_paired4=-0.0552 win_unpaired_REM7_2=-0.0191 win_diff=-0.0744 | loss_paired4=+0.0987 loss_unpaired_REM7_2=+0.0332 loss_resid_diff=+0.1319 | resid_log_diff=+0.0576 OK")

print("\n== 5185 胜配对4对逐对log差构成(REM5-REM7, 0.5%) ==")
win_paired_sum=sum(pair_win); cumw=0.0
for k in range(4):
    a,b=w5r[k],w7r[k]; d=pair_win[k]; cumw+=d
    print(f" WINPAIR5185 rank={k+1}/4 REM5 seq={a['seq']} idx={a['idx']} code={a['code']} slot={a['slot']} entry={a['entry_date']} exit={a['exit_date']} net={net(a):+.4%} log={lg(a):+.4f} | "
          f"REM7 seq={b['seq']} idx={b['idx']} code={b['code']} slot={b['slot']} entry={b['entry_date']} exit={b['exit_date']} net={net(b):+.4%} log={lg(b):+.4f} | "
          f"log_diff={d:+.4f} share_of_win_paired_abs={abs(d)/abs(win_paired_sum):.2%} share_of_win_diff_abs={abs(d)/abs(dwin):.2%} "
          f"share_of_total_resid_diff={d/dtot:+.2%} cum_paired={cumw:+.4f} cum_share_of_win_paired_abs={abs(cumw)/abs(win_paired_sum):.2%} "
          f"net_gap_pp={net(a)-net(b):+.4%} log_ratio_REM5_over_REM7={lg(a)/lg(b):.4f} offset_of_same_rank_loss_pair={abs(d)/pair_loss[k]:.2%}")
wshares=[abs(d)/abs(win_paired_sum) for d in pair_win]; wh=sum(s*s for s in wshares)
wsrt=sorted(pair_win,key=lambda x:-abs(x))
print(f" WINPAIRHEAD paired4_sum={win_paired_sum:+.4f} mean={win_paired_sum/4:+.4f} median={statistics.median(pair_win):+.4f} "
      f"max_abs_rank={pair_win.index(min(pair_win))+1} max_abs={min(pair_win):+.4f} min_abs_rank={pair_win.index(max(pair_win))+1} min_abs={max(pair_win):+.4f} "
      f"abs_range={abs(min(pair_win))-abs(max(pair_win)):+.4f} max_min_abs_ratio={abs(min(pair_win))/abs(max(pair_win)):.4f} "
      f"top1_share={abs(wsrt[0])/abs(win_paired_sum):.2%} top2_share={sum(abs(x) for x in wsrt[:2])/abs(win_paired_sum):.2%} "
      f"herfindahl={wh:.4f} effective_n={1/wh:.2f} equal_share_benchmark=25.00% same_sign_negative={sum(1 for d in pair_win if d<0)}/4")
print(f" WINPAIRORDER by_abs_log_diff_desc ranks={[pair_win.index(d)+1 for d in wsrt]} values={[f'{d:+.4f}' for d in wsrt]}")
# 前3对近等量 vs 名次4: 剔名次4后三对集中度(描述性, 不换口径重跑结论)
w3=pair_win[:3]; w3sh=[abs(d)/abs(sum(w3)) for d in w3]; w3h=sum(s*s for s in w3sh)
print(f" WINPAIR3 rank1_3_sum={sum(w3):+.4f} share_of_win_paired_abs={abs(sum(w3))/abs(win_paired_sum):.2%} "
      f"mean={sum(w3)/3:+.4f} abs_range={max(abs(x) for x in w3)-min(abs(x) for x in w3):.4f} "
      f"shares={[f'{s:.2%}' for s in w3sh]} herfindahl={w3h:.4f} effective_n={1/w3h:.2f} | "
      f"rank4={pair_win[3]:+.4f} share={abs(pair_win[3])/abs(win_paired_sum):.2%} excess_abs_over_rank1_3_mean={abs(pair_win[3])-abs(sum(w3)/3):+.4f} "
      f"rank4_REM5_code={w5r[3]['code']} rank4_REM5_net={net(w5r[3]):+.4%} rank4_REM7_code={w7r[3]['code']} rank4_REM7_net={net(w7r[3]):+.4%}")

print("\n== 5185 胜未配对项 ==")
for k,p in enumerate(w7r[4:],5):
    print(f" UNPAIRWIN5185 rank={k}/6 REM7 seq={p['seq']} idx={p['idx']} code={p['code']} slot={p['slot']} entry={p['entry_date']} exit={p['exit_date']} "
          f"net={net(p):+.4%} log={lg(p):+.4f} contrib_to_diff={-lg(p):+.4f} share_of_win_unpaired_abs={lg(p)/abs(unpair_win):.2%} "
          f"share_of_win_diff_abs={lg(p)/abs(dwin):.2%} share_of_win_paired_equiv_abs={lg(p)/abs(win_paired_sum):.2%}")
print(f" UNPAIRWINSUM n=2 log={L(w7r[4:]):+.4f} contrib={unpair_win:+.4f} mean_contrib_per_trade={unpair_win/2:+.4f} "
      f"vs_paired_mean={win_paired_sum/4:+.4f} ratio_abs_unpaired_to_paired={abs(unpair_win)/abs(win_paired_sum):.2%} "
      f"vs_max_abs_single_pair={min(pair_win):+.4f} excess_abs_over_max_pair={abs(unpair_win)-abs(min(pair_win)):+.4f} "
      f"share_of_win_diff_abs={abs(unpair_win)/abs(dwin):.2%}")

print("\n== 5185 胜配对与亏配对逐对并列(同名次, 0.5%) ==")
cum_net=0.0
for k in range(4):
    ld,wd=pair_loss[k],pair_win[k]; nd=ld+wd; cum_net+=nd
    print(f" SIDE5185 rank={k+1}/4 loss_pair={ld:+.4f} (REM5 {rl5[k]['code']} net={net(rl5[k]):+.4%} vs REM7 {rl7[k]['code']} net={net(rl7[k]):+.4%}) | "
          f"win_pair={wd:+.4f} (REM5 {w5r[k]['code']} net={net(w5r[k]):+.4%} vs REM7 {w7r[k]['code']} net={net(w7r[k]):+.4%}) | "
          f"rank_net={nd:+.4f} win_offset_of_loss={abs(wd)/ld:.2%} loss_share_of_loss_paired={ld/sum(pair_loss):.2%} "
          f"win_share_of_win_paired_abs={abs(wd)/abs(win_paired_sum):.2%} cum_rank_net={cum_net:+.4f}")
print(f" SIDEHEAD loss_paired4={sum(pair_loss):+.4f} win_paired4={win_paired_sum:+.4f} paired_net={sum(pair_loss)+win_paired_sum:+.4f} "
      f"win_offset_of_loss_paired={abs(win_paired_sum)/sum(pair_loss):.2%} | "
      f"loss_unpaired={unpair_loss:+.4f} win_unpaired={unpair_win:+.4f} unpaired_net={unpair_loss+unpair_win:+.4f} "
      f"win_unpaired_offset_of_loss_unpaired={abs(unpair_win)/unpair_loss:.2%} | "
      f"loss_side={dloss:+.4f} win_side={dwin:+.4f} win_offset_of_loss_side={abs(dwin)/dloss:.2%} total={dtot:+.4f}")
# 集中度/同号/有效n 并列(胜 vs 亏)
lshares=[d/sum(pair_loss) for d in pair_loss]; lh=sum(s*s for s in lshares)
lsrt=sorted(pair_loss,reverse=True)
print(f" CONCCMP5185 win: top1={abs(wsrt[0])/abs(win_paired_sum):.2%}(rank{pair_win.index(wsrt[0])+1}) top2={sum(abs(x) for x in wsrt[:2])/abs(win_paired_sum):.2%} "
      f"herfindahl={wh:.4f} effective_n={1/wh:.2f} same_sign={sum(1 for d in pair_win if d<0)}/4_negative mean={win_paired_sum/4:+.4f} median={statistics.median(pair_win):+.4f} "
      f"max_min_abs_ratio={abs(min(pair_win))/abs(max(pair_win)):.4f} | "
      f"loss: top1={lsrt[0]/sum(pair_loss):.2%}(rank{pair_loss.index(lsrt[0])+1}) top2={sum(lsrt[:2])/sum(pair_loss):.2%} "
      f"herfindahl={lh:.4f} effective_n={1/lh:.2f} same_sign={sum(1 for d in pair_loss if d>0)}/4_positive mean={sum(pair_loss)/4:+.4f} median={statistics.median(pair_loss):+.4f} "
      f"max_min_ratio={max(pair_loss)/min(pair_loss):.4f}")
print(f" CONCCMP5185 diff win_minus_loss: herfindahl={wh-lh:+.4f} effective_n={1/wh-1/lh:+.2f} "
      f"top1_share_pp={abs(wsrt[0])/abs(win_paired_sum)-lsrt[0]/sum(pair_loss):+.2%} top2_share_pp={sum(abs(x) for x in wsrt[:2])/abs(win_paired_sum)-sum(lsrt[:2])/sum(pair_loss):+.2%} "
      f"abs_mean_ratio_win_over_loss={abs(win_paired_sum/4)/(sum(pair_loss)/4):.4f}")
items5=[('win_paired4',win_paired_sum),('win_unpaired_REM7_2',unpair_win),('loss_paired4',sum(pair_loss)),('loss_unpaired_REM7_2',unpair_loss)]
for name,v in items5:
    print(f" ITEMCMP5185 {name} value={v:+.4f} abs_share_of_gross_abs_items={abs(v)/sum(abs(x) for _,x in items5):.2%} "
          f"signed_share_of_total_resid_diff={v/dtot:+.2%} ratio_abs_to_loss_paired={abs(v)/sum(pair_loss):.2%}")
print(f" ITEMSUM5185 gross_abs_items={sum(abs(x) for _,x in items5):.4f} net_total={sum(x for _,x in items5):+.4f} "
      f"paired_net={sum(pair_loss)+win_paired_sum:+.4f} unpaired_net={unpair_loss+unpair_win:+.4f} "
      f"check={sum(pair_loss)+win_paired_sum+unpair_loss+unpair_win:+.4f}")


# ---- 5190 新增: 胜亏配对名次4抵消构成审计(续5185) ----
# 口径逐字沿5185: 胜残余降序名次1-4配对(REM5-REM7), 亏残余最差序名次1-4配对; 本项只拆名次4两对四腿并与名次1-3并列.
# 断言对账5185关键数(output为准)
assert [round(x,4) for x in pair_win]==[-0.0127,-0.0122,-0.0123,-0.0181]
assert [round(x,4) for x in pair_loss]==[0.0290,0.0313,0.0210,0.0174]
assert (w5r[3]['code'],w7r[3]['code'],rl5[3]['code'],rl7[3]['code'])==('sh603685','sz002778','sh600791','sz001332')
assert abs(abs(pair_win[3])/pair_loss[3]-1.0376)<5e-5
assert abs(pair_loss[3]+pair_win[3]+0.0007)<5e-5
assert abs(dtot-0.0576)<5e-5 and abs(sum(pair_win)+0.0552)<5e-5 and abs(sum(pair_loss)-0.0987)<5e-5
print("\nANCHOR5185 win_rank4=-0.0181 loss_rank4=+0.0174 offset=103.76% rank4_net=-0.0007 | win_paired4=-0.0552 loss_paired4=+0.0987 resid_log_diff=+0.0576 OK")

def leg5190(tag,p,side_rank):
    print(f" LEG5190 {tag} rank={side_rank}/4 REM{p['slot']} seq={p['seq']} idx={p['idx']} code={p['code']} slot={p['slot']} "
          f"entry={p['entry_date']} exit={p['exit_date']} gross={p['gross']:+.4%} net={net(p):+.4%} log={lg(p):+.4f} "
          f"log_gross={math.log(1+p['gross']):+.4f} cost_log_drag={lg(p)-math.log(1+p['gross']):+.4f} "
          f"abslog={abs(lg(p)):.4f} dist_net_to_zero={net(p):+.4%}")

print("\n== 5190 名次4胜配对逐笔log构成(REM5-REM7, 0.5%) ==")
leg5190('win',w5r[3],4); leg5190('win',w7r[3],4)
wd4=pair_win[3]
print(f" WINR4 log_diff={wd4:+.4f} = REM5_log {lg(w5r[3]):+.4f} - REM7_log {lg(w7r[3]):+.4f} | "
      f"REM7_leg_share_of_absdiff={lg(w7r[3])/abs(wd4):.2%} REM5_leg_offset_share={lg(w5r[3])/abs(wd4):.2%} "
      f"net_gap_pp={net(w5r[3])-net(w7r[3]):+.4%} gross_gap_pp={w5r[3]['gross']-w7r[3]['gross']:+.4%} "
      f"log_ratio_REM5_over_REM7={lg(w5r[3])/lg(w7r[3]):.4f} share_of_win_paired_abs={abs(wd4)/abs(sum(pair_win)):.2%} "
      f"share_of_win_diff_abs={abs(wd4)/abs(dwin):.2%} share_of_total_resid_diff={wd4/dtot:+.2%}")
print("\n== 5190 名次4亏配对逐笔log构成(REM5-REM7, 0.5%) ==")
leg5190('loss',rl5[3],4); leg5190('loss',rl7[3],4)
ld4=pair_loss[3]
print(f" LOSSR4 log_diff={ld4:+.4f} = REM5_log {lg(rl5[3]):+.4f} - REM7_log {lg(rl7[3]):+.4f} | "
      f"REM7_leg_share_of_diff={abs(lg(rl7[3]))/ld4:.2%} REM5_leg_offset_share={abs(lg(rl5[3]))/ld4:.2%} "
      f"net_gap_pp={net(rl5[3])-net(rl7[3]):+.4%} gross_gap_pp={rl5[3]['gross']-rl7[3]['gross']:+.4%} "
      f"abslog_ratio_REM7_over_REM5={abs(lg(rl7[3]))/abs(lg(rl5[3])):.4f} share_of_loss_paired={ld4/sum(pair_loss):.2%} "
      f"share_of_loss_resid_diff={ld4/dloss:+.2%} share_of_total_resid_diff={ld4/dtot:+.2%}")

print("\n== 5190 名次4抵消103.76%成因分解(四腿) ==")
print(f" OFFSET5190 offset={abs(wd4)/ld4:.2%} = |win_diff| {abs(wd4):.4f} / loss_diff {ld4:.4f} | excess_abs={abs(wd4)-ld4:+.4f} rank_net={ld4+wd4:+.4f}")
print(f" OFFSETLEGS REM5_legs win_log={lg(w5r[3]):+.4f} loss_log={lg(rl5[3]):+.4f} both_near_zero_abslog_max={max(abs(lg(w5r[3])),abs(lg(rl5[3]))):.4f} | "
      f"REM7_legs win_log={lg(w7r[3]):+.4f} loss_log={lg(rl7[3]):+.4f} abslog_gap_REM7_win_minus_loss={abs(lg(w7r[3]))-abs(lg(rl7[3])):+.4f} | "
      f"REM5_abslog_gap_loss_minus_win={abs(lg(rl5[3]))-abs(lg(w5r[3])):+.4f} check_excess={(abs(lg(w7r[3]))-abs(lg(rl7[3])))+(abs(lg(rl5[3]))-abs(lg(w5r[3]))):+.4f}")
# 与名次1-3均值对照的描述性替换(会计恒等拆分, 非阈值扫描/非新规则): 分子/分母各换成余3名次均值
w13=sum(pair_win[:3])/3; l13=sum(pair_loss[:3])/3
print(f" OFFSETVS13 win_rank1_3_mean={w13:+.4f} loss_rank1_3_mean={l13:+.4f} offset_rank1_3_mean_ratio={abs(w13)/l13:.2%} "
      f"win_rank4_abs_excess_over_mean={abs(wd4)-abs(w13):+.4f} ({abs(wd4)/abs(w13):.4f}x) "
      f"loss_rank4_shortfall_vs_mean={ld4-l13:+.4f} ({ld4/l13:.4f}x)")
print(f" OFFSETSWAP descriptive_only: win4_replaced_by_rank1_3_mean offset={abs(w13)/ld4:.2%} | "
      f"loss4_replaced_by_rank1_3_mean offset={abs(wd4)/l13:.2%} | both_replaced offset={abs(w13)/l13:.2%} | actual={abs(wd4)/ld4:.2%}")
# 名次3->4台阶: 两边腿的落差差
print(f" STEP34 win REM5_log rank3={lg(w5r[2]):+.4f}->rank4={lg(w5r[3]):+.4f} step={lg(w5r[3])-lg(w5r[2]):+.4f} | "
      f"REM7_log rank3={lg(w7r[2]):+.4f}->rank4={lg(w7r[3]):+.4f} step={lg(w7r[3])-lg(w7r[2]):+.4f} | "
      f"win_diff rank3={pair_win[2]:+.4f}->rank4={wd4:+.4f} change={wd4-pair_win[2]:+.4f}")
print(f" STEP34 loss REM5_log rank3={lg(rl5[2]):+.4f}->rank4={lg(rl5[3]):+.4f} step={lg(rl5[3])-lg(rl5[2]):+.4f} | "
      f"REM7_log rank3={lg(rl7[2]):+.4f}->rank4={lg(rl7[3]):+.4f} step={lg(rl7[3])-lg(rl7[2]):+.4f} | "
      f"loss_diff rank3={pair_loss[2]:+.4f}->rank4={ld4:+.4f} change={ld4-pair_loss[2]:+.4f}")
print(f" OFFSETSTEP offset rank1={abs(pair_win[0])/pair_loss[0]:.2%} rank2={abs(pair_win[1])/pair_loss[1]:.2%} "
      f"rank3={abs(pair_win[2])/pair_loss[2]:.2%} rank4={abs(wd4)/ld4:.2%} rank4_minus_rank3_pp={abs(wd4)/ld4-abs(pair_win[2])/pair_loss[2]:+.2%}")

print("\n== 5190 四名次四腿并列(胜/亏 x REM5/REM7, 0.5%) ==")
cum_net5190=0.0
for k in range(4):
    nd=pair_loss[k]+pair_win[k]; cum_net5190+=nd
    print(f" RANK5190 rank={k+1}/4 win REM5 {w5r[k]['code']} net={net(w5r[k]):+.4%} log={lg(w5r[k]):+.4f} vs REM7 {w7r[k]['code']} net={net(w7r[k]):+.4%} log={lg(w7r[k]):+.4f} diff={pair_win[k]:+.4f} | "
          f"loss REM5 {rl5[k]['code']} net={net(rl5[k]):+.4%} log={lg(rl5[k]):+.4f} vs REM7 {rl7[k]['code']} net={net(rl7[k]):+.4%} log={lg(rl7[k]):+.4f} diff={pair_loss[k]:+.4f} | "
          f"offset={abs(pair_win[k])/pair_loss[k]:.2%} rank_net={nd:+.4f} cum_rank_net={cum_net5190:+.4f} "
          f"win_share_paired_abs={abs(pair_win[k])/abs(sum(pair_win)):.2%} loss_share_paired={pair_loss[k]/sum(pair_loss):.2%}")
print(f" RANK13SUM win_rank1_3={sum(pair_win[:3]):+.4f} loss_rank1_3={sum(pair_loss[:3]):+.4f} net_rank1_3={sum(pair_loss[:3])+sum(pair_win[:3]):+.4f} "
      f"offset_rank1_3={abs(sum(pair_win[:3]))/sum(pair_loss[:3]):.2%} | win_rank4={wd4:+.4f} loss_rank4={ld4:+.4f} net_rank4={ld4+wd4:+.4f} offset_rank4={abs(wd4)/ld4:.2%} | "
      f"paired_net={sum(pair_loss)+sum(pair_win):+.4f} rank4_net_share_of_paired_net={(ld4+wd4)/(sum(pair_loss)+sum(pair_win)):+.2%}")
print(f" RANKEXTREME win_absdiff max_rank={pair_win.index(min(pair_win))+1} ({min(pair_win):+.4f}) min_rank={pair_win.index(max(pair_win))+1} ({max(pair_win):+.4f}) | "
      f"loss_diff max_rank={pair_loss.index(max(pair_loss))+1} ({max(pair_loss):+.4f}) min_rank={pair_loss.index(min(pair_loss))+1} ({min(pair_loss):+.4f}) | "
      f"offset max_rank=4 ({abs(wd4)/ld4:.2%}) min_rank={min(range(4),key=lambda k:abs(pair_win[k])/pair_loss[k])+1} ({min(abs(pair_win[k])/pair_loss[k] for k in range(4)):.2%})")
# 名次4四腿在本侧排序中的位置/与本侧均值
for tag,arr,p in [('win_REM5',w5r,w5r[3]),('win_REM7',w7r,w7r[3]),('loss_REM5',rl5,rl5[3]),('loss_REM7',rl7,rl7[3])]:
    vals=[lg(x) for x in arr]
    print(f" LEGPOS5190 {tag} code={p['code']} log={lg(p):+.4f} side_n={len(arr)} side_mean_log={sum(vals)/len(vals):+.4f} "
          f"side_median_log={statistics.median(vals):+.4f} dev_from_side_mean={lg(p)-sum(vals)/len(vals):+.4f} "
          f"abslog_share_of_side={abs(lg(p))/sum(abs(v) for v in vals):.2%}")

print("\n== 5190 名次4两对固定配对成本三档(不重配对/不重判胜亏, 描述性) ==")
for tc in (0.0025,0.005,0.01):
    wd=lg(w5r[3],tc)-lg(w7r[3],tc); ld=lg(rl5[3],tc)-lg(rl7[3],tc)
    print(f" COSTR4 tc={tc:.2%} win REM5 {w5r[3]['code']} net={net(w5r[3],tc):+.4%} log={lg(w5r[3],tc):+.4f} vs REM7 {w7r[3]['code']} net={net(w7r[3],tc):+.4%} log={lg(w7r[3],tc):+.4f} diff={wd:+.4f} | "
          f"loss REM5 {rl5[3]['code']} net={net(rl5[3],tc):+.4%} log={lg(rl5[3],tc):+.4f} vs REM7 {rl7[3]['code']} net={net(rl7[3],tc):+.4%} log={lg(rl7[3],tc):+.4f} diff={ld:+.4f} | "
          f"offset={abs(wd)/ld:.2%} rank_net={ld+wd:+.4f}")

print("NOTE 最差2笔/剔除均事后选定, 含选择偏差; 剔除为会计反事实非路径重算; 定义不对称沿5165(余集剔最好1 vs 剔最差4, 再剔>=+5%尾槽7剔1笔/槽5剔4笔)")
print("NOTE 名次配对为事后会计分解, 配对笔不同票/不同时点(槽7全2023/槽5全2024), 名次4四腿亦不同票/不同时点, 不作因果或显著性推断; 均值替换为会计恒等拆分非阈值扫描; 只seed0两余集, 不立过滤")
print("formal_pass=0")
