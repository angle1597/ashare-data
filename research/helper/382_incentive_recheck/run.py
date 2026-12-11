#!/usr/bin/env python3
"""382: independent recheck of 41 incentive-draft baseline (spec from 41/331 reports).
Event: type_name contains 股权激励计划, title contains 草案, excl 员工持股;
dedup (code6,signal_date) non-摘要 first. t0: disclosure <09:15 on trading day
-> same day else next trading day (announcement -> first buyable open, T+1 exec).
Filters PIT: t0-1 close>=3, isST(t0-1)=False, main board. Buy t0 open only if
gap in (-9.5%,+9.5%) [一字涨停/跌停开盘剔除并计数]; exit t0+h close, missing dropped.
Bench: main EW (finite close, prev>=3, non-ST) compounded t0..t0+h incl.
Placebo: same-day random eligible stock, seed 0. Basket: single-stock sequential
non-overlap, 30 seeds. Primary = ALL events (=41); de-overlap (=331) also shown.
Variants (predeclared here, 7): ALL / deoverlap / first-draft / revised /
gap<=2% / pre20<=0 / option-only. Trials = 7 variants x 3 horizons = 21 cells
(+segments/years descriptive). No parameter search.
Run: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py > output.txt 2>&1
"""
import glob, hashlib, math, os, re
from collections import defaultdict
import numpy as np, pandas as pd

W = os.path.expanduser("~/workspace/18w-work")
ANN = os.environ.get("ANN_DIR", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann"))
print("MANIFEST 382 recheck41 universe=main PIT-isST(t0-1) prev>=3 entry=t0-open gap(-9.5,9.5)% "
      "exit=t0+h close h=20/60/120 cost=0.25/0.5/1% trials=21cells(7var x 3h) no-search")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C = d["O"].astype(float), d["C"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
di = {x: i for i, x in enumerate(days)}
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} "
      f"finite_close_firstday={int(np.isfinite(C[0]).sum())} lastday={int(np.isfinite(C[-1]).sum())} "
      f"ever_finite={int(np.isfinite(C).any(0).sum())} dead_by_end={int((np.isfinite(C).any(0)&~np.isfinite(C[-1])).sum())}")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
elig = np.isfinite(C) & np.vstack([np.zeros((1,N),bool), C[:-1] >= 3]) & ~ISST
mkt = np.where(elig.sum(1) > 0, (R*elig).sum(1)/np.maximum(elig.sum(1),1), 0.0)
cum = np.cumprod(1+mkt[s0:e0+1])
print(f"WINDOW {days[s0]}..{days[e0]} BENCH_EW gross={cum[-1]:.4f} mdd={(cum/np.maximum.accumulate(cum)-1).min():.4f}")

files = sorted(glob.glob(f"{ANN}/data_raw/ann_raw_*.parquet"))
import pyarrow.parquet as pq
schemas = {tuple(pq.ParquetFile(f).schema_arrow.names) for f in files}
print(f"ANN files={len(files)} distinct_schemas={len(schemas)} cols={list(next(iter(schemas)))}")
raw = pd.concat([pd.read_parquet(f, columns=["art_code","code","title","type_name",
                 "notice_date","display_time","ei_time"]) for f in files], ignore_index=True)
tt, tn = raw.title.fillna(""), raw.type_name.fillna("")
print(f"FUNNEL ann_raw={len(raw)}")
draft = raw[tn.str.contains("股权激励计划") & tt.str.contains("草案")].copy()
print(f"FUNNEL type+草案={len(draft)}")
draft = draft[~draft.title.str.contains("员工持股", na=False)].copy()
print(f"FUNNEL excl员工持股={len(draft)} title_行权价={int(draft.title.str.contains('行权价').sum())} "
      f"title_授予价={int(draft.title.str.contains('授予价').sum())} title_元/股={int(draft.title.str.contains(r'元\\s*/\\s*股',regex=True).sum())}")

def signal_date(row):
    ts = ""
    for col in ("ei_time","display_time"):
        v = str(row.get(col) or "").strip().replace("T"," ")
        m = re.match(r"(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2}:\d{2})", v)
        if m: ts = f"{m.group(1)} {m.group(2)}"; break
        m = re.match(r"(\d{4}-\d{2}-\d{2})", v)
        if m: ts = f"{m.group(1)} 15:00:00"; break
    if not ts:
        nd = str(row.get("notice_date") or "")[:10]; ts = f"{nd} 15:00:00" if nd else ""
    if not ts: return None, "unknown"
    dd, tm = ts[:10], ts[11:19]
    bucket = "pre" if tm < "09:15:00" else ("intra" if "09:30:00" <= tm < "15:00:00" else "post")
    if dd not in di: bucket = "post"
    if bucket == "pre" and dd in di: return dd, bucket
    nxt = [x for x in days if x > dd]
    return (nxt[0] if nxt else None), bucket

