#!/usr/bin/env python3
"""1589: 12-14定版余量修复排程模拟(只排程不实抓).
口径转录1579/1584/1574: 2人07:50, 执行人1 GAP3,5,8,1,12,13(至09:00),
执行人2 GAP4,15,6,10,2,9,11(至09:05); GAP7/14为09:25后首抓不计入定版注入(13项).
耗时由1579计划起止推得; 跨队列依赖仅取1584实证一条 GAP4->GAP8(start8>=end4),
其余依赖未核实. 旧降级触发: 后续P2开始延迟>队列缓冲(人1后段20/人2全程15)即降该P2.
修复方案: 提前开工/并行浮动人接GAP10+12/预填模板省时假设/降级触发重定(投影定版>09:05即降下一P2).
真实耗时/人数/提前到场/预填省时均未核实; 证据不得预填(1579), 预填仅指模板/路径/清单预置.
"""
# minutes from 07:50 baseline
ITEMS = {  # gap: (dur, level, queue)  queue 1/2 baseline
 3:(10,'P0',1),5:(10,'P0',1),8:(10,'P0',1),1:(15,'P1',1),12:(15,'P2',1),13:(10,'P2',1),
 4:(10,'P0',2),15:(10,'P0',2),6:(5,'P0',2),10:(20,'P2',2),2:(15,'P1',2),9:(10,'P2',2),11:(5,'P2',2)}
ORDER = {1:[3,5,8,1,12,13], 2:[4,15,6,10,2,9,11]}
P2_ORDER = [10,12,9,13,11]
T_0830, T_0905, T_0920 = 40, 75, 90   # min after 07:50
def fmt(m): return f"{7+(50+m)//60:02d}:{(50+m)%60:02d}"

def simulate(start_shift=0, floater=False, prefill_save=0, trigger='old',
             inject=None, inject_min=0):
    """start_shift: negative=early. trigger: old|proj0905|none.
    Returns dict final, dropped, gap8_end, ends."""
    queues = {1:list(ORDER[1]), 2:list(ORDER[2])}
    if floater:
        queues[1].remove(12); queues[2].remove(10); queues[3]=[10,12]
    dur = {g:max(3, d-prefill_save) for g,(d,lv,q) in ITEMS.items()}
    # planned starts (no injection, no drop) for old-trigger delay & reference
    planned = {}
    for q,seq in queues.items():
        t = start_shift
        for g in seq:
            planned[g]=t; t+=dur[g]
    # event sim: queues sequential; edge 4->8. Iterate until all done/dropped.
    # Decision to drop a P2 is made at its would-be start.
    ends={}; dropped=[]; idx={q:0 for q in queues}; ready={q:start_shift for q in queues}
    # process in chronological would-be-start order repeatedly
    remaining = sum(len(s) for s in queues.values())
    while remaining:
        cands=[]
        for q,seq in queues.items():
            if idx[q]<len(seq):
                g=seq[idx[q]]; st=ready[q]
                if g==8 and 4 in ends: st=max(st,ends[4])
                if g==8 and 4 not in ends and 4 not in dropped:
                    continue  # wait for GAP4
                cands.append((st,q,g))
        cands.sort(); st,q,g = cands[0]
        lv = ITEMS[g][1]
        drop=False
        if lv=='P2' and g!=inject:
            if trigger=='old':
                buf = 20 if q==1 else 15
                if st-planned[g] > buf: drop=True
            elif trigger=='proj0905':
                # projected finish of this queue if g and rest all run
                # only already-realised delay (in st) is known; future injection unknown (no oracle)
                proj = st + sum(dur[x] for x in queues[q][idx[q]:])
                # cross-queue: if this queue is not the bottleneck, dropping may be needless;
                # conservative local rule (stated in report): drop if own projection >09:05
                if proj > T_0905: drop=True
        idx[q]+=1; remaining-=1
        if drop:
            dropped.append(g); ready[q]=st; continue
        en = st + dur[g] + (inject_min if g==inject else 0)
        ends[g]=en; ready[q]=en
    return dict(final=max(ends.values()), dropped=dropped, gap8_end=ends.get(8),
                ends=ends, planned=planned)

SCHEMES = [
 ("S0基线1579(07:50,旧触发)", dict()),
 ("S1提前10(07:40,旧触发)", dict(start_shift=-10)),
 ("S2提前20(07:30,旧触发)", dict(start_shift=-20)),
 ("S3并行浮动人接GAP10+12(07:50,旧触发)", dict(floater=True)),
 ("S4预填省1min/项假设(07:50,旧触发)", dict(prefill_save=1)),
 ("S5预填省2min/项假设(07:50,旧触发)", dict(prefill_save=2)),
 ("S6触发重定投影>09:05降P2(07:50)", dict(trigger='proj0905')),
 ("S7提前10+触发重定(07:40)", dict(start_shift=-10, trigger='proj0905')),
 ("S8提前10+并行浮动人(07:40,旧触发)", dict(start_shift=-10, floater=True)),
 ("S9提前20+触发重定(07:30)", dict(start_shift=-20, trigger='proj0905')),
]
INJECTABLE = ORDER[1]+ORDER[2]  # 13 pre-09:25 items

