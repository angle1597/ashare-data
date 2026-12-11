#!/usr/bin/env python3
"""HELPER_TODO #65: cold pool entry timing open vs 09:35/10:00/14:50 (minute data).

Frozen definitions (before running):
- Cold rule = 62 D+gate lag1 verbatim via helper-53 panel/mask/engine:
  main-board, v2 panel T=1500 N=3446, incl delisted, point-in-time real isST
  excluded, price>=3, hist>=120d, bad60=0; mask pct(r20)>0.6 &
  pct(amt20)<=0.2 & pct(off60)<=0.2 on signal day T; entry T+1, gate =
  main-board EW level > 20d MA, sealed limit-up entry excluded, 8 slots
  equal weight, hold 10d, exit close deferring limit-down-sealed/suspended,
  30 seeds. Canonical entry price = entry-day CLOSE (62). Full-window base
  must reproduce 2.535 @0.5%.
- Minute sample (NOT full board): helper-03 pilot 73 + helper-14 expanded
  212 + helper-53 cold-top200 fetch 185 = 469 stocks merged daily aggregates
  (known cand-days 4906/8070 in #53). Sample-restricted cold = mask & known
  on signal day; its close-entry baseline reported separately (sample bias:
  #53 sample 2.956 > full same-window 2.504). Full-board intraday coverage
  UNVERIFIED.
- Entry prices on entry day (bar labelled by start minute, HF
  vessel888/china-a-share-1min-ohlcv, ends 2026-08-07):
  open = 09:30 bar open; 0935/1000/1450 = open of bar labelled that time.
  Minute=raw, daily=forward-adjusted: entry_adj = daily_open*(px/min_open);
  factor F = Cf[entry]/entry_adj; trade return = (P[exit]/P[entry])*F-1.
  Open variant uses daily open directly (full coverage). Intraday variants
  fetched only for sample event entry-days (streamed range reads, raw
  deleted, cache results/minute_entry.csv; rerun uses cache, no download).
- Layer A (primary, paired repricing): SAME sample trades/gate as canonical
  close entry, only entry price changes. WARNING: gate/elig/sealed-LU use
  entry-day close info, unknown intraday -> A is price sensitivity, NOT
  executable as-is. Uncovered intraday trades hybrid F=1 (=close) disclosed;
  clean comparison = covered event layer + coverage counts.
- Layer B (executable): gate/elig/mask all as of signal day T (known at T
  close), buy T+1 at the stated time; excluded if minute missing or price
  approx sealed limit-up (px vs prev close >= +9.5% via daily gap x
  px/min_open) or bar volume 0. B-open uses daily open + gap>=9.5% exclude.
- Costs 0.25/0.5/1% round-trip on top of entry price. Weekly t on ISO-week
  means (overlap-safe). Controls: main-board EW, gated random (close entry,
  timing differs - disclosed), paired diffs vs open and vs close.
- Rolling OOS: no parameter search; event layer prior-3y pick best of 4
  entry times by mean diff vs close, test next year (2024/25/26).
- Trial count printed at end. 403/429: stop fetching, record, no bypass.
Run: ~/workspace/expert-lane-B/venv/bin/python run.py > output.txt 2>&1
 (needs pyarrow; paths overridable V2DIR/PILOT/EXPANDED/COLDTAIL/HF_LOCAL)"""
