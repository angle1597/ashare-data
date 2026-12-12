#!/usr/bin/env python3
"""1177: W4 non-deferred 246 overnight negative segment yearly vs entry
intraday segment offset. Extension of 1172 run.py, same caliber,
descriptive only, trials=0, no filter, no parameter search.
Non-deferred = x == xo (1172 definition), n=246, nights=1.
Entry intraday (1167 segments): log(Cf[en]/O[en]).
Overnight: log(O[en+1]/Cf[en]) (=1172 overnight for non-deferred).
Excess = trade segment - EW mean segment over same ew_base universe
(1158 base, verbatim 1172), finite-filtered, n printed.
Offset: combined = entry + overnight (raw and excess); offset_ratio =
-overnight_ex_sum / entry_ex_sum when entry_ex_sum>0 (share of entry
excess eaten by overnight excess); also per-trade sign quadrants and
Pearson/Spearman corr(entry_ex, overnight_ex). Descriptive only.
Paper only, offline."""
import os, hashlib, warnings, importlib.util
from collections import Counter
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
def lg(num, den):
    with np.errstate(divide='ignore', invalid='ignore'):
        v = np.log(num/den)
    return np.where(np.isfinite(v), v, np.nan)
def segments(p, en, x, idx):
    single = np.isscalar(idx)
    idx = np.atleast_1d(np.asarray(idx))
    entry = lg(p.Cf[en,idx], p.O[en,idx])
    exit_ = lg(p.Cf[x,idx], p.O[x,idx])
    mid = np.zeros(len(idx)); mid_ok = np.ones(len(idx), bool)
    for d in range(en+1, x):
        v = lg(p.Cf[d,idx], p.O[d,idx]); mid_ok &= np.isfinite(v); mid += np.nan_to_num(v)
    mid = np.zeros(len(idx)) if x == en+1 else np.where(mid_ok, mid, np.nan)
    over = np.zeros(len(idx)); over_ok = np.ones(len(idx), bool)
    for d in range(en, x):
        v = lg(p.O[d+1,idx], p.Cf[d,idx]); over_ok &= np.isfinite(v); over += np.nan_to_num(v)
    over = np.where(over_ok, over, np.nan)
    out = dict(entry_intra=entry, overnight=over, mid_intra=mid, exit_intra=exit_)
    return {k: float(v[0]) for k,v in out.items()} if single else out
def ew_base(p, en, xo, x):
    return p.main & p.traded[xo] & p.traded[x] & ~p.bad[xo] & ~p.bad[x] \
           & np.isfinite(p.O[en]) & (p.O[en]>0) & np.isfinite(p.O[xo]) & (p.O[xo]>0) \
           & np.isfinite(p.O[en+1]) & (p.O[en+1]>0)
def stats(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v)==0: return None
    return dict(n=len(v), sum=float(v.sum()), mean=float(v.mean()),
                med=float(np.median(v)), std=float(v.std(ddof=1)) if len(v)>1 else 0.0,
                p10=float(np.quantile(v,0.1)), p25=float(np.quantile(v,0.25)),
                p75=float(np.quantile(v,0.75)), p90=float(np.quantile(v,0.9)),
                min=float(v.min()), max=float(v.max()),
                pos=int((v>0).sum()), neg=int((v<0).sum()))
def fmt(tag, name, s):
    if s is None:
        print(f"{tag} {name} n=0"); return
    print(f"{tag} {name} n={s['n']} sum={s['sum']:.4f} mean={s['mean']:.4f} med={s['med']:.4f} "
          f"std={s['std']:.4f} p10={s['p10']:.4f} p25={s['p25']:.4f} p75={s['p75']:.4f} p90={s['p90']:.4f} "
          f"min={s['min']:.4f} max={s['max']:.4f} pos_n={s['pos']}/{s['n']} pos_rate={s['pos']/s['n']:.4f} "
          f"neg_n={s['neg']}/{s['n']} neg_rate={s['neg']/s['n']:.4f}")
def corr(a,b):
    a=np.asarray(a,float); b=np.asarray(b,float); ok=np.isfinite(a)&np.isfinite(b)
    a,b=a[ok],b[ok]
    if len(a)<3: return float('nan'),float('nan'),len(a)
    pear=float(np.corrcoef(a,b)[0,1])
    ra=np.argsort(np.argsort(a)).astype(float); rb=np.argsort(np.argsort(b)).astype(float)
    spear=float(np.corrcoef(ra,rb)[0,1])
    return pear,spear,len(a)
