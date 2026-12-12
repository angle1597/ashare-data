#!/usr/bin/env python3
"""1225: W4 2026 worsen-14 (1217 yr2026 left-tail worsen) per-trade entry/overnight/exit three segments, descriptive only, no filter. Extends 1217 verbatim (all recon asserts kept); 1217: W4 left-tail exit-recovery composition: 1192 partial-backfill 9 vs worsen 18 (full 4 for accounting), yearly/two-segment counts and magnitudes. Descriptive only, no filter. Extends 1192 verbatim (all 1187/1192 recon asserts kept). 1192:  W4 left-tail (31) full three-segment yearly: entry-intraday + overnight + exit-intraday sums/means and whether exit segment backfills (exit>0 / total>0 / exit_sum vs |entry+overnight sum|), yearly + two segments, left vs rest. Descriptive only, no filter. Extends 1187 run.py verbatim (recon asserts kept); 1187: W4 non-deferred entry-intraday left tail (entry excess <= -0.03,
fixed descriptive cut from 1182; 2026: 19/90=21.11%) vs same-trade
overnight segment, yearly. Descriptive only, trials=0, no filter:
entry segment is known only at entry-day close (post-entry), so the
left-tail grouping cannot be an entry filter; overnight is the next
segment of the SAME trades. Reuses 1182 data loading / W4
non-deferred 246-trade caliber verbatim (1177 segments/EW).
Segments (log): entry=log(Cf[en]/O[en]), overnight=log(O[en+1]/Cf[en])
(non-deferred nights=1), exit=log(Cf[x]/O[x]); excess = trade minus
same-window EW mean per segment (1158 ew_base verbatim via 1182).
Paper only, offline, no orders."""
import os, hashlib, warnings, importlib.util
from collections import Counter
from datetime import date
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
                p10=float(np.quantile(v,0.1)), p90=float(np.quantile(v,0.9)),
                min=float(v.min()), max=float(v.max()),
                pos=int((v>0).sum()))
def fmt(s):
    if s is None: return "n=0 sum=nan mean=nan med=nan std=nan p10=nan p90=nan min=nan max=nan pos=0/0 pos_rate=nan"
    return (f"n={s['n']} sum={s['sum']:.4f} mean={s['mean']:.4f} med={s['med']:.4f} "
            f"std={s['std']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} min={s['min']:.4f} "
            f"max={s['max']:.4f} pos={s['pos']}/{s['n']} pos_rate={s['pos']/s['n']:.4f}")
def ranks(v):
    v=np.asarray(v,float); order=np.argsort(v); r=np.empty(len(v),float); r[order]=np.arange(len(v),dtype=float)
    # average ranks for ties
    sv=v[order]; i=0
    while i<len(v):
        j=i
        while j+1<len(v) and sv[j+1]==sv[i]: j+=1
        if j>i: r[order[i:j+1]]=(i+j)/2.0
        i=j+1
    return r
def corr(a,b):
    a=np.asarray(a,float); b=np.asarray(b,float); m=np.isfinite(a)&np.isfinite(b); a,b=a[m],b[m]
    if len(a)<3 or a.std()==0 or b.std()==0: return float('nan'), float('nan'), len(a)
    return float(np.corrcoef(a,b)[0,1]), float(np.corrcoef(ranks(a),ranks(b))[0,1]), len(a)

