#!/usr/bin/env python3
"""5311 奇半②后段裕度逐年构成审计(续5306):奇半去600641后2024-26段因子1.0412(裕度+0.0412)
逐年/逐笔来源与偶半2024-26段1.1462对照. 只审计不改冻结、不立过滤、不扫阈值、formal_pass=0.
以下5306/5301口径代码原样复用(548冻结build/basket、奇偶分半、去600641),5311新增段在文件末尾.
--- 原5306说明 --- 548奇半去600641后裕度构成审计(续5301):奇半其余四线(②两段③p10④增量⑤重抽p10)
距门槛裕度(绝对/相对/log)与奇半基线、偶半基线/去后对照,含成本三档裕度类比. 只审计.
不改冻结、不立过滤、不扫阈值、不报过线 formal_pass=0(去事件审计变体非策略;两半读数
 仅为依赖度量,不构成过线判定,报告门槛分半程序不适用于审计变体).
口径复用5296/冻结18w-work/548_qturn_lowcold.py: build(5)+basket(单票序贯非重叠,种子0-29);
奇偶分半=冻结build(5,parity):事件股票代码末位奇偶过滤事件池后同种子重跑basket
 (parity=1奇/parity=0偶);随机对照沿冻结evaluate:全池control(5)种子1000-1029,
 两半共用同一对照中位(对照不按奇偶过滤,与冻结split_half一致).
变体:基线两半 vs 去600641两半(池剔除重跑:从对应半池剔除600641唯一事件,允许替补).
 600641末位1属奇半,偶半池应逐事件不变->断言偶半taken逐种子全同、全部读数逐位相同.
对账断言:全池基线中位1.9259、全池去600641中位1.6383(5296);奇偶两池事件数和=153、
 不交、并集=全池.
五线定义(548冻结evaluate逐字,@0.5%):①篮子中位>1.44;②两段(入场年2021-23/2024-26
 逐笔因子连乘、种子中位)均>1;③种子p10>1;④随机对照增量(中位-对照中位)>0.2;
 ⑤重抽p10>1(冻结boot:每种子500次有放回重抽taken因子,池化).
成本三档0.25/0.5/1%逐笔因子1+f*(r-cost). MDD=种子日曲线MDD中位.
周t=中位曲线周log收益t及对主板等权代理(5200 mret)周log差t,同5296口径.
滚动样本外未跑=未核实;纸面0/30."""
import datetime as dt
import numpy as np
from collections import defaultdict, Counter

COSTS=[0.0025,0.005,0.01]
def mdd(c): c=np.asarray(c,float); return float((c/np.maximum.accumulate(c)-1).min())
def tstat(x): x=np.asarray(x,float); return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
def q(v): v=np.asarray(v,float); return np.median(v),np.percentile(v,10),np.percentile(v,90)

# ---------- 5200 panel prefix (only for EQW proxy mret / window, as 5296) ----------
src=open('/home/hatch/workspace/5200_task/run.py').read(); g={}
exec(src[:src.index('def run(')],g)
days5200,mret=g['days'],g['mret']
s=days5200.index('2021-01-04'); e=days5200.index('2026-11-30'); win=days5200[s:e+1]
print(f"FUNNEL panel={len(g['syms'])} mainboard={int(g['main'].sum())} mask_stockdays={int(g['mask'].sum())} window={win[0]}..{win[-1]} trading_days={len(win)}")

# ---------- 548 frozen ----------
s2=open('/home/hatch/workspace/18w-work/548_qturn_lowcold.py').read(); gg={}
exec(s2[:s2.index('out=dict(funnel=funnel')],gg)
days=gg['days']; assert days[s:e+1]==win
build,control,basket,Cf,O=gg['build'],gg['control'],gg['basket'],gg['Cf'],gg['O']
by5,sk5=build(5); by_odd,sk_odd=build(5,parity=1); by_even,sk_even=build(5,parity=0)
ctrl5=control(5)

def events(by): return [x for v in by.values() for x in v]
def ekey(x): return (x['i'],x['en'])
ev_full,ev_odd,ev_even=events(by5),events(by_odd),events(by_even)
target=[x for x in ev_full if x['sym'][-6:]=='600641']
print(f"[548-pool] full events={len(ev_full)} days={len(by5)} odd events={len(ev_odd)} days={len(by_odd)} even events={len(ev_even)} days={len(by_even)} "
      f"odd+even={len(ev_odd)+len(ev_even)} disjoint={not (set(map(ekey,ev_odd))&set(map(ekey,ev_even)))} "
      f"union_eq_full={set(map(ekey,ev_odd))|set(map(ekey,ev_even))==set(map(ekey,ev_full))}")
