#!/usr/bin/env python3
"""932 ST戴帽/摘帽日期对齐复核(审计,非策略)。只读本地面板。
抽样:2021-01-01..2026-12-08内切换事件按(日期,代码)排序,戴帽/摘帽各池,
np.random.default_rng(932)无放回各抽5,共10只(事件)。"""
import numpy as np, os
from collections import Counter
D=os.path.expanduser("~/workspace/18w-work")
c=np.load(f"{D}/data/cache_full5_v2.npz"); b=np.load(f"{D}/bs_aligned_v2.npz")
days=[str(x) for x in c['days']]; syms=[str(x) for x in c['syms']]
C=c['C']; isST=b['isST']
assert days==[str(x) for x in b['days']] and syms==[str(x) for x in b['syms']]
T,N=C.shape; traded=np.isfinite(C)
print(f"panel T={T} N={N} {days[0]}..{days[-1]} days_syms_aligned=True")
print(f"parquet daily_bs.parquet exists={os.path.exists(D+'/data/daily_bs.parquet')} pyarrow/fastparquet unavailable -> fields unverified (未核实), audit uses bs_aligned_v2.isST")
print(f"isST_cells={int(isST.sum())} isST_traded={int((isST&traded).sum())} isST_notraded={int((isST&~traded).sum())} traded_cells={int(traded.sum())} ST_share_of_traded={float((isST&traded).sum()/traded.sum()):.4f}")
print(f"stocks_ever_ST={int(isST.any(0).sum())} ST_at_start={int(isST[0].sum())} ST_at_end={int(isST[-1].sum())}")
# switches
ev=[]  # (t_idx_of_new_state, j, direction) direction +1戴帽 -1摘帽
for j in range(N):
    d=np.flatnonzero(isST[1:,j]!=isST[:-1,j])+1
    for t in d: ev.append((int(t),j,1 if isST[t,j] else -1))
ev.sort(key=lambda x:(days[x[0]],syms[x[1]]))
print(f"switches_total={len(ev)} on={sum(e[2]>0 for e in ev)} off={sum(e[2]<0 for e in ev)} stocks_with_switch={len(set(e[1] for e in ev))}")
for y in sorted(set(d[:4] for d in days)):
    e=[x for x in ev if days[x[0]].startswith(y)]
    m=[i for i,d in enumerate(days) if d.startswith(y)]
    print(f"year {y}: on={sum(x[2]>0 for x in e)} off={sum(x[2]<0 for x in e)} ST_share_traded={float((isST[m]&traded[m]).sum()/max(traded[m].sum(),1)):.4f} ST_stocks_any={int(isST[m].any(0).sum())}")
# run lengths of ST spells (within panel; spells touching edges censored)
spells=[]
for j in range(N):
    s=isST[:,j]; i=0
    while i<T:
        if s[i]:
            k=i
            while k<T and s[k]: k+=1
            spells.append((k-i,i==0,k==T)); i=k
        else: i+=1
lens=np.array([s[0] for s in spells])
print(f"ST_spells={len(spells)} len_median={float(np.median(lens)):.1f} len_p10={float(np.percentile(lens,10)):.1f} len_p90={float(np.percentile(lens,90)):.1f} len_le5={int((lens<=5).sum())} len_1={int((lens==1).sum())} left_censored={sum(s[1] for s in spells)} right_censored={sum(s[2] for s in spells)}")
# switch-day tradability / gaps / pseudo-摘帽
def prev_traded(t,j):
    idx=np.flatnonzero(traded[:t,j]); return int(idx[-1]) if len(idx) else -1
def next_traded(t,j):
    idx=np.flatnonzero(traded[t:,j]); return int(t+idx[0]) if len(idx) else -1
stats=Counter()
for t,j,dr in ev:
    if not traded[t,j]: stats['switch_day_notraded']+=1
    if not traded[t-1,j]: stats['prev_day_notraded']+=1
    nt=next_traded(t,j)
    if nt<0: stats['no_trade_after_switch']+=1
    if dr<0:
        # pseudo摘帽: no trade at/after, or last trade within 20 panel days
        last=np.flatnonzero(traded[:,j]); last=int(last[-1]) if len(last) else -1
        if last<t: stats['off_no_trade_after']+=1
        elif last-t<=20: stats['off_last_trade_le20d']+=1
    if dr>0 and prev_traded(t,j)<0: stats['on_no_trade_before']+=1
