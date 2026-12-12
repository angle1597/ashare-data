#!/usr/bin/env python3
"""1172: W4 deferred-9 overnight segment vs non-deferred 246 overnight
distribution. Extension of 1167 run.py, same caliber, descriptive only,
trials=0, no filter, no parameter search.
Overnight (1167 segments): sum over d in en..x-1 of log(O[d+1]/Cf[d]),
x = close-exit day (first day >=en+1 not suspended / not limit-down close).
Overnight excess = trade overnight - EW mean overnight over the same
1158-base universe (ew_base verbatim 1167), finite-filtered, n printed.
Deferred = x != xo (xo = open-exit day, 1167 definition), n=9;
non-deferred = x == xo, n=246.
NOTE duration: close-deferred overnight sums 2 nights, non-deferred
usually 1 night (nights=x-en printed); therefore also report
(a) first-night overnight log(O[en+1]/Cf[en]) excess for both groups
    (same EW universe, one night each), and
(b) per-night overnight excess = overnight_ex / nights,
as descriptive like-for-like companions. No filter is proposed.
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
    """1167 grouped holding segments for stocks idx (array) or single int."""
    single = np.isscalar(idx)
    idx = np.atleast_1d(np.asarray(idx))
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
                             yr=int(p.days[en][:4]),sym=p.syms[i],nights=x-en))
    mis=[r for r in rows if r['x']!=r['xo']]
    non=[r for r in rows if r['x']==r['xo']]
    print(f"RECON1172 n={len(rows)} deferred_n={len(mis)} nondeferred_n={len(non)} "
          f"deferred_seg_sum={sum(r['seg'] for r in mis):.4f} (1167:-0.7758)")
    assert len(rows)==255 and len(mis)==9 and len(non)==246
    assert abs(round(sum(r['seg'] for r in mis),4)+0.7758)<5e-5

    # EW per (en,xo,x) cached: seg / segments / first-night means + counts
    cache={}
    def ew_for(en,xo,x):
        key=(en,xo,x)
        if key in cache: return cache[key]
        idx=np.where(ew_base(p,en,xo,x))[0]
        seg_i=np.log(p.Cf[x,idx]/p.O[xo,idx])
        ok=np.isfinite(seg_i); idx,seg_i=idx[ok],seg_i[ok]
        ewseg=segments(p,en,x,idx)
        first=lg(p.O[en+1,idx], p.Cf[en,idx])
        out=dict(ew_n=len(idx), ew_seg=float(seg_i.mean()),
                 ew_segm={}, ew_segm_n={})
        for k,v in ewseg.items():
            vv=v[np.isfinite(v)]
            out['ew_segm_n'][k]=len(vv); out['ew_segm'][k]=float(vv.mean())
        fv=first[np.isfinite(first)]
        out['ew_first_n']=len(fv); out['ew_first']=float(fv.mean())
        if x-en>=2:
            second=lg(p.O[en+2,idx], p.Cf[en+1,idx])
            sv=second[np.isfinite(second)]
            out['ew_second_n']=len(sv); out['ew_second']=float(sv.mean())
        else:
            out['ew_second_n']=0; out['ew_second']=float('nan')
        cache[key]=out
        return out

    for r in rows:
        en,i,x,xo=r['en'],r['i'],r['x'],r['xo']
        ew=ew_for(en,xo,x)
        r['ew_n']=ew['ew_n']; r['ew_seg']=ew['ew_seg']; r['excess']=r['seg']-r['ew_seg']
        r['kind']=('close_deferred' if x>xo else 'open_deferred') if x!=xo else 'nondeferred'
        r['segm']=segments(p,en,x,i)
        r['total']=float(np.log(p.Cf[x,i]/p.O[en,i]))
        assert abs(sum(r['segm'].values())-r['total'])<1e-9, r['sym']
        r['ew_segm']=ew['ew_segm']; r['ew_segm_n']=ew['ew_segm_n']
        r['segm_ex']={k:r['segm'][k]-ew['ew_segm'][k] for k in r['segm']}
        r['overnight']=r['segm']['overnight']
        r['ew_overnight']=ew['ew_segm']['overnight']
        r['overnight_ex']=r['segm_ex']['overnight']
        r['overnight_ex_per_night']=r['overnight_ex']/r['nights']
        r['first_overnight']=float(lg(np.array([p.O[en+1,i]]), np.array([p.Cf[en,i]]))[0])
        r['ew_first']=ew['ew_first']; r['ew_first_n']=ew['ew_first_n']
        r['first_overnight_ex']=r['first_overnight']-r['ew_first']
        if r['nights']>=2:
            r['second_overnight']=float(lg(np.array([p.O[en+2,i]]), np.array([p.Cf[en+1,i]]))[0])
            r['ew_second']=ew['ew_second']
            r['second_overnight_ex']=r['second_overnight']-r['ew_second']
            assert abs(r['first_overnight']+r['second_overnight']-r['overnight'])<1e-9, r['sym']
        else:
            r['second_overnight']=float('nan'); r['ew_second']=float('nan'); r['second_overnight_ex']=float('nan')

    # recon vs 1167
    print(f"RECON1172 deferred excess_sum={sum(r['excess'] for r in mis):.4f} (1167:-0.4603) "
          f"ew_seg_sum={sum(r['ew_seg'] for r in mis):.4f} (1167:-0.3155) "
          f"overnight_sum={sum(r['overnight'] for r in mis):.4f} (1167:-0.8290) "
          f"overnight_ex_sum={sum(r['overnight_ex'] for r in mis):.4f} (1167:-0.7299) "
          f"overnight_neg_n={sum(r['overnight']<0 for r in mis)}/9 "
          f"overnight_ex_neg_n={sum(r['overnight_ex']<0 for r in mis)}/9 "
          f"entry_intra_ex_sum={sum(r['segm_ex']['entry_intra'] for r in mis):.4f} (1167:+0.4902) "
          f"mid_intra_ex_sum={sum(r['segm_ex']['mid_intra'] for r in mis):.4f} (1167:-0.3138) "
          f"exit_intra_ex_sum={sum(r['segm_ex']['exit_intra'] for r in mis):.4f} (1167:+0.3418)")
    assert abs(round(sum(r['excess'] for r in mis),4)+0.4603)<5e-5
    assert abs(round(sum(r['overnight'] for r in mis),4)+0.8290)<5e-5
    assert abs(round(sum(r['overnight_ex'] for r in mis),4)+0.7299)<5e-5
    assert abs(round(sum(r['segm_ex']['entry_intra'] for r in mis),4)-0.4902)<5e-5
    assert abs(round(sum(r['segm_ex']['mid_intra'] for r in mis),4)+0.3138)<5e-5
    assert abs(round(sum(r['segm_ex']['exit_intra'] for r in mis),4)-0.3418)<5e-5
    print(f"RECON1172 ew_cache_windows={len(cache)} ew_n_range={min(r['ew_n'] for r in rows)}..{max(r['ew_n'] for r in rows)} "
          f"ew_overnight_n_range={min(r['ew_segm_n']['overnight'] for r in rows)}..{max(r['ew_segm_n']['overnight'] for r in rows)} "
          f"finite_overnight_ex deferred={sum(np.isfinite(r['overnight_ex']) for r in mis)}/9 "
          f"nondeferred={sum(np.isfinite(r['overnight_ex']) for r in non)}/246")

    # nights (duration) distribution
    for tag,sel in [('deferred9',mis),('nondeferred246',non),('all255',rows)]:
        c=Counter(r['nights'] for r in sel)
        print(f"NIGHTS1172 {tag} " + " ".join(f"nights{k}={c[k]}" for k in sorted(c)) +
              f" entry_range={p.days[min(r['en'] for r in sel)]}..{p.days[max(r['en'] for r in sel)]} "
              f"entry_days={len(set(r['en'] for r in sel))}")

    # headline distributions
    for tag,sel in [('deferred9',mis),('nondeferred246',non),('all255',rows)]:
        for name,key in [('overnight','overnight'),('overnight_ex','overnight_ex'),
                         ('ew_overnight','ew_overnight'),
                         ('first_overnight','first_overnight'),
                         ('first_overnight_ex','first_overnight_ex'),
                         ('overnight_ex_per_night','overnight_ex_per_night')]:
            fmt('DIST1172', f"{tag} {name}", stats([r[key] for r in sel]))

    # deferred placement inside non-deferred distribution
    non_ex=np.array([r['overnight_ex'] for r in non])
    non_first=np.array([r['first_overnight_ex'] for r in non])
    for name,key,base in [('overnight_ex','overnight_ex',non_ex),
                          ('first_overnight_ex','first_overnight_ex',non_first)]:
        dv=np.array([r[key] for r in mis])
        pct=[float((base<=v).mean()) for v in dv]
        print(f"PLACE1172 {name} deferred9 pctile_in_nondeferred246 mean={np.mean(pct):.4f} med={np.median(pct):.4f} "
              f"min={np.min(pct):.4f} max={np.max(pct):.4f} "
              f"below_nondeferred_p10_n={int((dv<np.quantile(base,0.1)).sum())}/9 "
              f"below_nondeferred_med_n={int((dv<np.median(base)).sum())}/9 "
              f"deferred_mean_pctile={float((base<=dv.mean()).mean()):.4f} "
              f"deferred_med_pctile={float((base<=np.median(dv)).mean()):.4f} "
              f"mean_diff_deferred_minus_nondeferred={dv.mean()-base.mean():.4f} "
              f"med_diff={np.median(dv)-np.median(base):.4f}")

    # yearly + two-segment, both groups
    for tag,sel in [('deferred9',mis),('nondeferred246',non)]:
        for y in range(2021,2027):
            sub=[r for r in sel if r['yr']==y]
            if not sub:
                print(f"YEAR1172 {tag} yr{y} n=0"); continue
            so=stats([r['overnight'] for r in sub]); se=stats([r['overnight_ex'] for r in sub])
            sf=stats([r['first_overnight_ex'] for r in sub])
            print(f"YEAR1172 {tag} yr{y} n={len(sub)} overnight_mean={so['mean']:.4f} overnight_med={so['med']:.4f} "
                  f"overnight_pos_rate={so['pos']/so['n']:.4f} overnight_ex_sum={se['sum']:.4f} "
                  f"overnight_ex_mean={se['mean']:.4f} overnight_ex_med={se['med']:.4f} "
                  f"overnight_ex_pos_n={se['pos']}/{se['n']} overnight_ex_pos_rate={se['pos']/se['n']:.4f} "
                  f"first_overnight_ex_mean={sf['mean']:.4f} first_overnight_ex_med={sf['med']:.4f} "
                  f"first_overnight_ex_pos_rate={sf['pos']/sf['n']:.4f}")
        for lab,sub in [('seg2021_23',[r for r in sel if r['yr']<=2023]),
                        ('seg2024_26',[r for r in sel if r['yr']>=2024])]:
            if not sub:
                print(f"YEAR1172 {tag} {lab} n=0"); continue
            so=stats([r['overnight'] for r in sub]); se=stats([r['overnight_ex'] for r in sub])
            sf=stats([r['first_overnight_ex'] for r in sub])
            print(f"YEAR1172 {tag} {lab} n={len(sub)} overnight_mean={so['mean']:.4f} overnight_med={so['med']:.4f} "
                  f"overnight_pos_rate={so['pos']/so['n']:.4f} overnight_ex_sum={se['sum']:.4f} "
                  f"overnight_ex_mean={se['mean']:.4f} overnight_ex_med={se['med']:.4f} "
                  f"overnight_ex_pos_n={se['pos']}/{se['n']} overnight_ex_pos_rate={se['pos']/se['n']:.4f} "
                  f"first_overnight_ex_mean={sf['mean']:.4f} first_overnight_ex_med={sf['med']:.4f} "
                  f"first_overnight_ex_pos_rate={sf['pos']/sf['n']:.4f}")

    # second night (close-deferred only; non-deferred have no second night)
    cd=[r for r in mis if r['kind']=='close_deferred']
    for name,key in [('second_overnight','second_overnight'),('ew_second','ew_second'),
                     ('second_overnight_ex','second_overnight_ex')]:
        fmt('DIST1172', f"close_deferred8 {name}", stats([r[key] for r in cd]))
    print(f"DECOMP1172 close_deferred8 overnight_ex_sum={sum(r['overnight_ex'] for r in cd):.4f} "
          f"first_overnight_ex_sum={sum(r['first_overnight_ex'] for r in cd):.4f} "
          f"second_overnight_ex_sum={sum(r['second_overnight_ex'] for r in cd):.4f} "
          f"first_plus_second={sum(r['first_overnight_ex']+r['second_overnight_ex'] for r in cd):.4f} "
          f"note=ew_first/ew_second same ew_base universe, finite-filtered separately, "
          f"so first+second excess need not equal overnight_ex exactly")
    # deferred subgroups (inherit 1167 groupings)
    for tag,sel in [('close_deferred8',[r for r in mis if r['kind']=='close_deferred']),
                    ('open_deferred1',[r for r in mis if r['kind']=='open_deferred']),
                    ('cluster20240227_4',[r for r in mis if p.days[r['en']]=='2024-02-27']),
                    ('noncluster5',[r for r in mis if p.days[r['en']]!='2024-02-27'])]:
        for name,key in [('overnight','overnight'),('overnight_ex','overnight_ex'),
                         ('first_overnight_ex','first_overnight_ex')]:
            fmt('GROUP1172', f"{tag} {name}", stats([r[key] for r in sel]))

    # deferred detail sorted by overnight_ex, with pctile in non-deferred
    for r in sorted(mis,key=lambda r:r['overnight_ex']):
        print(f"TRADE1172 sym={r['sym']} entry={p.days[r['en']]} yr={r['yr']} kind={r['kind']} "
              f"x_open={p.days[r['xo']]} x_close={p.days[r['x']]} nights={r['nights']} "
              f"overnight={r['overnight']:.4f} ew_overnight={r['ew_overnight']:.4f} "
              f"overnight_ex={r['overnight_ex']:.4f} "
              f"pctile_in_nondeferred246={float((non_ex<=r['overnight_ex']).mean()):.4f} "
              f"first_overnight={r['first_overnight']:.4f} ew_first={r['ew_first']:.4f} "
              f"first_overnight_ex={r['first_overnight_ex']:.4f} "
              f"first_pctile_in_nondeferred246={float((non_first<=r['first_overnight_ex']).mean()):.4f} "
              f"ew_n={r['ew_n']} ew_overnight_n={r['ew_segm_n']['overnight']}")

    # non-deferred extremes (descriptive tails, no names-as-signal claim)
    for lab,sel in [('worst10',sorted(non,key=lambda r:r['overnight_ex'])[:10]),
                    ('best10',sorted(non,key=lambda r:r['overnight_ex'])[-10:][::-1])]:
        print(f"TAIL1172 nondeferred246 {lab} " +
              " ".join(f"{r['sym']}@{p.days[r['en']]}:{r['overnight_ex']:.4f}" for r in sel))

    print("TRIALS1172 trials=0 descriptive deferred9 vs nondeferred246 overnight distribution; "
          "0 searched, no filter, no rule change, no threshold; hist ~15000 param sets unchanged")
    print("NOTE1172 deferred overnight sums 2 nights for close-deferred8 vs usually 1 night non-deferred: "
          "raw/excess totals are duration-mismatched, read with first-night and per-night companions; "
          "n=9 with cluster4 same entry day/window, no significance/filter claim; overnight is post-entry "
          "information, not knowable at entry; EW finite-filtered per segment; limit-down -9.5% approx, "
          "auction fill, isST 2026-12-09..11 placeholder, delisted crash completeness, true OOS unverified. Paper only.")
    print("DONE1172")
if __name__=="__main__": main()