assert len(ev_odd)+len(ev_even)==len(ev_full)==153
assert not (set(map(ekey,ev_odd))&set(map(ekey,ev_even)))
assert set(map(ekey,ev_odd))|set(map(ekey,ev_even))==set(map(ekey,ev_full))
assert all(int(x['sym'][-1])%2==1 for x in ev_odd) and all(int(x['sym'][-1])%2==0 for x in ev_even)
assert len(target)==1 and int(target[0]['sym'][-1])%2==1
print(f"[548-target] 600641 last_digit={target[0]['sym'][-1]} parity=odd entry={target[0]['date']} exit={days[target[0]['ex']]} "
      f"f={target[0]['f']:.4f} r={target[0]['r']:+.4f} in_odd_pool={ekey(target[0]) in set(map(ekey,ev_odd))} in_even_pool={ekey(target[0]) in set(map(ekey,ev_even))} "
      f"same_day_candidates_full={len(by5[target[0]['en']])} same_day_candidates_odd={len(by_odd[target[0]['en']])}")

def minus(by):
    out={t:[x for x in lst if x['sym'][-6:]!='600641'] for t,lst in by.items()}
    return {t:lst for t,lst in out.items() if lst}
by_full_m,by_odd_m,by_even_m=minus(by5),minus(by_odd),minus(by_even)
print(f"[548-minus-pool] full events={len(events(by_full_m))} days={len(by_full_m)} odd events={len(events(by_odd_m))} days={len(by_odd_m)} "
      f"even events={len(events(by_even_m))} days={len(by_even_m)} even_pool_unchanged={events(by_even_m)==ev_even and by_even_m==by_even}")
assert len(events(by_full_m))==152 and len(events(by_odd_m))==len(ev_odd)-1
assert by_even_m==by_even  # 600641 odd -> even pool identical, event by event

def curves548(seed_trades):
    curves=np.ones((30,3,e-s+1))
    for si,trades in enumerate(seed_trades):
        for ci,cost in enumerate(COSTS):
            eq=curves[si,ci]; cap=1.0; pos=s
            for x in trades:
                en,ex,i=x['en'],x['ex'],x['i']; eq[pos-s:en-s]=cap
                for t in range(en,ex): eq[t-s]=cap*(1+x['f']*(Cf[t,i]/O[en,i]-1))
                cap*=1+x['f']*(x['r']-cost); eq[ex-s]=cap; pos=ex+1
            eq[pos-s:]=cap
    return curves

def weekly(curve_med):
    lr=np.diff(np.log(curve_med)); wk=defaultdict(float); wkm=defaultdict(float)
    for t,d in enumerate(win[1:]):
        k=dt.date.fromisoformat(d).isocalendar()[:2]; wk[k]+=lr[t]; wkm[k]+=np.log1p(mret[s+1+t])
    keys=sorted(wk); a=np.array([wk[k] for k in keys]); b=np.array([wkm[k] for k in keys])
    return len(keys),tstat(a),tstat(a-b),float(np.exp(b.sum()))

def seg_year_548(seed_trades):
    out={}
    for lab,fn in [('2021-23',lambda y:y<=2023),('2024-26',lambda y:y>=2024)]+[(str(y),lambda yy,y=y:yy==y) for y in range(2021,2027)]:
        vals=[float(np.prod([1+x['f']*(x['r']-0.005) for x in tr if fn(x['yr'])])) if any(fn(x['yr']) for x in tr) else 1.0 for tr in seed_trades]
        out[lab]=float(np.median(vals))
    return out

ctrl_runs=[basket(ctrl5,1000+sd) for sd in range(30)]
ctrl_med=float(np.median([r['terminal'] for r in ctrl_runs]))
print(f"[548-control] taken_med={np.median([len(r['trades']) for r in ctrl_runs]):.0f} term_med@0.5%={ctrl_med:.4f} (full-pool control, shared by both halves, frozen evaluate)")