print("switch_stats",dict(stats))
# isST outside traded span
before=after=0
for j in range(N):
    idx=np.flatnonzero(traded[:,j])
    if len(idx)==0: continue
    before+=int(isST[:idx[0],j].sum()); after+=int(isST[idx[-1]+1:,j].sum())
print(f"isST_cells_before_first_trade={before} after_last_trade={after} never_traded_stocks={int((~traded.any(0)).sum())}")
# 5% limit fingerprint: traded-day |ret| in ST vs non-ST, pre 2026-07-06 (ST limit 5% era per item283; date itself not re-verified here)
ret=np.full_like(C,np.nan); ret[1:]=C[1:]/C[:-1]-1
cut=max(i for i,d in enumerate(days) if d<'2026-07-06')
for lab,mask in [('ST',isST),('nonST',~isST)]:
    r=np.abs(ret[1:cut+1][mask[1:cut+1]&traded[1:cut+1]&traded[:cut]])
    r=r[np.isfinite(r)]
    print(f"fingerprint_pre20260706 {lab}: n={len(r)} share_absret_gt5.5pct={float((r>0.055).mean()):.4f} gt9.5pct={float((r>0.095).mean()):.4f} p99={float(np.percentile(r,99)):.4f} max={float(r.max()):.4f}")
gaps=Counter()
for t,j,dr in ev:
    pt=prev_traded(t,j); gaps[t-pt if pt>=0 else -1]+=1
print("gap_switch_minus_prev_traded_panel_days",sorted(gaps.items()))
print(f"switch_on_traded_day={sum(bool(traded[t,j]) for t,j,_ in ev)}/{len(ev)}")
bf=[]
for j in range(N):
    idx=np.flatnonzero(traded[:,j])
    if len(idx):
        n=int(isST[:idx[0],j].sum())
        if n: bf.append((n,syms[j],days[int(idx[0])]))
print(f"isST_before_first_trade_stocks={len(bf)} top={sorted(bf,reverse=True)[:5]}")
# deterministic sample 5+5
rng=np.random.default_rng(932)
pool=[e for e in ev if '2021-01-01'<=days[e[0]]<='2026-12-08']
sample=[]
for dr in (1,-1):
    p=[e for e in pool if e[2]==dr]
    idx=rng.choice(len(p),size=5,replace=False)
    sample += [p[i] for i in sorted(idx)]
    print(f"pool {'on' if dr>0 else 'off'}={len(p)} sampled_idx_sorted={sorted(int(i) for i in idx)}")
print("sample10:")
for t,j,dr in sample:
    pt,nt=prev_traded(t,j),next_traded(t,j)
    # new-state spell length
    k=t
    while k<T and isST[k,j]==isST[t,j]: k+=1
    # max |ret| over next 20 traded days from switch, and prior 20 traded days
    def maxret(idxs):
        vals=[abs(C[i,j]/C[i-1,j]-1) for i in idxs if i>0 and traded[i,j] and traded[i-1,j]]
        return f"{max(vals):.4f}" if vals else "NA"
    after_idx=[i for i in range(t,min(T,t+40)) if traded[i,j]][:20]
    before_idx=[i for i in range(max(0,t-40),t) if traded[i,j]][-20:]
    print(f"  {syms[j]} {'戴帽' if dr>0 else '摘帽'} switch={days[t]} prev_traded={days[pt] if pt>=0 else 'NA'} next_traded={days[nt] if nt>=0 else 'NA'} gap_prev_panel_days={t-pt if pt>=0 else 'NA'} new_state_len={k-t} traded_on_switch={bool(traded[t,j])} maxabsret_before20={maxret(before_idx)} maxabsret_after20={maxret(after_idx)} close_prev={C[pt,j]:.2f} close_next={C[nt,j]:.2f}" if pt>=0 and nt>=0 else f"  {syms[j]} {'戴帽' if dr>0 else '摘帽'} switch={days[t]} prev_traded_idx={pt} next_traded_idx={nt} new_state_len={k-t}")
print("announcement_alignment=未核实 (no announcement dates in local panel; external公告 not consulted in this run)")
print("conclusion: see report")