def group_line(tag, sel, denom_n=None, all_over_sum=None):
    """Same-trade segment stats for a group defined by entry excess."""
    n=len(sel)
    days=len(set(r['en'] for r in sel))
    weeks=len(set(r['week'] for r in sel))
    print(f"GROUP1187 {tag} n={n} entry_days={days} entry_weeks={weeks} "
          f"share_of_denom={n/denom_n:.4f}" if denom_n else
          f"GROUP1187 {tag} n={n} entry_days={days} entry_weeks={weeks}")
    for key,label in [('entry_ex','entry_ex'),('overnight_ex','overnight_ex'),
                      ('exit_ex','exit_ex'),('entry_over_ex','entry_plus_overnight_ex'),
                      ('total_ex','total_ex')]:
        print(f"SEG1187 {tag} {label} {fmt(stats([r[key] for r in sel]))}")
    for key,label in [('entry_raw','entry_raw'),('overnight_raw','overnight_raw'),
                      ('exit_raw','exit_raw'),('total_raw','total_raw'),
                      ('ew_entry','ew_entry'),('ew_overnight','ew_overnight'),
                      ('ew_exit','ew_exit'),('ew_total','ew_total')]:
        s=stats([r[key] for r in sel])
        if s is None:
            print(f"SEG1187 {tag} {label} n=0 mean=nan med=nan pos_rate=nan")
        else:
            print(f"SEG1187 {tag} {label} n={s['n']} sum={s['sum']:.4f} mean={s['mean']:.4f} "
                  f"med={s['med']:.4f} pos={s['pos']}/{s['n']} pos_rate={s['pos']/s['n']:.4f}")
    # joint fixed descriptive overnight bins (same round cuts as 1182, not searched)
    ov=np.array([r['overnight_ex'] for r in sel],float)
    if n:
        for lab,m in [('gt0',ov>0),('gt0.03',ov>0.03),('le-0.03',ov<=-0.03),('le-0.06',ov<=-0.06),
                      ('-0.03_0',(ov>-0.03)&(ov<=0))]:
            print(f"JOINT1187 {tag} overnight_ex_{lab} n={int(m.sum())}/{n} rate={m.mean():.4f} "
                  f"sum={float(ov[m].sum()):.4f}")
        if all_over_sum:
            print(f"CONTRIB1187 {tag} overnight_ex_sum={float(ov.sum()):.4f} "
                  f"share_of_all246_overnight_ex_sum={float(ov.sum())/all_over_sum:.4f} "
                  f"overnight_ex_contrib_per_246={float(ov.sum())/246:.4f} "
                  f"entry_ex_contrib_per_246={float(np.sum([r['entry_ex'] for r in sel]))/246:.4f}")
    pc,sc,cn=corr([r['entry_ex'] for r in sel],[r['overnight_ex'] for r in sel])
    print(f"CORR1187 {tag} entry_ex_vs_overnight_ex n={cn} pearson={pc:.4f} spearman={sc:.4f}")
    s=stats([r['overnight_ex'] for r in sel])
    return s

def diff_line(tag, left, rest):
    sl=stats([r['overnight_ex'] for r in left]); sr=stats([r['overnight_ex'] for r in rest])
    el=stats([r['entry_ex'] for r in left]); er=stats([r['entry_ex'] for r in rest])
    tl=stats([r['total_ex'] for r in left]); tr=stats([r['total_ex'] for r in rest])
    if sl is None or sr is None:
        print(f"DIFF1187 {tag} left_n={len(left)} rest_n={len(rest)} overnight_mean_diff=nan (empty group)")
        return
    print(f"DIFF1187 {tag} left_n={len(left)} rest_n={len(rest)} "
          f"entry_ex_mean left={el['mean']:.4f} rest={er['mean']:.4f} diff={el['mean']-er['mean']:.4f} "
          f"overnight_ex_mean left={sl['mean']:.4f} rest={sr['mean']:.4f} diff={sl['mean']-sr['mean']:.4f} "
          f"overnight_ex_med left={sl['med']:.4f} rest={sr['med']:.4f} diff={sl['med']-sr['med']:.4f} "
          f"overnight_pos_rate left={sl['pos']/sl['n']:.4f} rest={sr['pos']/sr['n']:.4f} "
          f"diff={sl['pos']/sl['n']-sr['pos']/sr['n']:.4f} "
          f"total_ex_mean left={tl['mean']:.4f} rest={tr['mean']:.4f} diff={tl['mean']-tr['mean']:.4f}")