def report548(label,seed_trades):
    curves=curves548(seed_trades); fin=curves[:,:,-1]; pooled=[x for tr in seed_trades for x in tr]
    print(f"[{label}] pooled_taken={len(pooled)} per_seed_med={np.median([len(t) for t in seed_trades]):.0f} "
          f"per_seed_min={min(len(t) for t in seed_trades)} per_seed_max={max(len(t) for t in seed_trades)} uniq_events={len(set(map(ekey,pooled)))}")
    for ci,c in enumerate(COSTS):
        med,p10,p90=q(fin[:,ci]); print(f"[{label} cost{c*100:.2f}%] term_med={med:.4f} p10={p10:.4f} p90={p90:.4f} "
          f"mdd_seed_med={np.median([mdd(curves[si,ci]) for si in range(30)]):.4f}")
    sy=seg_year_548(seed_trades)
    fseg=gg['seg']([dict(trades=tr) for tr in seed_trades])
    print(f"[{label} seg@0.5%] 2021-23={sy['2021-23']:.4f} 2024-26={sy['2024-26']:.4f} frozen_seg_check={fseg}")
    print(f"[{label} year@0.5%] "+" ".join(f"{y}={sy[str(y)]:.4f}" for y in range(2021,2027))
          +" taken_pooled_by_year="+" ".join(f"{y}:{sum(1 for x in pooled if x['yr']==y)}" for y in range(2021,2027)))
    medcurve=np.median(curves[:,1,:],axis=0); nw,tw,tdiff,eqw_term=weekly(medcurve)
    print(f"[{label} weekly@0.5%] n_wk={nw} t_own={tw:+.4f} t_excess_vs_EQWproxy={tdiff:+.4f} EQWproxy_term={eqw_term:.4f} medcurve_term={medcurve[-1]:.4f}")
    med,p10,p90=q(fin[:,1]); bs=gg['boot']([dict(trades=tr) for tr in seed_trades]); inc=med-ctrl_med
    lines=dict(median_gt_144=bool(med>1.44),segments_gt_1=bool(sy['2021-23']>1 and sy['2024-26']>1),
               p10_gt_1=bool(p10>1),inc_gt_02=bool(inc>0.2),boot_gt_1=bool(bs['p10']>1))
    print(f"[{label} FIVE-LINE@0.5%] median={med:.4f}(>1.44:{lines['median_gt_144']}) seg={sy['2021-23']:.4f}/{sy['2024-26']:.4f}(both>1:{lines['segments_gt_1']}) "
          f"p10={p10:.4f}(>1:{lines['p10_gt_1']}) ctrl_med={ctrl_med:.4f} inc={inc:+.4f}(>0.2:{lines['inc_gt_02']}) "
          f"boot_p10={bs['p10']:.4f} boot_med={bs['median']:.4f} boot_frac_lt1={bs['frac_lt_1']:.4f}(>1:{lines['boot_gt_1']}) pass_count={sum(lines.values())}/5 (reading only, formal_pass=0)")
    return dict(med=float(med),p10=float(p10),p90=float(p90),sy=sy,tw=tw,tdiff=tdiff,lines=lines,boot=bs,inc=float(inc),
                mdd=float(np.median([mdd(curves[si,1]) for si in range(30)])),
                costs=[float(np.median(fin[:,ci])) for ci in range(3)])

def substitutes(base_tr,minus_tr):
    subs=Counter()
    for b,m in zip(base_tr,minus_tr):
        bset=set(map(ekey,b))
        for x in m:
            if ekey(x) not in bset: subs[(x['sym'][-6:],x['date'],round(x['r'],4))]+=1
    return subs

# full-pool reconciliation vs 5296
full_tr=[basket(by5,sd)['trades'] for sd in range(30)]
full_m_tr=[basket(by_full_m,sd)['trades'] for sd in range(30)]
r_full=report548('548-full-base',full_tr); assert abs(r_full['med']-1.9259)<5e-4, r_full['med']
r_full_m=report548('548-full-minus600641',full_m_tr); assert abs(r_full_m['med']-1.6383)<5e-4, r_full_m['med']
print(f"[RECONCILE-5296] full base med={r_full['med']:.4f} (5296:1.9259) full minus med={r_full_m['med']:.4f} (5296:1.6383)")

