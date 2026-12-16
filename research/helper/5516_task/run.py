#!/usr/bin/env python3
"""5516 62强制双峰日构成审计(续5511): 2021集中段(3/4/5/9月)50候选日中
22天全强制/26天零强制/2天居中的逐日构成, 只审计不立过滤, formal_pass=0.
口径沿5511/5506/5200: 62 T信号T+1收盘买, 8槽持10日, 候选>20爆发日不进槽,
30种子池化. 候选日=cands[t]非空; free=离场后入场前空槽; cl=候选剔已持仓;
强制种子日=free>0且0<cl<=free; 部分=cl>free>0; 全强制日=30种子全强制;
零强制日=0种子强制; 居中日=1-29种子强制. 满复制=唯一(入场日,股票)事件mult=30.
本项新增: 集中段50候选日按强制种子数三类逐日构成——月×类矩阵、三类候选/
free/cl/重叠/种子日状态/picks/唯一/满复制、零强制日子类型(全无空槽/全cl=0/
部分主导/混合, 按种子日状态构成事后记账)、居中2天明细、全强制日唯一例外、
候选规模档×类(描述档, 非过滤)、类间时序转换; 对照6月与余五月同口径三类.
经济量沿5511继承, 本脚本不重跑(报告标未核实).
数据: ~/workspace/5200_task/run.py 冻结面板(exec stratification之前, stdout抑制),
~/workspace/18w-work/turn_aligned_v2.npz 同网格断言(沿5511)."""
import contextlib, io, warnings
warnings.filterwarnings('ignore')
from collections import Counter, defaultdict
import numpy as np

src = open('/home/hatch/workspace/5200_task/run.py').read()
g = {}
with contextlib.redirect_stdout(io.StringIO()):
    exec(src[:src.index('# --- stratification')], g)
o, days, syms = g['o'], g['days'], g['syms']
traded, mask, elig = g['traded'], g['mask'], g['elig']
P, luS, dnS = g['P'], g['luS'], g['dnS']
tz = np.load('/home/hatch/workspace/18w-work/turn_aligned_v2.npz', allow_pickle=True)
assert list(tz['days']) == days and list(tz['syms']) == syms
s, e = o['s'], o['e']
cands, burst = [None]*len(days), set()
for t in range(s, e):
    if int(mask[t-1].sum()) > 20:
        burst.add(t); continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cands[t] = idx