import os, io, csv, json, math, threading, urllib.request, urllib.error
import datetime as dt
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
W = os.environ.get("V2DIR", os.path.expanduser("~/workspace/18w-work"))
PILOT = os.environ.get("PILOT", os.path.expanduser("~/workspace/helper-03-hf-intraday/hf_intraday_daily_pilot.parquet"))
EXP = os.environ.get("EXPANDED", os.path.expanduser("~/workspace/helper-14-tail_lift/expanded_daily.parquet"))
CT = os.environ.get("COLDTAIL", os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-53/cold_tail_daily.parquet"))
HF_LOCAL = os.environ.get("HF_LOCAL", os.path.expanduser("~/workspace/expert-lane-B/hfdata"))
CACHE = os.path.join(HERE, "results", "minute_entry.csv")
TIMES = ["open", "0935", "1000", "1450"]
def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x) >= 3 and x.std(ddof=1) > 0 else float("nan")
# ---------- panel + cold mask (53 verbatim) ----------
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV"); days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]; T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True); ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
print(f"DATA v2 T={T} N={N} {days[0]}..{days[-1]}", flush=True)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0); Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0; bad = np.abs(R) > 0.25; Rc = np.where(bad, 0., R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); o = cs.copy(); o[w:] = cs[w:]-cs[:-w]; return o
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+.5)/len(idx)
    return P
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m_ = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_[t]].mean() if m_[t].any() else 0 for t in range(T)]); lvl = np.cumprod(1+mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values
# ---------- slot engine (53 + entry factor F + gate-lag mode) ----------
def run(mask_=None, K=8, Hd=10, lag=1, gate=True, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=False,
        F=None, gate_lag=False):
    """F[t,i]=Cf[t,i]/entry_adj (1=close entry); nan in F = not tradable that
    entry day (only used when gate_lag; in repricing mode caller fills 1)."""
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s0, e0):
        if gate_lag:
            if gate and not above[t-lag]: continue
            mm = mask_[t-lag] & traded[t]
            if F is not None: mm = mm & np.isfinite(F[t])
        else:
            if gate and not above[t]: continue
            mm = mask_[t-lag] & traded[t] & ~luS[t]
            if lag: mm = mm & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim); curves = []; trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((K, nc), 1./K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; fac = [1.]*K
        eq = np.zeros((e0-s0+1, nc)); tl = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]*fac[j]-1; cap[j] *= (1+r-np.array(costs))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r), fac=float(fac[j])))
                    hold[j] = -1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                        fac[j] = float(F[t, i]) if F is not None and np.isfinite(F[t, i]) else 1.
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(P[t, hold[j]]/P[ent[j], hold[j]]*fac[j])
            eq[t-s0] = v.sum(0)
        fin[k] = eq[-1]; mdd[k] = (eq/np.maximum.accumulate(eq, 0)-1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq)
        if collect and k == 0: trades = tl
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0-s0)/243, s=s0, e=e0, trades=trades)
    if curve: out["curves"] = np.array(curves)
    return out
def summ(o, ci=1):
    f = o["fin"][:, ci]; return dict(med=round(float(np.median(f)), 3), p10=round(float(np.percentile(f, 10)), 3),
        p90=round(float(np.percentile(f, 90)), 3), mdd_med=round(float(np.median(o["mdd"][:, ci])), 3), ntr_med=int(np.median(o["ntr"])))
