#!/usr/bin/env python3
"""5296 单事件依赖度量(续5291):548去600641后终值/五线读数与62去2025-04后读数. 只审计.
不改冻结、不立过滤、不报过线 formal_pass=0(去事件变体非策略,不跑奇偶分半).
口径复用:62沿5200引擎(T信号T+1收盘买,8槽,持10日,候选>20爆发日不进槽,种子0-29);
548沿冻结18w-work/548_qturn_lowcold.py build(5)+basket(单票序贯,种子0-29).
对账断言:62 base@0.5%中位2.7307;548 base 1.9259;600641占548 industry-only净log 36.94%(5291,
 本项不重算行业归因,只引用对账);62 2025-04 industry-only贡献+0.0659/2025净26.12%(5291引用).
变体(每线两口径,主口径在前):
 548-minus-pool: 从153事件池剔除600641事件(2026-08-03入场)后同种子重跑basket,允许同日/后续替补;
 548-delete-only: 基线taken中删该笔不补位,其余笔不变(纯单笔依赖下限/隔离读数).
 62-delete-apr(主): 基线成交中剔除入场月=2025-04的笔不补位,槽位该窗现金闲置,其余笔/时点不变
   (剔笔口径,与5291按入场月归因的事件集合相同,但5291是industry-only收益、本项是个股自身收益);
 62-block-apr(辅): 2025-04禁止新入场重跑引擎,槽位可在5月后补位,rng消费随之改变(剔月入场口径).
五线定义(548冻结evaluate逐字): @0.5% 篮子中位>1.44; 两段(入场年21-23/24-26逐笔因子连乘中位)
 均>1; 种子p10>1; 随机对照增量(中位-同日随机对照中位,种子1000-1029)>0.2; 重抽p10>1
 (冻结boot:每种子500次有放回重抽taken因子,池化15000). 62五线为同阈值类推读数:两段/逐年=
 8槽各槽内入场年因子连乘后槽均值、种子中位;随机对照=同候选日从elig池随机选(种子1000-1029,
 爆发日仍不进槽);重抽=槽内重抽因子、终值=槽均值连乘. 62原始五线对照/重抽定义在复用脚本中
 未核实,类推读数不作过线判定. 周t=中位曲线周log收益t(303周)及对主板等权代理周log差t.
成本三档0.25/0.5/1%逐笔因子1+f*(r-cost)(548)/1+r-cost(62槽内). MDD=种子日曲线MDD中位@0.5%.
滚动样本外未跑=未核实;纸面0/30."""
import datetime as dt, copy
import numpy as np
from collections import defaultdict, Counter

COSTS=[0.0025,0.005,0.01]
def mdd(c): c=np.asarray(c,float); return float((c/np.maximum.accumulate(c)-1).min())
def tstat(x): x=np.asarray(x,float); return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x))))
def q(v): v=np.asarray(v,float); return np.median(v),np.percentile(v,10),np.percentile(v,90)

# ---------- 62 panel/engine (5200 prefix verbatim for panel/mask) ----------
src=open('/home/hatch/workspace/5200_task/run.py').read(); g={}
exec(src[:src.index('def run(')],g)
days,syms,mask,elig,traded,luS,dnS,P,mret=g['days'],g['syms'],g['mask'],g['elig'],g['traded'],g['luS'],g['dnS'],g['P'],g['mret']
T=len(days); s=days.index('2021-01-04'); e=days.index('2026-11-30'); win=days[s:e+1]
print(f"FUNNEL panel={len(syms)} mainboard={int(g['main'].sum())} mask_stockdays={int(mask.sum())} window={win[0]}..{win[-1]} trading_days={len(win)}")