# parity halves: baseline and minus
odd_tr=[basket(by_odd,sd)['trades'] for sd in range(30)]
even_tr=[basket(by_even,sd)['trades'] for sd in range(30)]
odd_m_tr=[basket(by_odd_m,sd)['trades'] for sd in range(30)]
even_m_tr=[basket(by_even_m,sd)['trades'] for sd in range(30)]
for lab,tr in [('full',full_tr),('odd',odd_tr),('even',even_tr)]:
    print(f"[548-target-taken-{lab}] seeds_taken={sum(1 for t in tr if any(x['sym'][-6:]=='600641' for x in t))}/30 "
          f"pooled={sum(1 for t in tr for x in t if x['sym'][-6:]=='600641')}")
r_odd=report548('548-odd-base',odd_tr)
r_even=report548('548-even-base',even_tr)
r_odd_m=report548('548-odd-minus600641',odd_m_tr)
r_even_m=report548('548-even-minus600641',even_m_tr)

for lab,base_tr,minus_tr in [('full',full_tr,full_m_tr),('odd',odd_tr,odd_m_tr),('even',even_tr,even_m_tr)]:
    subs=substitutes(base_tr,minus_tr)
    print(f"[548-{lab}-minus substitutes] uniq={len(subs)} pooled={sum(subs.values())} "
          +" ".join(f"{k[0]}@{k[1]} r={k[2]:+.4f} nseed={v}" for k,v in subs.most_common()))

# even-half invariance: pool identical -> taken identical per seed -> every reading identical
even_trades_identical=all([ekey(x) for x in a]==[ekey(x) for x in b] for a,b in zip(even_tr,even_m_tr))
print(f"[EVEN-INVARIANCE] pool_identical={by_even_m==by_even} taken_identical_per_seed={even_trades_identical} "
      f"med {r_even['med']:.4f}->{r_even_m['med']:.4f} p10 {r_even['p10']:.4f}->{r_even_m['p10']:.4f} "
      f"seg {r_even['sy']['2021-23']:.4f}/{r_even['sy']['2024-26']:.4f}->{r_even_m['sy']['2021-23']:.4f}/{r_even_m['sy']['2024-26']:.4f} "
      f"inc {r_even['inc']:+.4f}->{r_even_m['inc']:+.4f} boot_p10 {r_even['boot']['p10']:.4f}->{r_even_m['boot']['p10']:.4f}")
assert even_trades_identical
assert r_even['med']==r_even_m['med'] and r_even['p10']==r_even_m['p10'] and r_even['inc']==r_even_m['inc']
assert r_even['boot']==r_even_m['boot'] and r_even['sy']==r_even_m['sy'] and r_even['lines']==r_even_m['lines']

for lab,rb,rm in [('odd',r_odd,r_odd_m),('even',r_even,r_even_m),('full',r_full,r_full_m)]:
    print(f"[548-{lab}-DELTA@0.5%] med {rb['med']:.4f}->{rm['med']:.4f} ratio={rm['med']/rb['med']:.4f} logdiff={np.log(rm['med']/rb['med']):+.4f} "
          f"p10 {rb['p10']:.4f}->{rm['p10']:.4f} seg {rb['sy']['2021-23']:.4f}/{rb['sy']['2024-26']:.4f}->{rm['sy']['2021-23']:.4f}/{rm['sy']['2024-26']:.4f} "
          f"inc {rb['inc']:+.4f}->{rm['inc']:+.4f} boot_p10 {rb['boot']['p10']:.4f}->{rm['boot']['p10']:.4f} "
          f"pass_count {sum(rb['lines'].values())}/5->{sum(rm['lines'].values())}/5")
print("NOTE parity halves of a removal variant are dependence audits, not strategies; no filter/threshold; "
      "formal_pass=0; no pass claim regardless of half readings; rolling_OOS=UNVERIFIED(not run; paper 0/30)")

# ================= 5306 margin audit (续5301): odd-minus remaining four lines =================
# Margins vs each line's own threshold: abs=v-thr, rel=v/thr-1, logm=log(v/thr).
# Line2 binding value = min(segment 2021-23, segment 2024-26); both sub-segments also printed.
# Line4 v=increment over control, thr=0.2. Frozen lines are @0.5% only; cost-tier rows are
# margin analogues at 0.25/1% (same formulas, cost-adjusted factors/control/boot), not frozen lines.
print("\n===== 5306 MARGIN AUDIT =====")
# reconciliation assertions (tol 1e-3, vs 5301 output)
assert abs(r_odd['med']-1.6201)<1e-3 and abs(r_odd_m['med']-1.3781)<1e-3, (r_odd['med'],r_odd_m['med'])
assert abs(r_even['med']-1.9091)<1e-3 and abs(r_even_m['med']-1.9091)<1e-3
assert abs(r_full['med']-1.9259)<1e-3 and abs(r_full_m['med']-1.6383)<1e-3
print(f"[RECONCILE-5301] odd {r_odd['med']:.4f}->minus {r_odd_m['med']:.4f} (5301:1.6201->1.3781) "
      f"even {r_even['med']:.4f}->minus {r_even_m['med']:.4f} (5301:1.9091 unchanged) "
      f"full {r_full['med']:.4f}->minus {r_full_m['med']:.4f} (5301:1.9259->1.6383) tol=1e-3 PASS")