def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; dd = np.array(days[o["s"]:o["e"]+1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if len(idx) == 0: continue
        rr = cur[:, idx[-1]]/cur[:, max(idx[0]-1, 0)]-1 if y > 2021 else cur[:, idx[-1]]-1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    return yr
def weekly(o, ci=1):
    cur = np.median(o["curves"][:, :, ci], axis=0); dd = days[o["s"]:o["e"]+1]; wk = {}
    for i in range(1, len(dd)):
        key = dt.date.fromisoformat(dd[i]).isocalendar()[:2]; wk[key] = wk.get(key, 0.)+np.log(cur[i]/cur[i-1])
    return wk
def weekly_t(o, other=None):
    a = weekly(o)
    if other is None:
        b = {}; dd = days[o["s"]:o["e"]+1]
        for i in range(1, len(dd)):
            key = dt.date.fromisoformat(dd[i]).isocalendar()[:2]; b[key] = b.get(key, 0.)+mret[o["s"]+i]
    else: b = weekly(other)
    keys = sorted(set(a) & set(b)); diff = np.array([a[k]-b[k] for k in keys])
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(diff.mean()), 4), t=round(tstat(diff), 2))
def bench(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); return dict(fin=round(float(lv[-1]), 3), mdd=round(float((lv/np.maximum.accumulate(lv)-1).min()), 3))
RES = {}
END = "2026-08-06"
# ---------- base alignment ----------
base = run(curve=True, collect=True)
B = {f"cost{c}": summ(base, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
B["yearly"] = yearly(base); B["2021-23"] = summ(run(end="2023-12-29")); B["2024-26"] = summ(run(start="2024-01-02"))
B["weekly_t_vs_bench"] = weekly_t(base); print("BASE full cold D+gate lag1 close-entry:", B, flush=True)
print("BENCH EW:", bench(), "2021-23", bench(end="2023-12-29"), "2024-26", bench(start="2024-01-02"), "window", bench(end=END))
rc = run(mask_=elig, curve=True); print("RANDOM gated close-entry:", {f"cost{c}": summ(rc, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))},
      "weekly_t base_vs_random", weekly_t(base, rc), flush=True)
rc_win = run(mask_=elig, end=END, curve=True)
print("RANDOM gated same-window:", {f"cost{c}": summ(rc_win, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}, flush=True)
RES["base"] = B; RES["bench"] = bench(); RES["bench_window"] = bench(end=END)
# ---------- minute sample known mask (53) ----------
frames = []
for path, src in [(PILOT, "pilot73"), (EXP, "expanded212"), (CT, "coldtop185")]:
    if os.path.exists(path):
        f = pd.read_parquet(path); f["code"] = f.code.str.replace("test_hf_", "", regex=False); f["src"] = src
        frames.append(f[["code", "date", "src"]]); print("MINUTE-DAILY", src, f.code.nunique(), "stocks", len(f), "rows")
    else:
        print("MINUTE-DAILY MISSING", src, path)
df = pd.concat(frames, ignore_index=True).drop_duplicates(["code", "date"])
df["date"] = pd.to_datetime(df["date"])
day_i = {x: i for i, x in enumerate(days)}; sym_i = {s[-6:]: j for j, s in enumerate(syms)}
df["t"] = df.date.dt.strftime("%Y-%m-%d").map(day_i); df["j"] = df.code.map(sym_i)
df = df[df.t.notna() & df.j.notna()].copy(); df["t"] = df.t.astype(int); df["j"] = df.j.astype(int)
print(f"MINUTE merged stocks={df.code.nunique()} rows={len(df)} {df.date.min().date()}..{df.date.max().date()}")
known = np.zeros((T, N), bool); known[df.t.values, df.j.values] = True
s = days.index("2021-01-04"); e = max(i for i, x in enumerate(days) if x <= END)
cand = mask.copy(); cand[:s] = False; cand[e+1:] = False
print(f"FUNNEL cold cand-days {days[s]}..{days[e]}: {int(cand.sum())} known {int((cand&known).sum())} "
      f"({(cand&known).sum()/cand.sum():.4f}) stocks={int((cand&known).any(0).sum())}")
# event targets: A tradable events (gate/elig/not-luS on entry) + B candidates (gate on signal)
targets = defaultdict(set); ev_rows = []
for t, j in zip(*np.where(cand & known)):
    en = t+1
    if en >= T: continue
    a_ok = above[en] and elig[en, j] and not luS[en, j] and traded[en, j]
    b_ok = above[t] and traded[en, j]
    if a_ok or b_ok: targets[syms[j]].add(days[en])
    if a_ok:
        x = en+10
        while x < T-1 and (not traded[x, j] or dnS[x, j]): x += 1
        if x < T: ev_rows.append(dict(t=int(t), en=int(en), ex=int(x), j=int(j), code=syms[j][-6:]))
ev = pd.DataFrame(ev_rows)
print(f"FUNNEL A-events {len(ev)} stocks={ev.code.nunique()} weeks={len(set(dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in ev.en))} "
      f"minute targets stock-days={sum(len(v) for v in targets.values())} syms={len(targets)}")
# ---------- minute extraction (36 RangeFile method) ----------
stop_flag = threading.Event(); stop_reason = []
class RangeFile(io.RawIOBase):
    def __init__(self, url):
        self.url = url; self.pos = 0; self.cache = {}
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "helper65-cold-intraday"})
        with urllib.request.urlopen(req, timeout=60) as r: self.size = int(r.headers["Content-Length"])
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos+off if whence == 1 else self.size+off
        return self.pos
    def read(self, n=-1):
        if n < 0: n = self.size-self.pos
        n = min(n, self.size-self.pos)
        if n <= 0: return b""
        key = (self.pos, n)
        if key not in self.cache:
            req = urllib.request.Request(self.url, headers={"User-Agent": "helper65-cold-intraday",
                                         "Range": f"bytes={self.pos}-{self.pos+n-1}"})
            with urllib.request.urlopen(req, timeout=120) as r:
                if r.status not in (200, 206): raise IOError(f"HTTP {r.status}")
                self.cache[key] = r.read()
        data = self.cache[key]; self.pos += len(data); return data
    def readinto(self, b):
        data = self.read(len(b)); b[:len(data)] = data; return len(data)