def run62(mode='base',seeds=range(30)):
    """mode: base/block_apr/control. returns per-seed trades(slot,en,ex,i,r), curves(30,3,nd)"""
    cands=[None]*T; burst=0
    for t in range(s,e):
        if int(mask[t-1].sum())>20: burst+=1; continue
        if mode=='block_apr' and days[t][:7]=='2025-04': continue
        if mode=='control':
            if not (mask[t-1]&traded[t]&~luS[t]&elig[t]).any(): continue
            idx=np.where(elig[t]&traded[t]&~luS[t])[0]
        else:
            idx=np.where(mask[t-1]&traded[t]&~luS[t]&elig[t])[0]
        if len(idx): cands[t]=idx
    all_trades=[]; curves=[]
    for k in seeds:
        rng=np.random.default_rng(k); cap=np.full((8,3),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e-s+1,3)); trades=[]
        for t in range(s,e+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1
                    trades.append(dict(slot=j,en=ent[j],ex=t,i=int(i),r=float(r)))
            if t<e and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            v=cap.copy()
            for j in range(8):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-s]=v.sum(0)
        for j in range(8):  # open at end: frozen engine marks to market, no exit cost deducted
            if hold[j]>=0:
                trades.append(dict(slot=j,en=ent[j],ex=e,i=int(hold[j]),r=float(P[e,hold[j]]/P[ent[j],hold[j]]-1),open_end=True))
        all_trades.append(trades); curves.append(np.transpose(eq,(1,0)))
    return all_trades,np.array(curves),burst

def curve62_from_trades(seed_trades):
    """reconstruct daily curves from slot trades (for delete-apr); verified vs engine on base."""
    curves=np.zeros((len(seed_trades),3,e-s+1))
    for si,trades in enumerate(seed_trades):
        eq=np.zeros((3,e-s+1))
        for j in range(8):
            cap=np.full(3,1/8); pos=s
            for x in sorted([x for x in trades if x['slot']==j],key=lambda x:x['en']):
                eq[:,pos-s:x['en']-s]+=cap[:,None]
                if x.get('open_end'):
                    for t in range(x['en'],x['ex']+1):
                        eq[:,t-s]+=cap*(P[t,x['i']]/P[x['en'],x['i']])
                    cap=cap*(1+x['r']); pos=x['ex']+1
                else:
                    for t in range(x['en'],x['ex']):
                        eq[:,t-s]+=cap*(P[t,x['i']]/P[x['en'],x['i']])
                    cap=cap*(1+x['r']-np.array(COSTS)); pos=x['ex']
            eq[:,pos-s:]+=cap[:,None]
        curves[si]=eq
    return curves

def weekly(curve_med):
    lr=np.diff(np.log(curve_med)); wk=defaultdict(float); wkm=defaultdict(float)
    for t,d in enumerate(win[1:]):
        k=dt.date.fromisoformat(d).isocalendar()[:2]; wk[k]+=lr[t]; wkm[k]+=np.log1p(mret[s+1+t])
    keys=sorted(wk); a=np.array([wk[k] for k in keys]); b=np.array([wkm[k] for k in keys])
    return len(keys),tstat(a),tstat(a-b),float(np.exp(b.sum()))

def seg_year_62(seed_trades):
    out={}
    for lab,fn in [('2021-23',lambda y:y<=2023),('2024-26',lambda y:y>=2024)]+[(str(y),lambda yy,y=y:yy==y) for y in range(2021,2027)]:
        vals=[]
        for trades in seed_trades:
            slot_prod=[]
            for j in range(8):
                fac=[1+x['r']-0.005 for x in trades if x['slot']==j and fn(int(days[x['en']][:4]))]
                slot_prod.append(float(np.prod(fac)) if fac else 1.0)
            vals.append(float(np.mean(slot_prod)))
        out[lab]=float(np.median(vals))
    return out

def boot62(seed_trades):
    rng=np.random.default_rng(20261214); terms=[]
    for trades in seed_trades:
        slot_fac=[[1+x['r']-0.005 for x in trades if x['slot']==j] for j in range(8)]
        for _ in range(500):
            prods=[]
            for fac in slot_fac:
                if not fac: prods.append(1.0); continue
                fac=np.array(fac); idx=rng.integers(0,len(fac),size=len(fac)); prods.append(float(np.prod(fac[idx])))
            terms.append(float(np.mean(prods)))
    terms=np.array(terms); return float(np.percentile(terms,10)),float(np.median(terms)),float(np.mean(terms<1))