def term_cost(seed_trades,cost):
    return np.array([float(np.prod([1+x['f']*(x['r']-cost) for x in tr])) if tr else 1.0 for tr in seed_trades])
def seg_cost(seed_trades,cost):
    out={}
    for lab,fn in [('2021-23',lambda y:y<=2023),('2024-26',lambda y:y>=2024)]:
        vals=[float(np.prod([1+x['f']*(x['r']-cost) for x in tr if fn(x['yr'])])) if any(fn(x['yr']) for x in tr) else 1.0 for tr in seed_trades]
        out[lab]=float(np.median(vals))
    return out
def boot_cost(seed_trades,cost):
    # frozen boot verbatim (rng 20261214, 500 resamples/seed, pooled) with cost-adjusted factors; unrounded
    rng=np.random.default_rng(20261214); terms=[]
    for tr in seed_trades:
        if not tr: continue
        fac=np.array([1+x['f']*(x['r']-cost) for x in tr])
        idx=rng.integers(0,len(fac),size=(500,len(fac))); terms.extend(np.prod(fac[idx],axis=1).tolist())
    terms=np.array(terms)
    return dict(p10=float(np.percentile(terms,10)),median=float(np.median(terms)),frac_lt_1=float(np.mean(terms<1)))
ctrl_tr=[r['trades'] for r in ctrl_runs]
ctrl_med_cost={c:float(np.median(term_cost(ctrl_tr,c))) for c in COSTS}
print("[5306-control-by-cost] "+" ".join(f"cost{c*100:.2f}% ctrl_med={ctrl_med_cost[c]:.4f}" for c in COSTS)
      +" (full-pool control shared by halves, frozen evaluate)")

def margin_vals(seed_trades,cost):
    terms=term_cost(seed_trades,cost); med=float(np.median(terms)); p10=float(np.percentile(terms,10))
    sg=seg_cost(seed_trades,cost); bs=boot_cost(seed_trades,cost); inc=med-ctrl_med_cost[cost]
    return dict(med=med,p10=p10,seg=sg,boot=bs,inc=inc,
                lines={'L2_seg_binding':(min(sg.values()),1.0),'L3_p10':(p10,1.0),
                       'L4_inc':(inc,0.2),'L5_boot_p10':(bs['p10'],1.0)})
def fmt_margin(v,thr):
    return f"v={v:.4f} thr={thr:.4f} abs={v-thr:+.4f} rel={v/thr-1:+.4f} logm={np.log(v/thr):+.4f} above={v>thr}"

variants=[('odd-base',odd_tr,r_odd),('odd-minus600641',odd_m_tr,r_odd_m),
          ('even-base',even_tr,r_even),('even-minus600641',even_m_tr,r_even_m)]
M={}
for lab,tr,r in variants:
    mv=margin_vals(tr,0.005); M[lab]=mv
    # cross-check unrounded recomputation against 5301 rounded readings
    assert abs(mv['med']-r['med'])<1e-9 and abs(mv['p10']-r['p10'])<1e-9
    assert abs(round(mv['seg']['2021-23'],4)-round(r['sy']['2021-23'],4))<1e-9
    assert abs(round(mv['seg']['2024-26'],4)-round(r['sy']['2024-26'],4))<1e-9
    assert abs(round(mv['boot']['p10'],4)-r['boot']['p10'])<1e-9, (lab,mv['boot'],r['boot'])
    assert abs(mv['inc']-r['inc'])<1e-9
    print(f"[MARGIN {lab} @0.50%] med={mv['med']:.4f} ctrl_med={ctrl_med_cost[0.005]:.4f}")
    print(f"[MARGIN {lab} L2-seg] 2021-23 {fmt_margin(mv['seg']['2021-23'],1.0)} | 2024-26 {fmt_margin(mv['seg']['2024-26'],1.0)} "
          f"| binding={'2021-23' if mv['seg']['2021-23']<=mv['seg']['2024-26'] else '2024-26'}")
    for ln in ['L2_seg_binding','L3_p10','L4_inc','L5_boot_p10']:
        v,thr=mv['lines'][ln]; print(f"[MARGIN {lab} {ln}] {fmt_margin(v,thr)}")
    print(f"[MARGIN {lab} L5-extra] boot_med={mv['boot']['median']:.4f} boot_frac_lt1={mv['boot']['frac_lt_1']:.4f}")

