#!/usr/bin/env python3
"""385 audit: financial no-loss filter announcement-date (pubDate) alignment.
(1) grep-count all local run.py/report uses of fin fields in hidden_files + 18w-work
    (venv excluded, this dir excluded, TODO copies counted separately), classify
    every .py that actually reads fin_bs by alignment pattern;
(2) fin_bs schema + pubDate-statDate lag distribution;
(3) PIT (pubDate) vs report-period (statDate) vs strict (pubDate<signal) loss-flag
    grids on the 62 panel window: cell diffs + 62-mask candidate diffs;
(4) calendar-day-index bug in 28/29/29b liqaShare ffill: delay/drop quantification.
Audit only, no new backtest. Paper only."""
import os, sys, re, hashlib, collections
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import numpy as np, pandas as pd
from datetime import date
HOME = os.path.expanduser("~"); W = f"{HOME}/workspace/18w-work"
ROOTS = [f"{HOME}/workspace/goals/goal-4/hidden_files", W]
SELF = "385_fin_announce_align"
PATS = {"fin_file": r"fin_bs|cache_fin", "netProfit": r"netProfit", "pubDate": r"pubDate",
        "statDate": r"statDate", "epsTTM": r"epsTTM", "cn_fin": r"财报|净利润|不亏|亏损"}
for f in [f"{W}/data/fin_bs.parquet", f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"]:
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}", flush=True)

# ---------- 1. grep census ----------
cnt = collections.Counter(); fin_py = []
for root in ROOTS:
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in ("venv", "lib", "lib64", "site-packages", "__pycache__") and SELF not in d]
        if SELF in dp: continue
        for f in fn:
            if not f.endswith((".py", ".md")): continue
            p = os.path.join(dp, f)
            try: t = open(p, errors="ignore").read()
            except Exception: continue
            ext = f.rsplit(".", 1)[1]; is_todo = bool(re.search(r"TODO|todo", f))
            cnt[f"files_{ext}"] += 1
            for k, pat in PATS.items():
                if re.search(pat, t):
                    cnt[f"{k}_{ext}"] += 1
                    if is_todo: cnt[f"{k}_{ext}_todo_copy"] += 1
            if ext == "py" and re.search(PATS["fin_file"] + "|" + PATS["netProfit"] + "|" + PATS["pubDate"], t):
                fin_py.append((p.replace(HOME + "/workspace/", ""), t))
print("CENSUS", dict(sorted(cnt.items())), flush=True)
print(f"FIN_PY_FILES {len(fin_py)}")
def classify(p, t):
    reads = bool(re.search(r"read_parquet\([^)]*(fin|FIN)", t)) or "fin_bs.parquet" in t and "read_parquet" in t
    if re.search(r"\[po[,\]]", t) and "2020, 9, 28" in t: return "CALENDAR_INDEX_BUG(delay_not_leak)"
    if "oracle" in t and "LOOKAHEAD" in t: return "ORACLE_LABELLED_LOOKAHEAD+pit_pred"
    if not reads: return "MENTION_ONLY(no_fin_read)"
    if re.search(r"columns=\[\"code\"\]", t): return "CODE_ONLY(no_value_use)"
    if "pubDate" in t or "pub" in t: return "PUBDATE_PIT"
    return "READS_FIN_NO_PUBDATE??"
cls = collections.Counter()
for p, t in fin_py:
    c = classify(p, t); cls[c] += 1
    same_day = "pub<=signal/same-day-usable" if re.search(r"side=\"left\"|pubDate.*<=|pub.*<=|side='right'\) ?- ?1|side=\"right\"\) ?- ?1", t) else ""
    strict = "strict_next_day" if re.search(r"side=\"right\"\)\s*\n|first day >|pubDate <|pub <|p<notice", t) else ""
    print(f"  {c:38s} {p} {same_day} {strict}")
print("CLASSIFY", dict(cls), flush=True)
# any statDate-as-effective-date pattern? (statDate used as the as-of key)
sus = [p for p, t in fin_py if re.search(r"searchsorted\([^)]*stat|statDate.*<=.*(day|signal|entry|asof)|stat.*<=.*signal", t)]
print("STATDATE_AS_EFFECTIVE_SUSPECTS", sus)

# ---------- 2. fin table ----------
fin = pd.read_parquet(f"{W}/data/fin_bs.parquet")
alt = pd.read_parquet(f"{HOME}/workspace/ashare-data/research/data/cache_fin_bs.parquet")
print(f"FIN shape={fin.shape} cols={list(fin.columns)} codes={fin.code.nunique()} "
      f"identical_to_cache_fin_bs={fin.equals(alt)}")