def three_seg_line(tag, sel):
    """1192: three-segment (entry/overnight/exit excess) yearly totals + exit backfill.
    Backfill defined descriptively by signs only (no new threshold):
    full = total_ex>0; partial = exit_ex>0 and total_ex<=0; worsen = exit_ex<=0.
    recovery_ratio_sum = exit_ex_sum / |entry+overnight sum| (only if that sum<0);
    per-trade recovery = exit_ex/|entry_over_ex| over trades with entry_over_ex<0."""
    n=len(sel)
    if n==0:
        print(f"THREE1192 {tag} n=0 entry_sum=nan overnight_sum=nan exit_sum=nan total_sum=nan (empty group)")
        print(f"BACKFILL1192 {tag} n=0 exit_pos=0/0 full_total_pos=0/0 partial=0/0 worsen_exit_nonpos=0/0 recovery_ratio_sum=nan")
        return
    e=np.array([r['entry_ex'] for r in sel]); o=np.array([r['overnight_ex'] for r in sel])
    x=np.array([r['exit_ex'] for r in sel]); t=np.array([r['total_ex'] for r in sel])
    assert np.allclose(e+o+x, t, atol=1e-9), tag
    eo=e+o
    def seg(v): 
        st=stats(v); return f"sum={st['sum']:.4f} mean={st['mean']:.4f} med={st['med']:.4f} pos={st['pos']}/{st['n']} pos_rate={st['pos']/st['n']:.4f}"
    print(f"THREE1192 {tag} n={n} entry_ex[{seg(e)}] overnight_ex[{seg(o)}] exit_ex[{seg(x)}] "
          f"entry_plus_overnight_ex[{seg(eo)}] total_ex[{seg(t)}] "
          f"cum_sum_after_entry={e.sum():.4f} cum_sum_after_overnight={eo.sum():.4f} cum_sum_after_exit={t.sum():.4f} "
          f"cum_mean_after_entry={e.mean():.4f} cum_mean_after_overnight={eo.mean():.4f} cum_mean_after_exit={t.mean():.4f}")
    full=int((t>0).sum()); partial=int(((x>0)&(t<=0)).sum()); worsen=int((x<=0).sum())
    rr = x.sum()/abs(eo.sum()) if eo.sum()<0 else float('nan')
    m = eo<0
    per = x[m]/np.abs(eo[m]) if m.sum() else np.array([])
    pst=stats(per)
    per_s = f"n={pst['n']} mean={pst['mean']:.4f} med={pst['med']:.4f} p10={pst['p10']:.4f} p90={pst['p90']:.4f} min={pst['min']:.4f} max={pst['max']:.4f}" if pst else "n=0"
    print(f"BACKFILL1192 {tag} n={n} exit_pos={int((x>0).sum())}/{n} exit_pos_rate={(x>0).mean():.4f} "
          f"exit_sum={x.sum():.4f} entry_plus_overnight_sum={eo.sum():.4f} recovery_ratio_sum={rr:.4f} "
          f"full_total_pos={full}/{n} full_rate={full/n:.4f} partial_exit_pos_total_nonpos={partial}/{n} partial_rate={partial/n:.4f} "
          f"worsen_exit_nonpos={worsen}/{n} worsen_rate={worsen/n:.4f} "
          f"per_trade_recovery_exit_over_abs_entry_over[{per_s}] "
          f"exit_offsets_at_least_half_entry_over={int((per>=0.5).sum())}/{int(m.sum()) if m.sum() else 0}")


def comp_class(r):
    if r['total_ex']>0: return 'full'
    if r['exit_ex']>0: return 'partial'
    return 'worsen'