BAR = {"0935": "09:35", "1000": "10:00", "1450": "14:50"}
def extract(args):
    sym, dates = args; code = sym[-6:]; ex = "SH" if sym.startswith("sh") else "SZ"
    local = None
    for candp in (os.path.join(HF_LOCAL, code+".parquet"),
                  os.path.join(HF_LOCAL, "data/stock_1m", ex, code+".parquet")):
        if os.path.exists(candp): local = candp; break
    try:
        import pyarrow.parquet as pq
        if local: pf = pq.ParquetFile(local)
        else:
            if stop_flag.is_set(): return sym, [], "skipped_stop"
            url = (f"https://huggingface.co/datasets/vessel888/china-a-share-1min-ohlcv"
                   f"/resolve/main/data/stock_1m/{ex}/{code}.parquet")
            pf = pq.ParquetFile(RangeFile(url))
        want = sorted(dates); frames2 = []
        for gi in range(pf.metadata.num_row_groups):
            rg = pf.metadata.row_group(gi); st = None
            for jj in range(rg.num_columns):
                if rg.column(jj).path_in_schema == "timestamp": st = rg.column(jj).statistics; break
            if st is not None and st.min is not None:
                lo, hi = str(st.min)[:10], str(st.max)[:10]
                if hi < want[0] or lo > want[-1]: continue
                if not any(lo <= dd <= hi for dd in want): continue
            frames2.append(pf.read_row_group(gi, columns=["timestamp", "open", "close", "volume", "turnover"]).to_pandas())
        mdf = pd.concat(frames2) if frames2 else pd.DataFrame(columns=["timestamp", "open", "close", "volume", "turnover"])
    except urllib.error.HTTPError as ex2:
        if ex2.code in (403, 429): stop_flag.set(); stop_reason.append(f"{sym} HTTP {ex2.code}")
        return sym, [], f"download_fail HTTP {ex2.code}"
    except Exception as ex2:
        msg = f"{type(ex2).__name__}: {str(ex2)[:100]}"
        if "403" in msg or "429" in msg: stop_flag.set(); stop_reason.append(f"{sym} {msg}")
        return sym, [], "read_fail "+msg
    rows = []
    if len(mdf):
        mdf = mdf.assign(timestamp=pd.to_datetime(mdf.timestamp))
        mdf = mdf[mdf.timestamp.dt.strftime("%Y-%m-%d").isin(dates)]
        mdf = mdf.assign(dd=mdf.timestamp.dt.strftime("%Y-%m-%d"), hm=mdf.timestamp.dt.strftime("%H:%M"))
        for dstr, g in mdf.groupby("dd"):
            g = g.sort_values("hm"); by = {r.hm: r for r in g.itertuples()}
            if "09:30" not in by: continue
            rec = dict(sym=sym, date=dstr, n_bars=len(g), min_open=float(by["09:30"].open),
                       vol_open=float(by["09:30"].volume))
            for lab, hm in BAR.items():
                if hm in by:
                    rec[f"px_{lab}"] = float(by[hm].open); rec[f"vol_{lab}"] = float(by[hm].volume)
                else:
                    rec[f"px_{lab}"] = float("nan"); rec[f"vol_{lab}"] = float("nan")
            rec["min_close"] = float(g.close.iloc[-1])
            rows.append(rec)
    return sym, rows, "ok_local" if local else "ok_range"