trades, sd, terminal_open = [], [], 0
for k in range(30):
    rng = np.random.default_rng(k)
    cap = np.full(8, 1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
    for t in range(s, e+1):
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (traded[t,i] and not dnS[t,i] or t == e):
                r = P[t,i]/P[ent[j],i]-1
                cap[j] *= (1+r-0.005); hold[j] = -1
                trades.append((k,j,ent[j],t,i))
        if t < e:
            free = [j for j in range(8) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            if cands[t] is not None:
                cl = [i for i in cands[t] if i not in held]
                overlap = len(cands[t])-len(cl)
            else:
                cl, overlap = [], 0
            forced = bool(free) and 0 < len(cl) <= len(free)
            pick = []
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+10
            sd.append(dict(k=k,t=t,free=len(free),cl=len(cl),
                           cand=len(cands[t]) if cands[t] is not None else 0,
                           overlap=overlap,picks=len(pick),forced=forced))
    terminal_open += sum(1 for j in range(8) if hold[j] >= 0)

ev = defaultdict(list)
for n,x in enumerate(trades): ev[(x[2],x[4])].append(n)
EV = [dict(t=t,i=i,mult=len(ns),year=int(days[t][:4]),month=int(days[t][5:7]))
      for (t,i),ns in ev.items()]
sd_by_t, ev_by_t = defaultdict(list), defaultdict(list)
for r in sd: sd_by_t[r['t']].append(r)
for x in EV: ev_by_t[x['t']].append(x)
SEG = {3,4,5,9}

# --- 复现5511锚点 ---
assert len(trades)==27342 and len(EV)==3123
assert sum(x['mult']==30 for x in EV)==270 and terminal_open==90
seg_ev = [x for x in EV if x['year']==2021 and x['month'] in SEG]
assert (len(seg_ev), sum(x['mult']==30 for x in seg_ev)) == (46,38)
print(f"REPLICA pooled_closed={len(trades)} uniq={len(EV)} full30=270 "
      f"terminal_open={terminal_open} seg_uniq=46 seg_full=38 rate=0.8261 CHECK_OK")

def state(r):
    if r['forced']: return 'forced'
    if r['free']==0: return 'nofree'
    if r['cl']==0: return 'cl0'
    return 'partial'   # cl>free>0

def dayrow(t):
    rec = sd_by_t[t]; fs = sum(r['forced'] for r in rec)
    st = Counter(state(r) for r in rec)
    evs = ev_by_t.get(t, [])
    cls = 'ALL30' if fs==30 else ('ZERO0' if fs==0 else 'MID')
    return dict(t=t,date=days[t],month=int(days[t][5:7]),cls=cls,fs=fs,
        cand=len(cands[t]), free=float(np.mean([r['free'] for r in rec])),
        free_std=float(np.std([r['free'] for r in rec])),
        cl=float(np.mean([r['cl'] for r in rec])),
        cl_min=min(r['cl'] for r in rec), cl_max=max(r['cl'] for r in rec),
        overlap=float(np.mean([r['overlap'] for r in rec])),
        seeds_free=sum(r['free']>0 for r in rec),
        st={k:st.get(k,0) for k in ('forced','partial','nofree','cl0')},
        picks=sum(r['picks'] for r in rec),
        forced_picks=sum(r['picks'] for r in rec if r['forced']),
        leftover=float(np.mean([r['free']-r['picks'] for r in rec])),
        uniq=len(evs), full=sum(x['mult']==30 for x in evs),
        mults=sorted((x['mult'] for x in evs), reverse=True))

def rows_for(months, year=2021):
    return [dayrow(t) for t in range(s,e)
            if int(days[t][:4])==year and int(days[t][5:7]) in months
            and cands[t] is not None]

seg = rows_for(SEG)
cc = Counter(r['cls'] for r in seg)
assert len(seg)==50 and cc==Counter({'ALL30':22,'ZERO0':26,'MID':2}), cc
assert sum(r['uniq'] for r in seg)==46 and sum(r['full'] for r in seg)==38
print(f"TITLE-CHECK seg_cand_days=50 ALL30={cc['ALL30']} ZERO0={cc['ZERO0']} "
      f"MID={cc['MID']} bimodal_share={(cc['ALL30']+cc['ZERO0'])/50:.4f} CHECK_OK")

def agg(rows, tag):
    n=len(rows); st=Counter()
    for r in rows: st.update(r['st'])
    tot=30*n
    print(f"CLASS {tag} days={n}({n/50:.4f}_of_seg50) months={sorted(Counter(r['month'] for r in rows).items())} "
          f"cand_sum={sum(r['cand'] for r in rows)} cand_mean={np.mean([r['cand'] for r in rows]):.4f} "
          f"cand_dist={sorted(Counter(r['cand'] for r in rows).items())} "
          f"free_mean={np.mean([r['free'] for r in rows]):.4f} free_std_mean={np.mean([r['free_std'] for r in rows]):.4f} "
          f"cl_mean={np.mean([r['cl'] for r in rows]):.4f} overlap_mean={np.mean([r['overlap'] for r in rows]):.4f} "
          f"gap={np.mean([r['free']-r['cl'] for r in rows]):+.4f} "
          f"seeds_free_mean={np.mean([r['seeds_free'] for r in rows]):.4f}/30 "
          f"leftover_mean={np.mean([r['leftover'] for r in rows]):.4f} | "
          f"seedday forced={st['forced']/tot:.4f} partial={st['partial']/tot:.4f} "
          f"nofree={st['nofree']/tot:.4f} cl0={st['cl0']/tot:.4f} | "
          f"picks={sum(r['picks'] for r in rows)} forced_picks={sum(r['forced_picks'] for r in rows)} "
          f"uniq={sum(r['uniq'] for r in rows)} full={sum(r['full'] for r in rows)} "
          f"ev_days={sum(r['uniq']>0 for r in rows)}")
    return st

for cls in ('ALL30','MID','ZERO0'):
    agg([r for r in seg if r['cls']==cls], f"SEG-{cls}")
agg(seg, "SEG-ALL50")

# 月 x 类矩阵 + 每月三类 outcome
for m in (3,4,5,9):
    rows=[r for r in seg if r['month']==m]; c=Counter(r['cls'] for r in rows)
    print(f"MONTHxCLASS 2021-{m:02d} cand_days={len(rows)} ALL30={c.get('ALL30',0)} "
          f"MID={c.get('MID',0)} ZERO0={c.get('ZERO0',0)} | " +
          " ".join(f"{cls}:uniq{sum(r['uniq'] for r in rows if r['cls']==cls)}/"
                   f"full{sum(r['full'] for r in rows if r['cls']==cls)}/"
                   f"picks{sum(r['picks'] for r in rows if r['cls']==cls)}"
                   for cls in ('ALL30','MID','ZERO0')))

# 零强制日子类型: 按30种子状态构成(事后记账, 互斥)
def zero_sub(r):
    st=r['st']
    if st['nofree']==30: return 'Z-NOFREE-ALL'
    if st['cl0']==30: return 'Z-CL0-ALL'
    if st['partial']==30: return 'Z-PARTIAL-ALL'
    if st['nofree']>=15: return 'Z-NOFREE-MAJ'
    if st['cl0']>=15: return 'Z-CL0-MAJ'
    if st['partial']>=15: return 'Z-PARTIAL-MAJ'
    return 'Z-MIXED'
zeros=[r for r in seg if r['cls']=='ZERO0']
for r in zeros: r['sub']=zero_sub(r)
zc=Counter(r['sub'] for r in zeros)
print(f"ZERO-SUBTYPES total={len(zeros)} {sorted(zc.items())}")
assert sum(zc.values())==26
assert zc==Counter({'Z-NOFREE-ALL':18,'Z-CL0-ALL':6,'Z-PARTIAL-ALL':2}), zc
uniform=sum(1 for r in seg if max(r['st'].values())==30)
assert uniform==48  # 仅2居中日种子状态分化(forced/cl0)
print(f"STATE-UNIFORMITY single_state_all30_days={uniform}/50 split_days={50-uniform} "
      f"(split=MID only) CHECK_OK")
for sub in sorted(zc):
    rows=[r for r in zeros if r['sub']==sub]
    print(f"ZEROSUB {sub} days={len(rows)} dates={[r['date'][5:] for r in rows]} "
          f"cand_mean={np.mean([r['cand'] for r in rows]):.4f} "
          f"free_mean={np.mean([r['free'] for r in rows]):.4f} "
          f"cl_mean={np.mean([r['cl'] for r in rows]):.4f} "
          f"overlap_mean={np.mean([r['overlap'] for r in rows]):.4f} "
          f"picks={sum(r['picks'] for r in rows)} uniq={sum(r['uniq'] for r in rows)} "
          f"full={sum(r['full'] for r in rows)} mults={[r['mults'] for r in rows if r['mults']]}")

# 居中2天 + 全强制例外 + 零强制有事件日 明细
for r in seg:
    if r['cls']=='MID' or (r['cls']=='ALL30' and r['uniq']>r['full']) or \
       (r['cls']=='ZERO0' and r['uniq']>0):
        print(f"DETAIL {r['date']} cls={r['cls']} fs={r['fs']} cand={r['cand']} "
              f"free={r['free']:.4f} free_std={r['free_std']:.4f} cl={r['cl']:.4f} "
              f"cl_range={r['cl_min']}-{r['cl_max']} overlap={r['overlap']:.4f} "
              f"states={r['st']} picks={r['picks']} uniq={r['uniq']} full={r['full']} mults={r['mults']}")

# 候选规模描述档 x 类 (非过滤/非阈值扫描)
for lab,lo,hi in [('cand=1',1,1),('cand2-3',2,3),('cand4-6',4,6),('cand>=7',7,99)]:
    rows=[r for r in seg if lo<=r['cand']<=hi]; c=Counter(r['cls'] for r in rows)
    print(f"CANDBIN {lab} days={len(rows)} ALL30={c.get('ALL30',0)} MID={c.get('MID',0)} "
          f"ZERO0={c.get('ZERO0',0)} uniq={sum(r['uniq'] for r in rows)} "
          f"full={sum(r['full'] for r in rows)}")

# 时序: 候选日序列类转换 + 同类连串(跨月间隔不断开记账, 仅序列)
seq=[r['cls'] for r in seg]
trans=Counter(zip(seq,seq[1:]))
runs=[]
for cls in seq:
    if runs and runs[-1][0]==cls: runs[-1][1]+=1
    else: runs.append([cls,1])
print(f"SEQUENCE {'-'.join('A' if c=='ALL30' else ('Z' if c=='ZERO0' else 'M') for c in seq)}")
print(f"TRANSITIONS total={len(seq)-1} {sorted((f'{a}->{b}',n) for (a,b),n in trans.items())} "
      f"runs={[(c,n) for c,n in runs]} max_run={max(n for _,n in runs)}")

# 逐日全表(50行, 供报告核对)
for r in seg:
    print(f"DAY {r['date']} {r['cls']} fs={r['fs']} cand={r['cand']} free={r['free']:.2f} "
          f"fstd={r['free_std']:.2f} cl={r['cl']:.2f} ov={r['overlap']:.2f} "
          f"st=F{r['st']['forced']}/P{r['st']['partial']}/N{r['st']['nofree']}/C{r['st']['cl0']} "
          f"picks={r['picks']} u={r['uniq']}/F{r['full']}")

# 对照: 6月 / 余五月同口径三类
for tag,months in [('JUN',{6}),('REST5',{7,8,10,11,12})]:
    rows=rows_for(months); c=Counter(r['cls'] for r in rows)
    print(f"CONTRAST {tag} cand_days={len(rows)} ALL30={c.get('ALL30',0)} MID={c.get('MID',0)} "
          f"ZERO0={c.get('ZERO0',0)} bimodal={(c.get('ALL30',0)+c.get('ZERO0',0))/len(rows):.4f} | " +
          " ".join(f"{cls}:uniq{sum(r['uniq'] for r in rows if r['cls']==cls)}/"
                   f"full{sum(r['full'] for r in rows if r['cls']==cls)}"
                   for cls in ('ALL30','MID','ZERO0')))
jun=rows_for({6}); rest=rows_for({7,8,10,11,12})
assert Counter(r['cls'] for r in jun)==Counter({'ALL30':1,'MID':3,'ZERO0':17})
assert Counter(r['cls'] for r in rest)==Counter({'ALL30':23,'MID':22,'ZERO0':51})
# 会计恒等式: 三类 uniq/full/picks = 集中段
for key,tot in [('uniq',46),('full',38),('picks',1279)]:
    assert sum(sum(r[key] for r in seg if r['cls']==c) for c in ('ALL30','MID','ZERO0'))==tot
print("ACCOUNTING ALL30+MID+ZERO0 days=22+2+26=50 uniq=46 full=38 picks=1279 CHECK_OK")
print("TRIALS: 0 new parameter sets (descriptive bimodal-day composition audit, "
      "no selection/filter/threshold scan); cumulative historical trials unverified")
print("formal_pass=0 (forced bimodal-day composition audit only, no filter, "
      "freeze unchanged, no pass report)")