def report62(label,seed_trades,curves,ctrl_med=None):
    fin=curves[:,:,-1]; pooled=[x for tr in seed_trades for x in tr]
    print(f"[{label}] pooled_trades={len(pooled)} open_end={sum(1 for x in pooled if x.get('open_end'))} per_seed_med={np.median([len(t) for t in seed_trades]):.0f} "
          f"uniq_events={len(set((x['i'],x['en']) for x in pooled))} uniq_stocks={len(set(x['i'] for x in pooled))}")
    for ci,c in enumerate(COSTS):
        med,p10,p90=q(fin[:,ci]); print(f"[{label} cost{c*100:.2f}%] term_med={med:.4f} p10={p10:.4f} p90={p90:.4f} "
          f"mdd_seed_med={np.median([mdd(curves[si,ci]) for si in range(30)]):.4f}")
    sy=seg_year_62(seed_trades)
    print(f"[{label} seg@0.5%] 2021-23={sy['2021-23']:.4f} 2024-26={sy['2024-26']:.4f} (slot-mean entry-year factor prod, seed median)")
    print(f"[{label} year@0.5%] "+" ".join(f"{y}={sy[str(y)]:.4f}" for y in range(2021,2027)))
    medcurve=np.median(curves[:,1,:],axis=0); nw,tw,tdiff,eqw_term=weekly(medcurve)
    print(f"[{label} weekly@0.5%] n_wk={nw} t_own={tw:+.4f} t_excess_vs_EQWproxy={tdiff:+.4f} EQWproxy_term={eqw_term:.4f} medcurve_term={medcurve[-1]:.4f}")
    med,p10,p90=q(fin[:,1]); bs=boot62(seed_trades)
    inc=med-ctrl_med if ctrl_med is not None else float('nan')
    lines=dict(median_gt_144=bool(med>1.44),segments_gt_1=bool(sy['2021-23']>1 and sy['2024-26']>1),
               p10_gt_1=bool(p10>1),inc_gt_02=bool(inc>0.2),boot_gt_1=bool(bs[0]>1))
    print(f"[{label} FIVE-LINE-ANALOGUE@0.5%] median={med:.4f}(>1.44:{lines['median_gt_144']}) "
          f"seg={sy['2021-23']:.4f}/{sy['2024-26']:.4f}(both>1:{lines['segments_gt_1']}) p10={p10:.4f}(>1:{lines['p10_gt_1']}) "
          f"ctrl_med={ctrl_med:.4f} inc={inc:+.4f}(>0.2:{lines['inc_gt_02']}) boot_p10={bs[0]:.4f} boot_med={bs[1]:.4f} boot_frac_lt1={bs[2]:.4f}(>1:{lines['boot_gt_1']}) "
          f"pass_count={sum(lines.values())}/5 (analogue only, formal_pass=0)")
    return dict(med=med,p10=p10,p90=p90,sy=sy,tw=tw,tdiff=tdiff,lines=lines,boot=bs,inc=inc)

base62_tr,base62_cur,burst=run62('base')
# verify reconstruction
recon=curve62_from_trades(base62_tr)
assert np.abs(recon-base62_cur).max()<1e-9, np.abs(recon-base62_cur).max()
print(f"62 burst_days={burst}/{e-s} curve_reconstruction_maxdiff={np.abs(recon-base62_cur).max():.2e}")
ctrl62_tr,ctrl62_cur,_=run62('control',seeds=range(1000,1030))
ctrl62_med=float(np.median(ctrl62_cur[:,1,-1]))
print(f"[62-control-analogue] pooled={sum(len(t) for t in ctrl62_tr)} per_seed_med={np.median([len(t) for t in ctrl62_tr]):.0f} term_med@0.5%={ctrl62_med:.4f} "
      f"p10={np.percentile(ctrl62_cur[:,1,-1],10):.4f} p90={np.percentile(ctrl62_cur[:,1,-1],90):.4f}")
r62_base=report62('62-base',base62_tr,base62_cur,ctrl62_med)
assert abs(r62_base['med']-2.7307)<5e-4
apr=[[x for x in tr if days[x['en']][:7]=='2025-04'] for tr in base62_tr]
apr_pool=[x for tr in apr for x in tr]
print(f"[62-2025-04-trades] pooled={len(apr_pool)} per_seed_med={np.median([len(t) for t in apr]):.0f} per_seed_mean={np.mean([len(t) for t in apr]):.2f} "
      f"uniq_events={len(set((x['i'],x['en']) for x in apr_pool))} uniq_stocks={len(set(x['i'] for x in apr_pool))} entry_days={len(set(x['en'] for x in apr_pool))} "
      f"gross_mean={np.mean([x['r'] for x in apr_pool]):+.4f} gross_med={np.median([x['r'] for x in apr_pool]):+.4f} win@0.5%={np.mean([x['r']>0.005 for x in apr_pool]):.4f} "
      f"(5291 industry-only Apr contrib=+0.0659 share2025=26.12% cited, own-return here)")
