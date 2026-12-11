#!/usr/bin/env python3
"""HELPER_TODO 35: limit-up/down fillability refinement with 1-min data.

Frozen definitions (written before running):
- Objects: W4 signals (recomputed, 116 formula: t-1 LU>=+9.5%, t-2 not,
  rp60<=0.5, main-board, point-in-time non-ST, price>=3, entry t open in
  [0.96,0.97]x prev close, exit en+1 close deferring missing/LD-sealed-close,
  T+1 executable) and cold-pool D+gate lag1 seed0 trades
  (results/cold_seed0_trades.csv, copied from helper-30; entry close excl.
  LU-sealed-close, exit en+10 close deferring LD-sealed-close).
- Daily touch: high/prev_close-1>=0.095 (LU touch) or low/prev_close-1<=-0.095
  (LD touch), adjusted daily cache v2. Target stock-days = signal/entry/
  scheduled-exit/deferred days of the above trades that touch a limit.
- Minute: HF vessel888/china-a-share-1min-ohlcv (ends 2026-08-07), only
  target stocks, streamed per stock (local pilot files reused, raw deleted).
  403/429: stop, no bypass. Limit prices from raw prev-day minute close:
  LU=round_half_up(prev*1.10,2), LD=round_half_up(prev*0.90,2) (10% main
  board; ST-flagged target days flagged, not re-based).
  LU sealed minute: low>=LU-0.001; LU open minute (after first touch):
  low<LU-0.001. LD sealed minute: high<=LD+0.001; LD open minute after
  first touch: high>LD+0.001. "Opened" = >=1 open minute after first touch.
  Queue fill on never-opened days is unobservable in OHLCV: reported as
  queue-only/unknown, never assumed filled or unfilled.
- Correction tested (only place the assumption binds for these objects):
  scheduled-exit day LD-sealed at close but opened >=k minutes (k=1,5) ->
  sell that day at adjusted close x (open-minute VWAP / LD raw price);
  uncovered minute days keep deferral (disclosed). W4 entry is -3/-4% open
  (never LU at open) and cold entry already excludes LU-sealed close, so no
  entry correction is identifiable from taken trades; excluded cold
  candidates are NOT in seed0 trades -> unmeasured, marked unverified.
- Trial count: no parameter search; scenarios base + k=1,5 x costs
  0.25/0.5/1% = 9 terminal cells, same trades. Rerun uses
  results/minute_limit_extract.csv cache if present (no download).
"""
import csv, json, math, os, threading, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, ROUND_HALF_UP
import numpy as np
import pandas as pd

WORK = os.path.expanduser("~/workspace/18w-work")
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_CSV = os.path.join(HERE, "results", "minute_limit_extract.csv")
HF_LOCAL = os.path.expanduser("~/workspace/expert-lane-B/hfdata")
TMP = "/tmp/hf35"
HF_END = "2026-08-07"

d = np.load(f"{WORK}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{WORK}/bs_aligned_v2.npz", allow_pickle=True)
ISST = bs["isST"].astype(bool)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
sidx = {s: i for i, s in enumerate(syms)}
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    with np.errstate(all="ignore"):
        H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(all="ignore"):
    rp60 = (Cf-L60)/(H60-L60)
print(f"data T={T} N={N} {days[0]}..{days[-1]}")

t0 = didx[next(x for x in days if x >= "2021-01-04")]
t1 = didx["2026-11-30"]  # entry in [2021-01-04, 2026-11-30), as 116/119

def w4_signals():
    sig = {}
    for t in range(max(t0, 2), t1):
        cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                        & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
        if not len(cand): continue
        op = O[t, cand]/Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): sig[t] = [int(i) for i in keep]
    return sig

def exit_day(en, i, hold=1):
    x = en + hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

sig = w4_signals()
w4 = []  # (en, ex, i) all signals
for en in sorted(sig):
    for i in sig[en]:
        ex = exit_day(en, i, 1)
        if ex: w4.append((en, ex, i))