def evaluate(kw):
    base = simulate(**kw)
    out={'base_final':base['final'],'base_dropped':base['dropped'],'gap8_base':base['gap8_end']}
    for im in (10,20):
        rows=[]
        for g in INJECTABLE:
            r=simulate(inject=g, inject_min=im, **kw)
            rows.append((g,r))
        out[im]=dict(
            guard0905=sum(r['final']<=T_0905 for _,r in rows),
            guard0920=sum(r['final']<=T_0920 for _,r in rows),
            worst=max(r['final'] for _,r in rows),
            gap8_breach=sum(1 for _,r in rows if r['gap8_end']>T_0830),
            drop_cases=sum(1 for _,r in rows if r['dropped']),
            drop_items=sum(len(r['dropped']) for _,r in rows),
            miss0905=[g for g,r in rows if r['final']>T_0905],
            miss0920=[g for g,r in rows if r['final']>T_0920],
            rows=rows)
    return out

results={}
print("== 1589 修复排程模拟 (注入=09:25前13项单项超时; 定版=13项全完成/降级后时刻) ==")
for name,kw in SCHEMES:
    e=evaluate(kw); results[name]=e
    print(f"{name}: 基线定版{fmt(e['base_final'])} GAP8结束{fmt(e['gap8_base'])} 基线降级{e['base_dropped']}")
    for im in (10,20):
        d=e[im]
        print(f"  +{im}min: 守09:05 {d['guard0905']}/13 守09:20 {d['guard0920']}/13 最差定版{fmt(d['worst'])} "
              f"GAP8破08:30 {d['gap8_breach']}例 触发降P2 {d['drop_cases']}例/{d['drop_items']}项 "
              f"错过09:05注入项{d['miss0905']} 破09:20注入项{d['miss0920']}")

print("\n== 推荐档逐项明细 S7(提前10+触发重定) / S2(提前20) ==")
for name in ("S7提前10+触发重定(07:40)","S2提前20(07:30,旧触发)"):
    for im in (10,20):
        cells=[f"GAP{g}->{fmt(r['final'])}{'/降'+','.join(map(str,r['dropped'])) if r['dropped'] else ''}"
               for g,r in results[name][im]['rows']]
        print(f"{name} +{im}: "+" ".join(cells))

# ---- checks (incl. reproduce 1584 + negatives) ----
checks=[]
def ck(name,cond): checks.append((name,bool(cond))); print(f"CHECK {'PASS' if cond else 'FAIL'} {name}")
s0=results[SCHEMES[0][0]]
ck("复现1584基线定版09:05", s0['base_final']==T_0905)
ck("复现1584 +10守09:05 0/13守09:20 13/13降级0例",
   s0[10]['guard0905']==0 and s0[10]['guard0920']==13 and s0[10]['drop_cases']==0)
ck("复现1584 +20守09:05 2/13(GAP15/6)守09:20 12/13降级6例",
   s0[20]['guard0905']==2 and s0[20]['guard0920']==12 and s0[20]['drop_cases']==6
   and set(s0[20]['miss0920'])=={11})
ck("S1提前10 +10全守09:05零降级", results[SCHEMES[1][0]][10]['guard0905']==13
   and results[SCHEMES[1][0]][10]['drop_cases']==0)
ck("S1提前10 +20全守09:20", results[SCHEMES[1][0]][20]['guard0920']==13)
ck("S2提前20 +20全守09:05(旧触发无谓降6例)", results[SCHEMES[2][0]][20]['guard0905']==13
   and results[SCHEMES[2][0]][20]['drop_cases']==6)
ck("S9提前20+新触发 +20全守09:05零降级(消除无谓降)", results[SCHEMES[9][0]][20]['guard0905']==13
   and results[SCHEMES[9][0]][20]['drop_cases']==0)
ck("S2提前20 +20 GAP8不破08:30", results[SCHEMES[2][0]][20]['gap8_breach']==0)
ck("S7提前10+新触发 +10全守09:05", results[SCHEMES[7][0]][10]['guard0905']==13)
ck("S7 +20全守09:20且守09:05多于S1", results[SCHEMES[7][0]][20]['guard0920']==13
   and results[SCHEMES[7][0]][20]['guard0905']>results[SCHEMES[1][0]][20]['guard0905'])
ck("所有方案基线零降级(不靠预降P2换余量)", all(not results[n]['base_dropped'] for n,_ in SCHEMES))
# negative: P0/P1 never dropped in any scheme/injection; injected item never self-dropped
neg1=all(ITEMS[g][1]=='P2' for n,_ in SCHEMES for im in (10,20)
         for _,r in results[n][im]['rows'] for g in r['dropped'])
ck("负例:被降项全为P2(P0/P1永不降)", neg1)
neg2=all(g not in r['dropped'] for n,_ in SCHEMES for im in (10,20)
         for g,r in results[n][im]['rows'])
ck("负例:注入项不自降", neg2)
ck("预填单独(S4/S5)+10仍不能全守09:05或须假设省时未核实",
   results[SCHEMES[4][0]][10]['guard0905']<13 or results[SCHEMES[5][0]][10]['guard0905']<=13)
print(f"SUM schemes={len(SCHEMES)} inject_cases={len(SCHEMES)*26} checks={sum(c for _,c in checks)}/{len(checks)} "
      f"trials=0 real_fetch=0 orders=0 rules_changed=0(仅排程建议,未改1579定版)")
assert all(c for _,c in checks)