del62_tr=[[x for x in tr if days[x['en']][:7]!='2025-04'] for tr in base62_tr]
r62_del=report62('62-delete-apr',del62_tr,curve62_from_trades(del62_tr),ctrl62_med)
blk62_tr,blk62_cur,_=run62('block_apr')
r62_blk=report62('62-block-apr',blk62_tr,blk62_cur,ctrl62_med)
print(f"[62-DELTA@0.5%] delete-apr med {r62_base['med']:.4f}->{r62_del['med']:.4f} ratio={r62_del['med']/r62_base['med']:.4f} logdiff={np.log(r62_del['med']/r62_base['med']):+.4f}; "
      f"block-apr med->{r62_blk['med']:.4f} ratio={r62_blk['med']/r62_base['med']:.4f}")

# ---------- 548 frozen ----------
s2=open('/home/hatch/workspace/18w-work/548_qturn_lowcold.py').read(); gg={}
exec(s2[:s2.index('out=dict(funnel=funnel')],gg)
assert gg['days'][gg['s']:gg['e']+1]==win
by5,sk5=gg['build'](5); ctrl5=gg['control'](5); basket,Cf,O=gg['basket'],gg['Cf'],gg['O']
ev=[x for v in by5.values() for x in v]
target=[x for x in ev if x['sym'][-6:]=='600641']
print(f"[548-pool] events={len(ev)} days={len(by5)} skips={sk5} target600641_events={len(target)} "
      +"; ".join(f"entry={x['date']} exit={days[x['ex']]} f={x['f']:.4f} r={x['r']:+.4f} same_day_candidates={len(by5[x['en']])}" for x in target))
assert len(target)==1
by_minus={t:[x for x in lst if x['sym'][-6:]!='600641'] for t,lst in by5.items()}
by_minus={t:lst for t,lst in by_minus.items() if lst}
print(f"[548-minus-pool] events={sum(len(v) for v in by_minus.values())} days={len(by_minus)}")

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

def seg_year_548(seed_trades):
    out={}
    for lab,fn in [('2021-23',lambda y:y<=2023),('2024-26',lambda y:y>=2024)]+[(str(y),lambda yy,y=y:yy==y) for y in range(2021,2027)]:
        vals=[float(np.prod([1+x['f']*(x['r']-0.005) for x in tr if fn(x['yr'])])) if any(fn(x['yr']) for x in tr) else 1.0 for tr in seed_trades]
        out[lab]=float(np.median(vals))
    return out

ctrl_runs=[basket(ctrl5,1000+sd) for sd in range(30)]
ctrl548_med=float(np.median([r['terminal'] for r in ctrl_runs]))
print(f"[548-control] taken_med={np.median([len(r['trades']) for r in ctrl_runs]):.0f} term_med@0.5%={ctrl548_med:.4f}")

