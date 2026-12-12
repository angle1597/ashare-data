#!/usr/bin/env python3
"""1158: 1154's 2024-02-27 deferred cluster (4 trades, seg sum -0.2680)
vs same-window main-board equal weight and same-day other W4 trades.
Descriptive only, trials=0, no rule change. seg=log(Cf[x_close]/O[x_open])
verbatim from 1154/1148; cluster entry 2024-02-27, x_open=2024-02-28,
x_close=2024-02-29 for all 4. EW analog per stock over identical segment:
seg_i=log(Cf[2024-02-29]/O[2024-02-28]), exit-intraday log(Cf[02-28]/O[02-28]),
r_current_i=log(Cf[02-29]/O[02-27]), r_nextopen_i=log(O[02-28]/O[02-27]).
Primary EW universe = panel mret universe (main & traded & ~bad, no ST
exclusion, as 981 mret); sensitivity = non-ST & Cf[02-26]>=3.
Breadth percentiles vs 2021-01-04..2026-12-11. Paper only, offline."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel = h.Panel
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()
def exit_open_day(p,en,i):
    x=en+1
    while x<p.T:
        if not np.isfinite(p.O[x,i]) or p.O[x,i]<=0 or not np.isfinite(p.C[x,i]): x+=1; continue
        if p.O[x,i]/p.Cf[x-1,i]-1<=-0.095: x+=1; continue
        break
    return x
def agg(tag, v):
    v=np.asarray(v,float); v=v[np.isfinite(v)]
    print(f"{tag} n={len(v)} sum={v.sum():.4f} mean={v.mean():.4f} med={np.median(v):.4f} "
          f"p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} min={v.min():.4f} max={v.max():.4f} "
          f"neg_share={(v<0).mean():.4f}")
    return v
def pctile(v, x):  # share of v <= x
    v=np.asarray(v,float); v=v[np.isfinite(v)]; return float((v<=x).mean())

def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz",f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]
    by=h.w4_events(p,a,b)
    en=p.di["2024-02-27"]; d28, d29 = en+1, en+2
    assert p.days[d28]=="2024-02-28" and p.days[d29]=="2024-02-29"
    # all W4 signals, seg verbatim 1154
    rows=[]
    for e in sorted(by):
        for (i,op,x) in by[e]:
            xo=exit_open_day(p,e,i)
            sell=p.O[xo,i] if xo<=b else p.Cf[b,i]
            rows.append(dict(en=e,i=i,op=op,x=x,xo=xo,seg=float(np.log(p.Cf[x,i]/sell)),sym=p.syms[i]))
    same=[r for r in rows if r['en']==en]
    cluster=[r for r in same if r['x']!=r['xo']]
    other=[r for r in same if r['x']==r['xo']]
    print(f"RECON1158 same_day_w4 n={len(same)} cluster_deferred n={len(cluster)} other n={len(other)} "
          f"cluster_seg_sum={sum(r['seg'] for r in cluster):.4f} (1154:-0.2680)")
    assert len(cluster)==4 and abs(round(sum(r['seg'] for r in cluster),4)+0.2680)<5e-5
    for tag,sel in [('CLUSTER1158',cluster),('OTHER1158',other),('SAMEDAY1158',same)]:
        for r in sorted(sel,key=lambda r:r['seg']):
            i=r['i']
            print(f"{tag} sym={r['sym']} op_ratio={r['op']:.4f} x_open={p.days[r['xo']]} x_close={p.days[r['x']]} "
                  f"seg={r['seg']:.4f} exit_intraday28={np.log(p.Cf[d28,i]/p.O[d28,i]):.4f} "
                  f"extra29={np.log(p.Cf[d29,i]/p.Cf[d28,i]):.4f} "
                  f"r_current={p.Cf[r['x'],i]/p.O[en,i]-1:.4f} r_nextopen={p.O[r['xo'],i]/p.O[en,i]-1:.4f} "
                  f"R28={p.R[d28,i]:.4f} R29={p.R[d29,i]:.4f} rp60_prev={p.rp60[en-1,i]:.4f}")
        if sel:
            agg(f"AGG1158 {tag}_seg",[r['seg'] for r in sel])
            agg(f"AGG1158 {tag}_exit_intraday28",[np.log(p.Cf[d28,r['i']]/p.O[d28,r['i']]) for r in sel])
            agg(f"AGG1158 {tag}_r_current_simple",[p.Cf[r['x'],r['i']]/p.O[en,r['i']]-1 for r in sel])
    # EW per-stock identical segments
    base = p.main & p.traded[d28] & p.traded[d29] & ~p.bad[d28] & ~p.bad[d29] \
           & np.isfinite(p.O[en]) & (p.O[en]>0) & np.isfinite(p.O[d28]) & (p.O[d28]>0)
    for tag,mask in [('EW1158_main',base),
                     ('EW1158_nonST_ge3',base & ~p.ISST[en-1] & (p.Cf[en-1]>=3))]:
        idx=np.where(mask)[0]
        seg=np.log(p.Cf[d29,idx]/p.O[d28,idx])
        intra=np.log(p.Cf[d28,idx]/p.O[d28,idx])
        extra=np.log(p.Cf[d29,idx]/p.Cf[d28,idx])
        rcur=np.log(p.Cf[d29,idx]/p.O[en,idx]); rno=np.log(p.O[d28,idx]/p.O[en,idx])
        agg(f"{tag}_seg",seg); agg(f"{tag}_exit_intraday28",intra); agg(f"{tag}_extra29",extra)
        agg(f"{tag}_r_current_log",rcur); agg(f"{tag}_r_nextopen_log",rno)
        print(f"{tag} ld28_n={int((p.R[d28,idx]<=-0.095).sum())} ld28_share={(p.R[d28,idx]<=-0.095).mean():.4f} "
              f"lu28_share={(p.R[d28,idx]>=0.095).mean():.4f} down28_share={(p.R[d28,idx]<0).mean():.4f} "
              f"ld29_share={(p.R[d29,idx]<=-0.095).mean():.4f}")
        cm=np.mean([r['seg'] for r in cluster]); ci=np.mean([np.log(p.Cf[d28,r['i']]/p.O[d28,r['i']]) for r in cluster])
        print(f"{tag}_vs_cluster cluster_mean_seg={cm:.4f} ew_mean_seg={seg.mean():.4f} excess={cm-seg.mean():.4f} "
              f"ew_share_of_cluster_mean={seg.mean()/cm:.4f} cluster_mean_pctile_in_ew={pctile(seg,cm):.4f} "
              f"cluster_intra_mean={ci:.4f} ew_intra_mean={intra.mean():.4f} intra_excess={ci-intra.mean():.4f} "
              f"cluster_intra_pctile={pctile(intra,ci):.4f}")
        for r in sorted(cluster,key=lambda r:r['seg']):
            print(f"{tag}_pctile {r['sym']} seg={r['seg']:.4f} pctile={pctile(seg,r['seg']):.4f} "
                  f"intra28={np.log(p.Cf[d28,r['i']]/p.O[d28,r['i']]):.4f} intra_pctile={pctile(intra,np.log(p.Cf[d28,r['i']]/p.O[d28,r['i']])):.4f}")
    # panel mret (close-close EW) + breadth, percentile vs window
    for t in [en-1,en,d28,d29,d29+1]:
        m=p.main & p.traded[t] & ~p.bad[t]
        print(f"BREADTH1158 {p.days[t]} mret={p.mret[t]:.4f} medR={np.median(p.R[t,m]):.4f} "
              f"ld_main_n={int((p.LD[t]&p.main).sum())} lu_main_n={int((p.LU[t]&p.main).sum())} "
              f"down_share={(p.R[t,m]<0).mean():.4f} n={int(m.sum())}")
    mret_win=p.mret[a:b+1]
    ld_win=np.array([int((p.LD[t]&p.main).sum()) for t in range(a,b+1)])
    lu_win=np.array([int((p.LU[t]&p.main).sum()) for t in range(a,b+1)])
    for t in [en,d28,d29]:
        print(f"BREADTHPCT1158 {p.days[t]} mret={p.mret[t]:.4f} mret_pctile={pctile(mret_win,p.mret[t]):.4f} "
              f"ld_n={int((p.LD[t]&p.main).sum())} ld_pctile={pctile(ld_win,int((p.LD[t]&p.main).sum())):.4f} "
              f"lu_n={int((p.LU[t]&p.main).sum())} lu_pctile={pctile(lu_win,int((p.LU[t]&p.main).sum())):.4f} win_days={b-a+1}")
    print(f"EWCLOSE1158 log_mret_0227={np.log1p(p.mret[en]):.4f} log_mret_0228={np.log1p(p.mret[d28]):.4f} "
          f"log_mret_0229={np.log1p(p.mret[d29]):.4f} cum_0227_0229={np.log1p(p.mret[en])+np.log1p(p.mret[d28])+np.log1p(p.mret[d29]):.4f}")
    # pre-pool: W4 conditions before open-ratio filter, entry 2024-02-27
    cnd=np.where(p.LU[en-1]&~p.LU[en-2]&p.main&p.valid[en-1]&~p.ISST[en-1]
                 &(p.Cf[en-1]>=3)&np.isfinite(p.rp60[en-1])&(p.rp60[en-1]<=0.5))[0]
    pool=[]
    for i in cnd:
        if not np.isfinite(p.O[en,i]) or p.O[en,i]<=0 or not np.isfinite(p.O[d28,i]) or p.O[d28,i]<=0: continue
        pool.append((int(i),float(p.O[en,i]/p.Cf[en-1,i])))
    print(f"PREPOOL1158 n_before_op_filter={len(pool)} (LU {p.days[en-1]}, no LU {p.days[en-2]}, rp60<=0.5, nonST, >=3)")
    for tag,sel in [('op_in_096_097',[q for q in pool if 0.96<=q[1]<=0.97]),
                    ('op_lt_096',[q for q in pool if q[1]<0.96]),
                    ('op_gt_097',[q for q in pool if q[1]>0.97]),
                    ('op_outside',[q for q in pool if not (0.96<=q[1]<=0.97)]),
                    ('all_pool',pool)]:
        if not sel: print(f"PREPOOL1158 {tag} n=0"); continue
        idx=np.array([q[0] for q in sel])
        agg(f"PREPOOL1158 {tag}_seg29_28",np.log(p.Cf[d29,idx]/p.O[d28,idx]))
        agg(f"PREPOOL1158 {tag}_intra28",np.log(p.Cf[d28,idx]/p.O[d28,idx]))
        print(f"PREPOOL1158 {tag} ld28_share={(p.R[d28,idx]<=-0.095).mean():.4f} "
              f"op_mean={np.mean([q[1] for q in sel]):.4f} syms={','.join(p.syms[i] for i in idx)}")
    # all-W4 seg distribution context + neighbouring entry days
    allseg=np.array([r['seg'] for r in rows])
    agg("ALLW4_1158 seg",allseg)
    cm=np.mean([r['seg'] for r in cluster])
    print(f"ALLW4_1158 cluster_mean_seg={cm:.4f} pctile_in_all_w4_seg={pctile(allseg,cm):.4f} n_all={len(rows)}")
    for e in range(en-5,en+6):
        sel=[r for r in rows if r['en']==e]
        if sel: print(f"NEIGH1158 entry={p.days[e]} n={len(sel)} seg_sum={sum(r['seg'] for r in sel):.4f} "
                      f"seg_mean={np.mean([r['seg'] for r in sel]):.4f} deferred_n={sum(r['x']!=r['xo'] for r in sel)}")

    # decomposition of cluster-vs-EW / vs-prepool excess (descriptive arithmetic)
    idx=np.where(base)[0]
    ew_seg=np.log(p.Cf[d29,idx]/p.O[d28,idx]).mean()
    ew_intra=np.log(p.Cf[d28,idx]/p.O[d28,idx]).mean()
    ew_extra=np.log(p.Cf[d29,idx]/p.Cf[d28,idx]).mean()
    cl_seg=np.mean([r['seg'] for r in cluster])
    cl_intra=np.mean([np.log(p.Cf[d28,r['i']]/p.O[d28,r['i']]) for r in cluster])
    cl_extra=np.mean([np.log(p.Cf[d29,r['i']]/p.Cf[d28,r['i']]) for r in cluster])
    agg("AGG1158 CLUSTER1158_extra29",[np.log(p.Cf[d29,r['i']]/p.Cf[d28,r['i']]) for r in cluster])
    agg("AGG1158 CLUSTER1158_r_current_log",[np.log(p.Cf[r['x'],r['i']]/p.O[en,r['i']]) for r in cluster])
    agg("AGG1158 CLUSTER1158_r_nextopen_log",[np.log(p.O[r['xo'],r['i']]/p.O[en,r['i']]) for r in cluster])
    print(f"DECOMP1158 cluster_mean_seg={cl_seg:.4f} ew_mean_seg={ew_seg:.4f} excess={cl_seg-ew_seg:.4f} "
          f"intra_cluster={cl_intra:.4f} intra_ew={ew_intra:.4f} intra_excess={cl_intra-ew_intra:.4f} "
          f"extra_cluster={cl_extra:.4f} extra_ew={ew_extra:.4f} extra_excess={cl_extra-ew_extra:.4f} "
          f"ew_share_seg={ew_seg/cl_seg:.4f} ew_share_intra={ew_intra/cl_intra:.4f} "
          f"expected_ld_of4_at_ew_share={4*(p.R[d28,idx]<=-0.095).mean():.4f} actual_ld=4")
    pp_idx=np.array([q[0] for q in pool]); out_idx=np.array([q[0] for q in pool if not (0.96<=q[1]<=0.97)])
    print(f"DECOMP1158 vs_prepool28 prepool_mean_seg={np.log(p.Cf[d29,pp_idx]/p.O[d28,pp_idx]).mean():.4f} "
          f"cluster_excess_vs_prepool={cl_seg-np.log(p.Cf[d29,pp_idx]/p.O[d28,pp_idx]).mean():.4f} "
          f"op_outside24_mean_seg={np.log(p.Cf[d29,out_idx]/p.O[d28,out_idx]).mean():.4f} "
          f"cluster_excess_vs_outside={cl_seg-np.log(p.Cf[d29,out_idx]/p.O[d28,out_idx]).mean():.4f} "
          f"prepool_excess_vs_ew={np.log(p.Cf[d29,pp_idx]/p.O[d28,pp_idx]).mean()-ew_seg:.4f}")
    print("TRIALS1158 trials=0 descriptive same-window comparison of 1154 cluster; 0 searched, no rule change; hist ~15000 param sets unchanged")
    print("NOTE1158 seg event-level log decomposition, not tradable return; EW per-stock mean log, not compounded portfolio; "
          "limit-down -9.5% approx, auction fill, isST 2026-12-09..11 placeholder, delisted crash completeness, true OOS unverified. Paper only.")
    print("DONE1158")
if __name__=="__main__": main()
