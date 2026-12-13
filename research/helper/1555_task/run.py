#!/usr/bin/env python3
"""HELPER_TODO 1555: industry-mapping completion PILOT (sample only, no full fill).
Background 1550: cold-pool candidates 630 stocks / 4928 stock-days, unmapped to
Sina-48 snapshot 375 stocks / 3101 stock-days; prefixes 603/605/001/003 =
304 distinct unmapped candidates, 2377/3101=0.7665 of unmapped stock-days.
This pilot samples ~40 of those 304 and checks cninfo Shenwan-row availability
+ strict-PIT caliber vs each stock's candidate signal days. No industry imputed,
no backtest, no parameter search, no full-universe fill.

Sampling FIXED BEFORE any fetch (deterministic, no seed):
 allocation proportional to prefix distinct counts (173/62/49/20 of 304):
 603->23, 605->8, 001->6, 003->3 (total 40, largest-remainder rounding);
 within prefix: codes sorted ascending, systematic indices floor((i+0.5)*n/k).

Candidate definition identical to 1534/1535/1550 (engine prefix reused):
 main board, price>=3, PIT isST excluded, no |ret|>25% in 60d, >=60 traded
 days, finite 20d mean turnover; candidate = r20 top40% & amt20 lowest20% &
 drawdown-from-60d-high deepest20%; signal window 2024-03-14..2026-12-09.
Mapping = Sina 48 snapshot 2026-12-11 (helper-45 csv, excl. xingu), non-PIT.

External source: cninfo webapi p_stock2110 per stock (method as 447/452,
akshare-documented), 0.5s interval, STOP immediately on 403/429, no bypass.
SW row = F002V == Shenwan standard string. Strict PIT for a signal day =
exists SW row with VARYDATE <= signal date (VARYDATE semantics as 447/452;
whether VARYDATE is announcement vs effective date is UNVERIFIED).
Repo check: PAT read-only get-file 452 sw_signal_map overlap for the sample.
Trials: 1 pilot configuration, 0 backtest configs, 0 parameters searched.
"""
import base64, hashlib, io, json, math, os, subprocess, sys, time
import urllib.parse, urllib.request, urllib.error
import numpy as np, pandas as pd

F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
IND_CSV = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv")
GH = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
ALLOC = {"603": 23, "605": 8, "001": 6, "003": 3}   # fixed pre-fetch, see docstring
INTERVAL = 0.5

df = pd.read_csv(F, usecols=["date", "symbol", "open", "high", "low", "close",
                             "volume", "isST", "turnover"])
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d: i for i, d in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
def mat(col):
    m = np.full((T, N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
H, C, V, TURN, ISST = mat("high"), mat("close"), mat("volume"), mat("turnover"), mat("isST")
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)}")