def report548(label,seed_trades):
    curves=curves548(seed_trades); fin=curves[:,:,-1]; pooled=[x for tr in seed_trades for x in tr]
    print(f"[{label}] pooled_taken={len(pooled)} per_seed_med={np.median([len(t) for t in seed_trades]):.0f} uniq_events={len(set((x['i'],x['en']) for x in pooled))}")
    for ci,c in enumerate(COSTS):
        med,p10,p90=q(fin[:,ci]); print(f"[{label} cost{c*100:.2f}%] term_med={med:.4f} p10={p10:.4f} p90={p90:.4f} "
          f"mdd_seed_med={np.median([mdd(curves[si,ci]) for si in range(30)]):.4f}")
    sy=seg_year_548(seed_trades)
    # cross-check frozen seg() @0.5
    fseg=gg['seg']([dict(trades=tr) for tr in seed_trades])
    print(f"[{label} seg@0.5%] 2021-23={sy['2021-23']:.4f} 2024-26={sy['2024-26']:.4f} frozen_seg_check={fseg}")
    print(f"[{label} year@0.5%] "+" ".join(f"{y}={sy[str(y)]:.4f}" for y in range(2021,2027))
          +" taken_pooled_by_year="+" ".join(f"{y}:{sum(1 for x in pooled if x['yr']==y)}" for y in range(2021,2027)))
    medcurve=np.median(curves[:,1,:],axis=0); nw,tw,tdiff,eqw_term=weekly(medcurve)
    print(f"[{label} weekly@0.5%] n_wk={nw} t_own={tw:+.4f} t_excess_vs_EQWproxy={tdiff:+.4f} EQWproxy_term={eqw_term:.4f} medcurve_term={medcurve[-1]:.4f}")
    med,p10,p90=q(fin[:,1]); bs=gg['boot']([dict(trades=tr) for tr in seed_trades]); inc=med-ctrl548_med
    lines=dict(median_gt_144=bool(med>1.44),segments_gt_1=bool(sy['2021-23']>1 and sy['2024-26']>1),
               p10_gt_1=bool(p10>1),inc_gt_02=bool(inc>0.2),boot_gt_1=bool(bs['p10']>1))
    print(f"[{label} FIVE-LINE@0.5%] median={med:.4f}(>1.44:{lines['median_gt_144']}) seg={sy['2021-23']:.4f}/{sy['2024-26']:.4f}(both>1:{lines['segments_gt_1']}) "
          f"p10={p10:.4f}(>1:{lines['p10_gt_1']}) ctrl_med={ctrl548_med:.4f} inc={inc:+.4f}(>0.2:{lines['inc_gt_02']}) "
          f"boot_p10={bs['p10']:.4f} boot_med={bs['median']:.4f} boot_frac_lt1={bs['frac_lt_1']:.4f}(>1:{lines['boot_gt_1']}) pass_count={sum(lines.values())}/5 (reading only, formal_pass=0)")
    return dict(med=med,p10=p10,p90=p90,sy=sy,tw=tw,tdiff=tdiff,lines=lines,boot=bs,inc=inc)

base548_tr=[basket(by5,sd)['trades'] for sd in range(30)]
n_taken_target=sum(1 for tr in base548_tr for x in tr if x['sym'][-6:]=='600641')
print(f"[548-target-taken] seeds_taken={sum(1 for tr in base548_tr if any(x['sym'][-6:]=='600641' for x in tr))}/30 pooled={n_taken_target} "
      f"factor@0.25/0.5/1%="+"/".join(f"{1+target[0]['f']*(target[0]['r']-c):.4f}" for c in COSTS)
      +" (5291 industry-only share of net log=36.94% cited)")
r548_base=report548('548-base',base548_tr); assert abs(r548_base['med']-1.9259)<5e-4
minus548_tr=[basket(by_minus,sd)['trades'] for sd in range(30)]
r548_minus=report548('548-minus-pool',minus548_tr)
# substitutes: taken in minus not in base (per seed set diff), pooled unique
subs=Counter()
for b,m in zip(base548_tr,minus548_tr):
    bset=set((x['i'],x['en']) for x in b)
    for x in m:
        if (x['i'],x['en']) not in bset: subs[(x['sym'][-6:],x['date'],round(x['r'],4))]+=1
print(f"[548-minus-pool substitutes] uniq={len(subs)} pooled={sum(subs.values())} "+" ".join(f"{k[0]}@{k[1]} r={k[2]:+.4f} nseed={v}" for k,v in subs.most_common()))
del548_tr=[[x for x in tr if x['sym'][-6:]!='600641'] for tr in base548_tr]
r548_del=report548('548-delete-only',del548_tr)
print(f"[548-DELTA@0.5%] minus-pool med {r548_base['med']:.4f}->{r548_minus['med']:.4f} ratio={r548_minus['med']/r548_base['med']:.4f} logdiff={np.log(r548_minus['med']/r548_base['med']):+.4f}; "
      f"delete-only med->{r548_del['med']:.4f} ratio={r548_del['med']/r548_base['med']:.4f} logdiff={np.log(r548_del['med']/r548_base['med']):+.4f}")
print("NOTE removal variants are dependence audits, not strategies; no filter/threshold; formal_pass=0; "
      "no parity split-half run (no pass claim); rolling_OOS=UNVERIFIED(not run; paper 0/30)")
