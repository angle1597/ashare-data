#!/usr/bin/env python3
"""5380 632量比<1组taken=0五笔构成审计(续5375):5笔未被选中原因/净收益与GE1组0/14对照.
只审计不改冻结,formal_pass=0,新试验0,不立过滤,不报过线.
口径复用5375/5370:量比=V[en]/V[en-1];gap/intra/day/net=r_fro-0.005/dlog/contrib=taken/30*dlog;
LT1=量比<1组21笔,GE1=量比>=1组14笔,taken=30种子篮子中被选中次数.
机制审计:逐种子复刻冻结basket()(en<=free整日跳过;否则同日候选rng.integers随机抽一,free=ex),
并断言复刻交易与冻结basket逐种子一致;每笔每种子分类为picked/blocked(槽位占用)/reached_not_picked(同日未抽中).
依赖18w-work冻结脚本632(截断exec,不改原文件)+本地缓存."""
import datetime as dt
import numpy as np
from collections import defaultdict, Counter
CAP=10000.0; COSTS=[0.0025,0.005,0.01]
src=open('/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py').read()
cut=src.index('out=dict(funnel=funnel'); gg={}; exec(src[:cut],gg)
by,sk=gg['build'](5); ev=[x for v in by.values() for x in v]
basket,Cf,O,V,days=gg['basket'],gg['Cf'],gg['O'],gg['V'],gg['days']
assert len(ev)==35, len(ev)
def alt_trade(x):
    ep=Cf[x['en'],x['i']]; sh=int(CAP//(ep*100))*100
    return dict(x,f=float(sh*ep/CAP),r=float((1+x['r'])*O[x['en'],x['i']]/ep-1))
def vals(trades_list,cost):
    return np.array([float(np.prod([1+x['f']*(x['r']-cost) for x in trs])) if trs else 1.0 for trs in trades_list])
runs=[basket(by,sd) for sd in range(30)]
fro_trades=[r['trades'] for r in runs]
pair_trades=[[alt_trade(x) for x in trs] for trs in fro_trades]
fro=[vals(fro_trades,c) for c in COSTS]; pair=[vals(pair_trades,c) for c in COSTS]
assert abs(float(np.median(fro[1]))-1.5274)<5e-4 and abs(float(np.median(pair[1]))-1.2555)<5e-4,"replica fail"
print(f"[632 REPLICA] events=35 skips={sk} frozen_med@0.5%={np.median(fro[1]):.4f} paired_close_med@0.5%={np.median(pair[1]):.4f} "
      f"med_diff={np.median(pair[1])-np.median(fro[1]):+.4f} seeds_alt_gt_frozen={int((pair[1]>fro[1]).sum())}/30")
for tag,v in [("FROZEN open",fro),("A-PAIRED close",pair)]:
    print(f"[{tag}] terminal_med@0.25/0.5/1%="+"/".join(f"{np.median(v[ci]):.4f}" for ci in range(3))+
          f" p10@0.5%={np.percentile(v[1],10):.4f} p90@0.5%={np.percentile(v[1],90):.4f}")
def mdd_med(trades_list,epf):
    s_,e_=gg['s'],gg['e']; out=[]
    for trs in trades_list:
        eq=np.ones(e_-s_+1); cap=1.0; pos=s_
        for x in trs:
            en_,ex_,i=x['en'],x['ex'],x['i']; ep=epf(x)
            eq[pos-s_:en_-s_]=cap
            for t in range(en_,ex_): eq[t-s_]=cap*(1+x['f']*(Cf[t,i]/ep-1))
            cap*=1+x['f']*(x['r']-0.005); eq[ex_-s_]=cap; pos=ex_+1
        eq[pos-s_:]=cap; out.append(float((eq/np.maximum.accumulate(eq)-1).min()))
    return float(np.median(out))
print(f"[MDD daily med@0.5%] frozen={mdd_med(fro_trades,lambda x:O[x['en'],x['i']]):.4f} paired={mdd_med(pair_trades,lambda x:Cf[x['en'],x['i']]):.4f}")

# ---- 冻结basket逐种子复刻+分类(与原函数同逻辑:en<=free跳过整日,否则同日随机抽一) ----
def basket_instr(by,seed):
    rng=np.random.default_rng(seed); taken=[]; free=-1; log={}
    for t in sorted(by):
        en=t
        if en<=free:
            log[t]=('blocked',free); continue
        lst=by[t]; idx=int(rng.integers(len(lst))); tr=lst[idx]
        taken.append(tr); log[t]=('picked_day',idx,tr['sym'][-6:],tr['ex']); free=tr['ex']
    return taken,log
instr=[basket_instr(by,sd) for sd in range(30)]
for sd in range(30):
    assert [(x['en'],x['i']) for x in fro_trades[sd]]==[(x['en'],x['i']) for x in instr[sd][0]],f"instr replica fail seed{sd}"
assert all(len(trs)==26 for trs in fro_trades)
evdays=sorted(by); blocked_days=[t for t in evdays if all(instr[sd][1][t][0]=='blocked' for sd in range(30))]
assert [days[t] for t in blocked_days]==['2022-04-27','2024-02-08','2025-04-10','2026-11-24'],[days[t] for t in blocked_days]
print(f"[MECHANISM] event_days={len(evdays)} blocked_days_all30seeds={len(blocked_days)}({','.join(days[t] for t in blocked_days)}) "
      f"picked_days_per_seed=26 trades_per_seed=26(all seeds) multi_candidate_days="
      f"{','.join(days[t]+':'+str(len(by[t])) for t in evdays if len(by[t])>1)}")
print("[MECHANISM-CODE] basket(by,seed): for t in sorted(by): if en<=free: continue; tr=lst[rng.integers(len(lst))]; free=tr['ex']  "
      "# selection reads only en/ex/same-day list length; vol_ratio/gap/intra/net are not inputs")

key=lambda x:(x['en'],x['i']); taken=defaultdict(int)
for trs in fro_trades:
    for x in trs: taken[key(x)]+=1
rows=[]
for x in sorted(ev,key=lambda z:(z['en'],z['i'])):
    en,i=x['en'],x['i']; a=alt_trade(x)
    dlog=np.log(1+a['f']*(a['r']-0.005))-np.log(1+x['f']*(x['r']-0.005))
    rows.append(dict(date=x['date'],sym=x['sym'],code=x['sym'][-6:],yr=x['yr'],en=en,ex=x['ex'],exdate=days[x['ex']],i=i,
                     gap=float(O[en,i]/Cf[en-1,i]-1),intra=float(Cf[en,i]/O[en,i]-1),vol_ratio=float(V[en,i]/V[en-1,i]),
                     r_fro=x['r'],net=x['r']-0.005,taken=taken[key(x)],
                     dlog=float(dlog),contrib=taken[key(x)]/30*float(dlog)+0.0,
                     same_day_n=len(by[en])))
    rows[-1]['day']=(1+rows[-1]['gap'])*(1+rows[-1]['intra'])-1
assert all(r['ex']-r['en']==4 for r in rows),"hold window not uniformly en..en+4"
lt=[r for r in rows if r['vol_ratio']<1]; ge=[r for r in rows if r['vol_ratio']>=1]
assert len(lt)==21 and len(ge)==14,(len(lt),len(ge))
zero=[r for r in lt if r['taken']==0]; ltnz=[r for r in lt if r['taken']>0]
assert [(r['code'],r['date']) for r in zero]==[('603990','2022-04-27'),('002627','2024-02-08'),('002829','2024-02-08'),
                                               ('600487','2025-04-10'),('002941','2026-11-24')]
assert all(r['taken']>0 for r in ge) and len(ge)==14
# 5375复现:taken加权net差反号
def wmean(sub,f):
    w=np.array([r['taken'] for r in sub],float); a=np.array([r[f] for r in sub]); return float((w*a).sum()/w.sum())
assert abs((wmean(lt,'net')-wmean(ge,'net'))-(-0.011903))<2e-6
assert abs(np.mean([r['net'] for r in zero])-0.104533)<2e-6
print(f"[5375 REPRODUCED] LT1 n=21 taken0=5 GE1 n=14 taken0=0 LT1_taken_mean={np.mean([r['taken'] for r in lt]):.4f} "
      f"GE1_taken_mean={np.mean([r['taken'] for r in ge]):.4f} taken_weighted_net LT1={wmean(lt,'net'):+.6f} GE1={wmean(ge,'net'):+.6f} "
      f"diff={wmean(lt,'net')-wmean(ge,'net'):+.6f} (event-equal diff={np.mean([r['net'] for r in lt])-np.mean([r['net'] for r in ge]):+.6f})")

# ---- 每笔每种子分类 + 阻断者 + 密度/时点 ----
for r in rows:
    cls=Counter(); blockers=Counter(); pickers=Counter(); bnet=[]; off=[]; rem=[]
    for sd in range(30):
        log=instr[sd][1][r['en']]
        if log[0]=='blocked':
            cls['blocked']+=1
            bt=[x for x in instr[sd][0] if x['en']<r['en'] and x['ex']>=r['en']]
            assert len(bt)==1,(r['code'],r['date'],sd,len(bt))
            bt=bt[0]; blockers[(bt['sym'][-6:],bt['date'],days[bt['ex']])]+=1
            bnet.append(bt['r']-0.005); off.append(r['en']-bt['en']); rem.append(bt['ex']-r['en'])
        elif by[r['en']][log[1]]['i']==r['i']:
            cls['picked']+=1
        else:
            cls['reached_not_picked']+=1; pickers[log[2]]+=1
    assert cls['picked']==r['taken']
    r['cls']=cls; r['blockers']=blockers; r['pickers']=pickers
    r['blocker_net_wmean']=float(np.mean(bnet)) if bnet else None
    r['offset']=off[0] if off and len(set(off))==1 else (sorted(set(off)) if off else None)
    r['remain']=rem[0] if rem and len(set(rem))==1 else (sorted(set(rem)) if rem else None)
    prev=[t for t in evdays if t<r['en']]
    r['prev_day_gap']=r['en']-prev[-1] if prev else None
    r['prior4_events']=sum(1 for z in rows if r['en']-4<=z['en']<r['en'])
    r['prior4_days']=sum(1 for t in evdays if r['en']-4<=t<r['en'])
    r['pm4_events']=sum(1 for z in rows if abs(z['en']-r['en'])<=4)-1
assert all(r['cls']['blocked']==30 and r['cls']['reached_not_picked']==0 and r['cls']['picked']==0 for r in zero)
assert all(r['cls']['blocked']==0 for r in ge) and all(r['cls']['blocked']==0 for r in ltnz)
tot_picked=sum(r['cls']['picked'] for r in rows); tot_blocked=sum(r['cls']['blocked'] for r in rows)
tot_rnp=sum(r['cls']['reached_not_picked'] for r in rows)
assert (tot_picked,tot_blocked,tot_rnp)==(780,150,120)
print(f"[EVENT-SEEDS] 35x30=1050 picked={tot_picked} blocked={tot_blocked} reached_not_picked={tot_rnp}")

# 1) 五笔逐笔
for r in zero:
    blk=";".join(f"{c}@{d}->ex{e}x{n}" for (c,d,e),n in sorted(r['blockers'].items(),key=lambda kv:-kv[1]))
    print(f"[ZERO5] {r['date']} {r['code']} vol={r['vol_ratio']:.4f} gap={r['gap']:+.4f} intra={r['intra']:+.4f} day={r['day']:+.4f} "
          f"net={r['net']:+.4f} dlog={r['dlog']:+.6f} taken={r['taken']}/30 contrib={r['contrib']:+.6f} ex_if_held={r['exdate']} "
          f"same_day_n={r['same_day_n']} prev_day_gap_td={r['prev_day_gap']} prior4_events={r['prior4_events']} "
          f"blocked_seeds={r['cls']['blocked']}/30 reached_not_picked={r['cls']['reached_not_picked']}/30 "
          f"blocker={blk} entry_offset_td={r['offset']} free_minus_en_td={r['remain']} "
          f"blocker_net_seedw={r['blocker_net_wmean']:+.4f} net_minus_blocker={r['net']-r['blocker_net_wmean']:+.4f}")
# 2) 组对照:种子分类/收益/密度
for tag,sub in [('LT1_ZERO5',zero),('LT1_TAKEN16',ltnz),('GE1_14',ge),('LT1_21',lt)]:
    print(f"[SEEDCLASS {tag}] n={len(sub)} picked={sum(r['cls']['picked'] for r in sub)}/{30*len(sub)} "
          f"blocked={sum(r['cls']['blocked'] for r in sub)}/{30*len(sub)} reached_not_picked={sum(r['cls']['reached_not_picked'] for r in sub)}/{30*len(sub)} "
          f"taken30={sum(r['taken']==30 for r in sub)} partial={sum(0<r['taken']<30 for r in sub)} zero={sum(r['taken']==0 for r in sub)} "
          f"taken_mean={np.mean([r['taken'] for r in sub]):.4f} taken_sum={sum(r['taken'] for r in sub)}")
    for f in ['vol_ratio','gap','intra','net','dlog','contrib']:
        a=np.array([r[f] for r in sub])
        print(f"  [GROUP {tag} {f}] mean={a.mean():+.6f} med={np.median(a):+.6f} min={a.min():+.6f} max={a.max():+.6f} sum={a.sum():+.6f} pos={int((a>0).sum())}/{len(sub)} neg={int((a<0).sum())}/{len(sub)}")
    gaps=[r['prev_day_gap'] for r in sub if r['prev_day_gap'] is not None]
    print(f"  [DENSITY {tag}] prev_day_gap_td n={len(gaps)} sorted={sorted(gaps)} mean={np.mean(gaps):.4f} med={np.median(gaps):.4f} "
          f"le4={sum(g<=4 for g in gaps)}/{len(gaps)} eq5={sum(g==5 for g in gaps)} "
          f"prior4_events_mean={np.mean([r['prior4_events'] for r in sub]):.4f} pm4_events_mean={np.mean([r['pm4_events'] for r in sub]):.4f} "
          f"same_day_n_mean={np.mean([r['same_day_n'] for r in sub]):.4f}")
# 3) GE1逐笔(对照:0笔被阻断;partial皆同日随机未抽中)
for r in ge:
    print(f"[GE1] {r['date']} {r['code']} vol={r['vol_ratio']:.4f} gap={r['gap']:+.4f} intra={r['intra']:+.4f} net={r['net']:+.4f} "
          f"dlog={r['dlog']:+.6f} taken={r['taken']}/30 contrib={r['contrib']:+.6f} same_day_n={r['same_day_n']} "
          f"prev_day_gap_td={r['prev_day_gap']} blocked={r['cls']['blocked']}/30 reached_not_picked={r['cls']['reached_not_picked']}/30")
# 4) 边界例:prev_day_gap<=4却未被阻断(前一事件日自身被阻断,槽位已空)
for r in rows:
    if r['prev_day_gap'] is not None and r['prev_day_gap']<=4 and r['cls']['blocked']==0:
        print(f"[BOUNDARY] {r['date']} {r['code']} prev_day_gap_td={r['prev_day_gap']} taken={r['taken']}/30 blocked=0/30 "
              f"(prev event day {days[r['en']-r['prev_day_gap']]} was itself a blocked day; slot already free)")
# 5) 净收益构成份额(诊断)
print(f"[NET-SHARE] zero5_net_sum={sum(r['net'] for r in zero):+.6f} LT1_net_sum={sum(r['net'] for r in lt):+.6f} "
      f"share={sum(r['net'] for r in zero)/sum(r['net'] for r in lt):.4f} ltnz16_net_sum={sum(r['net'] for r in ltnz):+.6f} "
      f"GE1_net_sum={sum(r['net'] for r in ge):+.6f} zero5_dlog_sum={sum(r['dlog'] for r in zero):+.6f} "
      f"zero5_blocker_net_eventmean={np.mean([r['blocker_net_wmean'] for r in zero]):+.6f} "
      f"zero5_net_minus_blocker_mean={np.mean([r['net']-r['blocker_net_wmean'] for r in zero]):+.6f}")
print(f"[EX-ZERO5-DIAG] LT1_taken16 net_mean={np.mean([r['net'] for r in ltnz]):+.6f} vs GE1 {np.mean([r['net'] for r in ge]):+.6f} "
      f"diff={np.mean([r['net'] for r in ltnz])-np.mean([r['net'] for r in ge]):+.6f} (diagnostic only, not a rule)")
# P2表所需:段/年/周t(沿5375)
for y in range(2021,2027):
    vf=vals([[x for x in trs if x['yr']==y] for trs in fro_trades],0.005)
    vp=vals([[x for x in trs if x['yr']==y] for trs in pair_trades],0.005)
    print(f"[YEAR {y}] events={sum(r['yr']==y for r in rows)} frozen_med@0.5%={np.median(vf):.4f} paired_med@0.5%={np.median(vp):.4f}")
for tag,m in [("2021-23",lambda y:y<=2023),("2024-26",lambda y:y>=2024)]:
    vf=vals([[x for x in trs if m(x['yr'])] for trs in fro_trades],0.005)
    vp=vals([[x for x in trs if m(x['yr'])] for trs in pair_trades],0.005)
    print(f"[SEG {tag}] events={sum(m(r['yr']) for r in rows)} frozen_med@0.5%={np.median(vf):.4f} paired_med@0.5%={np.median(vp):.4f}")
def weekly_t(evs):
    wk=defaultdict(list)
    for x in evs: wk[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x['r']-0.005)
    w=np.array([np.mean(wk[k]) for k in sorted(wk)])
    return len(w), float(w.mean()/(w.std(ddof=1)/np.sqrt(len(w))))
for tag,evs in [("FROZEN",ev),("A-PAIRED",[alt_trade(x) for x in ev])]:
    nw,t=weekly_t(evs); rs=np.array([x['r']-0.005 for x in evs])
    print(f"[EVENT {tag}] n=35 net_mean@0.5%={rs.mean():+.6f} event_weeks={nw} weekly_t={t:+.4f}")
print(f"[RANGE] events {min(r['date'] for r in rows)}..{max(r['date'] for r in rows)}")
print("formal_pass=0 (632 LT1 taken=0 five-trade composition audit only; frozen unchanged, no filter, paper HOLD 0/30)")
print("DONE 5380")