main = np.array([s[2:5] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
turn_ok = np.isfinite(TURN)
turn20 = rsum(np.where(turn_ok, TURN, 0.0), 20) / np.maximum(rsum(turn_ok, 20), 1)
turn20[rsum(turn_ok, 20) < 15] = np.nan
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as swv
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hi60[59:] = np.nanmax(swv(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 60) & (Cf >= 3) & (ISST == 0) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0) & np.isfinite(turn20)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300:
            continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5) / len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
base_mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
S, E = 61, T - 1
sub = base_mask[S-1:E-1]; sig_days = days[S-1:E-1]
print(f"SIGNAL window {sig_days[0]}..{sig_days[-1]} ({len(sig_days)} days)")

print(f"INPUT industry_csv sha256[:16]="
      f"{hashlib.sha256(open(IND_CSV,'rb').read()).hexdigest()[:16]}")
mem_all = pd.read_csv(IND_CSV, dtype=str)
mem = mem_all[mem_all.sector_name != "次新股"]
mapped_codes = set(mem.code)
codes = np.array([s[-6:] for s in syms])
unm = np.array([c not in mapped_codes for c in codes])
cand_any = sub.any(0); cand_unm = cand_any & unm
per_stock = sub.sum(0)
print(f"CHECK cand_sd={int(sub.sum())} unmapped_sd={int(sub[:,unm].sum())} "
      f"cand_distinct={int(cand_any.sum())} unmapped_distinct={int(cand_unm.sum())} "
      f"[1550: 4928/3101/630/375]")

# --- fixed systematic sample from the four prefixes ---
sample = []   # (prefix, code, j, [signal dates])
for p in ("603", "605", "001", "003"):
    pool = sorted([codes[j] for j in range(N) if cand_unm[j] and codes[j][:3] == p])
    k, n = ALLOC[p], len(pool)
    idx = [math.floor((i + 0.5) * n / k) for i in range(k)]
    picked = [pool[i] for i in idx]
    sd_pool = int(sum(per_stock[[j for j in range(N) if codes[j] == c][0]] for c in pool))
    print(f"FRAME prefix={p} unmapped_cand_distinct={n} unmapped_cand_sd={sd_pool} "
          f"alloc={k} systematic_idx={idx}")
    print(f"SAMPLE prefix={p} codes={','.join(picked)}")
    for c in picked:
        j = int(np.where(codes == c)[0][0])
        sdates = [sig_days[t] for t in range(len(sig_days)) if sub[t, j]]
        sample.append((p, c, j, sdates))
tot_sd_sample = sum(len(s[3]) for s in sample)
print(f"SAMPLE total={len(sample)} sample_cand_sd={tot_sd_sample} "
      f"(four-prefix frame distinct=304 sd=2377 per 1550; sample is pilot only)")

# --- repo existing mapping source: 452 overlap for sample (PAT read-only) ---
sample_codes = [c for _, c, _, _ in sample]
repo_overlap = None
if os.path.exists(GH):
    try:
        r = subprocess.run([sys.executable, GH, "get-file", "angle1597", "ashare-data",
                            "research/helper/452_sw_signal_map/sw_signal_map.csv"],
                           capture_output=True, text=True, timeout=60)
        d = json.loads(r.stdout)
        if d.get("status") in (403, 429):
            print(f"REPO 452 status={d.get('status')} STOP_no_bypass overlap=UNVERIFIED")
        elif d.get("content"):
            swm = pd.read_csv(io.StringIO(d["content"]), dtype=str)
            hit = sorted(set(swm.code) & set(sample_codes))
            repo_overlap = hit
            print(f"REPO 452 status={d.get('status')} stocks={len(swm)} "
                  f"sample_overlap={len(hit)}/{len(sample_codes)} codes={','.join(hit)}")
        else:
            print(f"REPO 452 status={d.get('status')} no_content overlap=UNVERIFIED")
    except Exception as e:
        print(f"REPO 452 UNVERIFIED {type(e).__name__}:{e}")
else:
    print("REPO 452 UNVERIFIED gh_pat_missing")

# --- cninfo per-stock Shenwan rows for the sample ---
def enckey():
    key = b"1234567887654321"
    p = subprocess.run(["openssl", "enc", "-aes-128-cbc", "-K", key.hex(), "-iv", key.hex()],
                       input=str(int(time.time())).encode(), capture_output=True)
    return base64.b64encode(p.stdout).decode()

results, stopped = [], None
t0 = time.time(); total_bytes = 0
for i, (p, c, j, sdates) in enumerate(sample):
    url = "https://webapi.cninfo.com.cn/api/stock/p_stock2110?" + urllib.parse.urlencode(
        {"scode": c, "sdate": "2009-12-27", "edate": "2026-12-13"})
    req = urllib.request.Request(url, data=b"", headers={
        "Accept-Enckey": enckey(), "Referer": "https://webapi.cninfo.com.cn/",
        "Origin": "https://webapi.cninfo.com.cn", "User-Agent": "Mozilla/5.0",
        "X-Requested-With": "XMLHttpRequest"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read(); status = resp.status
    except urllib.error.HTTPError as e:
        print(f"STOP http={e.code} code={c} at_i={i} (403/429 rule: stop source, no bypass/retry)")
        stopped = e.code; break
    except Exception as e:
        print(f"ERR code={c} {type(e).__name__}:{e}")
        results.append(dict(prefix=p, code=c, ok=False, sw=[], n=0, sdates=sdates))
        time.sleep(INTERVAL); continue
    total_bytes += len(body)
    try:
        recs = json.loads(body).get("records") or []
    except Exception:
        recs = []
    swrows = sorted([x for x in recs if x.get("F002V") == "申银万国行业分类标准"],
                    key=lambda x: x.get("VARYDATE") or "")
    pit_sd = sum(1 for d in sdates
                 if any((x.get("VARYDATE") or "9999") <= d for x in swrows))
    menlei_pit_sd = sum(1 for d in sdates
                        if any((x.get("VARYDATE") or "9999") <= d and x.get("F004V")
                               for x in swrows))
    results.append(dict(prefix=p, code=c, ok=(status == 200), sw=swrows, n=len(recs),
                        sdates=sdates, pit_sd=pit_sd, menlei_pit_sd=menlei_pit_sd))
    print(f"ROW {c} prefix={p} http={status} records={len(recs)} sw_rows={len(swrows)} "
          f"sw_first={swrows[0]['VARYDATE'] if swrows else 'NONE'} "
          f"sw_last={swrows[-1]['VARYDATE'] if swrows else 'NONE'} "
          f"menlei_last={swrows[-1].get('F004V') if swrows else 'NONE'} "
          f"cand_sd={len(sdates)} first_sig={sdates[0]} last_sig={sdates[-1]} "
          f"pit_sd={pit_sd}/{len(sdates)} bytes={len(body)}")
    if i + 1 < len(sample):
        time.sleep(INTERVAL)
elapsed = time.time() - t0
done = [x for x in results if x["ok"]]
print(f"FETCH attempted={len(results)} ok={len(done)} stopped_http={stopped} "
      f"elapsed_s={elapsed:.2f} per_stock_s={elapsed/max(len(results),1):.3f} "
      f"total_bytes={total_bytes}")

def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    ph = k / n; den = 1 + z * z / n
    ctr = (ph + z * z / (2 * n)) / den
    half = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return (max(0.0, ctr - half), min(1.0, ctr + half))

def cov(rows, pred):
    k = sum(1 for x in rows if pred(x)); n = len(rows)
    return k, n, (k / n if n else float("nan"))

for label, rows in [("overall", done)] + \
        [(f"prefix_{p}", [x for x in done if x["prefix"] == p]) for p in ALLOC]:
    k, n, v = cov(rows, lambda x: bool(x["sw"]))
    lo, hi = wilson(k, n)
    print(f"AVAIL_SW_ROW {label} {k}/{n}={v:.4f} wilson95=[{lo:.4f},{hi:.4f}]")
    k2, _, v2 = cov(rows, lambda x: bool(x["sw"]) and bool(x["sw"][-1].get("F004V")))
    print(f"AVAIL_SW_MENLEI {label} {k2}/{n}={v2:.4f}")
    # strict PIT at stock level: SW row exists by first signal day
    k3, _, v3 = cov(rows, lambda x: any((s.get("VARYDATE") or "9999") <= x["sdates"][0]
                                        for s in x["sw"]))
    print(f"PIT_BY_FIRST_SIGNAL {label} {k3}/{n}={v3:.4f}")
    sd_tot = sum(len(x["sdates"]) for x in rows)
    sd_pit = sum(x.get("pit_sd", 0) for x in rows)
    sd_men = sum(x.get("menlei_pit_sd", 0) for x in rows)
    print(f"PIT_STOCKDAYS {label} strict={sd_pit}/{sd_tot}="
          f"{sd_pit/max(sd_tot,1):.4f} with_menlei={sd_men}/{sd_tot}={sd_men/max(sd_tot,1):.4f}")

# prefix-weighted estimate to the 304-stock frame (distinct weights 173/62/49/20)
frame_w = {"603": 173, "605": 62, "001": 49, "003": 20}
for name, pred in (("avail_sw_row", lambda x: bool(x["sw"])),
                   ("pit_by_first_signal",
                    lambda x: any((s.get("VARYDATE") or "9999") <= x["sdates"][0]
                                  for s in x["sw"]))):
    est = 0.0; okflag = True
    for p, w in frame_w.items():
        rows = [x for x in done if x["prefix"] == p]
        if not rows:
            okflag = False; break
        est += w * (sum(1 for x in rows if pred(x)) / len(rows))
    print(f"FRAME_EST {name} est_stocks_of_304={est:.1f} share={est/304:.4f} "
          f"complete={okflag} (pilot estimate only, not a fill)")

swall = [s for x in done for s in x["sw"]]
firsts = sorted(x["sw"][0]["VARYDATE"] for x in done if x["sw"])
print(f"SW_ROWS total={len(swall)} covered_stocks={sum(bool(x['sw']) for x in done)} "
      f"multi_row_stocks={sum(len(x['sw'])>1 for x in done)} "
      f"varydate_min={min((s['VARYDATE'] for s in swall), default='NONE')} "
      f"varydate_max={max((s['VARYDATE'] for s in swall), default='NONE')}")
print(f"SW_FIRST_VARYDATE median={firsts[len(firsts)//2] if firsts else 'NONE'} "
      f"le_2021-07-30={sum(d<='2021-07-30' for d in firsts)}/{len(firsts)} "
      f"le_2024-03-14_signalwindow_start={sum(d<='2024-03-14' for d in firsts)}/{len(firsts)}")
menlei = sorted(set(x["sw"][-1].get("F004V") for x in done if x["sw"]))
print(f"MENLEI_LAST distinct={len(menlei)} values={menlei}")
no_sw = [x["code"] for x in done if not x["sw"]]
print(f"NO_SW_ROW codes={','.join(no_sw) if no_sw else 'NONE'}")
per = elapsed / max(len(results), 1)
for label, n in (("four_prefix_frame_304", 304), ("all_unmapped_cand_375", 375),
                 ("all_cand_630", 630)):
    print(f"COST_EST {label} n={n} minutes_at_measured={n*per/60:.1f} "
          f"minutes_interval_floor={n*INTERVAL/60:.1f}")
print("JSON " + json.dumps({
    "sample_n": len(sample), "fetched_ok": len(done), "stopped_http": stopped,
    "avail_sw": sum(bool(x["sw"]) for x in done),
    "sample_cand_sd": tot_sd_sample,
    "pit_sd": sum(x.get("pit_sd", 0) for x in done),
    "repo452_sample_overlap": (len(repo_overlap) if repo_overlap is not None else None),
    "no_sw_codes": no_sw}, ensure_ascii=False))
print("TRIALS pilot_configs=1 backtest_configs=0 params_searched=0; sample only, "
      "no full fill, no imputation; coverage gate for industry conclusions >=90% "
      "strict PIT on candidate stock-days (1550), pilot does not by itself pass it")