def get_minutes():
    if os.path.exists(CACHE):
        rows = list(csv.DictReader(open(CACHE)))
        for r in rows:
            for k in list(r):
                if k not in ("sym", "date"): r[k] = float(r[k])
        print(f"minute cache loaded {len(rows)} rows"); return rows
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    all_rows, status = [], {}
    with ThreadPoolExecutor(24) as ex3:
        for n, (sym, rows, st) in enumerate(ex3.map(extract, sorted(targets.items())), 1):
            status[sym] = st; all_rows += rows
            if n % 25 == 0: print(f"  {n}/{len(targets)} stocks rows={len(all_rows)}", flush=True)
    all_rows.sort(key=lambda r: (r["date"], r["sym"]))
    fields = ["sym", "date", "n_bars", "min_open", "vol_open", "px_0935", "vol_0935",
              "px_1000", "vol_1000", "px_1450", "vol_1450", "min_close"]
    with open(CACHE, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(all_rows)
    print("stock status", Counter(v.split()[0] for v in status.values()))
    for sym, v in sorted(status.items()):
        if not v.startswith("ok"): print("  FAIL", sym, v)
    if stop_reason: print("STOP 403/429:", stop_reason)
    return all_rows
mins = get_minutes()
mmap = {(r["date"], r["sym"]): r for r in mins}
print(f"MINUTE-ENTRY rows={len(mins)} syms={len(set(r['sym'] for r in mins))} "
      f"dates {min(r['date'] for r in mins) if mins else '-'}..{max(r['date'] for r in mins) if mins else '-'}")
# ---------- entry factor matrices ----------
def factor_matrix(lab, executable=False):
    """F[t,i] for entry day t. executable: nan if missing/sealed; else hybrid 1."""
    F = np.full((T, N), np.nan)
    if lab == "open":
        with np.errstate(all="ignore"): F = Cf/np.where(O > 0, O, np.nan)
        if executable:
            gap = np.full((T, N), np.nan); gap[1:] = O[1:]/Cf[:-1]-1
            F = np.where(gap >= 0.095, np.nan, F)
        return F
    for (dstr, sym), r in mmap.items():
        t, j = day_i.get(dstr), sym_i.get(sym[-6:])
        if t is None or j is None: continue
        px = r[f"px_{lab}"]
        if not (np.isfinite(px) and px > 0 and r["min_open"] > 0): continue
        if executable:
            gap = O[t, j]/Cf[t-1, j]-1 if t > 0 else np.nan
            if (1+gap)*(px/r["min_open"])-1 >= 0.095: continue  # approx sealed LU
            if not (r[f"vol_{lab}"] > 0): continue
        entry_adj = O[t, j]*(px/r["min_open"])
        if entry_adj > 0: F[t, j] = Cf[t, j]/entry_adj
    return F
F_A = {}; F_B = {}
for lab in TIMES:
    F_A[lab] = factor_matrix(lab, executable=False)
    F_B[lab] = factor_matrix(lab, executable=True)
# ---------- event layer (covered only, paired) ----------
def stats(a):
    a = np.array([x for x in a if np.isfinite(x)], float)
    if not len(a): return dict(n=0)
    return dict(n=int(len(a)), mean=round(float(a.mean()), 5), median=round(float(np.median(a)), 5),
                p10=round(float(np.percentile(a, 10)), 5), p90=round(float(np.percentile(a, 90)), 5),
                share_pos=round(float((a > 0).mean()), 3))
def paired_weekly(pairs):
    wk = defaultdict(list)
    for en, v in pairs:
        if np.isfinite(v): wk[dt.date.fromisoformat(days[en]).isocalendar()[:2]].append(v)
    a = np.array([np.mean(v) for v in wk.values()])
    return dict(weeks=len(a), mean_wk=round(float(a.mean()), 5), t=round(tstat(a), 2)) if len(a) >= 3 else dict(weeks=len(a))
ev["r_close"] = [P[x, j]/P[en, j]-1 for en, x, j in zip(ev.en, ev.ex, ev.j)]
ev["bench_r"] = [lvl[x]/lvl[en]-1 for en, x in zip(ev.en, ev.ex)]
for lab in TIMES:
    ev[f"r_{lab}"] = [(1+rc)*F_A[lab][en, j]-1 if np.isfinite(F_A[lab][en, j]) else np.nan
                      for rc, en, j in zip(ev.r_close, ev.en, ev.j)]
    ev[f"pxdiff_{lab}_vs_open"] = [np.nan if lab == "open" else
        (mmap[(days[en], syms[j])][f"px_{lab}"]/mmap[(days[en], syms[j])]["min_open"]-1)
        if (days[en], syms[j]) in mmap and np.isfinite(mmap[(days[en], syms[j])][f"px_{lab}"]) else np.nan
        for en, j in zip(ev.en, ev.j)]
cov = ev.r_0935.notna()
print(f"EVENT coverage intraday {int(cov.sum())}/{len(ev)}={cov.mean():.4f} by year:",
      {int(y): f"{int(g.r_0935.notna().sum())}/{len(g)}" for y, g in ev.groupby(ev.en.map(lambda t: int(days[t][:4])))})
print("EVENT r_close all", stats(ev.r_close), "covered", stats(ev[cov].r_close))
RES["event"] = {}
for lab in TIMES:
    sub = ev[ev[f"r_{lab}"].notna()]
    d_open = sub[f"r_{lab}"]-sub.r_open; d_close = sub[f"r_{lab}"]-sub.r_close
    seg = lambda g, col: round(float(g[col].mean()), 5) if len(g) else None
    s1 = sub[sub.en < days.index("2024-01-02")]; s2 = sub[sub.en >= days.index("2024-01-02")]
    out = dict(n=len(sub), r=stats(sub[f"r_{lab}"]), pxdiff_vs_open=stats(sub[f"pxdiff_{lab}_vs_open"]) if lab != "open" else None,
               diff_vs_open=stats(d_open), diff_vs_close=stats(d_close),
               paired_wk_vs_open=paired_weekly(list(zip(sub.en, d_open))),
               paired_wk_vs_close=paired_weekly(list(zip(sub.en, d_close))),
               excess_vs_bench_mean=round(float((sub[f"r_{lab}"]-sub.bench_r).mean()), 5),
               seg21_23_diff_vs_close=seg(s1.assign(dc=s1[f"r_{lab}"]-s1.r_close), "dc"),
               seg24_26_diff_vs_close=seg(s2.assign(dc=s2[f"r_{lab}"]-s2.r_close), "dc"),
               yearly_diff_vs_close={int(y): round(float((g[f"r_{lab}"]-g.r_close).mean()), 5)
                                     for y, g in sub.groupby(sub.en.map(lambda t: int(days[t][:4])))})
    RES["event"][lab] = out; print(f"EVENT {lab}:", json.dumps(out, default=str), flush=True)
ev_out = ev.copy(); ev_out["entry_day"] = [days[t] for t in ev.en]; ev_out["exit_day"] = [days[t] for t in ev.ex]
ev_out.to_csv(os.path.join(HERE, "results", "events.csv"), index=False)
# rolling OOS: prior-3y pick best time by mean diff vs close (open/0935/1000/1450), test next yr
oos = {}
for y in (2024, 2025, 2026):
    tr = ev[(ev.en.map(lambda t: int(days[t][:4])) >= y-3) & (ev.en.map(lambda t: int(days[t][:4])) < y)]
    te = ev[ev.en.map(lambda t: int(days[t][:4])) == y]
    cand_scores = {}
    for lab in TIMES:
        g = tr[tr[f"r_{lab}"].notna() & tr.r_0935.notna()]  # common covered subset
        cand_scores[lab] = float((g[f"r_{lab}"]-g.r_close).mean()) if len(g) else float("nan")
    best = max(cand_scores, key=cand_scores.get)
    g = te[te[f"r_{best}"].notna()]
    oos[y] = dict(chosen=best, train_scores={k: round(v, 5) for k, v in cand_scores.items()},
                  test_n=len(g), test_diff_vs_close=round(float((g[f"r_{best}"]-g.r_close).mean()), 5) if len(g) else None,
                  test_diff_vs_open=round(float((g[f"r_{best}"]-g.r_open).mean()), 5) if len(g) else None,
                  fixed_open_diff_vs_close=round(float((te[te.r_0935.notna()].r_open-te[te.r_0935.notna()].r_close).mean()), 5) if te.r_0935.notna().any() else None)
    print(f"ROLLING-OOS {y}:", oos[y], flush=True)
RES["rolling_oos"] = oos
# ---------- portfolio layers ----------
def port(label, mask_, F=None, gate_lag=False, end=END):
    Fh = None
    if F is not None and not gate_lag:
        Fh = np.where(np.isfinite(F), F, 1.0)  # hybrid uncovered=close, disclosed
    o = run(mask_=mask_, end=end, curve=True, collect=True, F=F if gate_lag else Fh, gate_lag=gate_lag)
    dd = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
    dd["yearly"] = yearly(o)
    dd["2021-23"] = summ(run(mask_=mask_, end="2023-12-29", F=F if gate_lag else Fh, gate_lag=gate_lag))
    dd["2024-26"] = summ(run(mask_=mask_, start="2024-01-02", end=end, F=F if gate_lag else Fh, gate_lag=gate_lag))
    dd["weekly_t_vs_bench"] = weekly_t(o)
    print(f"PORT {label} (end {end}):", dd, flush=True)
    return o, dd
ports = {}
o_samp_close, d_ = port("A sample-cold close-entry (subset baseline)", mask & known); ports["A_close"] = (o_samp_close, d_)
o_full_win, d_ = port("full cold base same window close", mask); ports["full_win"] = (o_full_win, d_)
for lab in TIMES:
    o, d_ = port(f"A sample-cold entry {lab} (repricing, hybrid uncovered=close)", mask & known, F=F_A[lab])
    ports[f"A_{lab}"] = (o, d_)
    print(f"WEEKLY-T A_{lab} vs A_close:", weekly_t(o, o_samp_close), "vs A_open:", weekly_t(o, ports["A_open"][0]) if lab != "open" else "-",
          "vs random-window(close):", weekly_t(o, rc_win), flush=True)
for lab in TIMES:
    o, d_ = port(f"B executable gate-lag sample-cold entry {lab}", mask & known, F=F_B[lab], gate_lag=True)
    ports[f"B_{lab}"] = (o, d_)
    print(f"WEEKLY-T B_{lab} vs A_close:", weekly_t(o, o_samp_close), "vs random-window(close):", weekly_t(o, rc_win), flush=True)
RES["ports"] = {k: v[1] for k, v in ports.items()}
RES["weekly_t"] = {k: weekly_t(v[0], o_samp_close) for k, v in ports.items()}
RES["weekly_t_vs_random_win"] = {k: weekly_t(v[0], rc_win) for k, v in ports.items()}
# breakeven + concentration for A variants
for lab in ["close"] + TIMES:
    Fh = None if lab == "close" else np.where(np.isfinite(F_A[lab]), F_A[lab], 1.0)
    costs = tuple(round(0.001*i, 4) for i in range(0, 31))
    o = run(mask_=mask & known, end=END, costs=costs, F=Fh)
    meds = np.array([np.median(o["fin"][:, i]) for i in range(len(costs))]); be = None
    for i in range(len(costs)-1):
        if (meds[i]-1)*(meds[i+1]-1) <= 0 and meds[i] != meds[i+1]:
            be = round(float(costs[i]+(1-meds[i])*(costs[i+1]-costs[i])/(meds[i+1]-meds[i])), 4); break
    print(f"BREAKEVEN A_{lab}: med=1 at roundtrip cost {be} scan0/0.5/1/1.5/2%={[round(float(meds[i]),3) for i in (0,5,10,15,20)]}")
    RES.setdefault("breakeven", {})[f"A_{lab}"] = be
for lab in ["close", "open", "1450"]:
    o = ports[f"A_{lab}"][0]; cur = np.median(o["curves"][:, :, 1], axis=0); dd = np.array(days[o["s"]:o["e"]+1])
    months = sorted(set(x[:7] for x in dd)); lm = {}; prev = 1.
    for mo in months:
        idx = np.where([x[:7] == mo for x in dd])[0]; lm[mo] = float(np.log(cur[idx[-1]]/prev)); prev = cur[idx[-1]]
    tot = sum(lm.values()); top3 = sorted(lm.items(), key=lambda kv: -kv[1])[:3]
    print(f"CONCENTRATION A_{lab}: total_log={tot:.4f} top3={[(m, round(v,4)) for m,v in top3]} "
          f"share={sum(v for _,v in top3)/tot if tot else float('nan'):.4f} terminal_wo_top3={np.exp(tot-sum(v for _,v in top3)):.3f} "
          f"worst_month={min(lm.items(), key=lambda kv: kv[1])}")
# capacity: entry-day turnover of events
amt = np.array([AMT_BS[en, j] for en, j in zip(ev.en, ev.j)], float)
print(f"CAPACITY events amt_med={int(np.median(amt))} amt_p10={int(np.percentile(amt,10))} " +
      " ".join(f"acct{int(a/10000)}w_over1pct={float((a/8>0.01*amt).mean()):.4f}" for a in (100000, 500000, 2000000)))
print("TRIALS: entry times 4 (open/0935/1000/1450) + close baseline; layers A repricing 5 ports + B executable 4 ports "
      "+ full-window base + same-window full + random 2 + event 4 + rolling-OOS selection among 4 x3y + breakeven 5 "
      "= 24 cells this item, no parameter search; inherited: cold rule from ~15000-set screen (62), "
      "minute sample selection by candidate-days (#53). Bonferroni |t| for 24 ~3.08")
json.dump(RES, open(os.path.join(HERE, "results", "results.json"), "w"), indent=1, default=str)
print("DONE results.json written")