draft[["signal_date","bucket"]] = draft.apply(lambda r: pd.Series(signal_date(r)), axis=1)
draft["code6"] = draft.code.astype(str).str.zfill(6)
draft["is_summary"] = draft.title.str.contains("摘要", na=False).astype(int)
draft = draft.sort_values(["signal_date","code6","is_summary"]).drop_duplicates(["code6","signal_date"], keep="first")
print(f"FUNNEL dedup(code6,signal_date)={len(draft)} buckets={draft.bucket.value_counts().to_dict()}")

ci = {s[-6:]: i for i, s in enumerate(syms)}
rng0 = np.random.default_rng(0); recs = []; skips = defaultdict(int)
for _, r in draft.iterrows():
    sd = str(r.signal_date)[:10]
    if sd not in di or r.code6 not in ci: skips["not_in_calendar_or_universe"] += 1; continue
    t, i = di[sd], ci[r.code6]
    if t-21 < 0 or t+20 >= T: skips["incomplete_window20"] += 1; continue
    if not (s0 <= t <= e0): skips["outside_window"] += 1; continue
    prev = C[t-1, i]
    if not np.isfinite(prev) or prev < 3: skips["prev_lt3_or_missing"] += 1; continue
    if ISST[t-1, i]: skips["st_pit_tminus1"] += 1; continue
    if not main[i]: skips["non_main_board"] += 1; continue
    gap = O[t,i]/prev-1 if np.isfinite(O[t,i]) else np.nan
    buyable = bool(np.isfinite(gap) and -0.095 < gap < 0.095)
    rec = dict(code=r.code6, signal_date=sd, year=int(sd[:4]), t0=t, bucket=r.bucket,
               buyable=buyable, gap=gap, title=r.title,
               revised=int("修订" in str(r.title)),
               option=int("股票期权" in str(r.title)),
               pre20=float(C[t-1,i]/C[t-21,i]-1) if np.isfinite(C[t-21,i]) else np.nan)
    for h in (20,60,120):
        ok = buyable and t+h < T and np.isfinite(C[t+h,i])
        rec[f"ret{h}"] = C[t+h,i]/O[t,i]-1 if ok else np.nan
        rec[f"bench{h}"] = float(np.prod(1+mkt[t:t+h+1])-1) if t+h < T else np.nan
        rec[f"exc{h}"] = rec[f"ret{h}"]-rec[f"bench{h}"] if np.isfinite(rec[f"ret{h}"]) else np.nan
        if t+h < T:
            pool = np.where(elig[t-1] & np.isfinite(O[t]) & np.isfinite(C[t+h]))[0]
            j = pool[rng0.integers(len(pool))] if len(pool) else -1
            rec[f"plac{h}"] = C[t+h,j]/O[t,j]-1 if j >= 0 else np.nan
        else: rec[f"plac{h}"] = np.nan
    recs.append(rec)
ev = pd.DataFrame(recs)
ev["week"] = pd.to_datetime(ev.signal_date).dt.strftime("%G-W%V")
nb = ev[~ev.buyable]
print(f"EVENTS n={len(ev)} codes={ev.code.nunique()} buyable={int(ev.buyable.sum())} not_buyable={len(nb)} "
      f"[gap>=+9.5%一字涨停类={int((nb.gap>=0.095).sum())} gap<=-9.5%={int((nb.gap<=-0.095).sum())} gap_nan={int(nb.gap.isna().sum())}] "
      f"skips={dict(skips)} years={ {int(y):int(n) for y,n in ev.groupby('year').size().items()} } "
      f"pre20_mean={ev.pre20.mean():.6f} gap_mean={ev.gap.mean():.6f}")

def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x) > 1 else float("nan")
def wk(vals, weeks):
    return pd.DataFrame({"v":np.asarray(vals,float),"w":np.asarray(weeks)}).dropna() \
        .groupby("w").v.mean().sort_index().to_numpy()
def hac_t(x, lag):
    x = np.asarray(x,float); x = x[np.isfinite(x)]; n=len(x); u=x-x.mean()
    var = (u@u)/n
    for L in range(1, lag+1): var += 2*(1-L/(lag+1))*(u[L:]@u[:-L])/n
    return float(x.mean()/math.sqrt(var/n)) if var > 0 else float("nan")

def deoverlap(sub, h):
    s = sub[sub[f"exc{h}"].notna()].sort_values(["code","t0"]); keep=[]; free={}
    for idx, r in s.iterrows():
        if r.t0 <= free.get(r.code, -1): continue
        keep.append(idx); free[r.code] = r.t0 + h
    return sub.loc[keep]