def comp_line(tag, sel):
    """1217: within left tail, partial (exit>0,total<=0) vs worsen (exit<=0), full reference.
    Magnitudes: segment sums/means/meds, per-trade recovery exit/|entry+overnight|,
    exit share of group exit-sum components. Signs only, no new threshold."""
    n=len(sel)
    groups={k:[r for r in sel if comp_class(r)==k] for k in ('full','partial','worsen')}
    assert sum(len(v) for v in groups.values())==n
    print(f"COMP1217 {tag} left_n={n} full={len(groups['full'])} partial={len(groups['partial'])} worsen={len(groups['worsen'])} "
          + (f"partial_rate={len(groups['partial'])/n:.4f} worsen_rate={len(groups['worsen'])/n:.4f} full_rate={len(groups['full'])/n:.4f}" if n else "rates=nan"))
    for k in ('full','partial','worsen'):
        g=groups[k]
        if not g:
            print(f"COMP1217 {tag} {k} n=0 (empty)"); continue
        parts=[]
        for key in ('entry_ex','overnight_ex','entry_over_ex','exit_ex','total_ex'):
            st=stats([r[key] for r in g])
            parts.append(f"{key}[sum={st['sum']:.4f} mean={st['mean']:.4f} med={st['med']:.4f} min={st['min']:.4f} max={st['max']:.4f}]")
        per=np.array([r['exit_ex']/abs(r['entry_over_ex']) for r in g if r['entry_over_ex']<0])
        pst=stats(per)
        per_s=(f"n={pst['n']} mean={pst['mean']:.4f} med={pst['med']:.4f} p10={pst['p10']:.4f} p90={pst['p90']:.4f} min={pst['min']:.4f} max={pst['max']:.4f}" if pst else "n=0")
        eo_sum=float(np.sum([r['entry_over_ex'] for r in g])); x_sum=float(np.sum([r['exit_ex'] for r in g]))
        rr=x_sum/abs(eo_sum) if eo_sum<0 else float('nan')
        print(f"COMP1217 {tag} {k} n={len(g)} entry_days={len(set(r['en'] for r in g))} entry_weeks={len(set(r['week'] for r in g))} "
              + " ".join(parts) + f" recovery_ratio_sum={rr:.4f} per_trade_recovery[{per_s}] "
              f"exit_offsets_at_least_half={int((per>=0.5).sum())}/{len(per)}")
    # partial vs worsen direct magnitude contrast (means/sums), only if both nonempty
    gp,gw=groups['partial'],groups['worsen']
    if gp and gw:
        def ms(g,key):
            v=np.array([r[key] for r in g]); return v.sum(),v.mean(),np.median(v)
        out=[]
        for key in ('entry_ex','overnight_ex','entry_over_ex','exit_ex','total_ex'):
            ps,pm,pmd=ms(gp,key); ws,wm,wmd=ms(gw,key)
            out.append(f"{key}[partial_sum={ps:.4f} worsen_sum={ws:.4f} partial_mean={pm:.4f} worsen_mean={wm:.4f} mean_diff_p_minus_w={pm-wm:.4f} partial_med={pmd:.4f} worsen_med={wmd:.4f}]")
        print(f"CONTRAST1217 {tag} partial_n={len(gp)} worsen_n={len(gw)} " + " ".join(out))
    # exit-sum accounting across classes
    xs={k:float(np.sum([r['exit_ex'] for r in groups[k]])) if groups[k] else 0.0 for k in groups}
    ts={k:float(np.sum([r['total_ex'] for r in groups[k]])) if groups[k] else 0.0 for k in groups}
    print(f"ACCT1217 {tag} exit_sum full={xs['full']:.4f} partial={xs['partial']:.4f} worsen={xs['worsen']:.4f} left_total={sum(xs.values()):.4f} "
          f"total_ex_sum full={ts['full']:.4f} partial={ts['partial']:.4f} worsen={ts['worsen']:.4f} left_total={sum(ts.values()):.4f} "
          f"pos_exit_sum_partial_plus_full={xs['partial']+xs['full']:.4f} neg_exit_sum_worsen={xs['worsen']:.4f}")


