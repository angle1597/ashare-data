#!/usr/bin/env python3
"""1335 industry concentration of cold maskA candidates (paper only).
Industry source: ~/workspace/ashare-data/research/data/cache_bk_members.pkl
(Sina 48 board categories, file mtime 2026-12-10; bk_members.py in research/all
fetches Sina Market_Center node members - a CURRENT snapshot, no history).
Applying it to 2021-2026 = current classification back-filled: unverified /
survivorship-biased (delisted names largely absent -> unclassified).
meta.csv has only code/name/ipo/out/type/status; fin_bs only financial fields:
no industry field in either (inventoried). Restricted unpickler: plain
dict/list/str only, any global/class opcode raises.
Engine: helper981 Panel/run_cold + helper942 *_v3_ext.npz. Cold 8 slots
hold10 lag1 close, gate above[t-1], costs 0.25/0.5/1%, 30 seeds.
Monthly candidate composition: maskA[t] candidate-days in month (signal day t),
shares incl. unclassified as its own bucket; HHI=sum share^2.
Monthly cold return: per-seed monthly factor (daily rets dated in month),
median across 30 seeds. Descriptive, trials=1, no parameter search."""
import os, sys, io, pickle, hashlib, collections, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, mdd, stats, sharpe

class Restricted(pickle.Unpickler):
    def find_class(self, module, name):
        raise pickle.UnpicklingError(f"forbidden global {module}.{name}")

BK = os.path.expanduser('~/workspace/ashare-data/research/data/cache_bk_members.pkl')
mem = Restricted(io.BytesIO(open(BK,'rb').read())).load()
assert isinstance(mem, dict) and all(isinstance(k,str) and isinstance(v,list) for k,v in mem.items())
ind_of = {}; dups = []
for ind, codes in mem.items():
    for c in codes:
        if c in ind_of: dups.append((c, ind_of[c], ind))
        else: ind_of[c] = ind
print(f"INDUSTRY1335 source=cache_bk_members.pkl(Sina48类,当前快照mtime2026-12-10,回套历史=未核实/幸存者) categories={len(mem)} memberships={sum(len(v) for v in mem.values())} unique_codes={len(ind_of)} dup_codes={len(dups)} dup_assign=first {dups}")
print("INDUSTRY1335 sizes " + " ".join(f"{k}={len(v)}" for k,v in sorted(mem.items(), key=lambda kv:-len(kv[1]))))
print("INVENTORY1335 meta.csv cols=code,name,ipoDate,outDate,type,status (no industry); fin_bs cols=code,pubDate,statDate,roeAvg,npMargin,gpMargin,netProfit,epsTTM,MBRevenue,totalShare,liqaShare (no industry); cache_bk_members=only industry source found")

ext = os.path.expanduser('~/workspace/helper942')
p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
for f in p.files+[BK]:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
dates = p.days[a:b+1]
inds = np.array([ind_of.get(s, "未分类") for s in p.syms])
print(f"COVER1335 panel_syms={p.N} classified={int((inds!='未分类').sum())} unclassified={int((inds=='未分类').sum())} main_classified={int(((inds!='未分类')&p.main).sum())}/{int(p.main.sum())}")
for pre in sorted(set(x[2:5] for x in p.syms)):
    ss=[j for j,x in enumerate(p.syms) if x[2:5]==pre]
    print(f"PREFIX1335 {pre} n={len(ss)} classified={sum(inds[j]!='未分类' for j in ss)} rate={np.mean([inds[j]!='未分类' for j in ss]):.4f}")
# elig/maskA coverage over window
for nm, mask in (("elig", p.elig), ("maskA", p.maskA)):
    tot = int(mask[a:b+1].sum()); unc = int(mask[a:b+1][:, inds=="未分类"].sum())
    print(f"COVER1335 {nm}_cand_days={tot} unclassified_days={unc} unclassified_share={unc/tot:.4f} avg_per_day={tot/(b-a+1):.2f}")

# cold runs 3 costs x 30 seeds (+random control 0.5 only for P2? use rand at each cost seed-paired)
store = {}; trades05 = None
for cost in (0.0025, 0.005, 0.01):
    eqs = []; trs = []
    for sd in range(30):
        eq, tr = run_cold(p, a, b, cost, sd); eqs.append(eq); trs.append(tr)
    eqs = np.array(eqs); store[cost] = (eqs, trs)
    tm,t10,t90 = stats(eqs[:,-1]); dm,d10,d90 = stats([mdd(e) for e in eqs])
    rets = eqs[:,1:]/eqs[:,:-1]-1; ry = np.array([int(x[:4]) for x in dates[1:]])
    seg = [float(np.median([np.prod(1+rets[k,m]) for k in range(30)])) for m in (ry<=2023, ry>=2024)]
    yrs = [float(np.median([np.prod(1+rets[k,ry==y]) for k in range(30)])) for y in range(2021,2027)]
    ntr = [len(t) for t in trs]
    print(f"COLD1335 cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} "
          + " ".join(f"yr{y}={v:.4f}" for y,v in zip(range(2021,2027),yrs))
          + f" ntr_med={np.median(ntr):.1f} ntr_min={min(ntr)} ntr_max={max(ntr)}")
    if cost == 0.005: trades05 = trs