# narrowing: odd base -> odd minus; even base -> even minus (must be zero); odd-minus vs even
for ln in ['L2_seg_binding','L3_p10','L4_inc','L5_boot_p10']:
    vb,tb=M['odd-base']['lines'][ln]; vm,_=M['odd-minus600641']['lines'][ln]
    ve,_=M['even-base']['lines'][ln]; vem,_=M['even-minus600641']['lines'][ln]
    assert ve==vem
    print(f"[NARROW {ln}] odd abs_margin {vb-tb:+.4f}->{vm-tb:+.4f} retained={(vm-tb)/(vb-tb):.4f} "
          f"rel {vb/tb-1:+.4f}->{vm/tb-1:+.4f} logm {np.log(vb/tb):+.4f}->{np.log(vm/tb):+.4f} dlogm={np.log(vm/vb):+.4f} "
          f"| even abs_margin {ve-tb:+.4f}->{vem-tb:+.4f} dlogm={np.log(vem/ve):+.4f} "
          f"| odd-minus_vs_even logm_diff={np.log(vm/tb)-np.log(ve/tb):+.4f} abs_diff={(vm-tb)-(ve-tb):+.4f}")

for lab in ['odd-base','odd-minus600641','even-base','even-minus600641']:
    ranked=sorted(M[lab]['lines'].items(),key=lambda kv:np.log(kv[1][0]/kv[1][1]))
    print(f"[THINNEST {lab}] by_logm ascending: "+" < ".join(f"{ln}(logm={np.log(v/t):+.4f},rel={v/t-1:+.4f})" for ln,(v,t) in ranked))

# cost-tier margin analogues (frozen lines remain @0.5% only)
for lab,tr,r in variants:
    for c in COSTS:
        mv=margin_vals(tr,c)
        cells=[]
        for ln in ['L2_seg_binding','L3_p10','L4_inc','L5_boot_p10']:
            v,thr=mv['lines'][ln]
            cells.append(f"{ln}:v={v:.4f},abs={v-thr:+.4f},rel={v/thr-1:+.4f},logm={np.log(v/thr):+.4f},above={v>thr}")
        print(f"[COST-MARGIN {lab} cost{c*100:.2f}%] med={mv['med']:.4f} ctrl_med={ctrl_med_cost[c]:.4f} "
              f"seg={mv['seg']['2021-23']:.4f}/{mv['seg']['2024-26']:.4f} boot_frac_lt1={mv['boot']['frac_lt_1']:.4f} | "+" | ".join(cells))
print("NOTE 5306 audits margins of the four non-median lines only; cost-tier rows are analogues, "
      "frozen five lines are @0.5%; no freeze change/filter/threshold scan; formal_pass=0; rolling_OOS=UNVERIFIED")

# ================= 5311 segment-margin composition audit (续5306) =================
# Frozen segment factor = median over 30 seeds of prod(1+f*(r-0.005)) over taken trades
# with entry year in segment. Exact additive decomposition uses seed-mean log:
# contrib(event) = (nseed/30)*log(fac); sum over unique taken events = mean_seed log(seg factor).
# Shares are vs that mean-log total (net) and vs gross positive contrib; median-log margin
# log(1.0412)=+0.0403 differs from mean-log and is printed alongside, not decomposed.
# Head-removal sensitivity, two labelled variants, audit only (no rule change):
#  (A) taken-deletion: drop event from every seed's taken list, no substitute;
#  (B) pool-removal: drop event(s) from the half pool and rerun basket seeds 0-29 (substitutes allowed).
print("\n===== 5311 SEGMENT 2024-26 COMPOSITION AUDIT =====")
def seg_vals(seed_trades,yr_lo=2024,remove=frozenset()):
    vals=[]
    for tr in seed_trades:
        fac=[1+x['f']*(x['r']-0.005) for x in tr if x['yr']>=yr_lo and ekey(x) not in remove]
        vals.append(float(np.prod(fac)) if fac else 1.0)
    return np.array(vals)