def main():
    ext=os.path.expanduser('~/workspace/helper942')
    p=Panel(f"{ext}/cache_full5_v3_ext.npz",f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    # W4 curve numbers carried from 1182 report (1177/1172 caliber), NOT recomputed here
    print("ALONG1182 source=1182_report_not_recomputed signal_n=255 signal_days=191 exec_med_n_per_seed=158 "
          "indep_weeks=297 range=2021-01-04..2026-12-11 days=1440 cost_terminal_med_0.25/0.5/1pct=4.8644/3.4146/1.6782 "
          "terminal_0.5pct_med_p10_p90=3.4146/2.6376/4.2434 maxdd_med_0.25/0.5/1pct=-0.3189/-0.3526/-0.4493 "
          "seg_2021_23/2024_26_0.5pct=2.6825/1.2574 yearly_0.5pct=1.5208/1.2967/1.3429/1.1454/1.3436/0.8550 "
          "weekly_t_med=1.51 ew_terminal=1.3572 ew_maxdd=-0.3080 w4_vs_ew_weekly_diff_t_med=1.17 "
          "rolling24m_0.5pct=1.9239/1.7639/1.5403/1.5255 seeds=30")
    print("CALIBER1187 inherited_from_1182_not_reverified panel942_extended mainboard3446 incl_delisted "
          "PIT_isST_excluded prev_close>=3 rp60<=0.5 entry=prev_limitup_and_day_before_not "
          "next_open_ratio_[0.960,0.970]_buy_at_open sell_next_close_deferred_if_limitdown_or_suspended "
          "single_stock_10000_lot_fraction cap=1+f*(r-cost) isST_2026-12-09..11_placeholder_unverified "
          "delisted_crash_completeness_unverified ew_n_per_trade_printed_in_RECON")
    a=p.di["2021-01-04"]; b=p.di["2026-12-11"]
    by=h.w4_events(p,a,b)
    rows=[]
    for en in sorted(by):
        for (i,op,x) in by[en]:
            xo=exit_open_day(p,en,i)
            d=date.fromisoformat(p.days[en]); iso=d.isocalendar()
            rows.append(dict(en=en,i=i,op=op,x=x,xo=xo,yr=int(p.days[en][:4]),
                             sym=p.syms[i],nights=x-en,week=(iso[0],iso[1])))
    mis=[r for r in rows if r['x']!=r['xo']]
    non=[r for r in rows if r['x']==r['xo']]
    print(f"RECON1187 n={len(rows)} deferred_n={len(mis)} nondeferred_n={len(non)}")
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
        r['total_raw']=float(np.log(p.Cf[x,i]/p.O[en,i]))
        assert abs(sum(r['segm'].values())-r['total_raw'])<1e-9, r['sym']
        r['ew_segm']=ew['ew_segm']
        r['segm_ex']={k:r['segm'][k]-ew['ew_segm'][k] for k in r['segm']}
        r['entry_ex']=r['segm_ex']['entry_intra']
        r['overnight_ex']=r['segm_ex']['overnight']
        r['exit_ex']=r['segm_ex']['exit_intra']
        r['entry_over_ex']=r['entry_ex']+r['overnight_ex']
        r['total_ex']=sum(r['segm_ex'].values())
        r['entry_raw']=r['segm']['entry_intra']; r['overnight_raw']=r['segm']['overnight']
        r['exit_raw']=r['segm']['exit_intra']
        r['ew_entry']=ew['ew_segm']['entry_intra']; r['ew_overnight']=ew['ew_segm']['overnight']
        r['ew_exit']=ew['ew_segm']['exit_intra']; r['ew_total']=sum(ew['ew_segm'].values())
    # recon vs 1182: entry yearly, left tail counts/sums, overnight headline
    exp_entry={2021:(27,0.4620,18),2022:(63,0.9371,38),2023:(12,0.1719,10),
               2024:(28,0.3437,19),2025:(26,0.2242,13),2026:(90,0.6078,48)}
    exp_left={2021:(2,-0.0801),2022:(4,-0.2232),2023:(0,0.0000),
              2024:(2,-0.0856),2025:(4,-0.1462),2026:(19,-0.9734)}
    for y in range(2021,2027):
        sub=[r for r in non if r['yr']==y]
        s=stats([r['entry_ex'] for r in sub])
        left=[r for r in sub if r['entry_ex']<=-0.03]
        ls=stats([r['entry_ex'] for r in left])
        lsum=ls['sum'] if ls else 0.0
        print(f"RECON1187 yr{y} n={s['n']} (1182:{exp_entry[y][0]}) entry_ex_sum={s['sum']:.4f} "
              f"(1182:{exp_entry[y][1]:.4f}) pos_n={s['pos']} (1182:{exp_entry[y][2]}) "
              f"left_le-0.03_n={len(left)}/{len(sub)} rate={len(left)/len(sub):.4f} "
              f"(1182:{exp_left[y][0]}/{exp_entry[y][0]}) left_entry_ex_sum={lsum:.4f} (1182:{exp_left[y][1]:.4f})")
        assert s['n']==exp_entry[y][0] and s['pos']==exp_entry[y][2]
        assert abs(round(s['sum'],4)-exp_entry[y][1])<5e-5
        assert len(left)==exp_left[y][0] and abs(round(lsum,4)-exp_left[y][1])<5e-5
    so=stats([r['overnight_ex'] for r in non]); se=stats([r['entry_ex'] for r in non])
    left_all=[r for r in non if r['entry_ex']<=-0.03]
    rest_all=[r for r in non if r['entry_ex']>-0.03]
    print(f"RECON1187 nondeferred entry_ex_sum={se['sum']:.4f} (1182:2.7467) pos_n={se['pos']}/246 (1182:146/246) "
          f"overnight_ex_sum={so['sum']:.4f} (1182:-1.2842) overnight_pos_n={so['pos']}/246 (1182:80/246) "
          f"left_n={len(left_all)}/246 left_rate={len(left_all)/246:.4f} (1182:31/246=0.1260) "
          f"left_entry_ex_sum={float(np.sum([r['entry_ex'] for r in left_all])):.4f} (1182:-1.5085) "
          f"rest_n={len(rest_all)} ew_n_range={min(r['ew_n'] for r in rows)}..{max(r['ew_n'] for r in rows)} "
          f"finite entry_ex={sum(np.isfinite(r['entry_ex']) for r in non)}/246 "
          f"finite overnight_ex={sum(np.isfinite(r['overnight_ex']) for r in non)}/246 "
          f"nights_non={dict(Counter(r['nights'] for r in non))} entry_days_non={len(set(r['en'] for r in non))} "
          f"entry_weeks_non={len(set(r['week'] for r in non))} "
          f"entry_range_non={p.days[min(r['en'] for r in non)]}..{p.days[max(r['en'] for r in non)]}")
    assert abs(round(se['sum'],4)-2.7467)<5e-5 and se['pos']==146
    assert abs(round(so['sum'],4)+1.2842)<5e-5 and so['pos']==80
    assert len(left_all)==31 and len(rest_all)==215
    all_over_sum=so['sum']
    # headline groups
    group_line('all246', non, denom_n=246, all_over_sum=all_over_sum)
    group_line('left_le-0.03', left_all, denom_n=246, all_over_sum=all_over_sum)
    group_line('rest_gt-0.03', rest_all, denom_n=246, all_over_sum=all_over_sum)
    diff_line('all246', left_all, rest_all)
    # fixed sub-split of left tail (1182 bins) + six fixed entry bins, overnight same-trade
    group_line('deep_le-0.06', [r for r in non if r['entry_ex']<=-0.06], denom_n=246, all_over_sum=all_over_sum)
    group_line('shallow_left_-0.06_-0.03', [r for r in non if -0.06<r['entry_ex']<=-0.03],
               denom_n=246, all_over_sum=all_over_sum)
    bins=[('bin_le-0.06',lambda v:v<=-0.06),('bin_-0.06_-0.03',lambda v:-0.06<v<=-0.03),
          ('bin_-0.03_0',lambda v:-0.03<v<=0.0),('bin_0_0.03',lambda v:0.0<v<=0.03),
          ('bin_0.03_0.06',lambda v:0.03<v<=0.06),('bin_gt0.06',lambda v:v>0.06)]
    for lab,f in bins:
        sel=[r for r in non if f(r['entry_ex'])]
        s=stats([r['overnight_ex'] for r in sel]); e=stats([r['entry_ex'] for r in sel])
        t=stats([r['total_ex'] for r in sel])
        print(f"BIN1187 {lab} n={len(sel)}/246 rate={len(sel)/246:.4f} entry_ex_mean={e['mean']:.4f} "
              f"overnight_ex {fmt(s)} total_ex_mean={t['mean']:.4f} total_ex_med={t['med']:.4f}")
    # yearly + two segments: all / left / rest, diff
    for y in range(2021,2027):
        sub=[r for r in non if r['yr']==y]
        left=[r for r in sub if r['entry_ex']<=-0.03]; rest=[r for r in sub if r['entry_ex']>-0.03]
        group_line(f'yr{y}_all', sub, denom_n=len(sub), all_over_sum=all_over_sum)
        group_line(f'yr{y}_left', left, denom_n=len(sub), all_over_sum=all_over_sum)
        group_line(f'yr{y}_rest', rest, denom_n=len(sub), all_over_sum=all_over_sum)
        diff_line(f'yr{y}', left, rest)
    for lab,cond in [('seg2021_23',lambda r:r['yr']<=2023),('seg2024_26',lambda r:r['yr']>=2024)]:
        sub=[r for r in non if cond(r)]
        left=[r for r in sub if r['entry_ex']<=-0.03]; rest=[r for r in sub if r['entry_ex']>-0.03]
        group_line(f'{lab}_all', sub, denom_n=len(sub), all_over_sum=all_over_sum)
        group_line(f'{lab}_left', left, denom_n=len(sub), all_over_sum=all_over_sum)
        group_line(f'{lab}_rest', rest, denom_n=len(sub), all_over_sum=all_over_sum)
        diff_line(lab, left, rest)

    # 1192 extension: left-tail three-segment yearly + exit backfill (descriptive, signs only)
    three_seg_line('all246', non)
    three_seg_line('left_le-0.03', left_all)
    three_seg_line('rest_gt-0.03', rest_all)
    for y in range(2021,2027):
        sub=[r for r in non if r['yr']==y]
        three_seg_line(f'yr{y}_all', sub)
        three_seg_line(f'yr{y}_left', [r for r in sub if r['entry_ex']<=-0.03])
        three_seg_line(f'yr{y}_rest', [r for r in sub if r['entry_ex']>-0.03])
    for lab,cond in [('seg2021_23',lambda r:r['yr']<=2023),('seg2024_26',lambda r:r['yr']>=2024)]:
        sub=[r for r in non if cond(r)]
        three_seg_line(f'{lab}_all', sub)
        three_seg_line(f'{lab}_left', [r for r in sub if r['entry_ex']<=-0.03])
        three_seg_line(f'{lab}_rest', [r for r in sub if r['entry_ex']>-0.03])

    # 1217 extension: left-tail partial(9) vs worsen(18) composition, full(4) accounting
    assert len([r for r in left_all if comp_class(r)=='partial'])==9
    assert len([r for r in left_all if comp_class(r)=='worsen'])==18
    assert len([r for r in left_all if comp_class(r)=='full'])==4
    comp_line('left_all', left_all)
    for y in range(2021,2027):
        comp_line(f'yr{y}_left', [r for r in left_all if r['yr']==y])
    for lab,cond in [('seg2021_23_left',lambda r:r['yr']<=2023),('seg2024_26_left',lambda r:r['yr']>=2024)]:
        comp_line(lab, [r for r in left_all if cond(r)])
    # 1225 extension: 2026 worsen 14 per-trade three segments (descriptive only)
    import csv as _csv
    drag=sorted([r for r in left_all if r['yr']==2026 and comp_class(r)=='worsen'],
                key=lambda r:(r['en'],r['sym']))
    assert len(drag)==14, len(drag)
    for k,r in enumerate(drag,1):
        assert abs(r['entry_ex']+r['overnight_ex']+r['exit_ex']-r['total_ex'])<1e-9
        print(f"TRADE1225 {k:02d} entry_date={p.days[r['en']]} exit_date={p.days[r['x']]} sym={r['sym']} "
              f"entry_ex={r['entry_ex']:.4f} overnight_ex={r['overnight_ex']:.4f} exit_ex={r['exit_ex']:.4f} "
              f"entry_over_ex={r['entry_over_ex']:.4f} total_ex={r['total_ex']:.4f} "
              f"entry_raw={r['entry_raw']:.4f} overnight_raw={r['overnight_raw']:.4f} exit_raw={r['exit_raw']:.4f} total_raw={r['total_raw']:.4f}")
    _sums={key:float(np.sum([r[key] for r in drag])) for key in ('entry_ex','overnight_ex','exit_ex','entry_over_ex','total_ex')}
    # recon vs 1217 COMP yr2026 worsen sums
    for _k,_exp in [('entry_ex',-0.6876),('overnight_ex',-0.1492),('exit_ex',-0.5798),('total_ex',-1.4167)]:
        assert abs(round(_sums[_k],4)-_exp)<5e-5, (_k,_sums[_k],_exp)
    for key in ('entry_ex','overnight_ex','exit_ex','entry_over_ex','total_ex'):
        _st=stats([r[key] for r in drag])
        print(f"SUM1225 {key} n={_st['n']} sum={_st['sum']:.4f} mean={_st['mean']:.4f} med={_st['med']:.4f} "
              f"min={_st['min']:.4f} max={_st['max']:.4f} pos={_st['pos']}/{_st['n']}")
    _tot=_sums['total_ex']; _gross=sum(abs(_sums[k]) for k in ('entry_ex','overnight_ex','exit_ex'))
    print(f"SHARE1225 total_ex_sum={_tot:.4f} entry_share_of_total={_sums['entry_ex']/_tot:.4f} "
          f"overnight_share_of_total={_sums['overnight_ex']/_tot:.4f} exit_share_of_total={_sums['exit_ex']/_tot:.4f} "
          f"entry_over_share_of_total={_sums['entry_over_ex']/_tot:.4f} gross_abs_seg_sum={_gross:.4f} "
          f"entry_abs_share={abs(_sums['entry_ex'])/_gross:.4f} overnight_abs_share={abs(_sums['overnight_ex'])/_gross:.4f} "
          f"exit_abs_share={abs(_sums['exit_ex'])/_gross:.4f}")
    _months=Counter(p.days[r['en']][:7] for r in drag)
    _days=Counter(p.days[r['en']] for r in drag)
    _tot_sorted=sorted((r['total_ex'] for r in drag))
    print(f"CLUSTER1225 n=14 entry_days={len(set(r['en'] for r in drag))} entry_weeks={len(set(r['week'] for r in drag))} "
          f"entry_range={p.days[min(r['en'] for r in drag)]}..{p.days[max(r['en'] for r in drag)]} "
          f"months={dict(sorted(_months.items()))} max_same_entry_day={max(_days.values())} "
          f"days_with_ge2={sum(1 for v in _days.values() if v>=2)} "
          f"overnight_pos={sum(1 for r in drag if r['overnight_ex']>0)}/14 "
          f"worst3_total_sum={sum(_tot_sorted[:3]):.4f} worst3_share_of_total={sum(_tot_sorted[:3])/_tot:.4f} "
          f"worst1_total={_tot_sorted[0]:.4f} worst1_share_of_total={_tot_sorted[0]/_tot:.4f}")
    for _d in sorted(_days):
        if _days[_d]>=2:
            _g=[r for r in drag if p.days[r['en']]==_d]
            print(f"SAME1225 entry_date={_d} n={len(_g)} syms={','.join(r['sym'] for r in _g)} total_ex_sum={float(np.sum([r['total_ex'] for r in _g])):.4f}")
    _csv_path=os.path.join(os.path.dirname(os.path.abspath(__file__)),'trades1225.csv')
    with open(_csv_path,'w',newline='') as _f:
        _w=_csv.writer(_f)
        _w.writerow(['k','entry_date','exit_date','sym','entry_ex','overnight_ex','exit_ex','entry_over_ex','total_ex','entry_raw','overnight_raw','exit_raw','total_raw'])
        for k,r in enumerate(drag,1):
            _w.writerow([k,p.days[r['en']],p.days[r['x']],r['sym']] +
                        [f"{r[key]:.6f}" for key in ('entry_ex','overnight_ex','exit_ex','entry_over_ex','total_ex','entry_raw','overnight_raw','exit_raw','total_raw')])
    print(f"CSV1225 path=trades1225.csv rows={len(drag)}")
    print("TRIALS1225 trials=0 descriptive per-trade three-segment listing of 1217 yr2026 left-tail worsen 14; 0 searched, 0 new thresholds, no filter, no rule change; hist ~15000 param sets unchanged")
    print("NOTE1225 worsen class known only at exit close, not knowable at entry open, no filter; n=14, same-day trades not independent; log-excess sums, not portfolio returns; significance/true OOS unverified. Paper only, no orders.")
    print("DONE1225")
    print("TRIALS1217 trials=0 descriptive 1192 left-tail partial(exit>0,total<=0,9) vs worsen(exit<=0,18) yearly/magnitude composition, full(total>0,4) accounting only; 0 searched, 0 new thresholds, no filter, no rule change; hist ~15000 param sets unchanged")
    print("TRIALS1192 trials=0 descriptive left-tail(entry_ex<=-0.03 fixed from 1182/1187) three-segment "
          "entry+overnight+exit yearly/two-segment totals and exit-backfill sign counts; 0 searched, "
          "0 new thresholds (0.5 in per-trade recovery count is a fixed descriptive half, not searched), "
          "no filter, no rule change; hist ~15000 param sets unchanged")
    print("NOTE1217 class known only at exit close (post-entry+overnight), not knowable at entry open, no filter; yearly partial/worsen n small (2023 empty, 2026 worsen dominates); magnitudes are log-excess sums/means, not portfolio returns; diff significance, true OOS unverified. Paper only, no orders.")
    print("NOTE1192 entry segment known at entry-day close: post-entry grouping, not knowable at entry open, "
          "no entry filter; left yearly n=0..19 small (2023 empty, 2026=19/31); exit backfill is sign/ratio "
          "description only; EW finite-filtered per segment; limit-down -9.5% approx, auction fill, "
          "isST 2026-12-09..11 placeholder, delisted crash completeness, diff significance, true OOS unverified. "
          "Paper only, no orders.")
    print("DONE1217")
if __name__=="__main__": main()
