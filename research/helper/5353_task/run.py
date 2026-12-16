#!/usr/bin/env python3
"""5353 信号拥挤度与换手: 候选当日换手分布与结果关系, 只记录事实.
本地无真换手字段(5282已核: OCHLV only, 无流通股本, 真换手未核实).
代理口径(事前写死, 描述性分桶, 不立过滤/不选阈值):
 pa1 = 信号日单日成交额 AMT=Cf*V 在当日 elig 横截面分位(62 elig口径同5200);
 pa20= 20日均成交额 amt20 同口径分位(62冻结过滤即 pa20<=0.2);
 ratio= AMT/amt20 (当日相对20日均, 放量倍数代理);
 crowd= 同信号日候选数(62: mask当日总数, 非爆发<=20; 548/632: 同入场日事件数).
时点防未来: 62取信号日T=ent-1; 548/632取入场日前一交易日 en-1(入场开盘前已知).
结果: 62为30种子池化逐笔毛收益(持10日, 净=毛-成本, 主读0.5%; 池化含种子重复,
 另报逐种子高低五分位配对差t); 548/632为全部可买事件毛收益r(持5日, 非篮子选中).
分桶: 62五分位(池化样本分位切, 描述性含全样本信息不可作事前过滤);
 548/632三分位(632仅35事件, 薄); crowd固定箱 62:[1-2,3-4,5-7,8-20], 548/632:[1,2,>=3].
Spearman为池化/事件级描述性相关, 62池化依赖使显著性未核实, 不报p.
冻结口径复用5200(62)/18w-work 548/632 build(5); formal_pass=0, 不改冻结不报过线."""
import numpy as np

def ranks(x):
    o=np.argsort(np.argsort(x)); return o.astype(float)
def spear(x,y):
    m=np.isfinite(x)&np.isfinite(y)
    return float(np.corrcoef(ranks(x[m]),ranks(y[m]))[0,1]),int(m.sum())
def dist(tag,x):
    x=x[np.isfinite(x)]
    q=np.percentile(x,[10,25,50,75,90])
    print(f"DIST {tag} n={len(x)} p10={q[0]:.4f} p25={q[1]:.4f} p50={q[2]:.4f} p75={q[3]:.4f} p90={q[4]:.4f} mean={x.mean():.4f}")
def buckets(tag,x,gross,nb,seed=None):
    m=np.isfinite(x); x,gross=x[m],gross[m]
    if seed is not None: seed=seed[m]
    qs=np.percentile(x,[100*i/nb for i in range(1,nb)])
    grp=np.searchsorted(qs,x,side='left')
    print(f"BUCKET {tag} cuts="+" ".join(f"{q:.4f}" for q in qs)+f" spearman_vs_gross={spear(x,gross)[0]:+.4f} n={spear(x,gross)[1]}")
    means=[]
    for g in range(nb):
        sel=grp==g; gg=gross[sel]; means.append(gg.mean()-0.005)
        print(f"  q{g+1} n={sel.sum()} feat_med={np.median(x[sel]):.4f} net_mean@0.25/0.5/1%={gg.mean()-0.0025:+.6f}/{gg.mean()-0.005:+.6f}/{gg.mean()-0.01:+.6f} net_med@0.5%={np.median(gg)-0.005:+.6f} win@0.5%={(gg>0.005).mean():.4f}")
    print(f"  top-bottom net_mean_diff@0.5%={means[-1]-means[0]:+.6f}")
    if seed is not None:
        diffs=[]
        for k in range(30):
            hi=gross[(seed==k)&(grp==nb-1)]; lo=gross[(seed==k)&(grp==0)]
            if len(hi) and len(lo): diffs.append(hi.mean()-lo.mean())
        diffs=np.array(diffs)
        print(f"  per_seed_paired_top-bottom mean={diffs.mean():+.6f} sd={diffs.std(ddof=1):.6f} t={diffs.mean()/(diffs.std(ddof=1)/np.sqrt(len(diffs))):+.4f} nseeds={len(diffs)}")
def crowd_buckets(tag,crowd,gross,bins):
    print(f"CROWD {tag} spearman_vs_gross={spear(crowd.astype(float),gross)[0]:+.4f} n={len(gross)}")
    for lo,hi in bins:
        sel=(crowd>=lo)&(crowd<=hi)
        if not sel.any(): print(f"  crowd{lo}-{hi} n=0"); continue
        gg=gross[sel]
        print(f"  crowd{lo}-{hi} n={sel.sum()} share={sel.mean():.4f} net_mean@0.5%={gg.mean()-0.005:+.6f} net_med@0.5%={np.median(gg)-0.005:+.6f} win@0.5%={(gg>0.005).mean():.4f}")