def basket(sub, h, cost=0.005):
    s = sub[sub[f"exc{h}"].notna()]; by=defaultdict(list)
    for _, r in s.iterrows(): by[int(r.t0)].append((int(r.t0)+h, r[f"ret{h}"], r[f"exc{h}"]))
    finals, mdds, taken = [], [], []
    for seed in range(30):
        rng = np.random.default_rng(seed); cap, free, eq, tk = 1.0, -1, [1.0], 0
        for en in sorted(by):
            if en <= free: continue
            ex, ret, _ = by[en][rng.integers(len(by[en]))]
            cap *= (1+ret-cost); free = ex; eq.append(cap); tk += 1
        eq = np.array(eq); finals.append(cap)
        mdds.append(float((eq/np.maximum.accumulate(eq)-1).min())); taken.append(tk)
    f = np.array(finals)
    return (float(np.median(f)), float(np.quantile(f,.1)), float(np.quantile(f,.9)),
            float(np.median(mdds)), int(np.median(taken)))

def stats(tag, sub, h, with_basket=False):
    s = sub[sub[f"exc{h}"].notna()]; x = s[f"exc{h}"]
    xs = wk(s[f"exc{h}"], s.week); xd = wk(s[f"ret{h}"]-s[f"plac{h}"], s.week)
    lag = max(1, math.ceil(h/5))
    line = (f"{tag} h={h} n={len(x)} weeks={len(xs)} codes={s.code.nunique()} "
        f"entry={s.signal_date.min()}..{s.signal_date.max()} ret_mean={s[f'ret{h}'].mean():.6f} "
        f"ret_median={s[f'ret{h}'].median():.6f} bench_mean={s[f'bench{h}'].mean():.6f} "
        f"exc_mean={x.mean():.6f} exc_median={x.median():.6f} exc_win={float((x>0).mean()):.4f} "
        f"exc_p10={x.quantile(.1):.6f} exc_p90={x.quantile(.9):.6f} t_event_iid={tstat(x):.3f} "
        f"t_week_iid={tstat(xs):.3f} t_week_HAC{lag}={hac_t(xs,lag):.3f} "
        f"placebo_mean={s[f'plac{h}'].mean():.6f} t_week_vs_placebo={tstat(xd):.3f} "
        f"exc_net_0.25/0.5/1%={x.mean()-.0025:.6f}/{x.mean()-.005:.6f}/{x.mean()-.01:.6f}")
    if with_basket:
        med,p10,p90,mdd,tk = basket(sub,h)
        line += f" basket30_med={med:.4f} p10={p10:.4f} p90={p90:.4f} mdd_med={mdd:.4f} taken_med={tk}"
    print(line); return s

for h in (20,60,120):
    stats("ALL", ev, h, with_basket=True)
    stats("DEOVERLAP", deoverlap(ev,h), h, with_basket=True)
    for seg, sub in [("2021-23", ev[ev.year<=2023]), ("2024-26", ev[ev.year>=2024])]:
        stats(f"ALL_{seg}", sub, h)
    for y in range(2021,2027):
        s = ev[(ev.year==y) & ev[f"exc{h}"].notna()]
        print(f"YEAR h={h} y={y} n={len(s)} exc_mean={s[f'exc{h}'].mean():.6f} exc_median={s[f'exc{h}'].median():.6f} "
              f"ret_mean={s[f'ret{h}'].mean():.6f} bench_mean={s[f'bench{h}'].mean():.6f}")

VARIANTS = [("first_draft", ev[ev.revised==0]), ("revised", ev[ev.revised==1]),
            ("gap_le2pct", ev[ev.gap<=0.02]), ("pre20_le0", ev[ev.pre20<=0]),
            ("option_only", ev[ev.option==1])]
for name, sub in VARIANTS:
    for h in (20,60,120): stats(f"VAR_{name}", sub, h)

for h in (20,60):
    s = ev[ev[f"exc{h}"].notna()].sort_values(f"exc{h}")
    for tag, part in [("WORST10", s.head(10)), ("BEST10", s.tail(10).iloc[::-1])]:
        for _, r in part.iterrows():
            print(f"{tag} h={h} {r.code} {r.signal_date} gap={r.gap:.4f} pre20={r.pre20:.4f} "
                  f"ret={r[f'ret{h}']:.4f} bench={r[f'bench{h}']:.4f} exc={r[f'exc{h}']:.4f} title={r.title[:40]}")
    x = s[f"exc{h}"]
    print(f"CONC h={h} exc_sum={x.sum():.4f} top10_share_of_sum={s.tail(10)[f'exc{h}'].sum()/x.sum():.4f} "
          f"mean_ex_top10={s.iloc[:-10][f'exc{h}'].mean():.6f} mean_ex_top1pct={s.iloc[:int(len(s)*.99)][f'exc{h}'].mean():.6f}")
print("RECONCILE targets41 ALL h20 exc=0.012623 t_week=3.929 mdd=-0.4251; h60 exc=0.029818 t_week=4.171 mdd=-0.5297")
print("DONE")