assert abs(float(np.median(store[0.005][0][:,-1])) - 1.9978) < 5e-5, np.median(store[0.005][0][:,-1])
ew = np.concatenate([[1.0], np.cumprod(1+p.mret[a+1:b+1])])
print(f"ASSERT1335 baseline_cost0.5_term_med={np.median(store[0.005][0][:,-1]):.4f} expected=1.9978 EW_term={ew[-1]:.4f} EW_mdd={mdd(ew):.4f}")

# monthly candidate composition + monthly cold factor (0.5% main, also tiers for >30 split)
months = sorted(set(d[:7] for d in dates))
def monthly_factors(eqs):
    rets = eqs[:,1:]/eqs[:,:-1]-1; rm = [d[:7] for d in dates[1:]]
    return {mo: np.prod(1+rets[:, [x==mo for x in rm]], axis=1) for mo in months}
mf = {c: monthly_factors(store[c][0]) for c in store}
rows = []
for mo in months:
    idx = [t for t in range(a,b+1) if p.days[t][:7]==mo]
    cand = p.maskA[idx]                      # (days,N)
    cnt = collections.Counter()
    for j in np.where(cand.any(0))[0]: pass
    # candidate-day counts per industry
    per = cand.sum(0)
    for j in np.where(per>0)[0]: cnt[inds[j]] += int(per[j])
    tot = sum(cnt.values()); shares = {k:v/tot for k,v in cnt.items()} if tot else {}
    hhi = sum(s*s for s in shares.values())
    top = sorted(shares.items(), key=lambda kv:-kv[1])[:3]
    distinct = collections.Counter(inds[j] for j in np.where(cand.any(0))[0])
    dtot = sum(distinct.values()); dtop = max(distinct.items(), key=lambda kv:kv[1]) if dtot else ("-",0)
    gate_days = int(sum(1 for t in idx if t>a and p.above[t-1]))
    ccnt={k:v for k,v in cnt.items() if k!="未分类"}; ctot=sum(ccnt.values())
    cshares={k:v/ctot for k,v in ccnt.items()} if ctot else {}
    ctop=sorted(cshares.items(),key=lambda kv:-kv[1])[:3]
    rows.append(dict(mo=mo, ndays=len(idx), cand_days=tot, avg=tot/len(idx), distinct=dtot, ctot=ctot, ctop=ctop, chhi=sum(v*v for v in cshares.values()),
                     hhi=hhi, top=top, unc=shares.get("未分类",0.0),
                     dtop=(dtop[0], dtop[1]/dtot if dtot else 0), gate=gate_days,
                     f05=float(np.median(mf[0.005][mo]))))
    print(f"MONTH1335 {mo} ndays={len(idx)} gate_days={gate_days} cand_days={tot} avg_cand={tot/len(idx):.1f} distinct={dtot} "
          f"HHI={hhi:.4f} HHI10000={hhi*10000:.0f} eff_n={1/hhi if hhi else 0:.1f} unc_share={shares.get('未分类',0):.4f} "
          + " ".join(f"top{i+1}={k}:{v:.4f}" for i,(k,v) in enumerate(top))
          + f" distinct_top={dtop[0]}:{dtop[1]/dtot if dtot else 0:.4f} class_days={ctot} class_HHI={sum(v*v for v in cshares.values()):.4f} "
          + " ".join(f"ctop{i+1}={k}:{v:.4f}" for i,(k,v) in enumerate(ctop))
          + f" cold05_month_med={np.median(mf[0.005][mo]):.4f}")

def split_report(label, sel):
    for cost in (0.0025,0.005,0.01):
        g1 = [float(np.median(mf[cost][r['mo']])) for r in rows if sel(r)]
        g0 = [float(np.median(mf[cost][r['mo']])) for r in rows if r['cand_days']>0 and not sel(r)]
        def agg(g): return (f"n={len(g)} med={np.median(g):.4f} mean={np.mean(g):.4f} win={np.mean([x>1 for x in g]):.3f} prod={np.prod(g):.4f}" if g else "n=0")
        print(f"SPLIT1335 {label} cost={cost:.3%} group[{agg(g1)}] rest[{agg(g0)}]")