def year_vals(seed_trades,y):
    vals=[]
    for tr in seed_trades:
        fac=[1+x['f']*(x['r']-0.005) for x in tr if x['yr']==y]
        vals.append(float(np.prod(fac)) if fac else 1.0)
    return np.array(vals)

# reconciliation assertions vs 5306 (tol 1e-3)
odd_m_seg=float(np.median(seg_vals(odd_m_tr))); even_seg=float(np.median(seg_vals(even_tr)))
assert abs(odd_m_seg-1.0412)<1e-3, odd_m_seg
assert abs(even_seg-1.1462)<1e-3, even_seg
exp_year={'odd-minus600641':{2024:1.0272,2025:1.0037,2026:1.0098},
          'even-base(=minus)':{2024:1.0476,2025:1.0788,2026:1.0142}}
for lab,tr in [('odd-minus600641',odd_m_tr),('even-base(=minus)',even_tr)]:
    for y in (2024,2025,2026):
        med=float(np.median(year_vals(tr,y)))
        assert abs(med-exp_year[lab][y])<1e-3,(lab,y,med)
print(f"[RECONCILE-5306] odd-minus seg2024-26={odd_m_seg:.4f} (5306:1.0412) even seg2024-26={even_seg:.4f} (5306:1.1462) "
      f"yearly odd-minus 2024/25/26="+" ".join(f"{np.median(year_vals(odd_m_tr,y)):.4f}" for y in (2024,2025,2026))
      +" (5306:1.0272/1.0037/1.0098) even="+" ".join(f"{np.median(year_vals(even_tr,y)):.4f}" for y in (2024,2025,2026))
      +" (5306:1.0476/1.0788/1.0142) tol=1e-3 PASS")