print(f"W4 signals {len(w4)} days {len(sig)} syms {len(set(i for _,_,i in w4))} "
      f"deferred {sum(1 for en,ex,_ in w4 if ex>en+1)}")

cold = pd.read_csv(os.path.join(HERE, "results", "cold_seed0_trades.csv"))
cold_tr = [(didx[r.entry_day], didx[r.exit_day], sidx[r.sym]) for r in cold.itertuples()]
print(f"COLD seed0 trades {len(cold_tr)} syms {cold.sym.nunique()} "
      f"deferred {sum(1 for en,ex,_ in cold_tr if ex>en+10)}")

# ---------- daily funnel + targets ----------
def touch(t, i):
    pc = Cf[t-1, i]
    return (np.isfinite(H[t, i]) and H[t, i]/pc-1 >= 0.095,
            np.isfinite(L[t, i]) and L[t, i]/pc-1 <= -0.095)
def sealed(t, i):
    return (valid[t, i] and R[t, i] >= 0.095 and C[t, i] >= H[t, i]*0.999,
            valid[t, i] and R[t, i] <= -0.095 and C[t, i] <= L[t, i]*1.001)

targets = {}  # (sym,date) -> set of labels
funnel = {}
for name, trades, hold in [("W4", w4, 1), ("COLD", cold_tr, 10)]:
    for lab in ["sig", "entry", "sched_exit", "defer", "exit"]:
        funnel[f"{name}_{lab}"] = dict(n=0, lu_touch=0, ld_touch=0, lu_seal=0, ld_seal=0)
    for en, ex, i in trades:
        labs = [("sig", en-1), ("entry", en), ("sched_exit", en+hold), ("exit", ex)]
        labs += [("defer", t) for t in range(en+hold, ex)]
        for lab, t in labs:
            if t >= T: continue
            lu_t, ld_t = touch(t, i); lu_s, ld_s = sealed(t, i)
            f = funnel[f"{name}_{lab}"]; f["n"] += 1
            f["lu_touch"] += lu_t; f["ld_touch"] += ld_t
            f["lu_seal"] += lu_s; f["ld_seal"] += ld_s
            if lu_t or ld_t:
                targets.setdefault((syms[i], days[t]), set()).add(f"{name}_{lab}")
for k in sorted(funnel): print("FUNNEL", k, funnel[k])
print(f"TARGET stock-days {len(targets)} syms {len(set(s for s,_ in targets))} "
      f"postHF {sum(1 for _,dt in targets if dt>HF_END)}")

# ---------- minute extraction ----------
stop_flag = threading.Event(); stop_reason = []
def rhu(x): return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

def day_metrics(g, prev_close):
    lu, ld = rhu(prev_close*1.10), rhu(prev_close*0.90)
    o, h, l, c = g.open.values, g.high.values, g.low.values, g.close.values
    vol, turn = g.volume.values.astype(float), g.turnover.values.astype(float)
    rec = dict(n_bars=len(g), prev_close=prev_close, limit_up=lu, limit_dn=ld,
               day_vol=float(vol.sum()), day_turn=float(turn.sum()),
               min_open=float(o[0]), min_close=float(c[-1]))
    for side, lim, touch_m, seal_m, open_m in [
            ("lu", lu, h >= lu-0.001, l >= lu-0.001, l < lu-0.001),
            ("ld", ld, l <= ld+0.001, h <= ld+0.001, h > ld+0.001)]:
        idx = np.where(touch_m)[0]
        rec[f"{side}_touch_min"] = int(len(idx))
        rec[f"{side}_sealed_min"] = int(seal_m.sum())
        if len(idx):
            first = idx[0]
            om = open_m.copy(); om[:first] = False
            rec[f"{side}_first_touch_idx"] = int(first)
            rec[f"{side}_open_min"] = int(om.sum())
            # episodes + max consecutive open run after first touch
            eps = mx = cur = 0
            for v in om[first:]:
                cur = cur+1 if v else 0; mx = max(mx, cur)
                if v and cur == 1: eps += 1
            rec[f"{side}_open_episodes"] = int(eps)
            rec[f"{side}_open_maxrun"] = int(mx)
            rec[f"{side}_open_vol_share"] = float(vol[om].sum()/vol.sum()) if vol.sum() > 0 else float("nan")
            rec[f"{side}_open_vwap"] = float(turn[om].sum()/vol[om].sum()) if vol[om].sum() > 0 else float("nan")
            rec[f"{side}_sealed_vol_share"] = float(vol[seal_m].sum()/vol.sum()) if vol.sum() > 0 else float("nan")
        else:
            rec[f"{side}_first_touch_idx"] = -1; rec[f"{side}_open_min"] = 0
            rec[f"{side}_open_episodes"] = 0; rec[f"{side}_open_maxrun"] = 0
            rec[f"{side}_open_vol_share"] = 0.0; rec[f"{side}_open_vwap"] = float("nan")
            rec[f"{side}_sealed_vol_share"] = 0.0
    rec["oneword_lu"] = int(np.all(np.abs(h-l) < 1e-9) and abs(c[-1]-lu) < 0.001)
    rec["oneword_ld"] = int(np.all(np.abs(h-l) < 1e-9) and abs(c[-1]-ld) < 0.001)
    return rec

