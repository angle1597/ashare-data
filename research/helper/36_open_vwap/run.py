#!/usr/bin/env python3
"""HELPER_TODO 36: open-price vs VWAP5/15/30 entry repricing, cold pool + W4.

Frozen definitions (before running):
- W4: 116/119 verbatim. t-1 LU>=+9.5%, t-2 not, rp60<=0.5, main-board,
  point-in-time non-ST, price>=3; entry t open in [0.96,0.97]x prev close,
  entry in [2021-01-04,2026-11-30); exit en+1 close (defer missing/LD-sealed),
  T+1 executable; single stock, two-pass, 30 seeds, 100-share lot on raw price.
- COLD: 62 D+gate lag1 seed0 trades only (results/cold_seed0_trades.csv,
  676 trades copied from helper-35/30). Minute targets: W4 all signals +
  cold every-3rd trade sorted by (entry,sym) = 226 sampled trades
  (P3 shrink: full 640-stock stream measured ~7 stocks/min under
  contention, >80min; sampled union ~402 stocks). Cold slip estimated on
  sample, unsampled trades hybrid=open + mean-slip imputation; cold
  full-coverage VWAP terminal is UNVERIFIED, not extrapolated as fact. Canonical entry = entry-day CLOSE
  (signal t-1, gate on entry day, hold 10d, exit close deferring LD-sealed).
  This item reprices the SAME trades at entry-day open / VWAP5/15/30.
  WARNING: gate uses entry-day bench close, unknown at that day's open, so
  open/VWAP cold variants are repricing sensitivity, NOT executable as-is
  (gate-lagged version unmeasured). Slot terminal reconstructed greedily
  (8 slots, entry order, earliest-free slot), disclosed approximation.
- Minute: HF vessel888/china-a-share-1min-ohlcv ends 2026-08-07; only
  signal/trade stocks, streamed, raw deleted; local pilot reused.
  VWAP_k = sum(turnover)/sum(volume), first k 1-min bars from 09:30,
  k=5 (09:30-09:34), 15 (-09:44), 30 (-09:59). Daily=forward-adjusted,
  minute=raw: slip_k=VWAP_k/minute_open-1; repriced entry (adj)=
  daily_open*(1+slip_k). Uncovered: hybrid=open (disclosed, optimistic
  for W4 / neutral-ish cold) + mean-slip imputation sensitivity.
  Clean comparison = covered subset only. No extrapolation past coverage.
- Costs 0.25/0.5/1% round-trip subtracted on top of entry price (so for
  VWAP variants entry slip is additional; total cost = slip + cost col).
- Trial count: no parameter search; 2 objects x 4 entry prices x 3 costs
  = 24 terminal cells + imputation cells, same trades. 403/429: stop.
- Rerun: results/minute_extract.csv cache if present (no download).
  Needs numpy/pandas/pyarrow + ~/workspace/18w-work daily cache.
"""
import csv, json, math, os, threading, urllib.request, urllib.error
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import numpy as np
import pandas as pd

WORK = os.path.expanduser("~/workspace/18w-work")
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "results", "minute_extract.csv")
HF_LOCAL = os.path.expanduser("~/workspace/expert-lane-B/hfdata")
TMP = "/tmp/hf36"; HF_END = "2026-08-07"; KS = (5, 15, 30)

d = np.load(f"{WORK}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{WORK}/bs_aligned_v2.npz", allow_pickle=True)
ISST = bs["isST"].astype(bool); AMT = bs["amt"].astype(float)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
didx = {x: i for i, x in enumerate(days)}; sidx = {s: i for i, s in enumerate(syms)}
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    with np.errstate(all="ignore"):
        H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(all="ignore"):
    rp60 = (Cf-L60)/(H60-L60)
t0, t1 = didx["2021-01-04"], didx["2026-11-30"]
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} window {days[t0]}..{days[t1]}(excl)")

