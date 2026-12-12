#!/usr/bin/env python3
"""1163: expand 1158's same-window EW excess caliber to all 9 deferred
trades of 1154 (seg sum -0.7758), per trade and per year.
Descriptive only, trials=0, no rule change.
seg=log(Cf[x_close]/O[x_open]) verbatim 1154/1158 (x_open=next tradable
open not sealed limit-down, x_close=frozen next-close exit deferring past
suspension/close<=-9.5%; 8 close-deferred x_close=x_open+1d, 1 open-deferred
x_open=x_close+1d, formula unchanged).
EW analog per stock over the identical segment of each trade:
seg_i=log(Cf[x_close]/O[x_open]); excess=seg-mean(seg_i).
Primary EW universe = 1158 base generalized per trade:
main & traded[x_open] & traded[x_close] & ~bad[x_open] & ~bad[x_close]
& finite O[entry]>0 & finite O[x_open]>0 & finite O[entry+1]>0
(last term only binds for the open-deferred trade, needed for the
intra/extra/gap decomposition; for 2024-02-27 cluster it reproduces
1158 EW exactly, asserted below).
Sensitivity = non-ST & Cf[entry-1]>=3, as 1158.
Decomposition (1154 identity, applied to trade and EW alike):
seg = exitday_intraday log(Cf[en+1]/O[en+1]) + extra log(Cf[x]/Cf[en+1])
      - open_defer_gap log(O[x_open]/O[en+1]);
excess = intra_excess + extra_excess - gap_excess.
Paper only, offline."""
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
def pctile(v, x):
    v=np.asarray(v,float); v=v[np.isfinite(v)]; return float((v<=x).mean())

def ew_for(p, en, xo, x):
    base = p.main & p.traded[xo] & p.traded[x] & ~p.bad[xo] & ~p.bad[x] \
           & np.isfinite(p.O[en]) & (p.O[en]>0) & np.isfinite(p.O[xo]) & (p.O[xo]>0) \
           & np.isfinite(p.O[en+1]) & (p.O[en+1]>0)
    out={}
    for tag,mask in [('main',base),
                     ('nonST_ge3',base & ~p.ISST[en-1] & (p.Cf[en-1]>=3))]:
        idx=np.where(mask)[0]
        seg=np.log(p.Cf[x,idx]/p.O[xo,idx])
        intra=np.log(p.Cf[en+1,idx]/p.O[en+1,idx])
        extra=np.log(p.Cf[x,idx]/p.Cf[en+1,idx])
        gap=np.log(p.O[xo,idx]/p.O[en+1,idx])
        ok=np.isfinite(seg)&np.isfinite(intra)&np.isfinite(extra)&np.isfinite(gap)
        idx,seg,intra,extra,gap=idx[ok],seg[ok],intra[ok],extra[ok],gap[ok]
        out[tag]=dict(idx=idx,seg=seg,intra=intra,extra=extra,gap=gap,
                      ld_en1_share=float((p.R[en+1,idx]<=-0.095).mean()),
                      ld_en1_n=int((p.R[en+1,idx]<=-0.095).sum()))
    return out