def offset_line(tag, sel):
    e=np.array([r['entry_ex'] for r in sel]); o=np.array([r['overnight_ex'] for r in sel])
    c=e+o; er=np.array([r['entry'] for r in sel]); orr=np.array([r['overnight'] for r in sel]); cr=er+orr
    se,so,sc=stats(e),stats(o),stats(c); ser,sor,scr=stats(er),stats(orr),stats(cr)
    ratio = -so['sum']/se['sum'] if se['sum']>0 else float('nan')
    ratio_raw = -sor['sum']/ser['sum'] if ser['sum']>0 else float('nan')
    pear,spear,nc=corr(e,o)
    # quadrants on excess signs
    q_pp=int(((e>0)&(o>0)).sum()); q_pn=int(((e>0)&(o<=0)).sum())
    q_np=int(((e<=0)&(o>0)).sum()); q_nn=int(((e<=0)&(o<=0)).sum())
    print(f"OFFSET1177 {tag} n={len(sel)} entry_ex_sum={se['sum']:.4f} entry_ex_mean={se['mean']:.4f} entry_ex_med={se['med']:.4f} entry_ex_pos_n={se['pos']}/{se['n']} entry_ex_pos_rate={se['pos']/se['n']:.4f} "
          f"overnight_ex_sum={so['sum']:.4f} overnight_ex_mean={so['mean']:.4f} overnight_ex_med={so['med']:.4f} overnight_ex_pos_n={so['pos']}/{so['n']} overnight_ex_pos_rate={so['pos']/so['n']:.4f} "
          f"combined_ex_sum={sc['sum']:.4f} combined_ex_mean={sc['mean']:.4f} combined_ex_med={sc['med']:.4f} combined_ex_pos_n={sc['pos']}/{sc['n']} combined_ex_pos_rate={sc['pos']/sc['n']:.4f} "
          f"offset_ratio_ex={ratio:.4f} entry_raw_sum={ser['sum']:.4f} entry_raw_mean={ser['mean']:.4f} entry_raw_pos_rate={ser['pos']/ser['n']:.4f} "
          f"overnight_raw_sum={sor['sum']:.4f} overnight_raw_mean={sor['mean']:.4f} overnight_raw_pos_rate={sor['pos']/sor['n']:.4f} "
          f"combined_raw_sum={scr['sum']:.4f} combined_raw_mean={scr['mean']:.4f} combined_raw_pos_rate={scr['pos']/scr['n']:.4f} offset_ratio_raw={ratio_raw:.4f} "
          f"corr_entryex_overnightex_pearson={pear:.4f} spearman={spear:.4f} corr_n={nc} "
          f"quad_entrypos_overpos={q_pp} quad_entrypos_overnonpos={q_pn} quad_entrynonpos_overpos={q_np} quad_entrynonpos_overnonpos={q_nn}")
    return se,so,sc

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
            rows.append(dict(en=en,i=i,op=op,x=x,xo=xo,
                             yr=int(p.days[en][:4]),sym=p.syms[i],nights=x-en))
    mis=[r for r in rows if r['x']!=r['xo']]
    non=[r for r in rows if r['x']==r['xo']]
    print(f"RECON1177 n={len(rows)} deferred_n={len(mis)} nondeferred_n={len(non)}")
    assert len(rows)==255 and len(mis)==9 and len(non)==246
    cache={}
    def ew_for(en,xo,x):
        key=(en,xo,x)
        if key in cache: return cache[key]
        idx=np.where(ew_base(p,en,xo,x))[0]
        seg_i=np.log(p.Cf[x,idx]/p.O[xo,idx])
        ok=np.isfinite(seg_i); idx,seg_i=idx[ok],seg_i[ok]
        ewseg=segments(p,en,x,idx)
        out=dict(ew_n=len(idx), ew_segm={}, ew_segm_n={})
        for k,v in ewseg.items():
            vv=v[np.isfinite(v)]
            out['ew_segm_n'][k]=len(vv); out['ew_segm'][k]=float(vv.mean())
        cache[key]=out
        return out
    for r in rows:
        en,i,x,xo=r['en'],r['i'],r['x'],r['xo']
        ew=ew_for(en,xo,x)
        r['ew_n']=ew['ew_n']
        r['segm']=segments(p,en,x,i)
        r['total']=float(np.log(p.Cf[x,i]/p.O[en,i]))
        assert abs(sum(r['segm'].values())-r['total'])<1e-9, r['sym']
        r['ew_segm']=ew['ew_segm']; r['ew_segm_n']=ew['ew_segm_n']
        r['segm_ex']={k:r['segm'][k]-ew['ew_segm'][k] for k in r['segm']}
        r['entry']=r['segm']['entry_intra']; r['ew_entry']=ew['ew_segm']['entry_intra']
        r['entry_ex']=r['segm_ex']['entry_intra']
        r['overnight']=r['segm']['overnight']; r['ew_overnight']=ew['ew_segm']['overnight']
        r['overnight_ex']=r['segm_ex']['overnight']
        r['exit_ex']=r['segm_ex']['exit_intra']
    # recon vs 1172 non-deferred overnight
    so=stats([r['overnight_ex'] for r in non]); sor=stats([r['overnight'] for r in non])
    print(f"RECON1177 nondeferred overnight_ex_sum={so['sum']:.4f} (1172:-1.2842) overnight_ex_mean={so['mean']:.4f} (1172:-0.0052) "
          f"overnight_ex_med={so['med']:.4f} (1172:-0.0038) overnight_ex_pos_n={so['pos']}/246 (1172:80/246) "
          f"overnight_raw_sum={sor['sum']:.4f} (1172:-1.3684) overnight_raw_mean={sor['mean']:.4f} (1172:-0.0056) "
          f"ew_n_range={min(r['ew_n'] for r in rows)}..{max(r['ew_n'] for r in rows)} "
          f"finite entry_ex={sum(np.isfinite(r['entry_ex']) for r in non)}/246 overnight_ex={sum(np.isfinite(r['overnight_ex']) for r in non)}/246 "
          f"nights_non={dict(Counter(r['nights'] for r in non))} entry_days_non={len(set(r['en'] for r in non))} "
          f"entry_range_non={p.days[min(r['en'] for r in non)]}..{p.days[max(r['en'] for r in non)]}")
    assert abs(round(so['sum'],4)+1.2842)<5e-5 and abs(round(so['mean'],4)+0.0052)<5e-5
    assert so['pos']==80 and abs(round(sor['sum'],4)+1.3684)<5e-5
    # headline distributions non-deferred
    for name,key in [('entry_intra','entry'),('entry_intra_ex','entry_ex'),('ew_entry_intra','ew_entry'),
                     ('overnight','overnight'),('overnight_ex','overnight_ex'),('ew_overnight','ew_overnight'),
                     ('exit_intra_ex','exit_ex')]:
        fmt('DIST1177', f"nondeferred246 {name}", stats([r[key] for r in non]))
    fmt('DIST1177',"nondeferred246 combined_entry_overnight_raw",stats([r['entry']+r['overnight'] for r in non]))
    fmt('DIST1177',"nondeferred246 combined_entry_overnight_ex",stats([r['entry_ex']+r['overnight_ex'] for r in non]))
    # overall + yearly + segments offset
    offset_line('nondeferred246 all', non)
    for y in range(2021,2027):
        sub=[r for r in non if r['yr']==y]
        if not sub:
            print(f"YEAR1177 yr{y} n=0"); continue
        offset_line(f'yr{y}', sub)
        # yearly detail medians/p10p90 both segments
        for name,key in [('entry_ex','entry_ex'),('overnight_ex','overnight_ex')]:
            fmt('YEAR1177', f"yr{y} {name}", stats([r[key] for r in sub]))
    for lab,sub in [('seg2021_23',[r for r in non if r['yr']<=2023]),
                    ('seg2024_26',[r for r in non if r['yr']>=2024])]:
        offset_line(lab, sub)
    # conditional descriptive (sign split only, not a filter/threshold search)
    for lab,sub in [('entry_ex_pos',[r for r in non if r['entry_ex']>0]),
                    ('entry_ex_nonpos',[r for r in non if r['entry_ex']<=0]),
                    ('overnight_ex_pos',[r for r in non if r['overnight_ex']>0]),
                    ('overnight_ex_nonpos',[r for r in non if r['overnight_ex']<=0])]:
        if sub: offset_line(f'cond_{lab}', sub)
    # how often overnight wipes entry: combined_ex<=0 while entry_ex>0 etc.
    e=np.array([r['entry_ex'] for r in non]); o=np.array([r['overnight_ex'] for r in non]); c=e+o
    print(f"WIPE1177 entry_ex_pos_n={int((e>0).sum())}/246 of_which_combined_ex_nonpos_n={int(((e>0)&(c<=0)).sum())} "
          f"entry_ex_nonpos_n={int((e<=0).sum())}/246 of_which_combined_ex_pos_n={int(((e<=0)&(c>0)).sum())} "
          f"overnight_ex_abs_ge_entry_ex_abs_n={int((np.abs(o)>=np.abs(e)).sum())}/246")
    for y in range(2021,2027):
        sub=[r for r in non if r['yr']==y]
        if not sub: continue
        ee=np.array([r['entry_ex'] for r in sub]); oo=np.array([r['overnight_ex'] for r in sub]); cc=ee+oo
        print(f"WIPE1177 yr{y} n={len(sub)} entry_ex_pos_n={int((ee>0).sum())} of_which_combined_ex_nonpos_n={int(((ee>0)&(cc<=0)).sum())} "
              f"combined_ex_pos_n={int((cc>0).sum())}/{len(sub)}")
    print("TRIALS1177 trials=0 descriptive nondeferred246 yearly overnight vs entry-intraday offset; "
          "0 searched, no filter, no rule change, no threshold; sign-split conditional is descriptive only; hist ~15000 param sets unchanged")
    print("NOTE1177 entry intraday is known at entry-day close, overnight realized next open: both post-entry, "
          "not knowable at entry open, no entry filter; EW finite-filtered per segment; limit-down -9.5% approx, "
          "auction fill, isST 2026-12-09..11 placeholder, delisted crash completeness, true OOS unverified. Paper only.")
    print("DONE1177")
if __name__=="__main__": main()
