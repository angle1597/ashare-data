#!/usr/bin/env python3
"""1167: W4 deferred-9 excess (1163 caliber) vs entry features: entry open
ratio op=O[en]/Cf[en-1] in [0.96,0.97], rp60[en-1]<=0.5, and holding-period
segments. Descriptive only, n=9, trials=0, no filter, no parameter search.
Excess/seg/EW verbatim 1163 (1158 EW base generalized per trade):
seg=log(Cf[x_close]/O[x_open]), excess=seg-mean_i log(Cf[x_close]/O[x_open]).
Holding segments decompose total log return entry-open -> Cf[x_close]:
 entry_intra=log(Cf[en]/O[en]); overnight=sum over d in en..x-1 log(O[d+1]/Cf[d]);
 mid_intra=sum intraday log(Cf[d]/O[d]) for en<d<x (close-deferred: d=en+1);
 exit_intra=log(Cf[x]/O[x]).
Sum of the four == log(Cf[x]/O[en]) (asserted per trade).
Segment excess = trade segment - EW mean segment over same 1158-base universe
(finite-filtered per segment, n printed). Correlations Pearson/Spearman n=9
descriptive only; median splits descriptive only, NOT a filter proposal.
Context: op/rp60 of deferred 9 vs all 255 W4 signals / 246 non-deferred.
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

def segments(p, en, x, idx):
    """Grouped holding segments for stocks idx (array) or single int.
    Returns dict of arrays (or floats) + finite counts."""
    single = np.isscalar(idx)
    idx = np.atleast_1d(np.asarray(idx))
    def lg(num, den):
        with np.errstate(divide='ignore', invalid='ignore'):
            v = np.log(num/den)
        return np.where(np.isfinite(v), v, np.nan)
    entry = lg(p.Cf[en,idx], p.O[en,idx])
    exit_ = lg(p.Cf[x,idx], p.O[x,idx])
    mid = np.zeros(len(idx)); mid_ok = np.ones(len(idx), bool)
    for d in range(en+1, x):
        v = lg(p.Cf[d,idx], p.O[d,idx]); mid_ok &= np.isfinite(v); mid += np.nan_to_num(v)
    if x == en+1:
        mid = np.zeros(len(idx))
    else:
        mid = np.where(mid_ok, mid, np.nan)
    over = np.zeros(len(idx)); over_ok = np.ones(len(idx), bool)
    for d in range(en, x):
        v = lg(p.O[d+1,idx], p.Cf[d,idx]); over_ok &= np.isfinite(v); over += np.nan_to_num(v)
    over = np.where(over_ok, over, np.nan)
    out = dict(entry_intra=entry, overnight=over, mid_intra=mid, exit_intra=exit_)
    if single:
        return {k: float(v[0]) for k,v in out.items()}
    return out

def ew_base(p, en, xo, x):
    return p.main & p.traded[xo] & p.traded[x] & ~p.bad[xo] & ~p.bad[x] \
           & np.isfinite(p.O[en]) & (p.O[en]>0) & np.isfinite(p.O[xo]) & (p.O[xo]>0) \
           & np.isfinite(p.O[en+1]) & (p.O[en+1]>0)

def corr(x, y):
    x=np.asarray(x,float); y=np.asarray(y,float)
    pear = float(np.corrcoef(x,y)[0,1])
    rx = np.argsort(np.argsort(x)); ry = np.argsort(np.argsort(y))
    spear = float(np.corrcoef(rx,ry)[0,1])
    return pear, spear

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
                             rp60=float(p.rp60[en-1,i]),
                             yr=int(p.days[en][:4]),sym=p.syms[i]))
    mis=[r for r in rows if r['x']!=r['xo']]
    non=[r for r in rows if r['x']==r['xo']]
    print(f"RECON1167 n={len(rows)} mis_n={len(mis)} mis_seg_sum={sum(r['seg'] for r in mis):.4f} (1163:-0.7758)")
    assert len(rows)==255 and len(mis)==9
    assert abs(round(sum(r['seg'] for r in mis),4)+0.7758)<5e-5
    for r in mis:
        en,i,x,xo=r['en'],r['i'],r['x'],r['xo']
        idx=np.where(ew_base(p,en,xo,x))[0]
        seg_i=np.log(p.Cf[x,idx]/p.O[xo,idx])
        ok=np.isfinite(seg_i); idx,seg_i=idx[ok],seg_i[ok]
        r['ew_n']=len(idx); r['ew_seg']=float(seg_i.mean()); r['excess']=r['seg']-r['ew_seg']
        r['kind']='close_deferred' if x>xo else 'open_deferred'
        r['segm']=segments(p,en,x,i)
        r['total']=float(np.log(p.Cf[x,i]/p.O[en,i]))
        ssum=sum(r['segm'].values())
        assert abs(ssum-r['total'])<1e-9, (r['sym'],ssum,r['total'])
        ewseg=segments(p,en,x,idx)
        r['ew_segm']={}; r['segm_ex']={}; r['ew_segm_n']={}
        for k,v in ewseg.items():
            vv=v[np.isfinite(v)]
            r['ew_segm_n'][k]=len(vv); r['ew_segm'][k]=float(vv.mean())
            r['segm_ex'][k]=r['segm'][k]-r['ew_segm'][k]
    tot_ex=sum(r['excess'] for r in mis)
    print(f"RECON1167 excess_sum={tot_ex:.4f} (1163:-0.4603) excess_neg_n={sum(r['excess']<0 for r in mis)}/9 "
          f"ew_seg_sum={sum(r['ew_seg'] for r in mis):.4f} (1163:-0.3155)")
    assert abs(round(tot_ex,4)+0.4603)<5e-5
    # context: op/rp60 deferred vs all/non-deferred
    for feat in ['op','rp60']:
        allv=np.array([r[feat] for r in rows]); misv=np.array([r[feat] for r in mis]); nonv=np.array([r[feat] for r in non])
        pct=[float((allv<=v).mean()) for v in misv]
        print(f"CONTEXT1167 feat={feat} all255 mean={allv.mean():.4f} med={np.median(allv):.4f} "
              f"p10={np.quantile(allv,0.1):.4f} p90={np.quantile(allv,0.9):.4f} min={allv.min():.4f} max={allv.max():.4f} | "
              f"deferred9 mean={misv.mean():.4f} med={np.median(misv):.4f} min={misv.min():.4f} max={misv.max():.4f} "
              f"pctile_in_all255_mean={np.mean(pct):.4f} pctile_med={np.median(pct):.4f} | "
              f"nondeferred246 mean={nonv.mean():.4f} med={np.median(nonv):.4f}")
    for r in sorted(mis,key=lambda r:r['excess']):
        s=r['segm']; e=r['segm_ex']
        print(f"TRADE1167 sym={r['sym']} entry={p.days[r['en']]} yr={r['yr']} kind={r['kind']} "
              f"x_open={p.days[r['xo']]} x_close={p.days[r['x']]} op={r['op']:.4f} rp60={r['rp60']:.4f} "
              f"seg={r['seg']:.4f} ew_seg={r['ew_seg']:.4f} ew_n={r['ew_n']} excess={r['excess']:.4f} "
              f"total_entryopen_to_xclose={r['total']:.4f} "
              f"entry_intra={s['entry_intra']:.4f} overnight={s['overnight']:.4f} "
              f"mid_intra={s['mid_intra']:.4f} exit_intra={s['exit_intra']:.4f} "
              f"entry_intra_ex={e['entry_intra']:.4f} overnight_ex={e['overnight']:.4f} "
              f"mid_intra_ex={e['mid_intra']:.4f} exit_intra_ex={e['exit_intra']:.4f} "
              f"ew_segm_n_entry={r['ew_segm_n']['entry_intra']} ew_segm_n_over={r['ew_segm_n']['overnight']} "
              f"ew_segm_n_mid={r['ew_segm_n']['mid_intra']} ew_segm_n_exit={r['ew_segm_n']['exit_intra']}")
    ex=np.array([r['excess'] for r in mis])
    feats=dict(op=np.array([r['op'] for r in mis]), rp60=np.array([r['rp60'] for r in mis]))
    for k in ['entry_intra','overnight','mid_intra','exit_intra']:
        feats[k]=np.array([r['segm'][k] for r in mis])
        feats[k+'_ex']=np.array([r['segm_ex'][k] for r in mis])
    for name,v in feats.items():
        pe,sp=corr(v,ex)
        print(f"CORR1167 feat={name} n=9 pearson_vs_excess={pe:.4f} spearman_vs_excess={sp:.4f} "
              f"feat_mean={v.mean():.4f} feat_med={np.median(v):.4f} feat_min={v.min():.4f} feat_max={v.max():.4f} feat_sum={v.sum():.4f}")
    pe,sp=corr(feats['op'],feats['rp60'])
    print(f"CORR1167 feat=op_vs_rp60 n=9 pearson={pe:.4f} spearman={sp:.4f}")
    # descriptive median splits (NOT a filter)
    for name in ['op','rp60']:
        v=feats[name]; med=float(np.median(v))
        lo=[r for r in mis if r[name]<=med]; hi=[r for r in mis if r[name]>med]
        print(f"SPLIT1167 feat={name} med={med:.4f} le_med n={len(lo)} excess_mean={np.mean([r['excess'] for r in lo]):.4f} "
              f"excess_sum={sum(r['excess'] for r in lo):.4f} syms={','.join(r['sym'] for r in lo)} | "
              f"gt_med n={len(hi)} excess_mean={np.mean([r['excess'] for r in hi]):.4f} "
              f"excess_sum={sum(r['excess'] for r in hi):.4f} syms={','.join(r['sym'] for r in hi)}")
    # segment aggregates
    for k in ['entry_intra','overnight','mid_intra','exit_intra']:
        v=np.array([r['segm'][k] for r in mis]); e=np.array([r['segm_ex'][k] for r in mis])
        print(f"SEGM1167 seg={k} n=9 sum={v.sum():.4f} mean={v.mean():.4f} med={np.median(v):.4f} "
              f"min={v.min():.4f} max={v.max():.4f} neg_n={int((v<0).sum())}/9 "
              f"excess_sum={e.sum():.4f} excess_mean={e.mean():.4f} excess_neg_n={int((e<0).sum())}/9")
    print(f"SEGM1167 total_entryopen_to_xclose sum={sum(r['total'] for r in mis):.4f} "
          f"mean={np.mean([r['total'] for r in mis]):.4f} seg_sum={sum(r['seg'] for r in mis):.4f} excess_sum={tot_ex:.4f} "
          f"note=total includes entry day; seg/excess start at O[x_open] (1163)")
    # close vs open deferred, cluster vs non (inherit 1163 groupings, features only)
    def grp(tag,sel):
        if not sel: print(f"GROUP1167 {tag} n=0"); return
        print(f"GROUP1167 {tag} n={len(sel)} excess_sum={sum(r['excess'] for r in sel):.4f} "
              f"excess_mean={np.mean([r['excess'] for r in sel]):.4f} op_mean={np.mean([r['op'] for r in sel]):.4f} "
              f"op_med={np.median([r['op'] for r in sel]):.4f} rp60_mean={np.mean([r['rp60'] for r in sel]):.4f} "
              f"rp60_med={np.median([r['rp60'] for r in sel]):.4f} "
              f"entry_intra_sum={sum(r['segm']['entry_intra'] for r in sel):.4f} "
              f"overnight_sum={sum(r['segm']['overnight'] for r in sel):.4f} "
              f"mid_intra_sum={sum(r['segm']['mid_intra'] for r in sel):.4f} "
              f"exit_intra_sum={sum(r['segm']['exit_intra'] for r in sel):.4f}")
    grp('all9',mis)
    grp('close_deferred8',[r for r in mis if r['kind']=='close_deferred'])
    grp('open_deferred1',[r for r in mis if r['kind']=='open_deferred'])
    grp('cluster20240227_4',[r for r in mis if p.days[r['en']]=='2024-02-27'])
    grp('noncluster5',[r for r in mis if p.days[r['en']]!='2024-02-27'])
    grp('seg2021_23',[r for r in mis if r['yr']<=2023])
    grp('seg2024_26',[r for r in mis if r['yr']>=2024])
    for y in range(2021,2027):
        grp(f'yr{y}',[r for r in mis if r['yr']==y])
    print("TRIALS1167 trials=0 descriptive n=9 excess vs op/rp60/holding-segments; 0 searched, no filter, no rule change; hist ~15000 param sets unchanged")
    print("NOTE1167 n=9 (cluster 4 share entry day/window) correlations/splits descriptive only, no significance/filter claim; "
          "segment excess EW finite-filtered per segment (n in TRADE lines); limit-down -9.5% approx, auction fill, "
          "isST 2026-12-09..11 placeholder, delisted crash completeness, true OOS unverified. Paper only.")
    print("DONE1167")
if __name__=="__main__": main()