fin["pub"] = pd.to_datetime(fin.pubDate); fin["stat"] = pd.to_datetime(fin.statDate)
for c in ["roeAvg","npMargin","gpMargin","netProfit","epsTTM","MBRevenue","totalShare","liqaShare"]:
    fin[c] = pd.to_numeric(fin[c], errors="coerce")
lag = (fin.pub - fin.stat).dt.days
print(f"FIN pub {fin.pub.min().date()}..{fin.pub.max().date()} stat {fin.stat.min().date()}..{fin.stat.max().date()} "
      f"missing_pub={int(fin.pub.isna().sum())} missing_stat={int(fin.stat.isna().sum())} "
      f"netProfit_nan={int(fin.netProfit.isna().sum())} epsTTM_nan={int(fin.epsTTM.isna().sum())} "
      f"netProfit<0={int((fin.netProfit<0).sum())} epsTTM<0={int((fin.epsTTM<0).sum())}")
print(f"LAG pub-stat days: min={lag.min()} p10={lag.quantile(.1):.0f} median={lag.median():.0f} "
      f"mean={lag.mean():.1f} p90={lag.quantile(.9):.0f} p99={lag.quantile(.99):.0f} max={lag.max()} pub<=stat={int((lag<=0).sum())}")
for m in (3, 6, 9, 12):
    g = lag[fin.stat.dt.month == m]
    print(f"LAG stat_month={m} n={len(g)} median={g.median():.0f} p10={g.quantile(.1):.0f} p90={g.quantile(.9):.0f}")
print(f"DUP code+statDate groups>1={int((fin.groupby(['code','statDate']).size()>1).sum())} "
      f"code+pubDate groups>1={int((fin.groupby(['code','pubDate']).size()>1).sum())}")
sh = fin.gpMargin > 10
print(f"GPMARGIN>10 rows={int(sh.sum())} codes={fin[sh].code.nunique()} "
      f"(helper-20/58 'column-shift correction' target; sample netProfit/eps look plausible, see report)")

# ---------- 3. PIT vs statDate vs strict grids + 62 mask ----------
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O,C,H,L,V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
ISST = bs["isST"].astype(bool); T, N = C.shape
day_ord = np.array([date.fromisoformat(x).toordinal() for x in days])
S = days.index(next(x for x in days if x >= "2021-01-04")); E = max(i for i,x in enumerate(days) if x <= "2026-11-30")
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} window {days[S]}..{days[E]} ({E-S+1} days) "
      f"fin_codes_in_panel={len(set(fin.code.str.replace('.','',regex=False)) & set(syms))} panel_no_fin={N-len(set(fin.code.str.replace('.','',regex=False)) & set(syms))}")
fin["code2"] = fin.code.str.replace(".", "", regex=False)
cidx = {s: i for i, s in enumerate(syms)}
fin = fin[fin.code2.isin(cidx)].sort_values(["pubDate", "statDate"])
def loss_grid(key, strict=False, field="netProfit"):
    """latest record per code with key-date <= signal day (strict: < signal day,
    i.e. usable first trading day > pubDate); loss = field<0; NaN field -> unknown(not loss).
    Same-pubDate duplicates: last by statDate (236/353 calibre)."""
    g = fin.groupby(["code2", key], as_index=False).tail(1)
    loss = np.zeros((T, N), bool); known = np.zeros((T, N), bool)
    for code, gg in g.groupby("code2"):
        j = cidx[code]
        pos = np.searchsorted(days, gg[key].astype(str).str[:10].values, side="right" if strict else "left")
        vals = gg[field].values.astype(float)
        ev_l = np.full(T, np.nan); ev_k = np.zeros(T)
        for p, v in zip(pos, vals):
            if p < T and np.isfinite(v): ev_l[p] = 1.0 if v < 0 else 0.0; ev_k[p] = 1
        idx = np.where(np.isfinite(ev_l), np.arange(T), 0); np.maximum.accumulate(idx, out=idx)
        loss[:, j] = np.where(np.isfinite(ev_l[idx]), ev_l[idx] > 0, False)
        known[:, j] = np.maximum.accumulate(ev_k) > 0
    return loss, known
grids = {}
for name, kw in [("pit_pub_le", dict(key="pubDate")), ("strict_pub_lt", dict(key="pubDate", strict=True)),
                 ("leak_stat_le", dict(key="statDate")), ("pit_eps", dict(key="pubDate", field="epsTTM")),
                 ("leak_stat_eps", dict(key="statDate", field="epsTTM"))]:
    grids[name] = loss_grid(**kw)