def exit_day(en, i, hold=1):
    x = en + hold
    while x < T and (not np.isfinite(C[x, i]) or
                     (valid[x, i] and R[x, i] <= -0.095 and C[x, i] <= L[x, i]*1.001)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

# W4 signals
sig = {}
for t in range(max(t0, 2), t1):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if not len(cand): continue
    op = O[t, cand]/Cf[t-1, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep): sig[t] = [int(i) for i in keep]
w4 = [(en, exit_day(en, i, 1), i) for en in sorted(sig) for i in sig[en]]
w4 = [x for x in w4 if x[1]]
print(f"FUNNEL W4 signals {len(w4)} days {len(sig)} syms {len(set(i for _,_,i in w4))}")

cold_df = pd.read_csv(os.path.join(HERE, "results", "cold_seed0_trades.csv"))
cold = [(didx[r.entry_day], didx[r.exit_day], sidx[r.sym]) for r in cold_df.itertuples()]
print(f"FUNNEL COLD seed0 trades {len(cold)} syms {cold_df.sym.nunique()} "
      f"entry {cold_df.entry_day.min()}..{cold_df.entry_day.max()}")

cold_sorted = sorted(cold, key=lambda x: (days[x[0]], syms[x[2]]))
cold_sample = cold_sorted[::3]
print(f"FUNNEL COLD minute sample every3rd {len(cold_sample)} trades "
      f"syms {len(set(i for _,_,i in cold_sample))}")
targets = {}
for lab, trades in (("W4", w4), ("COLD", cold_sample)):
    for en, ex, i in trades:
        targets.setdefault((syms[i], days[en]), set()).add(lab)
print(f"FUNNEL target stock-days {len(targets)} syms {len(set(s for s,_ in targets))} "
      f"postHF {sum(1 for _,dt in targets if dt>HF_END)}")

# ---------- minute extraction ----------
stop_flag = threading.Event(); stop_reason = []
import io
class RangeFile(io.RawIOBase):
    """HTTP-range parquet reader: footer + needed column chunks only
    (~2-5MB/stock vs ~11MB full file; measured 2026-12-11)."""
    def __init__(self, url):
        self.url = url; self.pos = 0; self.cache = {}
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "helper36-open-vwap"})
        with urllib.request.urlopen(req, timeout=60) as r:
            self.size = int(r.headers["Content-Length"])
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos+off if whence == 1 else self.size+off
        return self.pos
    def read(self, n=-1):
        if n < 0: n = self.size - self.pos
        n = min(n, self.size - self.pos)
        if n <= 0: return b""
        key = (self.pos, n)
        if key not in self.cache:
            req = urllib.request.Request(self.url, headers={
                "User-Agent": "helper36-open-vwap",
                "Range": f"bytes={self.pos}-{self.pos+n-1}"})
            with urllib.request.urlopen(req, timeout=120) as r:
                if r.status not in (200, 206): raise IOError(f"HTTP {r.status}")
                self.cache[key] = r.read()
        data = self.cache[key]; self.pos += len(data); return data
    def readinto(self, b):
        data = self.read(len(b)); b[:len(data)] = data; return len(data)

