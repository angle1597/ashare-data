#!/usr/bin/env python3
"""5331 603922组残差对冲构成审计(续5326):603922组10种子残差段log均值+0.0387的逐种子构成与另2组对照,只审计不改冻结,formal_pass=0. 5326及以前口径代码原样复用,5331新增段在文件末尾.
--- 原5326说明 --- 5326 窗内603922单笔构成审计(续5321):持有窗内3替补中603922贡献-0.0368的入场/r/种子分布与另2笔对照,只审计不改冻结,formal_pass=0. 5321及以前口径代码原样复用,5326新增段在文件末尾.
--- 原5321说明 --- 5321 600678替补10笔构成审计(续5316):B池剔除重跑替补10唯一事件与被挤掉8唯一事件入场日/r/贡献/三桶对照,只审计不改冻结,formal_pass=0. 5316/5311/5306/548口径代码原样复用,5321新增段在文件末尾.
--- 原5316说明 --- 5316 头部单笔依赖对照审计(续5311):奇半000573与偶半600678入场日/同日候选数/替补结构/被选中种子数对照,只审计不改冻结,formal_pass=0. 5311/5306/548口径代码原样复用,5316新增段在文件末尾.
--- 原5311说明 --- 5311 奇半②后段裕度逐年构成审计(续5306):奇半去600641后2024-26段因子1.0412(裕度+0.0412)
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

# ================= 5316 head single-trade dependence contrast audit (续5311) =================
# Heads are the 5311 segment (2024-26, @0.5%) top-1 contributors: odd-minus600641 000573
# and even 600678. Audit only: entry/exit, same-day candidate counts (full/half pools),
# pool events blocked inside the holding window, nseed taken (half baseline / odd-minus /
# full pool), and single-head removal structure in two labelled variants:
#  (A) taken-deletion (drop from taken lists, no substitute);
#  (B) pool-removal rerun (drop the single event from the half pool, basket seeds 0-29,
#      substitutes + sequential/RNG-chain changes allowed; substitutes classified by timing
#      vs head entry/exit, dropped base trades likewise). No filter/threshold/freeze change.
print("\n===== 5316 HEAD SINGLE-TRADE DEPENDENCE CONTRAST AUDIT =====")
assert rows_odd_m[0]['sym']=='000573' and rows_even[0]['sym']=='600678'
# reconciliation vs 5311 top-1 readings (tol 1e-3)
assert abs(rows_odd_m[0]['contrib']-0.0248)<1e-3 and abs(rows_even[0]['contrib']-0.1279)<1e-3
print(f"[RECONCILE-5311] odd-minus head={rows_odd_m[0]['sym']}@{rows_odd_m[0]['date']} contrib={rows_odd_m[0]['contrib']:+.4f} "
      f"share_net={rows_odd_m[0]['contrib']/np.log(seg_vals(odd_m_tr)).mean():+.4f} (5311:+0.0248/+0.6611) | "
      f"even head={rows_even[0]['sym']}@{rows_even[0]['date']} contrib={rows_even[0]['contrib']:+.4f} "
      f"share_net={rows_even[0]['contrib']/np.log(seg_vals(even_tr)).mean():+.4f} (5311:+0.1279/+0.9607) tol=1e-3 PASS")

def nseed_taken(seed_trades,key):
    return sum(1 for tr in seed_trades if any(ekey(x)==key for x in tr))
def term_med(seed_trades,cost=0.005):
    return float(np.median(term_cost(seed_trades,cost)))
def timing_bucket(en,head):
    if en<head['en']: return 'before_entry'
    if en==head['en']: return 'same_day'
    if en<=head['ex']: return 'inside_hold_window'
    return 'after_exit_chain'

HEADS=[('odd-minus600641','000573',by_odd_m,odd_m_tr,by_odd,odd_tr,rows_odd_m),
       ('even-base(=minus)','600678',by_even,even_tr,by_even,even_tr,rows_even)]
head_summary={}
for label,sym,pool,seed_trades,pool_base,seed_trades_base,rows in HEADS:
    cand=[x for x in events(pool) if x['sym'][-6:]==sym]
    assert len(cand)==1, (label,sym,len(cand))
    head=cand[0]; key=ekey(head); fac=1+head['f']*(head['r']-0.005)
    row=rows[0]; assert row['key']==key
    meanlog=float(np.log(seg_vals(seed_trades)).mean())
    gross_pos=sum(d['contrib'] for d in rows if d['contrib']>0)
    print(f"[HEAD {label} {sym}] entry={head['date']} exit={days[head['ex']]} hold_trading_days={head['ex']-head['en']+1} "
          f"yr={head['yr']} last_digit={sym[-1]} r={head['r']:+.4f} f={head['f']:.4f} fac@0.5%={fac:.4f} logfac={np.log(fac):+.4f} "
          f"contrib={row['contrib']:+.4f} share_net={row['contrib']/meanlog:+.4f} share_grosspos={row['contrib']/gross_pos:+.4f} "
          f"seg_meanlog={meanlog:+.4f} seg_factor_median={np.median(seg_vals(seed_trades)):.4f}")
    # occurrences + nseed in each pool/basket
    for plab,p,tr in [('full',by5,full_tr),('odd-base',by_odd,odd_tr),('odd-minus600641',by_odd_m,odd_m_tr),
                      ('even-base(=minus)',by_even,even_tr)]:
        occ=[x for x in events(p) if x['sym'][-6:]==sym]
        print(f"[HEAD-POOL {label} {sym} in {plab}] occurrences={len(occ)} "
              +(" ".join(f"entry={x['date']} exit={days[x['ex']]} r={x['r']:+.4f} f={x['f']:.4f}" for x in occ) or 'none')
              +f" nseed_taken={nseed_taken(tr,key) if occ else 0}/30")
    # same-day candidates: full / own half / other half, with each candidate's nseed in that basket
    for plab,p,tr in [('full',by5,full_tr),('own-half',pool,seed_trades),
                      ('other-half',by_even if label.startswith('odd') else by_odd,
                       even_tr if label.startswith('odd') else odd_tr)]:
        lst=p.get(head['en'],[])
        print(f"[HEAD-SAMEDAY {label} {sym} {plab}] entry={head['date']} candidates={len(lst)} "
              +" ".join(f"{x['sym'][-6:]}(r={x['r']:+.4f},f={x['f']:.4f},fac={1+x['f']*(x['r']-0.005):.4f},"
                        f"nseed_taken={nseed_taken(tr,ekey(x))}/30)" for x in lst))
    # pool days/events blocked inside holding window (entry strictly after head entry, <= head exit)
    for plab,p in [('own-half',pool),('full',by5)]:
        blocked=[x for t,lst in sorted(p.items()) if head['en']<t<=head['ex'] for x in lst]
        bdays=sorted({x['date'] for x in blocked})
        print(f"[HEAD-BLOCKED {label} {sym} {plab}] window=({head['date']},{days[head['ex']]}] pool_days={len(bdays)} "
              f"events={len(blocked)} "+" ".join(f"{x['sym'][-6:]}@{x['date']}(r={x['r']:+.4f},f={x['f']:.4f},"
              f"fac={1+x['f']*(x['r']-0.005):.4f})" for x in blocked))
    # neighbouring taken trades per seed (prev exit / next entry around head, own-half basket)
    prevs=Counter(); nexts=Counter(); prev_gap=[]; next_gap=[]
    for tr in seed_trades:
        idx=[j for j,x in enumerate(tr) if ekey(x)==key]
        assert len(idx)<=1
        if not idx: continue
        j=idx[0]
        if j>0:
            p=tr[j-1]; prevs[(p['sym'][-6:],p['date'],days[p['ex']])]+=1; prev_gap.append(head['en']-p['ex'])
        else: prevs[('NONE','','')]+=1
        if j+1<len(tr):
            nx=tr[j+1]; nexts[(nx['sym'][-6:],nx['date'],days[nx['ex']])]+=1; next_gap.append(nx['en']-head['ex'])
        else: nexts[('NONE','','')]+=1
    print(f"[HEAD-NEIGHBOUR {label} {sym}] prev_taken="+" ".join(f"{k[0]}@{k[1]}..{k[2]} nseed={v}" for k,v in prevs.most_common())
          +f" prev_exit_to_entry_gap_trading_days={sorted(set(prev_gap))} next_taken="
          +" ".join(f"{k[0]}@{k[1]}..{k[2]} nseed={v}" for k,v in nexts.most_common())
          +f" exit_to_next_entry_gap_trading_days={sorted(set(next_gap))}")
    # next own-half pool day strictly after head exit (first day any seed could take after head)
    after=[t for t in sorted(pool) if t>head['ex']]
    if after:
        t0=after[0]
        print(f"[HEAD-NEXTPOOL {label} {sym}] first_pool_day_after_exit={days[t0]} gap_trading_days={t0-head['ex']} "
              f"candidates={len(pool[t0])} "+" ".join(f"{x['sym'][-6:]}(r={x['r']:+.4f},nseed_taken={nseed_taken(seed_trades,ekey(x))}/30)"
              for x in pool[t0]))
    # (A) taken-deletion and (B) pool-removal rerun, single head only
    seg_base=seg_vals(seed_trades); seg_a=seg_vals(seed_trades,remove=frozenset([key]))
    pool_m={t:[x for x in lst if ekey(x)!=key] for t,lst in pool.items()}
    pool_m={t:lst for t,lst in pool_m.items() if lst}
    tr_b=[basket(pool_m,sd)['trades'] for sd in range(30)]; seg_b=seg_vals(tr_b)
    tr_a=[[x for x in tr if ekey(x)!=key] for tr in seed_trades]
    print(f"[HEAD-REMOVE {label} {sym}] pool_events {len(events(pool))}->{len(events(pool_m))} pool_days {len(pool)}->{len(pool_m)} "
          f"head_day_removed_entirely={head['en'] not in pool_m} same_day_candidates_after={len(pool_m.get(head['en'],[]))}")
    for vlab,seg,tr in [('base',seg_base,seed_trades),('A-taken-del',seg_a,tr_a),('B-pool-rerun',seg_b,tr_b)]:
        print(f"[HEAD-REMOVE-{vlab} {label} {sym}] seg_factor_median={np.median(seg):.4f} margin={np.median(seg)-1:+.4f} "
              f"seg_meanlog={np.log(seg).mean():+.4f} seg_seed_min={seg.min():.4f} seg_seed_p10={np.percentile(seg,10):.4f} "
              f"seg_seed_p90={np.percentile(seg,90):.4f} seg_seed_max={seg.max():.4f} frac_seeds_le1={float(np.mean(seg<=1)):.4f} "
              f"term_med@0.5%={term_med(tr):.4f} pooled_taken={sum(len(t) for t in tr)} "
              f"trades_per_seed={sorted({len(t) for t in tr})} seg_trades_per_seed={sorted({sum(1 for x in t if x['yr']>=2024) for t in tr})}")
    # substitutes (in B not in base) and dropped (in base not in B, excl. head itself), by timing
    subs=substitutes(seed_trades,tr_b)
    ev_by_key={ekey(x):x for x in events(pool)}
    dropped=Counter()
    for b,m in zip(seed_trades,tr_b):
        mset=set(map(ekey,m))
        for x in b:
            if ekey(x)!=key and ekey(x) not in mset:
                dropped[(x['sym'][-6:],x['date'],round(x['r'],4))]+=1
    for kind,cnt in [('substitutes',subs),('dropped_excl_head',dropped)]:
        buckets={}
        for (s6,dte,rr),n in cnt.items():
            x=[y for y in events(pool) if y['sym'][-6:]==s6 and y['date']==dte][0]
            bk=timing_bucket(x['en'],head); buckets.setdefault(bk,[0,0]); buckets[bk][0]+=1; buckets[bk][1]+=n
        print(f"[HEAD-{kind.upper()} {label} {sym}] uniq={len(cnt)} pooled={sum(cnt.values())} "
              +" ".join(f"{bk}:uniq={v[0]},pooled={v[1]}" for bk,v in sorted(buckets.items()))
              +(" | "+" ".join(f"{k[0]}@{k[1]} r={k[2]:+.4f} nseed={v} bucket={timing_bucket([y for y in events(pool) if y['sym'][-6:]==k[0] and y['date']==k[1]][0]['en'],head)}"
                 for k,v in cnt.most_common()) if cnt else ' | none'))
    # per-seed first divergence + first taken on/after head entry in B (the effective replacement)
    div=Counter(); repl=Counter(); ntr_diff=Counter()
    for b,m in zip(seed_trades,tr_b):
        bk=[ekey(x) for x in b]; mk=[ekey(x) for x in m]
        j=next((j for j in range(max(len(bk),len(mk)))
                if (bk[j] if j<len(bk) else None)!=(mk[j] if j<len(mk) else None)),None)
        div['identical' if j is None else (m[j]['sym'][-6:]+'@'+m[j]['date'] if j<len(m) else 'END')]+=1
        cand=[x for x in m if x['en']>=head['en']]
        repl[(cand[0]['sym'][-6:],cand[0]['date'],round(cand[0]['r'],4)) if cand else ('NONE','',0.0)]+=1
        ntr_diff[len(m)-len(b)]+=1
    print(f"[HEAD-DIVERGENCE {label} {sym}] seeds_identical={div.get('identical',0)}/30 first_divergence_in_B="
          +" ".join(f"{k} nseed={v}" for k,v in div.most_common())
          +" first_taken_on_or_after_head_entry_in_B="
          +" ".join(f"{k[0]}@{k[1]} r={k[2]:+.4f} nseed={v}" for k,v in repl.most_common())
          +" trades_per_seed_diff_B_minus_base="+" ".join(f"{k:+d}:nseed={v}" for k,v in sorted(ntr_diff.items())))
    head_summary[sym]=dict(label=label,entry=head['date'],exit=days[head['ex']],
        same_day_own=len(pool.get(head['en'],[])),same_day_full=len(by5.get(head['en'],[])),
        nseed=nseed_taken(seed_trades,key),nseed_full=nseed_taken(full_tr,key),
        seg_base=float(np.median(seg_base)),seg_a=float(np.median(seg_a)),seg_b=float(np.median(seg_b)),
        subs_uniq=len(subs),subs_pooled=sum(subs.values()),dropped_uniq=len(dropped),
        dropped_pooled=sum(dropped.values()),contrib=row['contrib'],
        share_net=row['contrib']/meanlog,fac=fac,r=head['r'],f=head['f'])
    # 5311 top-1 reconciliation for A/B segment factors
    exp_a,exp_b=(1.0157,1.0157) if sym=='000573' else (1.0086,0.9851)
    assert abs(head_summary[sym]['seg_a']-exp_a)<1e-3 and abs(head_summary[sym]['seg_b']-exp_b)<1e-3
    print(f"[RECONCILE-5311-REMOVE {label} {sym}] A={head_summary[sym]['seg_a']:.4f} (5311:{exp_a:.4f}) "
          f"B={head_summary[sym]['seg_b']:.4f} (5311:{exp_b:.4f}) substitutes_uniq={len(subs)} pooled={sum(subs.values())} tol=1e-3 PASS")

a,b=head_summary['000573'],head_summary['600678']
print(f"[HEAD-CONTRAST] 000573(odd-minus) entry={a['entry']} exit={a['exit']} same_day_own={a['same_day_own']} same_day_full={a['same_day_full']} "
      f"nseed={a['nseed']}/30 nseed_full={a['nseed_full']}/30 r={a['r']:+.4f} fac={a['fac']:.4f} contrib={a['contrib']:+.4f} share_net={a['share_net']:+.4f} "
      f"seg base/A/B={a['seg_base']:.4f}/{a['seg_a']:.4f}/{a['seg_b']:.4f} subs={a['subs_uniq']}/{a['subs_pooled']} dropped={a['dropped_uniq']}/{a['dropped_pooled']}")
print(f"[HEAD-CONTRAST] 600678(even) entry={b['entry']} exit={b['exit']} same_day_own={b['same_day_own']} same_day_full={b['same_day_full']} "
      f"nseed={b['nseed']}/30 nseed_full={b['nseed_full']}/30 r={b['r']:+.4f} fac={b['fac']:.4f} contrib={b['contrib']:+.4f} share_net={b['share_net']:+.4f} "
      f"seg base/A/B={b['seg_base']:.4f}/{b['seg_a']:.4f}/{b['seg_b']:.4f} subs={b['subs_uniq']}/{b['subs_pooled']} dropped={b['dropped_uniq']}/{b['dropped_pooled']}")
print("NOTE 5316 audits the two 5311 head trades only (entry/same-day candidates/substitute structure/nseed); "
      "removal rows are dependence sensitivities, not filters/rules; no freeze change/threshold scan; "
      "formal_pass=0; rolling_OOS=UNVERIFIED(not run; paper 0/30)")

# ================= 5321 600678 substitute-10 composition audit (续5316) =================
# B-calibre only: even pool minus 600678 single event, basket seeds 0-29 rerun.
# Substitute = taken in B but not in base for that seed; dropped = taken in base but
# not in B for that seed (excl. head). Contribution (5311/5316 definition) uses the
# substitute/dropped seed count: contrib=(nseed_sub_or_dropped/30)*log(1+f*(r-0.005)).
# Same event may appear in BOTH lists (different seeds); then sub_contrib-dropped_contrib
# =(nseed_B-nseed_base)/30*logfac exactly. Base/B total nseed also printed per event.
# Buckets vs head entry/exit: same_day / inside_hold_window (entry in (head_en,head_ex])
# / after_exit_chain. Audit only: no freeze change/filter/threshold scan, formal_pass=0.
print("\n===== 5321 600678 SUBSTITUTE-10 COMPOSITION AUDIT (B pool-removal) =====")
head678=[x for x in events(by_even) if x['sym'][-6:]=='600678'][0]
key678=ekey(head678)
pool_b678={t:[x for x in lst if ekey(x)!=key678] for t,lst in by_even.items()}
pool_b678={t:lst for t,lst in pool_b678.items() if lst}
tr_b678=[basket(pool_b678,sd)['trades'] for sd in range(30)]
ev_even_by_key={ekey(x):x for x in events(by_even)}
sub_cnt=Counter(); drop_cnt=Counter()
for b,m in zip(even_tr,tr_b678):
    bset=set(map(ekey,b)); mset=set(map(ekey,m))
    for x in m:
        if ekey(x) not in bset: sub_cnt[ekey(x)]+=1
    for x in b:
        if ekey(x)!=key678 and ekey(x) not in mset: drop_cnt[ekey(x)]+=1
def nseed_of(seed_trades,key): return sum(1 for tr in seed_trades if any(ekey(x)==key for x in tr))
def audit_rows(cnt):
    rows=[]
    for k,n in cnt.items():
        x=ev_even_by_key[k]; fac=1+x['f']*(x['r']-0.005); logfac=float(np.log(fac))
        rows.append(dict(key=k,sym=x['sym'][-6:],date=x['date'],exit=days[x['ex']],yr=x['yr'],
                         r=x['r'],f=x['f'],fac=fac,logfac=logfac,n=n,
                         n_base=nseed_of(even_tr,k),n_b=nseed_of(tr_b678,k),
                         contrib=n/30*logfac,bucket=timing_bucket(x['en'],head678)))
    rows.sort(key=lambda d:(d['date'],-d['contrib']))
    return rows
sub_rows=audit_rows(sub_cnt); drop_rows=audit_rows(drop_cnt)
for lab,rows in [('SUBSTITUTE',sub_rows),('DROPPED',drop_rows)]:
    for i,d in enumerate(rows,1):
        print(f"[5321-{lab} #{i}] {d['sym']} entry={d['date']} exit={d['exit']} yr={d['yr']} r={d['r']:+.4f} f={d['f']:.4f} "
              f"fac@0.5%={d['fac']:.4f} logfac={d['logfac']:+.4f} nseed_{lab.lower()}={d['n']}/30 "
              f"nseed_base_total={d['n_base']}/30 nseed_B_total={d['n_b']}/30 contrib={d['contrib']:+.4f} bucket={d['bucket']}")
    for bk in ['same_day','inside_hold_window','after_exit_chain']:
        br=[d for d in rows if d['bucket']==bk]
        print(f"[5321-{lab}-BUCKET {bk}] uniq={len(br)} pooled={sum(d['n'] for d in br)} "
              f"contrib_sum={sum(d['contrib'] for d in br):+.4f} syms="+"+".join(d['sym'] for d in br))
    print(f"[5321-{lab}-TOTAL] uniq={len(rows)} pooled={sum(d['n'] for d in rows)} "
          f"contrib_sum={sum(d['contrib'] for d in rows):+.4f} "
          f"gross_pos={sum(d['contrib'] for d in rows if d['contrib']>0):+.4f} "
          f"gross_neg={sum(d['contrib'] for d in rows if d['contrib']<0):+.4f} "
          f"n_pos={sum(1 for d in rows if d['contrib']>0)} n_neg={sum(1 for d in rows if d['contrib']<0)}")
sub_sum=sum(d['contrib'] for d in sub_rows); drop_sum=sum(d['contrib'] for d in drop_rows)
head_row=rows_even[0]; assert head_row['sym']=='600678'
seg_base678=seg_vals(even_tr); seg_b678=seg_vals(tr_b678)
meanlog_base=float(np.log(seg_base678).mean()); meanlog_b=float(np.log(seg_b678).mean())
med_base=float(np.median(seg_base678)); med_b=float(np.median(seg_b678))
print(f"[5321-RECONCILE-MEANLOG] head600678_contrib={head_row['contrib']:+.4f} share_of_seg_netlog={head_row['contrib']/meanlog_base:+.4f} "
      f"sub_contrib_sum={sub_sum:+.4f} dropped_contrib_sum={drop_sum:+.4f} net_sub_minus_dropped={sub_sum-drop_sum:+.4f} "
      f"delta_meanlog_decomp={-head_row['contrib']+sub_sum-drop_sum:+.4f} meanlog base={meanlog_base:+.4f} B={meanlog_b:+.4f} "
      f"delta_meanlog_actual={meanlog_b-meanlog_base:+.4f} exp_meanlog base={np.exp(meanlog_base):.4f} B={np.exp(meanlog_b):.4f}")
print(f"[5321-RECONCILE-MEDIAN] seg_factor_median base={med_base:.4f} B={med_b:.4f} log_median base={np.log(med_base):+.4f} "
      f"B={np.log(med_b):+.4f} delta_log_median={np.log(med_b)-np.log(med_base):+.4f} "
      f"(median over seeds, NOT additively decomposable; meanlog decomposition above is the exact one) "
      f"frac_seeds_le1 base={float(np.mean(seg_base678<=1)):.4f} B={float(np.mean(seg_b678<=1)):.4f}")
# overlap structure: events in both lists vs only one side
sub_keys={d['key'] for d in sub_rows}; drop_keys={d['key'] for d in drop_rows}
for lab,keys in [('both',sub_keys&drop_keys),('sub_only',sub_keys-drop_keys),('dropped_only',drop_keys-sub_keys)]:
    print(f"[5321-OVERLAP {lab}] uniq={len(keys)} syms="+"+".join(sorted(ev_even_by_key[k]['sym'][-6:]+'@'+ev_even_by_key[k]['date'] for k in keys)))
    for k in sorted(keys,key=lambda k:ev_even_by_key[k]['date']):
        x=ev_even_by_key[k]
        print(f"[5321-OVERLAP-EVENT {lab}] {x['sym'][-6:]} entry={x['date']} r={x['r']:+.4f} "
              f"nseed_base={nseed_of(even_tr,k)}/30 nseed_B={nseed_of(tr_b678,k)}/30 "
              f"delta_nseed={nseed_of(tr_b678,k)-nseed_of(even_tr,k):+d} "
              f"net_contrib_delta={(nseed_of(tr_b678,k)-nseed_of(even_tr,k))/30*float(np.log(1+x['f']*(x['r']-0.005))):+.4f}")
# assertions vs 5316 (tol 1e-3)
assert len(sub_rows)==10 and sum(d['n'] for d in sub_rows)==71
assert len(drop_rows)==8 and sum(d['n'] for d in drop_rows)==41
assert abs(head_row['contrib']-0.1279)<1e-3 and abs(head_row['contrib']/meanlog_base-0.9607)<1e-3
assert abs(med_base-1.1462)<1e-3 and abs(med_b-0.9851)<1e-3
assert abs(meanlog_base-0.1331)<1e-3 and abs(meanlog_b-(-0.0119))<1e-3
assert abs((-head_row['contrib']+sub_sum-drop_sum)-(meanlog_b-meanlog_base))<1e-9
assert sum(1 for d in sub_rows if d['bucket']=='same_day')==0
assert sum(d['n'] for d in sub_rows if d['bucket']=='inside_hold_window')==30
assert sum(d['n'] for d in sub_rows if d['bucket']=='after_exit_chain')==41
assert all(d['bucket']=='after_exit_chain' for d in drop_rows)
print("[5321-ASSERT] substitutes 10uniq/71pooled, dropped 8/41, head contrib +0.1279 share 96.07%, "
      "seg median 1.1462->0.9851, meanlog +0.1331->-0.0119, decomposition exact (1e-9), tol vs 5316 =1e-3 PASS")
print("NOTE 5321 audits composition of the 600678 B-rerun substitutes/dropped only; "
      "no freeze change/filter/threshold scan/pass claim; formal_pass=0; rolling_OOS=UNVERIFIED(not run; paper 0/30)")

# ================= 5326 inside-window 603922 single-trade composition audit (续5321) =================
# Inside-window substitutes only (B pool-removal of 600678, even half, seeds 0-29):
# 601162/002208/603922 all entry 2025-05-06 exit 2025-05-12. Audit 603922's
# contribution -0.0368 (=10/30*logfac) vs the other two: entry prices/gap, daily
# close-vs-entry-open path, r/f/logfac, exact seed lists (partition of 0-29),
# per-seed B segment (2024-26) factor distribution by which window trade the seed
# took, residual seg log after removing the window trade's own logfac (chain/other
# seg trades), prev/next taken in B, pool occurrences, cost-tier contributions.
# Audit only: no freeze change/filter/threshold scan/pass claim, formal_pass=0.
print("\n===== 5326 INSIDE-WINDOW 603922 SINGLE-TRADE AUDIT (B pool-removal) =====")
C_raw,CAP548=gg['C'],gg['CAP']
win_rows=[d for d in sub_rows if d['bucket']=='inside_hold_window']
win_rows.sort(key=lambda d:-d['contrib'])
assert [d['sym'] for d in win_rows]==['601162','002208','603922']
# reconciliation assertions vs 5321 (tol 1e-3; exact identities 1e-9)
exp_contrib={'601162':0.0107,'002208':0.0009,'603922':-0.0368}
for d in win_rows:
    assert abs(d['contrib']-exp_contrib[d['sym']])<1e-3,(d['sym'],d['contrib'])
    assert d['date']=='2025-05-06' and d['exit']=='2025-05-12' and d['n']==10
    assert d['n_base']==0 and d['n_b']==10
assert abs(sum(d['contrib'] for d in win_rows)-(-0.0252))<1e-3
assert abs(sub_sum-(-0.0038))<1e-3 and abs(drop_sum-0.0133)<1e-3
assert len(sub_rows)==10 and sum(d['n'] for d in sub_rows)==71
assert len(drop_rows)==8 and sum(d['n'] for d in drop_rows)==41
print("[5326-RECONCILE-5321] window3 contrib 601162=%+.4f 002208=%+.4f 603922=%+.4f sum=%+.4f "
      "(5321:+0.0107/+0.0009/-0.0368/-0.0252) sub_total=%+.4f dropped_total=%+.4f (5321:-0.0038/+0.0133) "
      "substitutes 10uniq/71pooled dropped 8/41 tol=1e-3 PASS"
      %(win_rows[0]['contrib'],win_rows[1]['contrib'],win_rows[2]['contrib'],
        sum(d['contrib'] for d in win_rows),sub_sum,drop_sum))
# same-day pool context: even candidates that day + full pool (odd 000573 not in even)
en_win=ev_even_by_key[win_rows[0]['key']]['en']
print(f"[5326-POOLDAY] entry={days[en_win]} head600678 entry={head678['date']} exit={days[head678['ex']]} "
      f"window_entry_minus_head_entry_trading_days={en_win-head678['en']} head_exit_minus_window_entry={head678['ex']-en_win} "
      f"even_candidates={len(by_even[en_win])} full_candidates={len(by5[en_win])} "
      +" ".join(f"{x['sym'][-6:]}(r={x['r']:+.4f},parity={'odd' if int(x['sym'][-1])%2 else 'even'})" for x in by5[en_win]))
assert len(by_even[en_win])==3 and len(by5[en_win])==4
seed_of={}; seg_b_by_seed=seg_vals(tr_b678); term_b_by_seed=term_cost(tr_b678,0.005)
for d in win_rows:
    x=ev_even_by_key[d['key']]; i,en,ex=x['i'],x['en'],x['ex']
    seeds=[sd for sd,tr in enumerate(tr_b678) if any(ekey(y)==d['key'] for y in tr)]
    seed_of[d['sym']]=seeds
    assert len(seeds)==10
    # occurrences of this symbol in each pool (any entry date) + nseed taken there
    occ=[]
    for plab,p,tr in [('full',by5,full_tr),('odd',by_odd,odd_tr),('even',by_even,even_tr)]:
        oo=[y for y in events(p) if y['sym'][-6:]==d['sym']]
        occ.append(f"{plab}:occ={len(oo)}["+",".join(y['date'] for y in oo)
                   +f"]nseed_taken={sum(1 for t in tr if any(ekey(y)==d['key'] for y in t))}/30")
    sh=int(CAP548//(O[en,i]*100))*100
    path=" ".join(f"{days[t]}:close_vs_entry_open={C_raw[t,i]/O[en,i]-1:+.4f},day_ret={Cf[t,i]/Cf[t-1,i]-1:+.4f}"
                  for t in range(en,ex+1))
    print(f"[5326-TRADE {d['sym']}] entry={d['date']} exit={d['exit']} hold_trading_days={ex-en+1} "
          f"prev_close={Cf[en-1,i]:.4f} entry_open={O[en,i]:.4f} entry_gap_vs_prev_close={O[en,i]/Cf[en-1,i]-1:+.4f} "
          f"exit_close={C_raw[ex,i]:.4f} r={x['r']:+.4f} f={x['f']:.4f} shares_implied={sh} "
          f"fac@0.5%={d['fac']:.4f} logfac={d['logfac']:+.4f} contrib={d['contrib']:+.4f} "
          f"contrib_cost0.25%={10/30*float(np.log(1+x['f']*(x['r']-0.0025))):+.4f} "
          f"contrib_cost1%={10/30*float(np.log(1+x['f']*(x['r']-0.01))):+.4f}")
    print(f"[5326-PATH {d['sym']}] {path}")
    print(f"[5326-POOLOCC {d['sym']}] "+" ".join(occ))
    print(f"[5326-SEEDS {d['sym']}] seeds_B={seeds} nseed={len(seeds)}/30 "
          f"seed_mod3_counts={dict(sorted(Counter(sd%3 for sd in seeds).items()))} "
          f"seed_parity_counts={dict(sorted(Counter(sd%2 for sd in seeds).items()))}")
all_seeds=sorted(sd for v in seed_of.values() for sd in v)
assert all_seeds==list(range(30))  # exact partition: every seed takes exactly one window trade
print(f"[5326-SEED-PARTITION] union={all_seeds} disjoint_exact_partition_of_0_29=True "
      f"each_seed_exactly_one_window_trade=True (B first divergence day for all 30 seeds)")
# per-group B segment distribution + residual after removing own window logfac
grp={}
for d in win_rows:
    seeds=seed_of[d['sym']]; sv=seg_b_by_seed[seeds]; tv=term_b_by_seed[seeds]
    resid=np.log(sv)-d['logfac']
    grp[d['sym']]=dict(sv=sv,resid=resid,meanlog=float(np.log(sv).mean()))
    print(f"[5326-GROUPSEG {d['sym']}] nseed=10 seg_factor min={sv.min():.4f} p10={np.percentile(sv,10):.4f} "
          f"median={np.median(sv):.4f} p90={np.percentile(sv,90):.4f} max={sv.max():.4f} "
          f"meanlog={np.log(sv).mean():+.4f} frac_le1={float(np.mean(sv<=1)):.4f} "
          f"term_med@0.5%={np.median(tv):.4f} term_min={tv.min():.4f} term_max={tv.max():.4f}")
    print(f"[5326-GROUPRESID {d['sym']}] resid_seg_log_excl_window_logfac mean={resid.mean():+.4f} "
          f"median={np.median(resid):+.4f} min={resid.min():+.4f} max={resid.max():+.4f} "
          f"exp_mean_resid={np.exp(resid.mean()):.4f} (chain+other seg trades, audit decomposition)")
    print(f"[5326-GROUPSEEDSEG {d['sym']}] "+" ".join(f"seed{sd}={seg_b_by_seed[sd]:.4f}" for sd in seeds))
    # prev/next taken around window trade in B, for this group's seeds
    prevs=Counter(); nexts=Counter()
    for sd in seeds:
        tr=tr_b678[sd]; j=[k for k,y in enumerate(tr) if ekey(y)==d['key']][0]
        prevs[(tr[j-1]['sym'][-6:],tr[j-1]['date']) if j>0 else ('NONE','')]+=1
        nexts[(tr[j+1]['sym'][-6:],tr[j+1]['date']) if j+1<len(tr) else ('NONE','')]+=1
    print(f"[5326-NEIGHBOUR {d['sym']}] prev_taken_B="+" ".join(f"{k[0]}@{k[1]} nseed={v}" for k,v in prevs.most_common())
          +" next_taken_B="+" ".join(f"{k[0]}@{k[1]} nseed={v}" for k,v in nexts.most_common()))
# group meanlog identity: weighted group meanlogs = B seg meanlog; window contrib = sum 10/30 logfac
wmean=sum(grp[d['sym']]['meanlog'] for d in win_rows)/3
assert abs(wmean-meanlog_b)<1e-9
win_sum=sum(d['contrib'] for d in win_rows)
other2=win_rows[0]['contrib']+win_rows[1]['contrib']
d922=win_rows[2]
print(f"[5326-CONTRAST] 603922 contrib={d922['contrib']:+.4f} other2_sum={other2:+.4f} window_net={win_sum:+.4f} "
      f"603922_share_of_window_net={d922['contrib']/win_sum:+.4f} abs603922_over_other2={abs(d922['contrib'])/other2:.4f} "
      f"r_spread_vs_601162_pp={(ev_even_by_key[d922['key']]['r']-ev_even_by_key[win_rows[0]['key']]['r'])*100:+.2f} "
      f"r_spread_vs_002208_pp={(ev_even_by_key[d922['key']]['r']-ev_even_by_key[win_rows[1]['key']]['r'])*100:+.2f} "
      f"logfac_diff_vs_601162={d922['logfac']-win_rows[0]['logfac']:+.4f} logfac_diff_vs_002208={d922['logfac']-win_rows[1]['logfac']:+.4f} "
      f"contrib_diff_vs_601162={d922['contrib']-win_rows[0]['contrib']:+.4f} contrib_diff_vs_002208={d922['contrib']-win_rows[1]['contrib']:+.4f}")
print(f"[5326-GROUPMEANLOG] "+" ".join(f"{d['sym']}={grp[d['sym']]['meanlog']:+.4f}" for d in win_rows)
      +f" equal_weight_avg={wmean:+.4f} B_seg_meanlog={meanlog_b:+.4f} (identity, 1e-9) "
      f"603922_group_minus_601162_group={grp['603922']['meanlog']-grp['601162']['meanlog']:+.4f} "
      f"of_which_window_logfac_diff={d922['logfac']-win_rows[0]['logfac']:+.4f} "
      f"resid_diff={grp['603922']['resid'].mean()-grp['601162']['resid'].mean():+.4f} | "
      f"603922_group_minus_002208_group={grp['603922']['meanlog']-grp['002208']['meanlog']:+.4f} "
      f"window_logfac_diff={d922['logfac']-win_rows[1]['logfac']:+.4f} "
      f"resid_diff={grp['603922']['resid'].mean()-grp['002208']['resid'].mean():+.4f}")
print(f"[5326-SEGCONTEXT] B seg_factor_median_all30={med_b:.4f} frac_seeds_le1_all30={float(np.mean(seg_b_by_seed<=1)):.4f} "
      +" ".join(f"{d['sym']}_group_frac_le1={float(np.mean(grp[d['sym']]['sv']<=1)):.4f}" for d in win_rows)
      +f" seeds_le1_total={int(np.sum(seg_b_by_seed<=1))}/30")
print("[5326-ASSERT] window3 contrib +0.0107/+0.0009/-0.0368 sum -0.0252 vs 5321 tol=1e-3; "
      "seed partition exact 10/10/10 disjoint union 0-29; group meanlog identity 1e-9 PASS")
print("NOTE 5326 audits the inside-window 603922 substitute vs the other two window substitutes only; "
      "no freeze change/filter/threshold scan/pass claim; formal_pass=0; rolling_OOS=UNVERIFIED(not run; paper 0/30)")

# ================= 5331 603922-group residual-hedge composition audit (续5326) =================
# Residual (5326 definition) per seed = B segment (entry yr>=2024) log @0.5% minus the
# seed's own inside-window trade logfac = sum of logfac over that seed's other segment
# trades. Group residual mean = mean over the group's 10 seeds. Exact decomposition:
# group-mean contrib(event) = (nseed_in_group/10)*logfac(event), summed over unique
# residual events = group residual mean. Buckets by entry vs window trade
# (2025-05-06..2025-05-12): pre_window / post_window; also by entry year.
# Delta decomposition 603922 minus each other group = sum over events of the
# group-mean-contrib difference. Audit only: no freeze change/filter/threshold
# scan/pass claim, formal_pass=0.
print("\n===== 5331 603922-GROUP RESIDUAL-HEDGE COMPOSITION AUDIT (B pool-removal) =====")
win_key={d['sym']:d['key'] for d in win_rows}
win_logfac={d['sym']:d['logfac'] for d in win_rows}
def logfac_cost(x,cost=0.005): return float(np.log(1+x['f']*(x['r']-cost)))
# per-seed residual trades and residual value
seed_group={sd:sym for sym,seeds in seed_of.items() for sd in seeds}
assert sorted(seed_group)==list(range(30))
resid_trades={}; resid_val={}
for sd in range(30):
    sym=seed_group[sd]
    lst=[x for x in tr_b678[sd] if x['yr']>=2024 and ekey(x)!=win_key[sym]]
    resid_trades[sd]=lst
    resid_val[sd]=float(sum(logfac_cost(x) for x in lst))
    # identity vs 5326 residual definition
    assert abs(resid_val[sd]-(np.log(seg_b_by_seed[sd])-win_logfac[sym]))<1e-9
# reconciliation vs 5326 residual means/medians/min/max (tol 1e-3)
exp_resid={'601162':(0.0102,0.0085,-0.0799,0.0985),
           '002208':(-0.0089,-0.0061,-0.0799,0.0693),
           '603922':(0.0387,0.0488,-0.0799,0.0985)}
grp_resid={}
for d in win_rows:
    sym=d['sym']; vals=np.array([resid_val[sd] for sd in seed_of[sym]])
    grp_resid[sym]=vals
    em,emd,emn,emx=exp_resid[sym]
    assert abs(vals.mean()-em)<1e-3 and abs(np.median(vals)-emd)<1e-3
    assert abs(vals.min()-emn)<1e-3 and abs(vals.max()-emx)<1e-3
    print(f"[5331-RECONCILE-5326 {sym}] resid mean={vals.mean():+.4f} median={np.median(vals):+.4f} "
          f"min={vals.min():+.4f} max={vals.max():+.4f} (5326:{em:+.4f}/{emd:+.4f}/{emn:+.4f}/{emx:+.4f}) tol=1e-3 PASS")
assert abs(grp_resid['603922'].mean()-grp_resid['601162'].mean()-0.0285)<1e-3
assert abs(grp_resid['603922'].mean()-grp_resid['002208'].mean()-0.0476)<1e-3
# per-seed table (all 30, grouped), with bucket/year splits of the residual
def bucket_of(x):
    if x['date']<'2025-05-06': return 'pre_window'
    if x['date']>'2025-05-12': return 'post_window'
    return 'between'
for d in win_rows:
    sym=d['sym']
    for sd in seed_of[sym]:
        lst=resid_trades[sd]
        bk={b:sum(logfac_cost(x) for x in lst if bucket_of(x)==b) for b in ('pre_window','between','post_window')}
        yr={y:sum(logfac_cost(x) for x in lst if x['yr']==y) for y in (2024,2025,2026)}
        assert abs(sum(bk.values())-resid_val[sd])<1e-9 and abs(sum(yr.values())-resid_val[sd])<1e-9
        print(f"[5331-SEED {sym} seed{sd}] seg_factor={seg_b_by_seed[sd]:.4f} seg_log={np.log(seg_b_by_seed[sd]):+.4f} "
              f"window_logfac={win_logfac[sym]:+.4f} resid={resid_val[sd]:+.4f} exp_resid={np.exp(resid_val[sd]):.4f} "
              f"n_resid_trades={len(lst)} pre={bk['pre_window']:+.4f} between={bk['between']:+.4f} post={bk['post_window']:+.4f} "
              f"yr2024={yr[2024]:+.4f} yr2025exclwin={yr[2025]:+.4f} yr2026={yr[2026]:+.4f} "
              f"resid_trades="+" ".join(f"{x['sym'][-6:]}@{x['date']}(logfac={logfac_cost(x):+.4f})" for x in lst))
# group distribution + leave-one-seed-out + cost tiers + hedge ratios
for d in win_rows:
    sym=d['sym']; vals=grp_resid[sym]
    loso=np.array([(vals.sum()-v)/9 for v in vals])
    cost_means={}
    for c in COSTS:
        cost_means[c]=float(np.mean([sum(logfac_cost(x,c) for x in resid_trades[sd]) for sd in seed_of[sym]]))
    print(f"[5331-GROUP {sym}] nseed=10 resid mean={vals.mean():+.4f} median={np.median(vals):+.4f} "
          f"p10={np.percentile(vals,10):+.4f} p90={np.percentile(vals,90):+.4f} min={vals.min():+.4f} max={vals.max():+.4f} "
          f"sd={vals.std(ddof=1):.4f} n_pos={int(np.sum(vals>0))}/10 n_neg={int(np.sum(vals<0))}/10 "
          f"distinct_resid_values={len({round(float(v),10) for v in vals})} "
          f"loso_mean_min={loso.min():+.4f} loso_mean_max={loso.max():+.4f} "
          f"resid_mean_cost0.25%={cost_means[0.0025]:+.4f} cost0.5%={cost_means[0.005]:+.4f} cost1%={cost_means[0.01]:+.4f} "
          f"window_logfac={win_logfac[sym]:+.4f} resid_mean_over_abs_window_logfac={vals.mean()/abs(win_logfac[sym]):+.4f} "
          f"seg_log_mean={vals.mean()+win_logfac[sym]:+.4f} seeds_seg_le1={int(np.sum(seg_b_by_seed[seed_of[sym]]<=1))}/10")
# bucket / year group means (exact sums to residual mean)
for d in win_rows:
    sym=d['sym']; seeds=seed_of[sym]
    bk={b:float(np.mean([sum(logfac_cost(x) for x in resid_trades[sd] if bucket_of(x)==b) for sd in seeds]))
        for b in ('pre_window','between','post_window')}
    yr={y:float(np.mean([sum(logfac_cost(x) for x in resid_trades[sd] if x['yr']==y) for sd in seeds]))
        for y in (2024,2025,2026)}
    nbk={b:sorted({sum(1 for x in resid_trades[sd] if bucket_of(x)==b) for sd in seeds}) for b in bk}
    assert abs(sum(bk.values())-grp_resid[sym].mean())<1e-9
    assert abs(sum(yr.values())-grp_resid[sym].mean())<1e-9
    print(f"[5331-BUCKETS {sym}] resid_mean={grp_resid[sym].mean():+.4f} pre_window={bk['pre_window']:+.4f}(n_per_seed={nbk['pre_window']}) "
          f"between={bk['between']:+.4f}(n={nbk['between']}) post_window={bk['post_window']:+.4f}(n_per_seed={nbk['post_window']}) "
          f"| yr2024={yr[2024]:+.4f} yr2025exclwin={yr[2025]:+.4f} yr2026={yr[2026]:+.4f}")
# are pre-window residual trades identical for all 30 seeds? post-window first trade?
pre_keys={sd:tuple(ekey(x) for x in resid_trades[sd] if bucket_of(x)=='pre_window') for sd in range(30)}
post_keys={sd:tuple(ekey(x) for x in resid_trades[sd] if bucket_of(x)=='post_window') for sd in range(30)}
print(f"[5331-PRE-IDENTICAL] distinct_pre_window_trade_lists_all30={len(set(pre_keys.values()))} "
      f"pre_trades="+" ".join(f"{ev_even_by_key[k]['sym'][-6:]}@{ev_even_by_key[k]['date']}(logfac={logfac_cost(ev_even_by_key[k]):+.4f})"
                             for k in pre_keys[0])
      +f" pre_sum_logfac={sum(logfac_cost(ev_even_by_key[k]) for k in pre_keys[0]):+.4f}")
first_post=Counter()
for sd in range(30):
    x=resid_trades[sd][[bucket_of(y) for y in resid_trades[sd]].index('post_window')] if post_keys[sd] else None
    first_post[(x['sym'][-6:],x['date']) if x else ('NONE','')]+=1
print(f"[5331-FIRST-POST] "+" ".join(f"{k[0]}@{k[1]} nseed={v}" for k,v in first_post.most_common()))
# distinct residual patterns across 30 seeds (by residual trade list)
pat=defaultdict(list)
for sd in range(30): pat[tuple(ekey(x) for x in resid_trades[sd])].append(sd)
print(f"[5331-PATTERNS] distinct_residual_trade_lists_all30={len(pat)}")
for keys_,seeds_ in sorted(pat.items(),key=lambda kv:-resid_val[kv[1][0]]):
    gc=Counter(seed_group[sd] for sd in seeds_)
    print(f"[5331-PATTERN resid={resid_val[seeds_[0]]:+.4f}] nseed={len(seeds_)} seeds={sorted(seeds_)} "
          f"by_group="+" ".join(f"{s}:{gc.get(s,0)}" for s in ('601162','002208','603922'))
          +" resid_trades="+" ".join(f"{ev_even_by_key[k]['sym'][-6:]}@{ev_even_by_key[k]['date']}" for k in keys_))
# per-event group-mean decomposition of each group's residual mean
sub_key_set={d2['key'] for d2 in sub_rows}; drop_key_set={d2['key'] for d2 in drop_rows}
all_resid_keys=sorted({ekey(x) for sd in range(30) for x in resid_trades[sd]},
                      key=lambda k:ev_even_by_key[k]['date'])
ev_grp_contrib={}
for sym in ('601162','002208','603922'):
    cnt=Counter(ekey(x) for sd in seed_of[sym] for x in resid_trades[sd])
    ev_grp_contrib[sym]={k:cnt.get(k,0)/10*logfac_cost(ev_even_by_key[k]) for k in all_resid_keys}
    assert abs(sum(ev_grp_contrib[sym].values())-grp_resid[sym].mean())<1e-9
    rows=sorted(cnt.items(),key=lambda kv:-kv[1]/10*logfac_cost(ev_even_by_key[kv[0]]))
    print(f"[5331-EVENTS {sym}] uniq_resid_events={len(cnt)} pooled={sum(cnt.values())} "
          f"gross_pos_groupmean={sum(v for v in ev_grp_contrib[sym].values() if v>0):+.4f} "
          f"gross_neg_groupmean={sum(v for v in ev_grp_contrib[sym].values() if v<0):+.4f} "
          f"net_resid_mean={grp_resid[sym].mean():+.4f}")
    for k,n in rows:
        x=ev_even_by_key[k]
        print(f"[5331-EVENT {sym}] {x['sym'][-6:]} entry={x['date']} exit={days[x['ex']]} yr={x['yr']} r={x['r']:+.4f} "
              f"f={x['f']:.4f} logfac={logfac_cost(x):+.4f} nseed_in_group={n}/10 "
              f"groupmean_contrib={ev_grp_contrib[sym][k]:+.4f} bucket={bucket_of(x)} "
              f"is_after_exit_substitute={k in sub_key_set} is_dropped_overlap={k in drop_key_set} "
              f"nseed_base_total={nseed_of(even_tr,k)}/30 nseed_B_total={nseed_of(tr_b678,k)}/30")
# delta decomposition: 603922 group minus each other group, by event
for other in ('601162','002208'):
    delta=grp_resid['603922'].mean()-grp_resid[other].mean()
    rows=[]
    for k in all_resid_keys:
        dd=ev_grp_contrib['603922'][k]-ev_grp_contrib[other][k]
        if abs(dd)>1e-12: rows.append((k,dd))
    rows.sort(key=lambda kv:-kv[1])
    assert abs(sum(dd for _,dd in rows)-delta)<1e-9
    win_diff=win_logfac['603922']-win_logfac[other]
    print(f"[5331-DELTA 603922_minus_{other}] resid_mean_diff={delta:+.4f} window_logfac_diff={win_diff:+.4f} "
          f"hedge_share_of_window_gap={delta/abs(win_diff):.4f} seg_meanlog_diff={delta+win_diff:+.4f} "
          f"n_events_with_nonzero_delta={len(rows)} gross_pos_delta={sum(dd for _,dd in rows if dd>0):+.4f} "
          f"gross_neg_delta={sum(dd for _,dd in rows if dd<0):+.4f}")
    for k,dd in rows:
        x=ev_even_by_key[k]
        n922=sum(1 for sd in seed_of['603922'] if k in [ekey(y) for y in resid_trades[sd]])
        noth=sum(1 for sd in seed_of[other] if k in [ekey(y) for y in resid_trades[sd]])
        print(f"[5331-DELTA-EVENT vs_{other}] {x['sym'][-6:]} entry={x['date']} r={x['r']:+.4f} logfac={logfac_cost(x):+.4f} "
              f"nseed_603922grp={n922}/10 nseed_{other}grp={noth}/10 delta_nseed={n922-noth:+d} "
              f"delta_groupmean_contrib={dd:+.4f} bucket={bucket_of(x)}")
# common vs group-specific residual events
for k in all_resid_keys:
    x=ev_even_by_key[k]
    ns={sym:sum(1 for sd in seed_of[sym] if k in [ekey(y) for y in resid_trades[sd]])
        for sym in ('601162','002208','603922')}
    print(f"[5331-COMMON] {x['sym'][-6:]} entry={x['date']} logfac={logfac_cost(x):+.4f} "
          f"nseed_by_group 601162={ns['601162']}/10 002208={ns['002208']}/10 603922={ns['603922']}/10 "
          f"total={sum(ns.values())}/30 bucket={bucket_of(x)}")
# common-7 (taken by all 30 seeds) vs last-2 chain picks (2026-10-26 + 2026-11-02)
common7=[k for k in all_resid_keys
         if sum(1 for sd in range(30) if k in [ekey(y) for y in resid_trades[sd]])==30]
last2=[k for k in all_resid_keys if k not in common7]
common7_sum=sum(logfac_cost(ev_even_by_key[k]) for k in common7)
print(f"[5331-COMMON7] n_common_events={len(common7)} syms="
      +" ".join(f"{ev_even_by_key[k]['sym'][-6:]}@{ev_even_by_key[k]['date']}" for k in common7)
      +f" common_sum_logfac_every_seed={common7_sum:+.4f} n_last2_candidate_events={len(last2)} "
      f"last2_entry_dates={sorted({ev_even_by_key[k]['date'] for k in last2})}")
for sym in ('601162','002208','603922'):
    last2_mean=float(np.mean([sum(logfac_cost(x) for x in resid_trades[sd]
                                  if ekey(x) in set(last2)) for sd in seed_of[sym]]))
    assert abs(common7_sum+last2_mean-grp_resid[sym].mean())<1e-9
    print(f"[5331-COMMON7-VS-LAST2 {sym}] resid_mean={grp_resid[sym].mean():+.4f} "
          f"=common7 {common7_sum:+.4f} + last2_chain_mean {last2_mean:+.4f}")
print("[5331-ASSERT] residual means +0.0387/+0.0102/-0.0089 vs 5326 tol=1e-3; per-seed identity, "
      "bucket/year sums, per-event group-mean sums and delta sums exact 1e-9 PASS")
print("NOTE 5331 audits composition of the 603922-group residual (segment log excl. window logfac) "
      "vs the other two groups only; residual is an audit decomposition of chain/other segment "
      "trades, not a hedge strategy; no freeze change/filter/threshold scan/pass claim; "
      "formal_pass=0; rolling_OOS=UNVERIFIED(not run; paper 0/30)")