def seg_audit(label,seed_trades,pool):
    sv=seg_vals(seed_trades); med=float(np.median(sv)); meanlog=float(np.log(sv).mean())
    print(f"[SEG {label}] seg_factor_median={med:.4f} margin_abs={med-1:+.4f} log_median={np.log(med):+.4f} "
          f"meanlog={meanlog:+.4f} exp_meanlog={np.exp(meanlog):.4f} seed_min={sv.min():.4f} seed_p10={np.percentile(sv,10):.4f} "
          f"seed_p90={np.percentile(sv,90):.4f} seed_max={sv.max():.4f} frac_seeds_le1={float(np.mean(sv<=1)):.4f} "
          f"trades_per_seed_seg={sorted({sum(1 for x in tr if x['yr']>=2024) for tr in seed_trades})}")
    # yearly composition
    ylog={}
    for y in (2024,2025,2026):
        yv=year_vals(seed_trades,y); ymed=float(np.median(yv)); ylog[y]=float(np.log(yv).mean())
        pooled=sum(1 for tr in seed_trades for x in tr if x['yr']==y)
        uniq=len({ekey(x) for tr in seed_trades for x in tr if x['yr']==y})
        print(f"[SEG-YEAR {label} {y}] year_factor_median={ymed:.4f} log_median={np.log(ymed):+.4f} "
              f"meanlog_contrib={ylog[y]:+.4f} share_of_seg_meanlog={ylog[y]/meanlog:+.4f} "
              f"exp_meanlog={np.exp(ylog[y]):.4f} pooled_taken={pooled} uniq_events={uniq}")
    assert abs(sum(ylog.values())-meanlog)<1e-9
    prod_year_med=float(np.prod([np.median(year_vals(seed_trades,y)) for y in (2024,2025,2026)]))
    print(f"[SEG-YEAR {label} check] sum_year_meanlog={sum(ylog.values()):+.4f} seg_meanlog={meanlog:+.4f} (exact) "
          f"prod_year_medians={prod_year_med:.4f} vs seg_median={med:.4f} (medians need not multiply exactly)")
    # per-event decomposition
    cnt=Counter(); ev={}
    for tr in seed_trades:
        for x in tr:
            if x['yr']>=2024:
                cnt[ekey(x)]+=1; ev[ekey(x)]=x
    rows=[]
    for k,n in cnt.items():
        x=ev[k]; fac=1+x['f']*(x['r']-0.005)
        rows.append(dict(key=k,sym=x['sym'][-6:],date=x['date'],yr=x['yr'],r=x['r'],f=x['f'],
                         fac=fac,logfac=float(np.log(fac)),nseed=n,contrib=n/30*float(np.log(fac))))
    rows.sort(key=lambda d:-d['contrib'])
    gross_pos=sum(d['contrib'] for d in rows if d['contrib']>0)
    gross_neg=sum(d['contrib'] for d in rows if d['contrib']<0)
    assert abs(sum(d['contrib'] for d in rows)-meanlog)<1e-9
    print(f"[SEG-EVENTS {label}] uniq_taken_events_seg={len(rows)} pooled_taken_seg={sum(cnt.values())} "
          f"gross_pos_contrib={gross_pos:+.4f} gross_neg_contrib={gross_neg:+.4f} net_meanlog={meanlog:+.4f} "
          f"n_pos={sum(1 for d in rows if d['contrib']>0)} n_neg={sum(1 for d in rows if d['contrib']<0)}")
    cum=0.0
    for i,d in enumerate(rows,1):
        cum+=d['contrib']
        print(f"[SEG-EVENT {label} #{i}] {d['sym']} entry={d['date']} yr={d['yr']} r={d['r']:+.4f} f={d['f']:.4f} "
              f"fac={d['fac']:.4f} logfac={d['logfac']:+.4f} nseed={d['nseed']}/30 contrib={d['contrib']:+.4f} "
              f"share_net={d['contrib']/meanlog:+.4f} share_grosspos={d['contrib']/gross_pos:+.4f} cum_share_net={cum/meanlog:+.4f}")
    for k in (1,2,3,5):
        top=sum(d['contrib'] for d in rows[:k])
        print(f"[SEG-HEAD {label} top{k}] syms="+"+".join(d['sym'] for d in rows[:k])
              +f" contrib_sum={top:+.4f} share_net={top/meanlog:+.4f} share_grosspos={top/gross_pos:+.4f}")
    # head-removal sensitivity A: taken-deletion, no substitute
    for k in (1,2,3):
        rem=frozenset(d['key'] for d in rows[:k])
        v=float(np.median(seg_vals(seed_trades,remove=rem)))
        print(f"[SEG-REMOVE-A-taken-del {label} top{k}] removed="+"+".join(d['sym'] for d in rows[:k])
              +f" seg_factor_median={v:.4f} margin_abs={v-1:+.4f} below1={v<1}")
    # head-removal sensitivity B: pool-removal rerun, substitutes allowed
    for k in (1,2,3):
        rem={d['key'] for d in rows[:k]}
        pool_m={t:[x for x in lst if ekey(x) not in rem] for t,lst in pool.items()}
        pool_m={t:lst for t,lst in pool_m.items() if lst}
        tr_m=[basket(pool_m,sd)['trades'] for sd in range(30)]
        v=float(np.median(seg_vals(tr_m)))
        subs=substitutes(seed_trades,tr_m)
        print(f"[SEG-REMOVE-B-pool-rerun {label} top{k}] removed="+"+".join(d['sym'] for d in rows[:k])
              +f" seg_factor_median={v:.4f} margin_abs={v-1:+.4f} below1={v<1} "
              f"substitutes_uniq={len(subs)} pooled={sum(subs.values())} "
              +" ".join(f"{kk[0]}@{kk[1]} r={kk[2]:+.4f} nseed={vv}" for kk,vv in subs.most_common()))
    return rows

rows_odd_m=seg_audit('odd-minus600641',odd_m_tr,by_odd_m)
rows_even=seg_audit('even-base(=minus)',even_tr,by_even)
print(f"[SEG-CONTRAST] odd-minus seg_median={odd_m_seg:.4f} margin={odd_m_seg-1:+.4f} vs even seg_median={even_seg:.4f} "
      f"margin={even_seg-1:+.4f} margin_ratio_odd_over_even={(odd_m_seg-1)/(even_seg-1):.4f} "
      f"log_median odd={np.log(odd_m_seg):+.4f} even={np.log(even_seg):+.4f}")
print("NOTE 5311 audits composition of the 2024-26 segment margin only; head-removal rows are sensitivity "
      "audits, not filters/rules; no freeze change/threshold scan; formal_pass=0; rolling_OOS=UNVERIFIED")
