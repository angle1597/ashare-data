#!/usr/bin/env python3
"""5541 行业集中度审计: 62/548/632 候选池(事件层) 申万一级 PIT 行业占比/HHI/净log与负log(回撤)贡献.
SW 映射: workspace/helper2*/**/sw_rows_*.csv 并集 (code,VARYDATE,F004V=申万一级), PIT 取 VARYDATE<=入场日最新一条;
无映射记'未知'不编造. 净log=log(1+r-0.005). 回撤贡献=该行业负净log绝对值占全池负净log总绝对值份额.
池: 62=冻结脚本 build_grid('A') 全部可买候选(含lot0); 548=548b_qturn_events.csv 153笔; 632=冻结脚本 build(5) 全部可买事件.
只审计 formal_pass=0."""
import csv, glob, math, collections, statistics as st

W='/home/hatch/workspace'
# --- SW PIT map ---
sw=collections.defaultdict(list)
files=sorted(glob.glob(f'{W}/helper2*/**/sw_rows_*.csv',recursive=True))
for f in files:
    for r in csv.DictReader(open(f)):
        if r['F004V']: sw[r['code']].append((r['VARYDATE'],r['F004V']))
for c in sw: sw[c]=sorted(set(sw[c]))
print(f'SW files={len(files)} codes={len(sw)} rows={sum(len(v) for v in sw.values())}')
def industry(code,date):
    v=sw.get(code)
    if not v: return '未知'
    best=None
    for d,ind in v:
        if d<=date: best=ind
        else: break
    return best if best else '未知(映射晚于入场)'

def exec_trunc(path,marker):
    src=open(path).read(); src=src[:src.index(marker)]
    g={'__name__':'__main__'}; exec(compile(src,path,'exec'),g); return g

pools={}
# 62
g=exec_trunc(f'{W}/18w-work/62_ld_nextday_stabilize.py','\ngrids = {}')
res=g['build_grid']('A'); days=g['days']
pools['62']=[(days[tr['en']],tr['sym'][-6:],tr['r_entry']) for v in res['trades'].values() for tr in v]
# 548
pools['548']=[(r['date'],r['sym'][-6:],float(r['r'])) for r in csv.DictReader(open(f'{W}/18w-work/548b_qturn_events.csv'))]
# 632
g2=exec_trunc(f'{W}/18w-work/632_bidincseq_lowcold.py','out=dict(funnel=funnel,grids={})')
by,sk=g2['build'](5)
pools['632']=[(tr['date'],tr['sym'][-6:],tr['r']) for v in by.values() for tr in v]

def hhi(counter):
    n=sum(counter.values()); return sum((c/n)**2 for c in counter.values()) if n else float('nan')

for name,ev in pools.items():
    ev=sorted(ev)
    rows=[(d,c,industry(c,d),math.log(max(1+r-0.005,1e-9))) for d,c,r in ev]
    n=len(rows); known=[x for x in rows if not x[2].startswith('未知')]
    cnt=collections.Counter(x[2] for x in rows); cntk=collections.Counter(x[2] for x in known)
    print(f"\n== {name} n={n} {rows[0][0]}..{rows[-1][0]} SW覆盖={len(known)}/{n}={len(known)/n:.4f} 行业数(已知)={len(cntk)}")
    print(f"HHI_含未知={hhi(cnt):.4f} HHI_已知内={hhi(cntk):.4f} 最大单行业(已知)={cntk.most_common(1)[0][0]} {cntk.most_common(1)[0][1]}/{len(known)}={cntk.most_common(1)[0][1]/len(known):.4f}")
    print('top5占比(已知内):',[(k,v,round(v/len(known),4)) for k,v in cntk.most_common(5)])
    # yearly
    for y in sorted(set(x[0][:4] for x in rows)):
        yr=[x for x in rows if x[0][:4]==y]; yk=[x for x in yr if not x[2].startswith('未知')]
        ck=collections.Counter(x[2] for x in yk)
        top=ck.most_common(1)[0] if ck else ('-',0)
        print(f" {y}: n={len(yr)} 覆盖={len(yk)}/{len(yr)} HHI_已知={hhi(ck):.4f} 最大={top[0]} {top[1]}/{len(yk)}={top[1]/max(len(yk),1):.4f} 净log和={sum(x[3] for x in yr):+.4f}")
    # monthly max share (known, months with >=3 known)
    months=collections.defaultdict(list)
    for x in known: months[x[0][:7]].append(x[2])
    mshare=[(m,collections.Counter(v).most_common(1)[0][1]/len(v),len(v),collections.Counter(v).most_common(1)[0][0])
            for m,v in sorted(months.items()) if len(v)>=3]
    if mshare:
        mx=max(mshare,key=lambda x:x[1])
        print(f"逐月(已知>=3月数={len(mshare)}): 最大行业占比 中位={st.median(x[1] for x in mshare):.4f} 最大={mx[1]:.4f}@{mx[0]}({mx[3]},{mx[2]}笔)")
    # industry net log + drawdown(neg log) contribution
    net=collections.defaultdict(float); neg=collections.defaultdict(float)
    for d,c,ind,lg in rows:
        net[ind]+=lg
        if lg<0: neg[ind]+=-lg
    tot_neg=sum(neg.values()); tot_net=sum(net.values())
    print(f"净log总和={tot_net:+.4f} 负log总绝对={tot_neg:.4f}")
    print('净log贡献top3正:',[(k,round(v,4)) for k,v in sorted(net.items(),key=lambda x:-x[1])[:3]])
    print('净log贡献top3负:',[(k,round(v,4)) for k,v in sorted(net.items(),key=lambda x:x[1])[:3]])
    print('回撤贡献top3(负log份额):',[(k,round(v,4),round(v/tot_neg,4)) for k,v in sorted(neg.items(),key=lambda x:-x[1])[:3]])
print('\nformal_pass=0 只审计')