def extract_stock(args):
    sym, dates = args
    code = sym[-6:]; ex = "SH" if sym.startswith("sh") else "SZ"
    local = None
    for cand in (os.path.join(HF_LOCAL, code+".parquet"),
                 os.path.join(HF_LOCAL, "data/stock_1m", ex, code+".parquet")):
        if os.path.exists(cand): local = cand; break
    path, downloaded = local, False
    if path is None:
        if stop_flag.is_set(): return sym, [], "skipped_stop"
        url = (f"https://huggingface.co/datasets/vessel888/china-a-share-1min-ohlcv"
               f"/resolve/main/data/stock_1m/{ex}/{code}.parquet")
        path = os.path.join(TMP, f"{ex}_{code}.parquet")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "helper35-limit-fill"})
            with urllib.request.urlopen(req, timeout=120) as r, open(path, "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk: break
                    f.write(chunk)
            downloaded = True
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                stop_flag.set(); stop_reason.append(f"{sym} HTTP {e.code}")
            return sym, [], f"download_fail HTTP {e.code}"
        except Exception as e:
            return sym, [], f"download_fail {type(e).__name__}: {str(e)[:120]}"
    try:
        df = pd.read_parquet(path, columns=["timestamp","open","high","low","close","volume","turnover"])
    except Exception as e:
        return sym, [], f"read_fail {type(e).__name__}: {str(e)[:120]}"
    finally:
        if downloaded:
            try: os.remove(path)
            except OSError: pass
    df = df.sort_values("timestamp")
    dstr = df.timestamp.dt.strftime("%Y-%m-%d")
    rows = []
    for dt in sorted(dates):
        g = df[dstr == dt]
        prev = df[dstr < dt]
        if g.empty or prev.empty: continue
        rec = day_metrics(g, float(prev.close.iloc[-1]))
        rec.update(sym=sym, date=dt)
        rows.append(rec)
    return sym, rows, "ok_local" if local else "ok_download"

def get_minutes():
    if os.path.exists(CACHE_CSV):
        rows = list(csv.DictReader(open(CACHE_CSV)))
        print(f"minute cache loaded {len(rows)} rows from {CACHE_CSV}")
        return rows, {"cache": len(rows)}
    by_sym = {}
    for (sym, dt) in targets:
        if dt <= HF_END: by_sym.setdefault(sym, set()).add(dt)
    print(f"downloading/streaming {len(by_sym)} target stocks (12 workers)...", flush=True)
    os.makedirs(TMP, exist_ok=True); os.makedirs(os.path.dirname(CACHE_CSV), exist_ok=True)
    all_rows, status = [], {}
    with ThreadPoolExecutor(12) as ex:
        for n, (sym, rows, st) in enumerate(ex.map(extract_stock, sorted(by_sym.items())), 1):
            status[sym] = st; all_rows += rows
            if n % 40 == 0: print(f"  {n}/{len(by_sym)} stocks, rows={len(all_rows)}", flush=True)
    all_rows.sort(key=lambda r: (r["date"], r["sym"]))
    if all_rows:
        with open(CACHE_CSV, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
            w.writeheader(); w.writerows(all_rows)
    from collections import Counter
    print("stock status", Counter(v.split()[0] for v in status.values()))
    for s, v in sorted(status.items()):
        if not v.startswith("ok"): print("  FAIL", s, v)
    if stop_reason: print("STOP 403/429:", stop_reason)
    return all_rows, status

rows, status = get_minutes()
M = {}
for r in rows:
    rr = dict(r)
    for k, v in list(rr.items()):
        if k not in ("sym", "date"):
            try: rr[k] = float(v)
            except (TypeError, ValueError): pass
    M[(rr["sym"], rr["date"])] = rr
covered = [k for k in targets if k in M]
print(f"COVERAGE target stock-days {len(covered)}/{len(targets)} = {len(covered)/len(targets):.4f} "
      f"preHF {sum(1 for k in covered if k[1]<=HF_END)}/{sum(1 for k in targets if k[1]<=HF_END)}")

def stats(a):
    a = np.array([x for x in a if x is not None and np.isfinite(x)], dtype=float)
    if not len(a): return {"n": 0}
    return {"n": int(len(a)), "mean": round(float(a.mean()), 4),
            "median": round(float(np.median(a)), 4),
            "p90": round(float(np.percentile(a, 90)), 4),
            "p10": round(float(np.percentile(a, 10)), 4),
            "share_pos": round(float((a > 0).mean()), 4)}

# ---------- anatomy by label ----------
detail = []
for (sym, dt), labs in sorted(targets.items()):
    t, i = didx[dt], sidx[sym]
    lu_s, ld_s = sealed(t, i)
    m = M.get((sym, dt), {})
    detail.append(dict(sym=sym, date=dt, labels="|".join(sorted(labs)),
                       isST=int(ISST[t, i]), daily_r=round(float(R[t, i]), 4),
                       lu_seal_close=int(lu_s), ld_seal_close=int(ld_s),
                       covered=int((sym, dt) in M), **{k: m.get(k) for k in
                       ["n_bars","limit_up","limit_dn","lu_touch_min","lu_sealed_min",
                        "lu_open_min","lu_open_episodes","lu_open_maxrun","lu_open_vol_share",
                        "lu_open_vwap","oneword_lu","ld_touch_min","ld_sealed_min",
                        "ld_open_min","ld_open_episodes","ld_open_maxrun","ld_open_vol_share",
                        "ld_open_vwap","oneword_ld","day_vol","day_turn"]}))
pd.DataFrame(detail).to_csv(os.path.join(HERE, "results", "limit_day_detail.csv"), index=False)

for name, trades, hold in [("W4", w4, 1), ("COLD", cold_tr, 10)]:
    for lab, get_t in [("sig", lambda en, ex: en-1), ("entry", lambda en, ex: en),
                       ("sched_exit", lambda en, ex: en+hold), ("exit", lambda en, ex: ex)]:
        sub = [(en, ex, i) for en, ex, i in trades
               if touch(get_t(en, ex), i)[0] or touch(get_t(en, ex), i)[1]]
        cov = [(en, ex, i) for en, ex, i in sub if (syms[i], days[get_t(en, ex)]) in M]
        for side in ["lu", "ld"]:
            ssub = [(en, ex, i) for en, ex, i in cov
                    if M[(syms[i], days[get_t(en, ex)])][f"{side}_touch_min"] > 0]
            if not ssub: continue
            om = [M[(syms[i], days[get_t(en, ex)])][f"{side}_open_min"] for en, ex, i in ssub]
            seal_close = [sealed(get_t(en, ex), i)[0 if side == "lu" else 1] for en, ex, i in ssub]
            side_n = sum(1 for en, ex, i in trades if touch(get_t(en, ex), i)[0 if side=='lu' else 1])
            print(f"ANATOMY {name}_{lab}_{side} touch_cov {len(ssub)}/{side_n} "
                  f"seal_close {sum(seal_close)} opened_ge1 {sum(1 for x in om if x>=1)} "
                  f"opened_ge5 {sum(1 for x in om if x>=5)} never_open {sum(1 for x in om if x==0)} "
                  f"open_min {stats(om)}")
            sc = [x for x, s in zip(om, seal_close) if s]
            if sc:
                print(f"  seal_close subset n={len(sc)} opened_ge1 {sum(1 for x in sc if x>=1)} "
                      f"opened_ge5 {sum(1 for x in sc if x>=5)} never_open {sum(1 for x in sc if x==0)} "
                      f"open_min {stats(sc)}")

# deferred-exit correction event layer
for name, trades, hold in [("W4", w4, 1), ("COLD", cold_tr, 10)]:
    defs = [(en, ex, i) for en, ex, i in trades if ex > en+hold]
    for en, ex, i in defs:
        t = next((tt for tt in range(en+hold, ex)
                  if (M.get((syms[i], days[tt])) or {}).get("ld_open_min", 0) >= 1), en+hold)
        m = M.get((syms[i], days[t]))
        entry_px = O[en, i] if name == "W4" else C[en, i]
        r_base = C[ex, i]/entry_px-1
        if m and m["ld_open_min"] >= 1 and np.isfinite(m["ld_open_vwap"]):
            sell_adj = C[t, i] * m["ld_open_vwap"]/m["limit_dn"]
            r_corr = sell_adj/entry_px-1
            print(f"DEFER {name} {syms[i]} sched {days[t]} actual_exit {days[ex]} "
                  f"ld_open_min {int(m['ld_open_min'])} open_vwap/limit {m['ld_open_vwap']/m['limit_dn']:.4f} "
                  f"r_base {r_base:.4f} r_corr_k1 {r_corr:.4f}")
        else:
            print(f"DEFER {name} {syms[i]} sched {days[t]} actual_exit {days[ex]} "
                  f"minute {'uncovered' if not any((syms[i], days[tt]) in M for tt in range(en+hold, ex)) else 'no_open_minute'} r_base {r_base:.4f}")

# ---------- W4 terminal: base vs minute-open exit correction ----------
def run_single(seed0=0, pool=None):
    runs = []
    src_sig = sig
    for sd in range(30):
        rng = np.random.default_rng(seed0+sd); tl = []; free = t0
        for en in sorted(src_sig):
            if en < free: continue
            idx = pool.get(en, []) if pool is not None else src_sig[en]
            idx = [i for i in idx if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); ex = exit_day(en, i, 1)
            if ex is None or ex <= en: continue
            tl.append((en, ex, i)); free = ex+1
        taken = []; free2 = t0
        for en, ex, i in tl:
            if en < free2: continue
            if int(10000//(O[en, i]*100)) <= 0: continue
            taken.append((en, ex, i)); free2 = ex+1
        runs.append(taken)
    return runs

def corrected_exit(en, ex, i, k):
    """Return (exit_t, exit_price_adj). k=0 base."""
    if k == 0 or ex <= en+1: return ex, C[ex, i]
    for t in range(en+1, ex):
        m = M.get((syms[i], days[t]))
        if m and m["ld_open_min"] >= k and np.isfinite(m["ld_open_vwap"]):
            return t, C[t, i] * m["ld_open_vwap"]/m["limit_dn"]
    return ex, C[ex, i]

def terminal(runs, cost, k=0):
    terms, seg_a, seg_b, years, per_run = [], [], [], {}, []
    for taken in runs:
        eq = fa = fb = 1.0; yf = {}; facs = []
        for en, ex, i in taken:
            xt, xp = corrected_exit(en, ex, i, k)
            p = O[en, i]
            sh = int(10000//(p*100))*100; f = sh*p/10000 if sh > 0 else 0.0
            fac = 1 + f*(xp/p-1-cost); facs.append(fac); eq *= fac
            yr = int(yrs[en]); yf[yr] = yf.get(yr, 1.0)*fac
            if yr <= 2023: fa *= fac
            else: fb *= fac
        terms.append(eq); seg_a.append(fa); seg_b.append(fb); per_run.append(facs)
        for y, v in yf.items(): years.setdefault(y, []).append(v)
    terms = np.array(terms); med_i = int(np.argsort(terms)[len(terms)//2])
    eq = peak = 1.0; mdd = 0.0; uw = max_uw = 0
    for fac in per_run[med_i]:
        eq *= fac; peak = max(peak, eq); mdd = min(mdd, eq/peak-1)
        uw = uw+1 if eq < peak else 0; max_uw = max(max_uw, uw)
    return dict(median=round(float(np.median(terms)), 4),
                p10=round(float(np.percentile(terms, 10)), 4),
                p90=round(float(np.percentile(terms, 90)), 4),
                seg21_23=round(float(np.median(seg_a)), 4),
                seg24_26=round(float(np.median(seg_b)), 4),
                years={str(y): round(float(np.median(v)), 4) for y, v in sorted(years.items())},
                mdd_median_seed=round(float(mdd), 4), max_underwater_trades=int(max_uw),
                n_trades_median=int(np.median([len(r) for r in runs])))

runs = run_single()
for k in (0, 1, 5):
    for cost in (0.0025, 0.005, 0.01):
        print(f"W4TERMINAL k={k} cost {cost} {json.dumps(terminal(runs, cost, k))}")

# controls: main-board EW + random pool
ew_fac, ew_daily = 1.0, {}
for t in range(max(t0, 1), t1):
    m = main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & valid[t]
    r = float(np.mean(R[t, m])) if m.sum() else 0.0
    ew_daily[t] = r; ew_fac *= 1+r
print(f"EW terminal no-cost {ew_fac:.4f}")
pool = {}
for t in range(t0, t1):
    U = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]
    pool[t] = [int(i) for i in U]
print(f"RANDOM control cost 0.005 {json.dumps(terminal(run_single(seed0=1000, pool=pool), 0.005, 0))}")

# weekly t: median-seed base trades (cost 0.005) vs EW weekly
base_terms = []
for taken in runs:
    eq = 1.0
    for en, ex, i in taken: eq *= 1 + (C[ex, i]/O[en, i]-1-0.005)
    base_terms.append(eq)
med_taken = runs[int(np.argsort(base_terms)[len(base_terms)//2])]
from collections import defaultdict
wk_s, wk_e = defaultdict(float), defaultdict(float)
for en, ex, i in med_taken:
    wk = pd.Timestamp(days[en]).strftime("%G-W%V")
    wk_s[wk] += math.log(max(1e-9, 1 + C[ex, i]/O[en, i]-1-0.005))
for t, r in ew_daily.items():
    wk_e[pd.Timestamp(days[t]).strftime("%G-W%V")] += math.log1p(r)
common = sorted(set(wk_s) & set(wk_e))
diff = np.array([wk_s[w]-wk_e[w] for w in common])
tstat = float(diff.mean()/(diff.std(ddof=1)/math.sqrt(len(diff)))) if len(diff) > 2 else float("nan")
print(f"WEEKLY base cost0.005 vs_EW weeks {len(common)} mean_diff {diff.mean():.4f} t {tstat:.2f}")
det = pd.DataFrame(detail)
print(f"ONEWORD lu {int(det.oneword_lu.fillna(0).sum())} ld {int(det.oneword_ld.fillna(0).sum())} isST_targets {int(det.isST.sum())}")
w4sig = det[det.labels.str.contains("W4_sig") & (det.covered == 1) & (det.lu_touch_min > 0)]
print(f"W4SIG lu_open_vol_share {stats(w4sig.lu_open_vol_share.values)}")
print(f"COLD event r {stats(cold.r.values)}")
print("DONE 35")