# ===== 62 (5200 engine, prints panel/replica/seg/year/weekly) =====
src=open('/home/hatch/workspace/5200_task/run.py').read()
g={}; exec(src[:src.index('# --- stratification')],g)
o,mask,elig,AMT,amt20,pct,days=g['o'],g['mask'],g['elig'],g['AMT'],g['amt20'],g['pct'],g['days']
print("TURNOVER true field: NOT in cache (OCHLV only, 5282 verified); proxy=amt pctile UNVERIFIED as turnover")
pa1,pa20=pct(AMT),pct(amt20)
ratio=np.where(amt20>0,AMT/np.where(amt20>0,amt20,1),np.nan)
tr=o['trades']; seed=np.array([x[0] for x in tr]); ent=np.array([x[1] for x in tr])
idx=np.array([x[3] for x in tr]); gross=np.array([x[4] for x in tr]); sig=ent-1
crowd_all=mask.sum(1)
print(f"[62 TRADES pooled30] n={len(tr)} per_seed_med={np.median(o['ntr']):.0f} gross_mean={gross.mean():+.6f} net_mean@0.5%={gross.mean()-0.005:+.6f} win@0.5%={(gross>0.005).mean():.4f}")
# unique candidate pool (non-burst entry-eligible, as in run())
s,e=o['s'],o['e']; cand=[]
for t in range(s,e):
    if int(mask[t-1].sum())>20: continue
    ii=np.where(mask[t-1]&g['traded'][t]&~g['luS'][t]&elig[t])[0]
    cand += [(t-1,int(i)) for i in ii]
cs=np.array([c[0] for c in cand]); ci=np.array([c[1] for c in cand])
print(f"[62 CANDIDATE POOL unique] n={len(cand)} sigdays_with_cand={len(np.unique(cs))} burst_days_excluded={o['burst']}/{o['sigdays']}")
for tag,x in [("62cand pa1",pa1[cs,ci]),("62cand pa20",pa20[cs,ci]),("62cand ratio",ratio[cs,ci]),("62cand crowd",crowd_all[cs].astype(float))]:
    dist(tag,x)
for tag,x in [("62trade pa1",pa1[sig,idx]),("62trade pa20",pa20[sig,idx]),("62trade ratio",ratio[sig,idx]),("62trade crowd",crowd_all[sig].astype(float))]:
    dist(tag,x)
buckets("62 pa1 quintile",pa1[sig,idx],gross,5,seed)
buckets("62 pa20 quintile",pa20[sig,idx],gross,5,seed)
buckets("62 ratio quintile",ratio[sig,idx],gross,5,seed)
crowd_buckets("62",crowd_all[sig],gross,[(1,2),(3,4),(5,7),(8,20)])

# ===== 548 / 632 events =====
for name,path,expect_n,expect_med in [
        ('548','/home/hatch/workspace/18w-work/548_qturn_lowcold.py',153,1.9259),
        ('632','/home/hatch/workspace/18w-work/632_bidincseq_lowcold.py',35,1.5274)]:
    src=open(path).read(); gg={}
    exec(src[:src.index('out=dict(funnel=funnel')],gg)
    assert gg['days']==days
    by,sk=gg['build'](5); ev=[x for v in by.values() for x in v]
    assert len(ev)==expect_n, (name,len(ev))
    runs=[gg['basket'](by,sd) for sd in range(30)]
    for c in (0.0025,0.005,0.01):
        vals=[]
        for r in runs:
            v=1.0
            for x in r['trades']: v*=1+x['f']*(x['r']-c)
            vals.append(v)
        print(f"[{name} BASKET] cost{c*100:.2f}% med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} p90={np.percentile(vals,90):.4f}")
    assert abs(float(np.median([r['terminal'] for r in runs]))-expect_med)<5e-4
    en=np.array([x['en'] for x in ev]); ii=np.array([x['i'] for x in ev]); r=np.array([x['r'] for x in ev])
    pre=en-1; crowd=np.array([len(by[x['en']]) for x in ev])
    print(f"[{name} EVENTS] n={len(ev)} entry_days={len(by)} gross_mean={r.mean():+.6f} net_mean@0.5%={r.mean()-0.005:+.6f} net_med@0.5%={np.median(r)-0.005:+.6f} win@0.5%={(r>0.005).mean():.4f} skips={sk}")
    for tag,x in [(f"{name} pa1(pre)",pa1[pre,ii]),(f"{name} pa20(pre)",pa20[pre,ii]),
                  (f"{name} ratio(pre)",ratio[pre,ii]),(f"{name} crowd",crowd.astype(float))]:
        dist(tag,x)
    print(f"[{name} pa1 missing] nan={int((~np.isfinite(pa1[pre,ii])).sum())}/{len(ev)} (pre-day not in 62 elig set -> pctile nan)")
    buckets(f"{name} pa1 tercile",pa1[pre,ii],r,3)
    buckets(f"{name} ratio tercile",ratio[pre,ii],r,3)
    crowd_buckets(name,crowd,r,[(1,1),(2,2),(3,999)])
print("TRIALS: 0 new parameter sets (descriptive buckets only, cuts from sample quantiles, no selection); cumulative historical trials unverified")
print("formal_pass=0 (crowding/turnover-proxy fact audit only, no filter, freeze unchanged, no pass report)")