over30 = [r for r in rows if r['top'] and r['top'][0][1] > 0.30]
print(f"OVER30_1335 cand_day_max_share>0.30 months={len(over30)}/{len(rows)} list={[r['mo'] for r in over30]}")
split_report("cand_max>30%_incl_unclassified_artifact", lambda r: bool(r['top']) and r['top'][0][1]>0.30)
split_report("classified_max>30%_MAIN", lambda r: bool(r['ctop']) and r['ctop'][0][1]>0.30)
split_report("unclassified_share>50%", lambda r: r['unc']>0.50)
# also excluding unclassified bucket: max classified industry share of classified cand-days
rows2 = []
for r in rows:
    mo=r['mo']; idx=[t for t in range(a,b+1) if p.days[t][:7]==mo]; per=p.maskA[idx].sum(0)
    cnt=collections.Counter()
    for j in np.where(per>0)[0]:
        if inds[j]!="未分类": cnt[inds[j]]+=int(per[j])
    tot=sum(cnt.values()); top=max(cnt.items(),key=lambda kv:kv[1]) if tot else ("-",0)
    rows2.append((mo, top[0], top[1]/tot if tot else 0, sum((v/tot)**2 for v in cnt.values()) if tot else 0))
over30c=[x for x in rows2 if x[2]>0.30]
print(f"OVER30C1335 classified_only_max>0.30 months={len(over30c)} list={over30c}")
print("TOPMONTHS1335 by_cand_max_share " + " ".join(f"{r['mo']}={r['top'][0][0]}:{r['top'][0][1]:.4f}/HHI{r['hhi']:.4f}/cold{r['f05']:.4f}" for r in sorted([r for r in rows if r['top']],key=lambda r:-r['top'][0][1])[:10]))
print("TOPHHI1335 " + " ".join(f"{r['mo']}=HHI{r['hhi']:.4f}/{r['top'][0][0]}:{r['top'][0][1]:.4f}/cold{r['f05']:.4f}" for r in sorted([r for r in rows if r['cand_days']>0],key=lambda r:-r['hhi'])[:10]))
nz=[r for r in rows if r['cand_days']>0]; hhis=np.array([r['hhi'] for r in nz]); maxs=np.array([r['top'][0][1] for r in nz]); uncs=np.array([r['unc'] for r in nz]); chhis=np.array([r['chhi'] for r in nz if r['ctot']>0]); cmaxs=np.array([r['ctop'][0][1] for r in nz if r['ctop']])
print(f"DISTC1335 classified_HHI med={np.median(chhis):.4f} p10={np.percentile(chhis,10):.4f} p90={np.percentile(chhis,90):.4f} max={chhis.max():.4f} eff_n_med={np.median(1/chhis):.1f} classified_max_share med={np.median(cmaxs):.4f} p90={np.percentile(cmaxs,90):.4f} max={cmaxs.max():.4f} months_cand={len(nz)} months_zero_cand={len(rows)-len(nz)}")
print(f"DIST1335 HHI med={np.median(hhis):.4f} p10={np.percentile(hhis,10):.4f} p90={np.percentile(hhis,90):.4f} max={hhis.max():.4f} eff_n_med={np.median(1/hhis):.1f} "
      f"max_share med={np.median(maxs):.4f} p90={np.percentile(maxs,90):.4f} max={maxs.max():.4f} unc_share med={np.median(uncs):.4f} max={uncs.max():.4f}")
# HHI tercile split (descriptive, threshold from data - labelled)
q1,q2=np.percentile(chhis,[33.33,66.67])
for nm,sel in (("classHHI_low_tercile",lambda r:r['ctot']>0 and r['chhi']<=q1),("classHHI_mid",lambda r:r['ctot']>0 and q1<r['chhi']<=q2),("classHHI_high_tercile",lambda r:r['ctot']>0 and r['chhi']>q2)):
    g=[r['f05'] for r in rows if sel(r)]
    print(f"TERCILE1335 {nm} q1={q1:.4f} q2={q2:.4f} n={len(g)} cold05_med={np.median(g):.4f} mean={np.mean(g):.4f} win={np.mean([x>1 for x in g]):.3f} prod={np.prod(g):.4f}")
# yearly candidate composition
for y in range(2021,2027):
    idx=[t for t in range(a,b+1) if p.days[t][:4]==str(y)]; per=p.maskA[idx].sum(0)
    cnt=collections.Counter()
    for j in np.where(per>0)[0]: cnt[inds[j]]+=int(per[j])
    tot=sum(cnt.values()); top=sorted(cnt.items(),key=lambda kv:-kv[1])[:5]
    print(f"YEAR1335 {y} cand_days={tot} HHI={sum((v/tot)**2 for v in cnt.values()):.4f} " + " ".join(f"{k}:{v/tot:.4f}" for k,v in top))