win = slice(S, E + 1)
for name, (loss, known) in grids.items():
    print(f"GRID {name}: known_cells={int(known[win].sum())} loss_cells={int(loss[win].sum())} "
          f"loss_share_known={loss[win].sum()/max(known[win].sum(),1):.4f}")
for a, b in [("leak_stat_le","pit_pub_le"), ("strict_pub_lt","pit_pub_le"), ("leak_stat_eps","pit_eps")]:
    la, ka = grids[a]; lb, kb = grids[b]
    diff = (la != lb)[win]; both = (ka & kb)[win]
    print(f"DIFF {a} vs {b}: diff_cells={int(diff.sum())} share_of_both_known={diff.sum()/max(both.sum(),1):.4f} "
          f"{a}_only_loss={int((la & ~lb)[win].sum())} {b}_only_loss={int((lb & ~la)[win].sum())}")
# leak window in trading days: stat-effective -> pub-effective per record
pos_pub = np.searchsorted(days, fin.pubDate.astype(str).str[:10].values, side="left")
pos_stat = np.searchsorted(days, fin.statDate.astype(str).str[:10].values, side="left")
early = pos_pub - pos_stat; m = (pos_stat >= S) & (pos_stat <= E)
print(f"LEAK_WINDOW records_stat_in_window={int(m.sum())} trading_days_early median={np.median(early[m]):.0f} "
      f"p10={np.quantile(early[m],.1):.0f} p90={np.quantile(early[m],.9):.0f} max={early[m].max()} "
      f"calendar_lag_median={lag[(fin.stat>=days[S])&(fin.stat<=days[E])].median():.0f}d")
# 62 mask (384/372 calibre) candidate diff
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); o = cs.copy(); o[w:] = cs[w:] - cs[:-w]; return o
bad60 = rsum(bad, 61); amt20 = rsum(np.where(traded, Cf*np.nan_to_num(V), 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
Hf = np.where(np.isfinite(H), H, Cf); hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        P[t, idx] = (np.argsort(np.argsort(x[t, idx])) + 0.5)/len(idx)
    return P
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
mw = mask[S-1:E]  # signal days s=t-1 for entry in window (384 calibre)
print(f"MASK62 signal_cells={int(mw.sum())}")
for name in grids:
    loss, known = grids[name]
    lw, kw_ = loss[S-1:E], known[S-1:E]
    print(f"MASK62 {name}: known={int((mw&kw_).sum())} loss_excluded={int((mw&lw).sum())} "
          f"kept={int((mw&~lw).sum())}")
la, _ = grids["leak_stat_le"]; lb, _ = grids["pit_pub_le"]; ls_, _ = grids["strict_pub_lt"]
print(f"MASK62 diff leak_vs_pit={int((mw & (la[S-1:E]!=lb[S-1:E])).sum())} "
      f"strict_vs_pit={int((mw & (ls_[S-1:E]!=lb[S-1:E])).sum())}")
# correct PIT example (one stock, annual report)
ex = fin[(fin.code2 == "sh600000") & (fin.statDate == "2023-12-31")]
if len(ex):
    r = ex.iloc[0]
    ep = int(np.searchsorted(days, str(r.pubDate)[:10], side="left"))
    es = int(np.searchsorted(days, str(r.statDate)[:10], side="left"))
    print(f"EXAMPLE sh600000 stat={r.statDate} pub={r.pubDate} netProfit={r.netProfit:.0f} epsTTM={r.epsTTM} "
          f"usable_from={days[ep]} stat_aligned_from={days[es]} early_trading_days={ep-es}")

# ---------- 4. calendar-index bug (28/29/29b liqaShare) ----------
po_cal = np.array([(date.fromisoformat(x) - date(2020, 9, 28)).days for x in fin.pubDate.astype(str).str[:10]])
po_trd = np.searchsorted(days, fin.pubDate.astype(str).str[:10].values, side="left")
inwin = (po_trd >= S) & (po_trd <= E)
placed = inwin & (po_cal < T)
print(f"CALBUG records_pub_in_window={int(inwin.sum())} dropped_po>=T={int((inwin & (po_cal>=T)).sum())} "
      f"placed={int(placed.sum())} delay_trading_days median={np.median((po_cal-po_trd)[placed]):.0f} "
      f"p10={np.quantile((po_cal-po_trd)[placed],.1):.0f} p90={np.quantile((po_cal-po_trd)[placed],.9):.0f} "
      f"placed_before_pub={int(((po_cal-po_trd)[placed]<0).sum())}")
print("DONE 385")