def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz",f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]
    by=h.w4_events(p,a,b)
    rows=[]
    for en in sorted(by):
        for (i,op,x) in by[en]:
            xo=exit_open_day(p,en,i)
            sell=p.O[xo,i] if xo<=b else p.Cf[b,i]
            rows.append(dict(en=en,i=i,op=op,x=x,xo=xo,seg=float(np.log(p.Cf[x,i]/sell)),
                             yr=int(p.days[en][:4]),sym=p.syms[i]))
    seg_all=np.array([r['seg'] for r in rows])
    mis=[r for r in rows if r['x']!=r['xo']]
    print(f"RECON1163 n={len(rows)} seg_net={seg_all.sum():.4f} (1154:+0.3661) "
          f"mis_n={len(mis)} mis_seg_sum={sum(r['seg'] for r in mis):.4f} (1154:-0.7758)")
    assert len(mis)==9 and abs(round(sum(r['seg'] for r in mis),4)+0.7758)<5e-5
    # per-trade EW excess (1158 caliber)
    for r in mis:
        en,i,x,xo=r['en'],r['i'],r['x'],r['xo']
        ew=ew_for(p,en,xo,x); r['ew']=ew
        m=ew['main']; s=ew['nonST_ge3']
        r['intra']=float(np.log(p.Cf[en+1,i]/p.O[en+1,i]))
        r['extra']=float(np.log(p.Cf[x,i]/p.Cf[en+1,i]))
        r['gap']=float(np.log(p.O[xo,i]/p.O[en+1,i]))
        r['ew_seg']=float(m['seg'].mean()); r['excess']=r['seg']-r['ew_seg']
        r['intra_ex']=r['intra']-float(m['intra'].mean())
        r['extra_ex']=r['extra']-float(m['extra'].mean())
        r['gap_ex']=r['gap']-float(m['gap'].mean())
        r['ew_seg_sens']=float(s['seg'].mean()); r['excess_sens']=r['seg']-r['ew_seg_sens']
        r['kind']='close_deferred' if x>xo else 'open_deferred'
    # recon vs 1158 cluster numbers
    cl=[r for r in mis if p.days[r['en']]=='2024-02-27']
    assert len(cl)==4
    print(f"RECON1163 cluster20240227 n={len(cl)} seg_sum={sum(r['seg'] for r in cl):.4f} (1158:-0.2680) "
          f"ew_n={len(cl[0]['ew']['main']['seg'])} (1158:3195) ew_mean_seg={cl[0]['ew_seg']:.4f} (1158:-0.0233) "
          f"excess_mean={np.mean([r['excess'] for r in cl]):.4f} (1158:-0.0437) "
          f"ew_nonST_n={len(cl[0]['ew']['nonST_ge3']['seg'])} (1158:2838) ew_nonST_mean={cl[0]['ew_seg_sens']:.4f} (1158:-0.0226)")
    assert len(cl[0]['ew']['main']['seg'])==3195 and abs(round(cl[0]['ew_seg'],4)+0.0233)<5e-5
    assert abs(round(float(np.mean([r['excess'] for r in cl])),4)+0.0437)<5e-5
    tot_seg=sum(r['seg'] for r in mis); tot_ew=sum(r['ew_seg'] for r in mis); tot_ex=sum(r['excess'] for r in mis)
    for r in sorted(mis,key=lambda r:r['seg']):
        m=r['ew']['main']
        print(f"TRADE1163 sym={r['sym']} entry={p.days[r['en']]} yr={r['yr']} kind={r['kind']} "
              f"x_open={p.days[r['xo']]} x_close={p.days[r['x']]} seg={r['seg']:.4f} "
              f"ew_n={len(m['seg'])} ew_seg_mean={r['ew_seg']:.4f} ew_seg_med={np.median(m['seg']):.4f} "
              f"excess={r['excess']:.4f} ew_share_of_seg={r['ew_seg']/r['seg']:.4f} "
              f"seg_pctile_in_ew={pctile(m['seg'],r['seg']):.4f} "
              f"intra={r['intra']:.4f} ew_intra={m['intra'].mean():.4f} intra_excess={r['intra_ex']:.4f} "
              f"extra={r['extra']:.4f} ew_extra={m['extra'].mean():.4f} extra_excess={r['extra_ex']:.4f} "
              f"gap={r['gap']:.4f} ew_gap={m['gap'].mean():.4f} gap_excess={r['gap_ex']:.4f} "
              f"decomp_check={r['intra_ex']+r['extra_ex']-r['gap_ex']-r['excess']:.2e} "
              f"ew_nonST_n={len(r['ew']['nonST_ge3']['seg'])} ew_nonST_seg_mean={r['ew_seg_sens']:.4f} "
              f"excess_nonST={r['excess_sens']:.4f} "
              f"mret_en1={p.mret[r['en']+1]:.4f} ld_en1_n_ew={m['ld_en1_n']} ld_en1_share_ew={m['ld_en1_share']:.4f} "
              f"share_of_mis_seg={r['seg']/tot_seg:.4f} share_of_excess_sum={r['excess']/tot_ex:.4f}")
    def agg(tag,sel):
        if not sel:
            print(f"AGG1163 {tag} n=0 seg_sum=0.0000 ew_seg_sum=0.0000 excess_sum=0.0000"); return
        s=sum(r['seg'] for r in sel); e=sum(r['ew_seg'] for r in sel); ex=sum(r['excess'] for r in sel)
        print(f"AGG1163 {tag} n={len(sel)} seg_sum={s:.4f} seg_mean={s/len(sel):.4f} "
              f"ew_seg_sum={e:.4f} ew_seg_mean={e/len(sel):.4f} excess_sum={ex:.4f} excess_mean={ex/len(sel):.4f} "
              f"excess_med={np.median([r['excess'] for r in sel]):.4f} excess_min={min(r['excess'] for r in sel):.4f} "
              f"excess_max={max(r['excess'] for r in sel):.4f} excess_neg_n={sum(r['excess']<0 for r in sel)}/{len(sel)} "
              f"ew_share_of_seg_sum={e/s if s!=0 else float('nan'):.4f} "
              f"intra_excess_sum={sum(r['intra_ex'] for r in sel):.4f} extra_excess_sum={sum(r['extra_ex'] for r in sel):.4f} "
              f"gap_excess_sum={sum(r['gap_ex'] for r in sel):.4f} "
              f"excess_nonST_sum={sum(r['excess_sens'] for r in sel):.4f}")
    agg('all9',mis)
    agg('close_deferred8',[r for r in mis if r['kind']=='close_deferred'])
    agg('open_deferred1',[r for r in mis if r['kind']=='open_deferred'])
    agg('cluster20240227_4',cl)
    agg('noncluster5',[r for r in mis if p.days[r['en']]!='2024-02-27'])
    agg('seg2021_23',[r for r in mis if r['yr']<=2023])
    agg('seg2024_26',[r for r in mis if r['yr']>=2024])
    for y in range(2021,2027):
        sel=[r for r in mis if r['yr']==y]
        ally=[r for r in rows if r['yr']==y]
        if sel:
            print(f"YEAR1163 yr{y} mis_n={len(sel)}/{len(ally)} seg_sum={sum(r['seg'] for r in sel):.4f} "
                  f"ew_seg_sum={sum(r['ew_seg'] for r in sel):.4f} excess_sum={sum(r['excess'] for r in sel):.4f} "
                  f"excess_mean={np.mean([r['excess'] for r in sel]):.4f} "
                  f"share_of_excess_sum={sum(r['excess'] for r in sel)/tot_ex:.4f} "
                  f"share_of_mis_seg={sum(r['seg'] for r in sel)/tot_seg:.4f} syms={','.join(r['sym'] for r in sel)}")
        else:
            print(f"YEAR1163 yr{y} mis_n=0/{len(ally)} seg_sum=0.0000 ew_seg_sum=0.0000 excess_sum=0.0000 "
                  f"share_of_excess_sum=0.0000 share_of_mis_seg=0.0000 syms=-")
    # distinct segment windows (cluster 4 share one EW window)
    seen={}
    for r in mis: seen.setdefault((r['en'],r['xo'],r['x']),r)
    print(f"WINDOWS1163 distinct_windows={len(seen)} ew_seg_sum_distinct={sum(r['ew_seg'] for r in seen.values()):.4f} "
          f"(per-trade ew_seg_sum={tot_ew:.4f} counts 2024-02-27 window 4x, matching 4 trades)")
    for k,r in sorted(seen.items()):
        print(f"WINDOW1163 entry={p.days[r['en']]} x_open={p.days[r['xo']]} x_close={p.days[r['x']]} "
              f"trades={sum(1 for q in mis if (q['en'],q['xo'],q['x'])==k)} ew_n={len(r['ew']['main']['seg'])} "
              f"ew_seg_mean={r['ew_seg']:.4f} ew_intra_mean={r['ew']['main']['intra'].mean():.4f} "
              f"mret_en1={p.mret[r['en']+1]:.4f} ld_en1_share_ew={r['ew']['main']['ld_en1_share']:.4f}")
    print("TRIALS1163 trials=0 descriptive per-trade EW excess of 1154 deferred9 in 1158 caliber; 0 searched, no rule change; hist ~15000 param sets unchanged")
    print("NOTE1163 seg/excess event-level log decomposition, not tradable return; EW per-stock mean log over identical segment, "
          "not compounded portfolio, no lot f/cost/selection order; cluster trades share one EW window (counted per trade); "
          "limit-down -9.5% approx, auction fill, isST 2026-12-09..11 placeholder, delisted crash completeness, true OOS unverified. Paper only.")
    print("DONE1163")
if __name__=="__main__": main()