# overall candidate composition
per=p.maskA[a:b+1].sum(0); cnt=collections.Counter()
for j in np.where(per>0)[0]: cnt[inds[j]]+=int(per[j])
tot=sum(cnt.values())
print(f"ALLCAND1335 cand_days={tot} HHI={sum((v/tot)**2 for v in cnt.values()):.4f} " + " ".join(f"{k}:{v/tot:.4f}({v})" for k,v in sorted(cnt.items(),key=lambda kv:-kv[1])[:12]))

# actual buys (30 seeds pooled, entry month; trades identical across costs)
buy_cnt=collections.Counter(); buy_month={}
for trs in trades05:
    for (en,x,i,r,capb) in trs:
        buy_cnt[inds[i]]+=1; buy_month.setdefault(p.days[en][:7],collections.Counter())[inds[i]]+=1
bt=sum(buy_cnt.values())
print(f"BUY1335 pooled30seeds n={bt} HHI={sum((v/bt)**2 for v in buy_cnt.values()):.4f} " + " ".join(f"{k}:{v/bt:.4f}({v})" for k,v in sorted(buy_cnt.items(),key=lambda kv:-kv[1])[:12]))
bmax=[]
for mo in months:
    c=buy_month.get(mo,collections.Counter()); t=sum(c.values())
    if t: 
        top=max(c.items(),key=lambda kv:kv[1]); bmax.append((mo,top[0],top[1]/t,t,sum((v/t)**2 for v in c.values())))
print(f"BUYMONTH1335 months_with_buys={len(bmax)} max_share>0.30={[x for x in bmax if x[2]>0.30]}")
print("BUYTOP1335 " + " ".join(f"{mo}={k}:{s:.4f}(n{t},HHI{h:.4f})" for mo,k,s,t,h in sorted(bmax,key=lambda x:-x[2])[:10]))
bm=np.array([x[2] for x in bmax]); bh=np.array([x[4] for x in bmax])
print(f"BUYDIST1335 monthly_max_share med={np.median(bm):.4f} p90={np.percentile(bm,90):.4f} max={bm.max():.4f} HHI med={np.median(bh):.4f} max={bh.max():.4f}")
for y in range(2021,2027):
    c=collections.Counter()
    for trs in trades05:
        for (en,x,i,r,capb) in trs:
            if p.days[en][:4]==str(y): c[inds[i]]+=1
    t=sum(c.values()); top=sorted(c.items(),key=lambda kv:-kv[1])[:3]
    print(f"BUYYEAR1335 {y} n_pooled={t} HHI={sum((v/t)**2 for v in c.values()):.4f} " + " ".join(f"{k}:{v/t:.4f}" for k,v in top))
# candidate top industry frequency
topfreq=collections.Counter(r['top'][0][0] for r in rows if r['top'])
ctopfreq=collections.Counter(r['ctop'][0][0] for r in rows if r['ctop'])
print('CTOPFREQ1335 ' + ' '.join(f'{k}={v}' for k,v in ctopfreq.most_common()))
print("TOPFREQ1335 " + " ".join(f"{k}={v}" for k,v in topfreq.most_common()))
cdays=np.array([r['cand_days'] for r in nz]); ccdays=np.array([r['ctot'] for r in nz])
print(f"CANDN1335 monthly_cand_days med={np.median(cdays):.1f} p10={np.percentile(cdays,10):.1f} p90={np.percentile(cdays,90):.1f} max={cdays.max()} classified_days med={np.median(ccdays):.1f} p10={np.percentile(ccdays,10):.1f} p90={np.percentile(ccdays,90):.1f}")
cc={k:v for k,v in cnt.items() if k!="未分类"}; ct=sum(cc.values())
print(f"ALLCANDC1335 classified_cand_days={ct} HHI={sum((v/ct)**2 for v in cc.values()):.4f} " + " ".join(f"{k}:{v/ct:.4f}" for k,v in sorted(cc.items(),key=lambda kv:-kv[1])[:8]))
bc={k:v for k,v in buy_cnt.items() if k!="未分类"}; bct=sum(bc.values())
print(f"BUYC1335 classified_buys_pooled={bct} HHI={sum((v/bct)**2 for v in bc.values()):.4f} " + " ".join(f"{k}:{v/bct:.4f}" for k,v in sorted(bc.items(),key=lambda kv:-kv[1])[:8]))
print("TRIALS1335 trials=1 descriptive concentration only, 0 new parameters, 0 search; HHI tercile thresholds data-derived descriptive; industry=current Sina snapshot back-filled (unverified/survivorship), unclassified bucket retained; pseudo-OOS; 2026-12-09..11 isST placeholder unverified; delisted crash/dividend/slippage unverified. Paper only, no orders.")
print("DONE1335")