def extract(args):
    sym, dates = args; code = sym[-6:]; ex = "SH" if sym.startswith("sh") else "SZ"
    local = None
    for cand in (os.path.join(HF_LOCAL, code+".parquet"),
                 os.path.join(HF_LOCAL, "data/stock_1m", ex, code+".parquet")):
        if os.path.exists(cand): local = cand; break
    try:
        import pyarrow.parquet as pq
        if local:
            pf = pq.ParquetFile(local)
        else:
            if stop_flag.is_set(): return sym, [], "skipped_stop"
            url = (f"https://huggingface.co/datasets/vessel888/china-a-share-1min-ohlcv"
                   f"/resolve/main/data/stock_1m/{ex}/{code}.parquet")
            pf = pq.ParquetFile(RangeFile(url))
        # row groups whose timestamp range intersects target dates
        want = sorted(dates); frames = []
        for gi in range(pf.metadata.num_row_groups):
            rg = pf.metadata.row_group(gi)
            st = None
            for j in range(rg.num_columns):
                if rg.column(j).path_in_schema == "timestamp":
                    st = rg.column(j).statistics; break
            if st is not None and st.min is not None:
                lo, hi = str(st.min)[:10], str(st.max)[:10]
                if hi < want[0] or lo > want[-1]: continue
                if not any(lo <= d <= hi for d in want): continue
            frames.append(pf.read_row_group(
                gi, columns=["timestamp","open","volume","turnover"]).to_pandas())
        df = pd.concat(frames) if frames else pd.DataFrame(
            columns=["timestamp","open","volume","turnover"])
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            stop_flag.set(); stop_reason.append(f"{sym} HTTP {e.code}")
        return sym, [], f"download_fail HTTP {e.code}"
    except Exception as e:
        msg = f"{type(e).__name__}: {str(e)[:100]}"
        if "403" in msg or "429" in msg:
            stop_flag.set(); stop_reason.append(f"{sym} {msg}")
        return sym, [], "read_fail " + msg
    if len(df):
        df = df.assign(timestamp=pd.to_datetime(df.timestamp))
        df = df[df.timestamp.dt.strftime("%Y-%m-%d").isin(dates)]
    rows = []
    if len(df):
        df = df.assign(dd=df.timestamp.dt.strftime("%Y-%m-%d"),
                       hm=df.timestamp.dt.strftime("%H:%M"))
        for dstr, g in df.groupby("dd"):
            g = g[(g.hm >= "09:30") & (g.hm <= "09:59")].sort_values("hm")
            if g.empty or g.hm.iloc[0] != "09:30": continue
            rec = dict(sym=sym, date=dstr, n_bars30=len(g), min_open=float(g.open.iloc[0]))
            for k in KS:
                gg = g.head(k); vol = float(gg.volume.sum()); turn = float(gg.turnover.sum())
                rec[f"vwap{k}"] = turn/vol if vol > 0 else float("nan")
                rec[f"turn{k}"] = turn; rec[f"vol{k}"] = vol; rec[f"n{k}"] = len(gg)
            rows.append(rec)
    return sym, rows, "ok_local" if local else "ok_range"

