#!/usr/bin/env python3
"""1182: W4 non-deferred entry-intraday segment yearly decay composition.
Extension of 1177 run.py, same caliber, descriptive only, trials=0,
no filter, no parameter search. Question: entry excess mean fell
+0.0171 (2021) -> +0.0068 (2026); decompose by n / win rate /
avg win / avg loss / right tail (fixed descriptive bins >0.03/>0.06/
>0.10, top1/3/5 contribution). Bins/thresholds are fixed round
descriptive cut points chosen before looking at 1182 output, not
searched and not proposed as filters (entry segment known only at
entry-day close, post-entry information).
Non-deferred = x == xo (1172/1177 definition), n=246, nights=1.
Entry intraday: log(Cf[en]/O[en]); excess = trade - EW same-window
mean (1158 ew_base verbatim 1177), finite-filtered.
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
                p95=float(np.quantile(v,0.95)),
                min=float(v.min()), max=float(v.max()),
                pos=int((v>0).sum()), neg=int((v<0).sum()))
def comp_line(tag, sel):
    """Entry-excess composition: win/loss split + right/left tail + bins."""
    e = np.array([r['entry_ex'] for r in sel], float)
    er = np.array([r['entry'] for r in sel], float)
    ew = np.array([r['ew_entry'] for r in sel], float)
    s, sr, sw = stats(e), stats(er), stats(ew)
    n = s['n']; pos = e[e>0]; non = e[e<=0]
    pos_sum, non_sum = float(pos.sum()), float(non.sum())
    avg_pos = float(pos.mean()) if len(pos) else float('nan')
    avg_non = float(non.mean()) if len(non) else float('nan')
    days = len(set(r['en'] for r in sel))
    print(f"COMP1182 {tag} n={n} entry_days={days} n_share246={n/246:.4f} "
          f"entry_ex_sum={s['sum']:.4f} entry_ex_mean={s['mean']:.4f} entry_ex_med={s['med']:.4f} "
          f"std={s['std']:.4f} p10={s['p10']:.4f} p25={s['p25']:.4f} p75={s['p75']:.4f} "
          f"p90={s['p90']:.4f} p95={s['p95']:.4f} min={s['min']:.4f} max={s['max']:.4f} "
          f"pos_n={len(pos)}/{n} pos_rate={len(pos)/n:.4f} nonpos_n={len(non)}/{n} "
          f"pos_sum={pos_sum:.4f} nonpos_sum={non_sum:.4f} avg_pos={avg_pos:.4f} avg_nonpos={avg_non:.4f} "
          f"pos_contrib_per_trade={pos_sum/n:.4f} nonpos_contrib_per_trade={non_sum/n:.4f} "
          f"entry_raw_mean={sr['mean']:.4f} entry_raw_med={sr['med']:.4f} entry_raw_pos_rate={sr['pos']/n:.4f} "
          f"ew_entry_mean={sw['mean']:.4f} ew_entry_med={sw['med']:.4f}")
    # fixed descriptive tail thresholds (not searched, not filters)
    for th in (0.03, 0.06, 0.10):
        t = e[e>th]
        share_pos = float(t.sum())/pos_sum if pos_sum>0 else float('nan')
        share_tot = float(t.sum())/s['sum'] if s['sum']>0 else float('nan')
        print(f"TAIL1182 {tag} gt{th:.2f} n={len(t)}/{n} rate={len(t)/n:.4f} sum={float(t.sum()):.4f} "
              f"share_of_pos_sum={share_pos:.4f} share_of_total_sum={share_tot:.4f} "
              f"mean_contrib_per_trade={float(t.sum())/n:.4f}")
    for th in (-0.03, -0.06):
        t = e[e<=th]
        share_non = float(t.sum())/non_sum if non_sum<0 else float('nan')
        print(f"TAIL1182 {tag} le{th:.2f} n={len(t)}/{n} rate={len(t)/n:.4f} sum={float(t.sum()):.4f} "
              f"share_of_nonpos_sum={share_non:.4f} mean_contrib_per_trade={float(t.sum())/n:.4f}")
    # top-k contribution (descriptive concentration, not a filter)
    es = np.sort(e)[::-1]
    for k in (1, 3, 5):
        kk = min(k, n); top = float(es[:kk].sum())
        rest_mean = float(es[kk:].mean()) if n>kk else float('nan')
        print(f"TOP1182 {tag} top{k} sum={top:.4f} share_of_pos_sum={top/pos_sum if pos_sum>0 else float('nan'):.4f} "
              f"share_of_total_sum={top/s['sum'] if s['sum']>0 else float('nan'):.4f} "
              f"mean_ex_top{k}={rest_mean:.4f}")
    # fixed bins
    edges = [(-np.inf,-0.06),(-0.06,-0.03),(-0.03,0.0),(0.0,0.03),(0.03,0.06),(0.06,np.inf)]
    labs = ['le-0.06','-0.06_-0.03','-0.03_0','0_0.03','0.03_0.06','gt0.06']
    parts = []
    for (lo,hi),lab in zip(edges,labs):
        m = (e>lo)&(e<=hi) if np.isfinite(lo) else (e<=hi)
        if lab=='0_0.03': m = (e>0.0)&(e<=0.03)
        if lab=='gt0.06': m = e>0.06
        parts.append(f"bin_{lab}_n={int(m.sum())} bin_{lab}_sum={float(e[m].sum()):.4f}")
    print(f"BIN1182 {tag} n={n} " + " ".join(parts))
    return dict(n=n, mean=s['mean'], med=s['med'], pos_rate=len(pos)/n,
                avg_pos=avg_pos, avg_non=avg_non,
                pos_contrib=pos_sum/n, non_contrib=non_sum/n,
                raw_mean=sr['mean'], ew_mean=sw['mean'])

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
    print(f"RECON1182 n={len(rows)} deferred_n={len(mis)} nondeferred_n={len(non)}")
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
        r['overnight_ex']=r['segm_ex']['overnight']
    # recon vs 1177 entry yearly (sum/mean/pos) + overnight headline
    exp = {2021:(27,0.4620,0.0171,18),2022:(63,0.9371,0.0149,38),2023:(12,0.1719,0.0143,10),
           2024:(28,0.3437,0.0123,19),2025:(26,0.2242,0.0086,13),2026:(90,0.6078,0.0068,48)}
    for y,(en_n,en_sum,en_mean,en_pos) in exp.items():
        sub=[r for r in non if r['yr']==y]
        s=stats([r['entry_ex'] for r in sub])
        print(f"RECON1182 yr{y} n={s['n']} (1177:{en_n}) entry_ex_sum={s['sum']:.4f} (1177:{en_sum:.4f}) "
              f"entry_ex_mean={s['mean']:.4f} (1177:{en_mean:.4f}) pos_n={s['pos']} (1177:{en_pos})")
        assert s['n']==en_n and s['pos']==en_pos
        assert abs(round(s['sum'],4)-en_sum)<5e-5 and abs(round(s['mean'],4)-en_mean)<5e-5
    so=stats([r['overnight_ex'] for r in non])
    print(f"RECON1182 nondeferred overnight_ex_sum={so['sum']:.4f} (1177:-1.2842) pos_n={so['pos']}/246 (1177:80/246) "
          f"ew_n_range={min(r['ew_n'] for r in rows)}..{max(r['ew_n'] for r in rows)} "
          f"finite entry_ex={sum(np.isfinite(r['entry_ex']) for r in non)}/246 "
          f"nights_non={dict(Counter(r['nights'] for r in non))} entry_days_non={len(set(r['en'] for r in non))} "
          f"entry_range_non={p.days[min(r['en'] for r in non)]}..{p.days[max(r['en'] for r in non)]}")
    assert abs(round(so['sum'],4)+1.2842)<5e-5 and so['pos']==80
    # composition: all + yearly + segments
    res={}
    res['all']=comp_line('nondeferred246 all', non)
    for y in range(2021,2027):
        sub=[r for r in non if r['yr']==y]
        res[f'yr{y}']=comp_line(f'yr{y}', sub)
    res['seg2021_23']=comp_line('seg2021_23', [r for r in non if r['yr']<=2023])
    res['seg2024_26']=comp_line('seg2024_26', [r for r in non if r['yr']>=2024])
    # exact decomposition of mean change: dmean = d(pos_contrib)+d(non_contrib)
    for lab,ka,kb in [('yr2021_to_yr2026','yr2021','yr2026'),
                      ('seg2021_23_to_seg2024_26','seg2021_23','seg2024_26'),
                      ('yr2021_to_yr2025','yr2021','yr2025')]:
        A,B=res[ka],res[kb]
        print(f"DECOMP1182 {lab} mean {A['mean']:.4f}->{B['mean']:.4f} dmean={B['mean']-A['mean']:.4f} "
              f"d_pos_contrib={B['pos_contrib']-A['pos_contrib']:.4f} d_nonpos_contrib={B['non_contrib']-A['non_contrib']:.4f} "
              f"check_sum={(B['pos_contrib']-A['pos_contrib'])+(B['non_contrib']-A['non_contrib']):.4f} "
              f"pos_rate {A['pos_rate']:.4f}->{B['pos_rate']:.4f} avg_pos {A['avg_pos']:.4f}->{B['avg_pos']:.4f} "
              f"avg_nonpos {A['avg_non']:.4f}->{B['avg_non']:.4f} med {A['med']:.4f}->{B['med']:.4f} "
              f"raw_mean {A['raw_mean']:.4f}->{B['raw_mean']:.4f} ew_mean {A['ew_mean']:.4f}->{B['ew_mean']:.4f} "
              f"n {A['n']}->{B['n']}")
    print("TRIALS1182 trials=0 descriptive nondeferred246 entry-intraday yearly decay composition; "
          "0 searched, fixed descriptive tail bins only, no filter, no rule change, no threshold proposed; "
          "hist ~15000 param sets unchanged")
    print("NOTE1182 entry intraday known at entry-day close: post-entry, not knowable at entry open, "
          "no entry filter; EW finite-filtered per segment; limit-down -9.5% approx, auction fill, "
          "isST 2026-12-09..11 placeholder, delisted crash completeness, true OOS unverified. Paper only.")
    print("DONE1182")
if __name__=="__main__": main()
