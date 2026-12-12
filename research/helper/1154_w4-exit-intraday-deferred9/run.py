#!/usr/bin/env python3
"""1154: expand 1148's 9 deferred/misaligned exit trades (seg sum -0.7758).
Descriptive only, trials=0, no rule change. Reuses 1148/1143/981 definitions
verbatim: seg=log(Cf[x_close]/sell_open[x_open]); x_close=frozen next-close
exit deferring past suspension/close<=-9.5%; x_open=next tradable open not
sealed limit-down (open<=-9.5% vs prev Cf). Decomposition per trade:
 seg = exitday_intraday log(Cf[en+1]/O[en+1]) + extra log(Cf[x_close]/Cf[en+1])
       - open_defer_gap log(sell_open[x_open]/O[en+1])   [last term 0 if xo=en+1]
Also seg = pure_close_day log(Cf[x]/O[x]) + bridge log(O[x]/sell_open[xo]).
Paper only, offline."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel = h.Panel
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()
def exit_open_day(p,en,i):
    x=en+1; susp=ld=0
    while x<p.T:
        if not np.isfinite(p.O[x,i]) or p.O[x,i]<=0 or not np.isfinite(p.C[x,i]): susp+=1; x+=1; continue
        if p.O[x,i]/p.Cf[x-1,i]-1<=-0.095: ld+=1; x+=1; continue
        break
    return x,susp,ld
def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz",f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]
    by=h.w4_events(p,a,b)
    sigs=[(en,i,op,x) for en in sorted(by) for (i,op,x) in by[en]]
    rows=[]
    for en,i,op,x in sigs:
        xo,susp,ld=exit_open_day(p,en,i)
        sell=p.O[xo,i] if xo<=b else p.Cf[b,i]
        seg=np.log(p.Cf[x,i]/sell)
        rows.append(dict(en=en,i=i,op=op,x=x,xo=xo,seg=float(seg),yr=int(p.days[en][:4]),sym=p.syms[i]))
    seg=np.array([r['seg'] for r in rows])
    print(f"RECON1154 n={len(rows)} seg_net={seg.sum():.4f} (1148:+0.3661)")
    assert abs(round(seg.sum(),4)-0.3661)<5e-5
    mis=[r for r in rows if r['x']!=r['xo']]
    print(f"MIS1154 n={len(mis)} seg_sum={sum(r['seg'] for r in mis):.4f} (1148:-0.7758) all_neg={all(r['seg']<0 for r in mis)}")
    assert len(mis)==9 and abs(round(sum(r['seg'] for r in mis),4)+0.7758)<5e-5
    tot=sum(r['seg'] for r in mis); cum=0
    for r in sorted(mis,key=lambda r:r['seg']):
        en,i,x,xo=r['en'],r['i'],r['x'],r['xo']; cum+=r['seg']
        sell=p.O[xo,i]
        pure=np.log(p.Cf[x,i]/p.O[x,i]); bridge=np.log(p.O[x,i]/sell)
        exit_intra=np.log(p.Cf[en+1,i]/p.O[en+1,i]) if np.isfinite(p.O[en+1,i]) and p.O[en+1,i]>0 else np.nan
        extra=np.log(p.Cf[x,i]/p.Cf[en+1,i]); opengap=np.log(sell/p.O[en+1,i])
        r_cur=p.Cf[x,i]/p.O[en,i]-1; r_no=sell/p.O[en,i]-1
        kind='close_deferred' if x>xo else 'open_deferred'
        print(f"TRADE1154 sym={r['sym']} entry={p.days[en]} yr={r['yr']} kind={kind} op_ratio={r['op']:.4f} "
              f"x_open={p.days[xo]} x_close={p.days[x]} hold_close_days={x-en} hold_open_days={xo-en} "
              f"seg={r['seg']:.4f} seg_simple={np.expm1(r['seg']):.4f} share_of_mis={r['seg']/tot:.4f} cum_sorted={cum:.4f} "
              f"r_current={r_cur:.4f} r_nextopen={r_no:.4f} pure_close_day={pure:.4f} bridge={bridge:.4f} "
              f"exitday_intraday_en1={exit_intra:.4f} extra_after_en1_close={extra:.4f} open_defer_gap={opengap:.4f} "
              f"decomp_check={exit_intra+extra-opengap-r['seg']:.2e}")
        for t in range(en+1,max(x,xo)+1):
            o,c=p.O[t,i],p.C[t,i]
            why=[]
            if not np.isfinite(c): why.append('close_susp')
            elif p.valid[t,i] and p.R[t,i]<=-0.095: why.append('close_ld_defer')
            if not np.isfinite(o) or o<=0 or not np.isfinite(c): why.append('open_susp_defer')
            elif o/p.Cf[t-1,i]-1<=-0.095: why.append('open_ld_defer')
            print(f"  PATH1154 {r['sym']} {p.days[t]} O={o:.4f} C={c:.4f} R_close={p.R[t,i]:.4f} "
                  f"open_vs_prevCf={o/p.Cf[t-1,i]-1 if np.isfinite(o) else float('nan'):.4f} "
                  f"intraday={np.log(c/o) if np.isfinite(o) and o>0 and np.isfinite(c) else float('nan'):.4f} flags={','.join(why) or '-'}")
    # aggregates
    for tag,sel in [('all9',mis),('close_deferred8',[r for r in mis if r['x']>r['xo']]),
                    ('open_deferred1',[r for r in mis if r['x']<r['xo']])]:
        s=np.array([r['seg'] for r in sel])
        pure=np.array([np.log(p.Cf[r['x'],r['i']]/p.O[r['x'],r['i']]) for r in sel])
        bridge=np.array([np.log(p.O[r['x'],r['i']]/p.O[r['xo'],r['i']]) for r in sel])
        ei=np.array([np.log(p.Cf[r['en']+1,r['i']]/p.O[r['en']+1,r['i']]) for r in sel])
        ex=np.array([np.log(p.Cf[r['x'],r['i']]/p.Cf[r['en']+1,r['i']]) for r in sel])
        og=np.array([np.log(p.O[r['xo'],r['i']]/p.O[r['en']+1,r['i']]) for r in sel])
        print(f"AGG1154 {tag} n={len(sel)} seg_sum={s.sum():.4f} mean={s.mean():.4f} med={np.median(s):.4f} "
              f"min={s.min():.4f} max={s.max():.4f} pure_close_day_sum={pure.sum():.4f} bridge_sum={bridge.sum():.4f} "
              f"exitday_intraday_sum={ei.sum():.4f} extra_after_en1_sum={ex.sum():.4f} open_defer_gap_sum={og.sum():.4f}")
    for y in range(2021,2027):
        sel=[r for r in mis if r['yr']==y]; ally=[r for r in rows if r['yr']==y]
        print(f"YEAR1154 yr{y} mis_n={len(sel)}/{len(ally)} mis_seg={sum(r['seg'] for r in sel):.4f} "
              f"share_of_mis={sum(r['seg'] for r in sel)/tot if sel else 0:.4f} "
              f"year_seg_net={sum(r['seg'] for r in ally):.4f} aligned_seg={sum(r['seg'] for r in ally if r['x']==r['xo']):.4f}")
    # clusters by entry date
    from collections import Counter
    c=Counter(p.days[r['en']] for r in mis)
    for d,n in sorted(c.items()):
        sel=[r for r in mis if p.days[r['en']]==d]
        print(f"CLUSTER1154 entry={d} n={n} seg_sum={sum(r['seg'] for r in sel):.4f} syms={','.join(r['sym'] for r in sel)}")
    # leave-one / leave-cluster out of total net
    net=seg.sum()
    for r in sorted(mis,key=lambda r:r['seg']):
        print(f"LOO1154 remove {r['sym']} {p.days[r['en']]} seg={r['seg']:.4f} net_without={net-r['seg']:.4f}")
    print(f"LOO1154 remove_all9 net_without={net-tot:.4f} remove_2024feb27cluster net_without={net-sum(r['seg'] for r in mis if p.days[r['en']]=='2024-02-27'):.4f}")
    # executed frequency across 30 seeds (frozen selection)
    keys={(r['en'],r['i']):r for r in mis}; cnt=Counter(); seed_mis=[]
    for sd in range(30):
        eq,tr=h.run_w4(p,a,b,0.005,sd,by)
        s=0.0
        for (en,x,i,rr,capb,f,px) in tr:
            if (en,i) in keys: cnt[(en,i)]+=1; s+=keys[(en,i)]['seg']
        seed_mis.append(s)
    for (en,i),r in sorted(keys.items(),key=lambda kv:kv[1]['seg']):
        print(f"EXEC1154 {r['sym']} entry={p.days[en]} seg={r['seg']:.4f} executed_in_seeds={cnt[(en,i)]}/30")
    sm=np.array(seed_mis)
    print(f"EXEC1154 mis_seg_per_seed med={np.median(sm):.4f} p10={np.percentile(sm,10):.4f} p90={np.percentile(sm,90):.4f} "
          f"min={sm.min():.4f} max={sm.max():.4f} seeds_with_any={int((sm!=0).sum())}/30")
    print("TRIALS1154 trials=0 descriptive expansion of 1148; 0 searched, no rule change; hist ~15000 param sets unchanged")
    print("NOTE1154 seg event-level log decomposition, not tradable return; open/close limit-down -9.5% approx, "
          "auction fill, isST 2026-12-09..11 placeholder, delisted crash completeness, true OOS unverified. Paper only.")
    print("DONE1154")
if __name__=="__main__": main()