def get_minutes():
    if os.path.exists(CACHE):
        rows = list(csv.DictReader(open(CACHE)))
        for r in rows:
            for k in list(r):
                if k not in ("sym", "date"): r[k] = float(r[k])
        print(f"minute cache loaded {len(rows)} rows"); return rows
    by_sym = defaultdict(set)
    for (sym, dt) in targets: by_sym[sym].add(dt)
    os.makedirs(TMP, exist_ok=True)
    all_rows, status = [], {}
    with ThreadPoolExecutor(24) as ex:
        for n, (sym, rows, st) in enumerate(ex.map(extract, sorted(by_sym.items())), 1):
            status[sym] = st; all_rows += rows
            if n % 25 == 0: print(f"  {n}/{len(by_sym)} stocks rows={len(all_rows)}", flush=True)
    all_rows.sort(key=lambda r: (r["date"], r["sym"]))
    fields = ["sym","date","n_bars30","min_open"] + \
             [f"{p}{k}" for k in KS for p in ("vwap","turn","vol","n")]
    with open(CACHE, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(all_rows)
    print("stock status", Counter(v.split()[0] for v in status.values()))
    for s, v in sorted(status.items()):
        if not v.startswith("ok"): print("  FAIL", s, v)
    if stop_reason: print("STOP 403/429:", stop_reason)
    return all_rows

mins = get_minutes()
mmap = {(r["date"], r["sym"]): r for r in mins}

def stats(a):
    a = np.array([x for x in a if np.isfinite(x)], dtype=float)
    if not len(a): return dict(n=0)
    return dict(n=int(len(a)), mean=round(float(a.mean()),5), median=round(float(np.median(a)),5),
                p10=round(float(np.percentile(a,10)),5), p90=round(float(np.percentile(a,90)),5),
                share_pos=round(float((a>0).mean()),3))

def weekly_t(pairs):
    """pairs: (entry_date, value); weekly mean then t vs 0."""
    wk = defaultdict(list)
    for dt, v in pairs:
        y, m, dd = map(int, dt.split("-")); wk[date(y,m,dd).isocalendar()[:2]].append(v)
    a = np.array([np.mean(v) for v in wk.values()])
    if len(a) < 3 or a.std(ddof=1) == 0: return dict(weeks=len(a))
    return dict(weeks=len(a), mean_wk=round(float(a.mean()),5),
                t=round(float(a.mean()/(a.std(ddof=1)/math.sqrt(len(a)))),2))

def build(trades, lab):
    ev = []
    for en, ex, i in trades:
        m = mmap.get((days[en], syms[i]))
        rec = dict(obj=lab, sym=syms[i], entry=days[en], exit=days[ex], yr=int(days[en][:4]),
                   open=float(O[en,i]), close_en=float(Cf[en,i]), exit_close=float(C[ex,i]),
                   r_open=float(C[ex,i]/O[en,i]-1), r_close=float(C[ex,i]/Cf[en,i]-1),
                   covered=bool(m and np.isfinite(m["vwap30"])))
        if rec["covered"]:
            for k in KS:
                rec[f"slip{k}"] = m[f"vwap{k}"]/m["min_open"]-1
                rec[f"vwap{k}_adj"] = rec["open"]*(1+rec[f"slip{k}"])
                rec[f"r_vwap{k}"] = rec["exit_close"]/rec[f"vwap{k}_adj"]-1
                rec[f"turn{k}"] = m[f"turn{k}"]
            rec["min_open"] = m["min_open"]; rec["n_bars30"] = int(m["n_bars30"])
        ev.append(rec)
    return ev

def analyse(ev, lab, base_key):
    cov = [e for e in ev if e["covered"]]
    print(f"\n== {lab} n={len(ev)} covered {len(cov)}/{len(ev)}={len(cov)/len(ev):.4f} "
          f"weeks {len(set(date.fromisoformat(e['entry']).isocalendar()[:2] for e in ev))}")
    for y in range(2021, 2027):
        ey = [e for e in ev if e["yr"]==y]
        if ey: print(f"COVERAGE {lab} {y} {sum(e['covered'] for e in ey)}/{len(ey)}")
    for lab2, ys in (("2021-23",{2021,2022,2023}),("2024-26",{2024,2025,2026})):
        ey = [e for e in ev if e["yr"] in ys]
        print(f"COVERAGE {lab} {lab2} {sum(e['covered'] for e in ey)}/{len(ey)}="
              f"{sum(e['covered'] for e in ey)/max(len(ey),1):.4f}")
    print(f"EVENT {lab} {base_key} all", json.dumps(stats([e[base_key] for e in ev])))
    print(f"EVENT {lab} {base_key} covered", json.dumps(stats([e[base_key] for e in cov])))
    if lab == "COLD":
        print(f"EVENT COLD r_open covered", json.dumps(stats([e['r_open'] for e in cov])))
    for k in KS:
        print(f"SLIP{k} {lab} all-cov", json.dumps(stats([e[f'slip{k}'] for e in cov])))
        for lab2, ys in (("2021-23",{2021,2022,2023}),("2024-26",{2024,2025,2026})):
            print(f"SLIP{k} {lab} {lab2}", json.dumps(stats([e[f'slip{k}'] for e in cov if e['yr'] in ys])))
        print(f"EVENT {lab} r_vwap{k} covered", json.dumps(stats([e[f'r_vwap{k}'] for e in cov])))
        print(f"PAIRED {lab} r_vwap{k}-r_open weekly_t",
              json.dumps(weekly_t([(e['entry'], e[f'r_vwap{k}']-e['r_open']) for e in cov])))
    print(f"PAIRED {lab} slip30-slip5", json.dumps(stats([e['slip30']-e['slip5'] for e in cov])),
          "weekly_t", json.dumps(weekly_t([(e['entry'], e['slip30']-e['slip5']) for e in cov])))
    print(f"TURN {lab} turn5/15/30 med",
          [round(float(np.median([e[f'turn{k}'] for e in cov]))) if cov else None for k in KS])
    return cov

w4_ev = build(w4, "W4"); cold_ev = build(cold, "COLD")
w4_cov = analyse(w4_ev, "W4", "r_open")
cold_cov = analyse(cold_ev, "COLD", "r_close")

# ---------- W4 portfolio (30 seeds, 119 engine) ----------
def run_single(sig_, pool=None, seed0=0):
    runs = []
    for sd in range(30):
        rng = np.random.default_rng(seed0+sd); tl = []; free = t0
        for en in sorted(sig_):
            if en < t0 or en >= t1 or en < free: continue
            src = pool.get(en, []) if pool is not None else sig_[en]
            idx = [i for i in src if np.isfinite(O[en,i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i, 1)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        taken, free2 = [], t0
        for en, x, i in tl:
            if en < free2 or int(10000//(O[en,i]*100)) <= 0: continue
            taken.append((en, x, i)); free2 = x+1
        runs.append(taken)
    return runs

evmap = {(e["entry"], e["sym"]): e for e in w4_ev}
def w4_price(kind, impute=None):
    def fn(en, i):
        e = evmap.get((days[en], syms[i]))
        if kind == "open":
            return float(O[en,i]), (e["min_open"] if e and e["covered"] else float(O[en,i]))
        if e and e["covered"]:
            return e[f"vwap{kind}_adj"], e[f"vwap{kind}_adj"]  # lot on adj approx, disclosed
        if impute is not None:
            p = float(O[en,i])*(1+impute); return p, p
        return float(O[en,i]), float(O[en,i])
    return fn

def w4_terminal(runs, price_fn, cost):
    terms, sa, sb, years, per = [], [], [], defaultdict(list), []
    for taken in runs:
        eq = fa = fb = 1.0; yf = defaultdict(lambda: 1.0); facs = []
        for en, x, i in taken:
            p, praw = price_fn(en, i)
            sh = int(10000//(praw*100))*100; f = sh*praw/10000 if sh > 0 else 0.0
            fac = 1 + f*(float(C[x,i]/p-1) - cost); facs.append(fac); eq *= fac
            yf[int(days[en][:4])] *= fac
            if int(days[en][:4]) <= 2023: fa *= fac
            else: fb *= fac
        terms.append(eq); sa.append(fa); sb.append(fb); per.append(facs)
        for y, v in yf.items(): years[y].append(v)
    med_i = int(np.argsort(terms)[len(terms)//2])
    eq = peak = 1.0; mdd = 0.0
    for fac in per[med_i]:
        eq *= fac; peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
    return dict(median=round(float(np.median(terms)),4), p10=round(float(np.percentile(terms,10)),4),
                p90=round(float(np.percentile(terms,90)),4), seg21_23=round(float(np.median(sa)),4),
                seg24_26=round(float(np.median(sb)),4),
                years={str(y): round(float(np.median(v)),4) for y, v in sorted(years.items())},
                mdd_medseed=round(float(mdd),4), ntr_med=int(np.median([len(r) for r in runs])))

runs = run_single(sig)
print("\nW4 PORTFOLIO hybrid uncovered=open (lot on adj price for VWAP, approx)")
for kind in ["open"] + list(KS):
    for c in (0.0025, 0.005, 0.01):
        print(f"W4TERM {kind} cost{c}", json.dumps(w4_terminal(runs, w4_price(kind), c)))
for k in KS:
    ms = float(np.mean([e[f"slip{k}"] for e in w4_cov])) if w4_cov else 0
    print(f"W4TERM vwap{k} impute-mean-slip{ms:.5f} cost0.005",
          json.dumps(w4_terminal(runs, w4_price(k, ms), 0.005)))

# EW bench + random pool (119 pool def: same open band, no LU/rp60 filter)
pool = {}
for t in range(max(t0,1), t1):
    cand = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(O[t]))[0]
    op = O[t, cand]/Cf[t-1, cand]
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep): pool[t] = [int(i) for i in keep]
rruns = run_single(sig, pool=pool, seed0=1000)
print("W4 RANDOM(open-band pool) open cost0.005", json.dumps(w4_terminal(rruns, w4_price("open"), 0.005)))
ewf, ewd = 1.0, {}
for t in range(max(t0,1), t1):
    m = main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & valid[t]
    r = float(np.mean(R[t, m])) if m.sum() else 0.0
    ewd[t] = r; ewf *= 1+r
print("EW terminal no-cost", round(ewf, 4))

def w4_weekly(runs_, price_fn, cost):
    terms = []
    for taken in runs_:
        eq = 1.0
        for en, x, i in taken:
            p, praw = price_fn(en, i); sh = int(10000//(praw*100))*100
            f = sh*praw/10000 if sh > 0 else 0.0
            eq *= 1 + f*(float(C[x,i]/p-1)-cost)
        terms.append(eq)
    taken = runs_[int(np.argsort(terms)[len(terms)//2])]
    out = defaultdict(float)
    for en, x, i in taken:
        p, praw = price_fn(en, i); sh = int(10000//(praw*100))*100
        f = sh*praw/10000 if sh > 0 else 0.0
        out[date.fromisoformat(days[en]).isocalendar()[:2]] += \
            math.log(max(1e-12, 1+f*(float(C[x,i]/p-1)-cost)))
    return dict(out)
for kind in ["open"] + list(KS):
    A = w4_weekly(runs, w4_price(kind), 0.005)
    B = w4_weekly(rruns, w4_price("open"), 0.005)
    E = defaultdict(float)
    for t, r in ewd.items(): E[date.fromisoformat(days[t]).isocalendar()[:2]] += math.log1p(r)
    for lab, Oth in (("vs_random", B), ("vs_EW", dict(E))):
        ks = sorted(set(A) & set(Oth)); diff = np.array([A[k]-Oth[k] for k in ks])
        print(f"WEEKLY W4 {kind} cost0.005 {lab} weeks {len(ks)} mean_diff {diff.mean():.4f} "
              f"t {diff.mean()/(diff.std(ddof=1)/math.sqrt(len(diff))):.2f}")

# ---------- COLD slot reconstruction (seed0, 8 slots) ----------
def cold_terminal(kind, cost, impute=None, years=None):
    trades = sorted(cold_ev, key=lambda e: (e["entry"], e["sym"]))
    if years: trades = [e for e in trades if e["yr"] in years]
    slots = [1.0/8]*8; free_at = [""]*8; facs = []
    for e in trades:
        if kind == "close": r = e["r_close"]
        elif kind == "open": r = e["r_open"]
        elif e["covered"]: r = e[f"r_vwap{kind}"]
        elif impute is not None: r = e["exit_close"]/(e["open"]*(1+impute))-1
        else: r = e["r_open"]  # hybrid
        j = min(range(8), key=lambda j: free_at[j])
        if free_at[j] > e["entry"]:
            pass  # overlap beyond 8: still assign earliest slot, disclosed
        slots[j] *= (1 + r - cost); free_at[j] = e["exit"]; facs.append((e["entry"], r-cost))
    eq = peak = 1.0; mdd = 0.0
    # mdd on trade-order slot-sum is not a daily curve; report factor-path approx
    return dict(terminal=round(float(sum(slots)),4), n=len(trades))

print("\nCOLD seed0 slot-reconstruction hybrid uncovered=open (approx, not 62 median)")
for kind in ["close", "open"] + list(KS):
    for c in (0.0025, 0.005, 0.01):
        print(f"COLDTERM {kind} cost{c}", json.dumps(cold_terminal(kind, c)),
              "seg21_23", json.dumps(cold_terminal(kind, c, years={2021,2022,2023})),
              "seg24_26", json.dumps(cold_terminal(kind, c, years={2024,2025,2026})))
    yrs = {y: cold_terminal(kind, 0.005, years={y})["terminal"] for y in range(2021,2027)}
    print(f"COLDTERM {kind} cost0.005 yearly-standalone", json.dumps(yrs))
for k in KS:
    ms = float(np.mean([e[f"slip{k}"] for e in cold_cov])) if cold_cov else 0
    print(f"COLDTERM vwap{k} impute-mean-slip{ms:.5f} cost0.005",
          json.dumps(cold_terminal(k, 0.005, impute=ms)))

# event files
for lab, ev in (("w4", w4_ev), ("cold", cold_ev)):
    with open(os.path.join(HERE, "results", f"{lab}_events.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sym","entry","exit","covered","open","close_en","r_open","r_close",
                    "slip5","slip15","slip30","r_vwap5","r_vwap15","r_vwap30","turn5","turn15","turn30","yr"])
        for e in ev:
            w.writerow([e["sym"], e["entry"], e["exit"], int(e["covered"]),
                        round(e["open"],4), round(e["close_en"],4),
                        round(e["r_open"],5), round(e["r_close"],5)] +
                       [round(e[f"slip{k}"],5) if e["covered"] else "" for k in KS] +
                       [round(e[f"r_vwap{k}"],5) if e["covered"] else "" for k in KS] +
                       [round(e[f"turn{k}"]) if e["covered"] else "" for k in KS] + [e["yr"]])
print("TRIALS no search; 2 objects x 4 entry x 3 costs = 24 cells + imputation")
print("DONE 36")
