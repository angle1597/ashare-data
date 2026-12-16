#!/usr/bin/env python3
"""5395 post错位段逐日构成审计(续5390):早/晚错位段逐日收益构成与共同段对照.
5390已给5对早/共/晚三段对数贡献;本项把三段拆到对-日层:每段各10个对-日(offset和=10,
共同日和=10),比逐日贡献分布/段内位置/原始日收益水平/集中度(最大日与最大对占比,HHI)/
日历重复(2024早段两对同源)/去一对与去一日敏感性,并以底层9对各18个对-日作未加权对照.
只审计不改冻结,formal_pass=0,新试验0,不立过滤,不报过线.
5390底稿口径如下(复用其脚本数据入口,只读):
5390 632阻断对post差逐对构成审计(续5385):5对post差来源与底层9对展开.
只审计不改冻结,formal_pass=0,新试验0,不立过滤,不报过线.
口径沿5380/5375:gap=O[en]/Cf[en-1]-1(入场日跳空,开盘买不赚取),intra=Cf[en]/O[en]-1,
net=r_fro-0.005(r_fro=Cf[ex]/O[en]-1,持5日en..en+4),taken=30种子被选中次数.
5对=5笔taken=0被阻断笔 vs 其阻断笔;2024-02-08两笔的阻断笔为2024-02-06同日三笔随机抽一,
按种子数(002168x12/000035x9/603033x9)加权合成阻断侧,另列6个子对明细(共9个底层对).
post逐日构成:post窗=(en,ex]共4个交易日,逐日对数收益log(Cf[t]/Cf[t-1])求和=log(1+post);按日历日分阻断独有早段(en_k+1..en_b)/共同段(en_b+1..ex_k)/被阻断独有晚段(ex_k+1..ex_b),逐日贡献=被阻断日对数收益(不在其post窗记0)-阻断侧种子加权日对数收益(不在其post窗记0),求和恒等于lg_post差.差的构成:算术pp差(net/intra/gap);对数精确分解 log(1+r)=log(1+intra)+log(1+post),
post=Cf[ex]/Cf[en]-1(入场日收盘后至离场),gap不在持有收益内、机械贡献为0.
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

# ---- 冻结basket逐种子复刻(5380同法) ----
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

key=lambda x:(x['en'],x['i']); taken=defaultdict(int)
for trs in fro_trades:
    for x in trs: taken[key(x)]+=1
rows={}
for x in sorted(ev,key=lambda z:(z['en'],z['i'])):
    en,i=x['en'],x['i']
    gap=float(O[en,i]/Cf[en-1,i]-1); intra=float(Cf[en,i]/O[en,i]-1)
    post=float(Cf[x['ex'],i]/Cf[en,i]-1)
    # 精确恒等式:1+r=(1+intra)(1+post);gap不在持有收益内
    assert abs((1+x['r'])-(1+intra)*(1+post))<1e-9,(x['sym'],x['date'])
    rows[key(x)]=dict(date=x['date'],sym=x['sym'],code=x['sym'][-6:],yr=x['yr'],en=en,ex=x['ex'],
                      exdate=days[x['ex']],i=i,gap=gap,intra=intra,post=post,
                      day=(1+gap)*(1+intra)-1,vol_ratio=float(V[en,i]/V[en-1,i]),
                      r_fro=x['r'],net=x['r']-0.005,taken=taken[key(x)],
                      lg_intra=float(np.log1p(intra)),lg_post=float(np.log1p(post)),
                      lg_r=float(np.log1p(x['r'])))
assert all(r['ex']-r['en']==4 for r in rows.values())
zero=sorted([r for r in rows.values() if r['taken']==0],key=lambda r:(r['en'],r['i']))
assert [(r['code'],r['date']) for r in zero]==[('603990','2022-04-27'),('002627','2024-02-08'),('002829','2024-02-08'),
                                               ('600487','2025-04-10'),('002941','2026-11-24')],[(r['code'],r['date']) for r in zero]
assert abs(np.mean([r['net'] for r in zero])-0.104533)<2e-6  # 5380:五笔net均+10.45%
print(f"[5380 REPRODUCED] zero5={[r['code'] for r in zero]} net_mean={np.mean([r['net'] for r in zero]):+.6f} "
      f"blocked_days=2022-04-27,2024-02-08,2025-04-10,2026-11-24")

# ---- 逐对构造:每笔被阻断笔在30种子中的阻断笔集合(种子权重) ----
pairs=[]
for b in zero:
    blk=Counter()
    for sd in range(30):
        assert instr[sd][1][b['en']][0]=='blocked',(b['code'],sd)
        bt=[x for x in instr[sd][0] if x['en']<b['en'] and x['ex']>=b['en']]
        assert len(bt)==1,(b['code'],sd,len(bt))
        blk[key(bt[0])]+=1
    assert sum(blk.values())==30
    # 阻断侧种子加权合成(算术量与对数量均按种子数加权)
    agg={}
    for f in ['gap','intra','post','day','net','vol_ratio','lg_intra','lg_post','lg_r']:
        agg[f]=sum(rows[k][f]*n for k,n in blk.items())/30
    # 入场日差/持仓窗:同日三阻断笔en/ex相同,故对内唯一
    ens={rows[k]['en'] for k in blk}; exs={rows[k]['ex'] for k in blk}
    assert len(ens)==1 and len(exs)==1
    k_en,k_ex=ens.pop(),exs.pop()
    offset=b['en']-k_en
    overlap=max(0,min(b['ex'],k_ex)-max(b['en'],k_en)+1)  # 持仓窗交集交易日数(含两端)
    assert overlap==5-offset and 1<=offset<=3
    cal=(dt.date.fromisoformat(b['date'])-dt.date.fromisoformat(days[k_en])).days
    d={f:b[f]-agg[f] for f in agg}
    # 对数分解恒等:lg_r差 = lg_intra差 + lg_post差(gap差机械贡献0)
    assert abs(d['lg_r']-(d['lg_intra']+d['lg_post']))<1e-9
    pairs.append(dict(b=b,blk=blk,agg=agg,d=d,offset=offset,overlap=overlap,cal=cal,
                      k_en=k_en,k_ex=k_ex))
assert [p['offset'] for p in pairs]==[3,2,2,1,2]
assert [p['overlap'] for p in pairs]==[2,3,3,4,3]
assert abs(np.mean([p['d']['net'] for p in pairs])-(-0.008114))<2e-6  # 5380:与阻断笔差均-0.81pp
print(f"[PAIRS] n_pairs=5 underlying_pairs={sum(len(p['blk']) for p in pairs)} "
      f"offsets={[p['offset'] for p in pairs]} overlaps={[p['overlap'] for p in pairs]} "
      f"net_diff_mean={np.mean([p['d']['net'] for p in pairs]):+.6f}")

# 1) 5对逐对表(阻断侧为种子加权合成;差=被阻断-阻断)
for idx,p in enumerate(pairs,1):
    b,agg,d=p['b'],p['agg'],p['d']
    blk=";".join(f"{rows[k]['code']}@{rows[k]['date']}x{n}" for k,n in sorted(p['blk'].items(),key=lambda kv:-kv[1]))
    print(f"[PAIR{idx}] blocked={b['code']}@{b['date']}->ex{b['exdate']} blocker={blk} blocker_ex={days[p['k_ex']]} "
          f"entry_diff_td={p['offset']} entry_diff_cal={p['cal']} overlap_td={p['overlap']} "
          f"blocked_only_td={5-p['overlap']} blocker_only_td={5-p['overlap']}")
    print(f"  [PAIR{idx} LEVELS] blocked gap={b['gap']:+.4f} intra={b['intra']:+.4f} post={b['post']:+.4f} net={b['net']:+.4f} vol={b['vol_ratio']:.4f} | "
          f"blocker(seedw) gap={agg['gap']:+.4f} intra={agg['intra']:+.4f} post={agg['post']:+.4f} net={agg['net']:+.4f} vol={agg['vol_ratio']:.4f}")
    print(f"  [PAIR{idx} DIFF blocked-blocker] net={d['net']:+.4f} intra={d['intra']:+.4f} gap={d['gap']:+.4f} post={d['post']:+.4f} day={d['day']:+.4f} vol={d['vol_ratio']:+.4f}")
    print(f"  [PAIR{idx} LOG-DECOMP] lg_r_diff={d['lg_r']:+.6f} = lg_intra_diff={d['lg_intra']:+.6f} + lg_post_diff={d['lg_post']:+.6f}; "
          f"gap_diff={d['gap']:+.4f} earned_contrib=0 (buy at open)")

# 2) 底层9对明细(2024两笔x三阻断笔展开,不加权)
print("[SUBPAIRS] underlying blocker/blocked pairs (unweighted):")
for p in pairs:
    b=p['b']
    for k,n in sorted(p['blk'].items(),key=lambda kv:-kv[1]):
        r=rows[k]
        print(f"  [SUBPAIR] blocker={r['code']}@{r['date']}->ex{r['exdate']}(seeds={n}) blocked={b['code']}@{b['date']}->ex{b['exdate']} "
              f"entry_diff_td={b['en']-r['en']} overlap_td={max(0,min(b['ex'],r['ex'])-max(b['en'],r['en'])+1)} "
              f"blocker gap={r['gap']:+.4f} intra={r['intra']:+.4f} post={r['post']:+.4f} net={r['net']:+.4f} vol={r['vol_ratio']:.4f} | "
              f"diff net={b['net']-r['net']:+.4f} intra={b['intra']-r['intra']:+.4f} gap={b['gap']-r['gap']:+.4f} post={b['post']-r['post']:+.4f} "
              f"lg_intra_diff={b['lg_intra']-r['lg_intra']:+.6f} lg_post_diff={b['lg_post']-r['lg_post']:+.6f} "
              f"weight_in_pair={n/30:.4f} weight_in_5pair_mean={n/150:.4f}")

# 3) 5对汇总:差的均值/中位/符号/构成
for f in ['net','intra','gap','post','day','vol_ratio','lg_r','lg_intra','lg_post']:
    a=np.array([p['d'][f] for p in pairs])
    print(f"[DIFF-SUMMARY {f}] mean={a.mean():+.6f} med={np.median(a):+.6f} min={a.min():+.6f} max={a.max():+.6f} "
          f"sum={a.sum():+.6f} pos={int((a>0).sum())}/5 neg={int((a<0).sum())}/5 abs_mean={np.abs(a).mean():.6f}")
for f in ['gap','intra','post','net']:
    print(f"[LEVEL-MEAN {f}] blocked_mean={np.mean([p['b'][f] for p in pairs]):+.6f} "
          f"blocker_seedw_eventmean={np.mean([p['agg'][f] for p in pairs]):+.6f}")
ov=np.array([p['overlap'] for p in pairs],float); off=np.array([p['offset'] for p in pairs],float)
print(f"[OVERLAP] overlap_td list={[int(x) for x in ov]} mean={ov.mean():.4f} med={np.median(ov):.4f} "
      f"share_of_5d_window_mean={ov.mean()/5:.4f} entry_diff_td mean={off.mean():.4f} med={np.median(off):.4f} "
      f"entry_diff_cal list={[p['cal'] for p in pairs]} mean={np.mean([p['cal'] for p in pairs]):.4f}")
# 构成占比:对数差绝对值口径(逐对|lg_intra差|与|lg_post差|之比,及汇总)
ai=np.array([abs(p['d']['lg_intra']) for p in pairs]); ap=np.array([abs(p['d']['lg_post']) for p in pairs])
ag=np.array([abs(p['d']['gap']) for p in pairs]); an=np.array([abs(p['d']['net']) for p in pairs])
print(f"[COMPOSITION] per-pair |lg_intra_diff|/(|lg_intra_diff|+|lg_post_diff|)="
      f"{[round(float(x),4) for x in ai/(ai+ap)]} pooled_share_intra={ai.sum()/(ai.sum()+ap.sum()):.4f} "
      f"pooled_share_post={ap.sum()/(ai.sum()+ap.sum()):.4f}")
print(f"[COMPOSITION-ARITH] abs_mean net_diff={an.mean():.6f} intra_diff={np.abs([p['d']['intra'] for p in pairs]).mean():.6f} "
      f"gap_diff={ag.mean():.6f} post_diff={np.abs([p['d']['post'] for p in pairs]).mean():.6f} "
      f"gap_abs_over_net_abs_pooled={ag.sum()/an.sum():.4f} intra_abs_over_net_abs_pooled="
      f"{np.abs([p['d']['intra'] for p in pairs]).sum()/an.sum():.4f}")
# 符号一致性:gap差/intra差与net差同号对数
for f in ['gap','intra','post']:
    same=sum(1 for p in pairs if np.sign(p['d'][f])==np.sign(p['d']['net']))
    print(f"[SIGN {f}_diff_vs_net_diff] same_sign={same}/5")
# 最大net差对的构成(诊断,不立规则)
pmax=max(pairs,key=lambda p:abs(p['d']['net']))
print(f"[MAX-ABS-NET-DIFF] blocked={pmax['b']['code']}@{pmax['b']['date']} net_diff={pmax['d']['net']:+.4f} "
      f"intra_diff={pmax['d']['intra']:+.4f} gap_diff={pmax['d']['gap']:+.4f} post_diff={pmax['d']['post']:+.4f} "
      f"lg_intra_diff={pmax['d']['lg_intra']:+.6f} lg_post_diff={pmax['d']['lg_post']:+.6f} overlap_td={pmax['overlap']}")

# ---- 5390新增:post差逐日来源(早段独有/共同段/晚段独有)+底层9对post逐日构成 ----
# 复现5385关键数(任务背景):net差均-0.81pp(3正2负)、intra差均-2.41pp、post差均+1.75pp、gap差均+1.76pp、
# 入场差均2.0日、重叠均3.0日、对数post占65.32%
assert abs(np.mean([p['d']['net'] for p in pairs])+0.008114)<2e-6
assert sum(p['d']['net']>0 for p in pairs)==3 and sum(p['d']['net']<0 for p in pairs)==2
assert abs(np.mean([p['d']['intra'] for p in pairs])+0.024072)<2e-6
assert abs(np.mean([p['d']['post'] for p in pairs])-0.017539)<2e-6
assert abs(np.mean([p['d']['gap'] for p in pairs])-0.017554)<2e-6
assert abs(np.mean([p['offset'] for p in pairs])-2.0)<1e-9
assert abs(np.mean([p['overlap'] for p in pairs])-3.0)<1e-9
_ai=sum(abs(p['d']['lg_intra']) for p in pairs); _ap=sum(abs(p['d']['lg_post']) for p in pairs)
assert abs(_ap/(_ai+_ap)-0.6532)<5e-4
print(f"[5385 REPRODUCED] net_diff_mean={np.mean([p['d']['net'] for p in pairs]):+.6f} pos3neg2 "
      f"intra_diff_mean={np.mean([p['d']['intra'] for p in pairs]):+.6f} post_diff_mean={np.mean([p['d']['post'] for p in pairs]):+.6f} "
      f"gap_diff_mean={np.mean([p['d']['gap'] for p in pairs]):+.6f} entry_diff_mean=2.0 overlap_mean=3.0 "
      f"pooled_log_post_share={_ap/(_ai+_ap):.4f}")

def lgret(t,i):
    v=float(np.log(Cf[t,i]/Cf[t-1,i])); assert np.isfinite(v); return v
def dret(t,i):
    v=float(Cf[t,i]/Cf[t-1,i]-1); assert np.isfinite(v); return v

def post_daily(b, blk_items):
    """blk_items=[(row,n_seeds)];返回逐日行与早/共/晚对数贡献和.贡献=被阻断-阻断种子加权."""
    k_en=blk_items[0][0]['en']; k_ex=blk_items[0][0]['ex']
    assert all(r['en']==k_en and r['ex']==k_ex for r,_ in blk_items)
    assert sum(n for _,n in blk_items)==30
    rows_d=[]; seg={'early':0.0,'common':0.0,'late':0.0}
    for t in range(k_en+1, b['ex']+1):
        cat='early' if t<=b['en'] else ('common' if t<=k_ex else 'late')
        bl_lg=lgret(t,b['i']) if t>b['en'] else 0.0
        bl_ret=dret(t,b['i']) if t>b['en'] else None
        bk_lg=sum(n/30*lgret(t,r['i']) for r,n in blk_items) if t<=k_ex else 0.0
        bk_ret=sum(n/30*dret(t,r['i']) for r,n in blk_items) if t<=k_ex else None
        contrib=bl_lg-bk_lg; seg[cat]+=contrib
        rows_d.append(dict(t=t,date=days[t],cat=cat,bl_lg=bl_lg,bk_lg=bk_lg,contrib=contrib,
                           bl_ret=bl_ret,bk_ret=bk_ret))
    return rows_d,seg

pair_seg=[]; pair_daily=[]
for idx,p in enumerate(pairs,1):
    b=p['b']; blk_items=[(rows[k],n) for k,n in sorted(p['blk'].items(),key=lambda kv:-kv[1])]
    rd,seg=post_daily(b,blk_items); pair_seg.append(seg); pair_daily.append(rd)
    assert abs(sum(x['contrib'] for x in rd)-p['d']['lg_post'])<1e-9
    assert abs(seg['early']+seg['common']+seg['late']-p['d']['lg_post'])<1e-9
    # post窗天数:各4日;共同post日=max(0,4-offset);独有各offset日
    assert len([x for x in rd if x['cat']=='early'])==p['offset']
    assert len([x for x in rd if x['cat']=='late'])==p['offset']
    assert len([x for x in rd if x['cat']=='common'])==4-p['offset']
    print(f"[POST-PAIR{idx}] blocked={b['code']} post={b['post']:+.4f} lg_post={b['lg_post']:+.6f} "
          f"blocker_seedw post={p['agg']['post']:+.4f} lg_post={p['agg']['lg_post']:+.6f} "
          f"post_diff_pp={p['d']['post']:+.4f} lg_post_diff={p['d']['lg_post']:+.6f} "
          f"entry_diff_td={p['offset']} exit_diff_td={b['ex']-p['k_ex']} exit_diff_cal={(dt.date.fromisoformat(b['exdate'])-dt.date.fromisoformat(days[p['k_ex']])).days} "
          f"hold_overlap_td={p['overlap']} post_common_td={4-p['offset']} post_only_each_td={p['offset']}")
    for x in rd:
        print(f"  [POST-DAY{idx}] {x['date']} cat={x['cat']} blocked_ret={('%+.4f'%x['bl_ret']) if x['bl_ret'] is not None else 'NA'} "
              f"blocker_seedw_ret={('%+.4f'%x['bk_ret']) if x['bk_ret'] is not None else 'NA'} "
              f"blocked_lg={x['bl_lg']:+.6f} blocker_seedw_lg={x['bk_lg']:+.6f} contrib_lg={x['contrib']:+.6f}")
    tot_abs=sum(abs(seg[c]) for c in seg)
    print(f"  [POST-SEG{idx}] early_blocker_only_lg={seg['early']:+.6f} common_lg={seg['common']:+.6f} "
          f"late_blocked_only_lg={seg['late']:+.6f} misalign_early_plus_late_lg={seg['early']+seg['late']:+.6f} "
          f"abs_share early={abs(seg['early'])/tot_abs:.4f} common={abs(seg['common'])/tot_abs:.4f} late={abs(seg['late'])/tot_abs:.4f}")
    mx=max(rd,key=lambda x:abs(x['contrib']))
    print(f"  [POST-MAXDAY{idx}] date={mx['date']} cat={mx['cat']} contrib_lg={mx['contrib']:+.6f} "
          f"share_of_abs_daily_contrib={abs(mx['contrib'])/sum(abs(x['contrib']) for x in rd):.4f}")

for c in ['early','common','late']:
    a=np.array([s[c] for s in pair_seg])
    print(f"[POST-SEG-SUMMARY {c}] mean={a.mean():+.6f} med={np.median(a):+.6f} sum={a.sum():+.6f} "
          f"pos={int((a>0).sum())}/5 neg={int((a<0).sum())}/5 abs_mean={np.abs(a).mean():.6f} abs_sum={np.abs(a).sum():.6f}")
_mis=np.array([s['early']+s['late'] for s in pair_seg]); _com=np.array([s['common'] for s in pair_seg])
_lgp=np.array([p['d']['lg_post'] for p in pairs])
print(f"[POST-SEG-SUMMARY misalign] mean={_mis.mean():+.6f} med={np.median(_mis):+.6f} sum={_mis.sum():+.6f} "
      f"pos={int((_mis>0).sum())}/5 neg={int((_mis<0).sum())}/5 abs_mean={np.abs(_mis).mean():.6f}")
print(f"[POST-SEG-CHECK] mean_early+mean_common+mean_late={np.mean([s['early'] for s in pair_seg])+np.mean([s['common'] for s in pair_seg])+np.mean([s['late'] for s in pair_seg]):+.6f} "
      f"mean_lg_post_diff={_lgp.mean():+.6f}")
_abs_seg={c:sum(abs(s[c]) for s in pair_seg) for c in ['early','common','late']}
print(f"[POST-SEG-ABSSHARE pooled] early={_abs_seg['early']/sum(_abs_seg.values()):.4f} common={_abs_seg['common']/sum(_abs_seg.values()):.4f} "
      f"late={_abs_seg['late']/sum(_abs_seg.values()):.4f} misalign_abs_over_common_plus_misalign_abs="
      f"{np.abs(_mis).sum()/(np.abs(_mis).sum()+np.abs(_com).sum()):.4f}")
# 与post差同号:错位段/共同段
for tag,a in [('misalign',_mis),('common',_com)]:
    print(f"[SIGN post_{tag}_vs_lg_post_diff] same_sign={sum(1 for x,y in zip(a,_lgp) if np.sign(x)==np.sign(y))}/5")

# 底层9对post逐日构成(不加权;权重另列)
print("[SUBPAIR-POST] underlying 9 pairs post daily decomposition (unweighted):")
sub=[]
for pi,p in enumerate(pairs,1):
    b=p['b']
    for k,n in sorted(p['blk'].items(),key=lambda kv:-kv[1]):
        r=rows[k]; rd,seg=post_daily(b,[(r,30)])
        assert abs(seg['early']+seg['common']+seg['late']-(b['lg_post']-r['lg_post']))<1e-9
        sub.append((pi,b,r,n,seg,rd))
        print(f"  [SUBPAIR-POST pair{pi}] blocker={r['code']}@{r['date']}(seeds={n},w_in_pair={n/30:.4f},w_in_5mean={n/150:.4f}) "
              f"blocked={b['code']}@{b['date']} diff net={b['net']-r['net']:+.4f} intra={b['intra']-r['intra']:+.4f} post={b['post']-r['post']:+.4f} "
              f"lg_post_diff={b['lg_post']-r['lg_post']:+.6f} early_lg={seg['early']:+.6f} common_lg={seg['common']:+.6f} late_lg={seg['late']:+.6f} "
              f"misalign_lg={seg['early']+seg['late']:+.6f}")
assert len(sub)==9
# 002829三子对符号翻转复核(5385)
_s829=[b['net']-r['net'] for pi,b,r,n,seg,rd in sub if b['code']=='002829']
assert len(_s829)==3 and min(_s829)<0<max(_s829)
print(f"[002829 SUBPAIR NET-DIFFS] {[round(float(x),4) for x in _s829]} sign_flip=True")
# 9对未加权汇总(仅描述,不替代5对种子加权口径)
for f in ['net','intra','post']:
    a=np.array([b[f]-r[f] for pi,b,r,n,seg,rd in sub])
    print(f"[SUBPAIR9-SUMMARY {f}_diff unweighted] mean={a.mean():+.6f} med={np.median(a):+.6f} pos={int((a>0).sum())}/9 neg={int((a<0).sum())}/9 abs_mean={np.abs(a).mean():.6f}")
for c in ['early','common','late']:
    a=np.array([seg[c] for pi,b,r,n,seg,rd in sub])
    print(f"[SUBPAIR9-POSTSEG {c}] mean={a.mean():+.6f} med={np.median(a):+.6f} pos={int((a>0).sum())}/9 neg={int((a<0).sum())}/9 abs_mean={np.abs(a).mean():.6f}")

# ---- 5395新增:错位段逐日构成与共同段对照(对-日层) ----
# 复现5390三段关键数
assert abs(np.mean([s['early'] for s in pair_seg])+0.055546)<2e-6
assert abs(np.mean([s['common'] for s in pair_seg])-0.023026)<2e-6
assert abs(np.mean([s['late'] for s in pair_seg])-0.048108)<2e-6
assert abs(np.mean([s['early']+s['late'] for s in pair_seg])+0.007437)<2e-6
assert abs(np.abs(_mis).sum()/(np.abs(_mis).sum()+np.abs(_com).sum())-0.6153)<5e-4
print(f"[5390 REPRODUCED] seg_mean early={np.mean([s['early'] for s in pair_seg]):+.6f} "
      f"common={np.mean([s['common'] for s in pair_seg]):+.6f} late={np.mean([s['late'] for s in pair_seg]):+.6f} "
      f"misalign_mean={_mis.mean():+.6f} misalign_abs_share=0.6153 lg_post_diff_mean={_lgp.mean():+.6f}")
# 摊平对-日:段内位置pos(1..段长);rel=相对被阻断入场日的交易日距离(t-en_b)
flat=[]
for idx,(p,rd) in enumerate(zip(pairs,pair_daily),1):
    poscnt=Counter()
    for x in rd:
        poscnt[x['cat']]+=1
        flat.append(dict(pair=idx,blocked=p['b']['code'],date=x['date'],cat=x['cat'],pos=poscnt[x['cat']],
                         rel=x['t']-p['b']['en'],contrib=x['contrib'],bl_lg=x['bl_lg'],bk_lg=x['bk_lg'],
                         bl_ret=x['bl_ret'],bk_ret=x['bk_ret']))
assert len(flat)==30
for c in ['early','common','late']:
    assert sum(1 for x in flat if x['cat']==c)==10,c  # offset和=10,共同日和=10
print(f"[PAIR-DAYS] total=30 early=10 common=10 late=10 (offsets={[p['offset'] for p in pairs]},sum=10)")
_tot_abs_daily=sum(abs(x['contrib']) for x in flat)
for c in ['early','common','late']:
    xs=[x for x in flat if x['cat']==c]; a=np.array([x['contrib'] for x in xs])
    top=sorted(xs,key=lambda x:-abs(x['contrib']))
    shares=np.abs(a)/np.abs(a).sum()
    print(f"[DAY-CAT {c}] n_pairdays=10 contrib_sum={a.sum():+.6f} contrib_mean_per_day={a.mean():+.6f} "
          f"med={np.median(a):+.6f} sample_std={a.std(ddof=1):.6f} min={a.min():+.6f} max={a.max():+.6f} "
          f"pos={int((a>0).sum())}/10 neg={int((a<0).sum())}/10 abs_mean_per_day={np.abs(a).mean():.6f} "
          f"abs_sum={np.abs(a).sum():.6f} share_of_all30_abs_daily={np.abs(a).sum()/_tot_abs_daily:.4f} "
          f"top1_abs_share_in_cat={shares.max():.4f} top2_abs_share_in_cat={np.sort(shares)[-2:].sum():.4f} "
          f"hhi_abs_shares={float((shares**2).sum()):.4f}")
    for r,x in enumerate(top[:3],1):
        print(f"  [DAY-CAT {c} TOP{r}] pair{x['pair']} blocked={x['blocked']} {x['date']} pos={x['pos']} rel_to_blocked_en={x['rel']:+d} "
              f"contrib_lg={x['contrib']:+.6f} abs_share_in_cat={abs(x['contrib'])/np.abs(a).sum():.4f}")
    # 原始日收益水平(早段只有阻断侧在post窗,晚段只有被阻断侧,共同段两侧都在)
    if c in ('early','common'):
        bk=np.array([x['bk_lg'] for x in xs]); bkr=np.array([x['bk_ret'] for x in xs])
        print(f"  [DAY-CAT {c} BLOCKER-LEVEL] blocker_lg_mean_per_day={bk.mean():+.6f} med={np.median(bk):+.6f} "
              f"blocker_ret_mean_per_day={bkr.mean():+.6f} up_days={int((bkr>0).sum())}/10 down_days={int((bkr<0).sum())}/10")
    if c in ('late','common'):
        bl=np.array([x['bl_lg'] for x in xs]); blr=np.array([x['bl_ret'] for x in xs])
        print(f"  [DAY-CAT {c} BLOCKED-LEVEL] blocked_lg_mean_per_day={bl.mean():+.6f} med={np.median(bl):+.6f} "
              f"blocked_ret_mean_per_day={blr.mean():+.6f} up_days={int((blr>0).sum())}/10 down_days={int((blr<0).sum())}/10")
    # 段绝对量在5对间的集中度 + 对内最大日占对内段逐日绝对和
    segabs=np.array([abs(s[c]) for s in pair_seg])
    print(f"  [DAY-CAT {c} PAIR-CONC] seg_abs_by_pair={[round(float(v),6) for v in segabs]} "
          f"top_pair={int(segabs.argmax())+1} top_pair_share_of_seg_abs_sum={segabs.max()/segabs.sum():.4f}")
    mxshare=[]
    for idx in range(1,6):
        px=[x for x in xs if x['pair']==idx]
        mxshare.append(max(abs(x['contrib']) for x in px)/sum(abs(x['contrib']) for x in px))
    print(f"  [DAY-CAT {c} WITHIN-PAIR-MAXDAY] maxday_share_of_pair_cat_abs_daily by_pair={[round(float(v),4) for v in mxshare]} "
          f"mean={np.mean(mxshare):.4f}")
# 错位段合并20对-日 vs 共同段10对-日(逐日口径)
_mis_days=np.array([x['contrib'] for x in flat if x['cat'] in ('early','late')])
_com_days=np.array([x['contrib'] for x in flat if x['cat']=='common'])
for tag,a in [('misalign20',_mis_days),('common10',_com_days)]:
    print(f"[DAY-POOL {tag}] n={len(a)} sum={a.sum():+.6f} mean_per_day={a.mean():+.6f} med={np.median(a):+.6f} "
          f"sample_std={a.std(ddof=1):.6f} pos={int((a>0).sum())}/{len(a)} abs_mean_per_day={np.abs(a).mean():.6f}")
# 段内位置构成(pos=段内第几天;早段pos大=越接近被阻断入场日,晚段pos1=阻断离场后首日)
for c in ['early','common','late']:
    for pos in sorted({x['pos'] for x in flat if x['cat']==c}):
        xs=[x for x in flat if x['cat']==c and x['pos']==pos]; a=np.array([x['contrib'] for x in xs])
        print(f"[DAY-POS {c} pos{pos}] n={len(a)} contrib_sum={a.sum():+.6f} mean={a.mean():+.6f} "
              f"pos_sign={int((a>0).sum())}/{len(a)} pairs={[x['pair'] for x in xs]} dates={[x['date'] for x in xs]}")
# 日历重复:同日期在多对出现(2024对2/3同阻断窗;早段贡献同源同值,共/晚段被阻断笔不同)
for c in ['early','common','late']:
    dc=Counter(x['date'] for x in flat if x['cat']==c)
    dup={d:n for d,n in dc.items() if n>1}
    print(f"[DAY-CAL {c}] pairdays=10 unique_dates={len(dc)} duplicated_dates={dup}")
_early_by_date={}
for x in flat:
    if x['cat']=='early':
        if x['date'] in _early_by_date: assert abs(_early_by_date[x['date']]-x['contrib'])<1e-12
        _early_by_date[x['date']]=x['contrib']
_win=sorted({(p['k_en'],p['k_ex']) for p in pairs})
assert len(_win)==4  # 对2/3共用2024-02-06阻断窗
_early_win=[pair_seg[i]['early'] for i in [0,1,3,4]]  # 每 distinct 阻断窗取一对
print(f"[DAY-CAL early-dedup] unique_dates={len(_early_by_date)} contrib_sum_unique_dates={sum(_early_by_date.values()):+.6f} "
      f"mean_per_unique_date={np.mean(list(_early_by_date.values())):+.6f} distinct_blocker_windows=4 "
      f"early_seg_by_window={[round(float(v),6) for v in _early_win]} mean_per_window={np.mean(_early_win):+.6f} "
      f"(vs 5-pair mean={np.mean([s['early'] for s in pair_seg]):+.6f},2024 window counted twice)")
# 段累计算术水平:早段阻断侧累计=exp(-early)-1,晚段被阻断累计=exp(late)-1,共同段比值=exp(common)-1
for tag,vals_ in [('blocker_early_cumret',[float(np.exp(-s['early'])-1) for s in pair_seg]),
                  ('blocked_late_cumret',[float(np.exp(s['late'])-1) for s in pair_seg]),
                  ('common_ratio',[float(np.exp(s['common'])-1) for s in pair_seg])]:
    a=np.array(vals_)
    print(f"[SEG-CUM {tag}] by_pair={[round(float(v),6) for v in a]} mean={a.mean():+.6f} med={np.median(a):+.6f} pos={int((a>0).sum())}/5")
# 去一对敏感性(段均值,描述性)
for c in ['early','common','late','misalign','lg_post']:
    full=np.array([s[c] if c in s else (s['early']+s['late'] if c=='misalign' else p['d']['lg_post'])
                   for s,p in zip(pair_seg,pairs)])
    lopo=[float(np.delete(full,i).mean()) for i in range(5)]
    print(f"[LOPO {c}] full_mean={full.mean():+.6f} leave_one_pair_out_means={[round(v,6) for v in lopo]} "
          f"min={min(lopo):+.6f} max={max(lopo):+.6f} sign_flips_vs_full={sum(1 for v in lopo if np.sign(v)!=np.sign(full.mean()))}/5")
# 去一日影响:段总和去掉最大绝对日后/5(与5对段均值同分母)
for c in ['early','common','late']:
    xs=[x for x in flat if x['cat']==c]; tot=sum(x['contrib'] for x in xs)
    mx=max(xs,key=lambda x:abs(x['contrib']))
    print(f"[LODO {c}] seg_mean={tot/5:+.6f} max_abs_day=pair{mx['pair']}@{mx['date']} contrib={mx['contrib']:+.6f} "
          f"influence_on_seg_mean={mx['contrib']/5:+.6f} seg_mean_without_that_day={(tot-mx['contrib'])/5:+.6f}")
# 子集描述:剔2024两对(对2/3,同阻断窗)/剔对1(offset=3唯一)
for tag,keep in [('ex_2024_pairs23',[0,3,4]),('ex_pair1',[1,2,3,4])]:
    print(f"[SUBSET {tag}] n_pairs={len(keep)} "+" ".join(
        f"{c}_mean={np.mean([pair_seg[i][c] for i in keep]):+.6f}" for c in ['early','common','late'])+
        f" misalign_mean={np.mean([pair_seg[i]['early']+pair_seg[i]['late'] for i in keep]):+.6f} "
        f"lg_post_diff_mean={np.mean([pairs[i]['d']['lg_post'] for i in keep]):+.6f}")
# 底层9对逐日池(未加权,每段18对-日;2024六子对同日重复计,仅描述)
subflat=[]
for pi,b,r,n,seg,rd in sub:
    for x in rd:
        subflat.append(dict(pair=pi,blocker=r['code'],blocked=b['code'],date=x['date'],cat=x['cat'],contrib=x['contrib']))
for c in ['early','common','late']:
    xs=[x for x in subflat if x['cat']==c]; a=np.array([x['contrib'] for x in xs])
    assert len(xs)==18
    top=max(xs,key=lambda x:abs(x['contrib']))
    print(f"[SUB9-DAY-CAT {c}] n_pairdays=18 contrib_sum={a.sum():+.6f} mean_per_day={a.mean():+.6f} med={np.median(a):+.6f} "
          f"sample_std={a.std(ddof=1):.6f} pos={int((a>0).sum())}/18 abs_mean_per_day={np.abs(a).mean():.6f} "
          f"top_day=pair{top['pair']} {top['blocker']}->{top['blocked']}@{top['date']} contrib={top['contrib']:+.6f} "
          f"top1_abs_share={abs(top['contrib'])/np.abs(a).sum():.4f}")

# P2表所需:段/年/周t(沿5380)
for y in range(2021,2027):
    vf=vals([[x for x in trs if x['yr']==y] for trs in fro_trades],0.005)
    vp=vals([[x for x in trs if x['yr']==y] for trs in pair_trades],0.005)
    print(f"[YEAR {y}] events={sum(r['yr']==y for r in rows.values())} frozen_med@0.5%={np.median(vf):.4f} paired_med@0.5%={np.median(vp):.4f}")
for tag,m in [("2021-23",lambda y:y<=2023),("2024-26",lambda y:y>=2024)]:
    vf=vals([[x for x in trs if m(x['yr'])] for trs in fro_trades],0.005)
    vp=vals([[x for x in trs if m(x['yr'])] for trs in pair_trades],0.005)
    print(f"[SEG {tag}] events={sum(m(r['yr']) for r in rows.values())} frozen_med@0.5%={np.median(vf):.4f} paired_med@0.5%={np.median(vp):.4f}")
def weekly_t(evs):
    wk=defaultdict(list)
    for x in evs: wk[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x['r']-0.005)
    w=np.array([np.mean(wk[k]) for k in sorted(wk)])
    return len(w), float(w.mean()/(w.std(ddof=1)/np.sqrt(len(w))))
for tag,evs in [("FROZEN",ev),("A-PAIRED",[alt_trade(x) for x in ev])]:
    nw,t=weekly_t(evs); rs=np.array([x['r']-0.005 for x in evs])
    print(f"[EVENT {tag}] n=35 net_mean@0.5%={rs.mean():+.6f} event_weeks={nw} weekly_t={t:+.4f}")
print(f"[RANGE] events {min(r['date'] for r in rows.values())}..{max(r['date'] for r in rows.values())}")
print("formal_pass=0 (632 post misalignment-segment daily composition audit only; frozen unchanged, no filter, paper HOLD 0/30)")
print("DONE 5395")
