#!/usr/bin/env python3
"""HELPER_TODO 1560: full industry-mapping completion for 375 unmapped candidates.
Method identical to 1555 pilot: candidate definition 1534/1535/1550, Sina-48
snapshot gap (helper-45, excl. xingu, static non-PIT), cninfo p_stock2110
per stock, SW row = F002V == Shenwan standard, 0.5s interval, STOP on
403/429 no bypass/retry. Strict PIT assignment = latest SW row with
VARYDATE <= signal date (VARYDATE announcement-vs-effective UNVERIFIED).
Incremental: fetch_log_1560.csv + sw_rows_1560.csv appended per stock;
rerun skips codes already in fetch_log (resume). No backtest, no params,
no imputation: stocks with no SW row listed, left blank.
Acceptance: strict-PIT coverage >=90% on unmapped candidate stock-days
(3101 caliber); also report all-candidate 4928 caliber two ways.
Trials: 1 completion config, 0 backtest, 0 params searched.
"""
import base64, csv, hashlib, json, math, os, subprocess, sys, time
import urllib.parse, urllib.request, urllib.error
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
IND_CSV = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv")
INTERVAL = 0.5
LOG = os.path.join(HERE, "fetch_log_1560.csv")
ROWS = os.path.join(HERE, "sw_rows_1560.csv")
MAP = os.path.join(HERE, "sw_map_1560.csv")

df = pd.read_csv(F, usecols=["date", "symbol", "open", "high", "low", "close",
                             "volume", "isST", "turnover"])
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d: i for i, d in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
def mat(col):
    m = np.full((T, N), np.nan)
    m[df.date.map(di).values, df[col].values if False else df.symbol.map(si).values] = df[col].values
    return m
H, C, V, TURN, ISST = mat("high"), mat("close"), mat("volume"), mat("turnover"), mat("isST")
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)}", flush=True)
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
print(f"SIGNAL window {sig_days[0]}..{sig_days[-1]} ({len(sig_days)} days)", flush=True)
print(f"INPUT industry_csv sha256[:16]="
      f"{hashlib.sha256(open(IND_CSV,'rb').read()).hexdigest()[:16]}", flush=True)
mem_all = pd.read_csv(IND_CSV, dtype=str)
mem = mem_all[mem_all.sector_name != "次新股"]
mapped_codes = set(mem.code)
codes = np.array([s[-6:] for s in syms])
unm = np.array([c not in mapped_codes for c in codes])
cand_any = sub.any(0); cand_unm = cand_any & unm
print(f"CHECK cand_sd={int(sub.sum())} unmapped_sd={int(sub[:,unm].sum())} "
      f"cand_distinct={int(cand_any.sum())} unmapped_distinct={int(cand_unm.sum())} "
      f"[1550/1555: 4928/3101/630/375]", flush=True)
targets = []  # (code, [signal dates]) sorted asc
for j in range(N):
    if cand_unm[j]:
        targets.append((codes[j], [sig_days[t] for t in range(len(sig_days)) if sub[t, j]]))
targets.sort()
print(f"TARGETS unmapped_cand={len(targets)} sd={sum(len(s) for _,s in targets)}", flush=True)
from collections import Counter
print(f"TARGET_PREFIX {dict(sorted(Counter(c[:3] for c,_ in targets).items()))}", flush=True)

# resume state
done_log = {}
if os.path.exists(LOG):
    for r in csv.DictReader(open(LOG)):
        done_log[r["code"]] = r
print(f"RESUME already_logged={len(done_log)}", flush=True)

def enckey():
    key = b"1234567887654321"
    p = subprocess.run(["openssl", "enc", "-aes-128-cbc", "-K", key.hex(), "-iv", key.hex()],
                       input=str(int(time.time())).encode(), capture_output=True)
    return base64.b64encode(p.stdout).decode()

log_new = not os.path.exists(LOG); rows_new = not os.path.exists(ROWS)
lf = open(LOG, "a", newline=""); lw = csv.writer(lf)
if log_new: lw.writerow(["code", "http", "records", "sw_rows", "bytes", "err"])
rf = open(ROWS, "a", newline=""); rw = csv.writer(rf)
if rows_new: rw.writerow(["code", "VARYDATE", "F004V_menlei", "F005V", "F006V", "F007V"])
lf.flush(); rf.flush()

stopped = None; fetched = 0; total_bytes = 0; errs = []
t0 = time.time()
todo = [(c, s) for c, s in targets
        if done_log.get(c, {}).get("http") != "200"]  # ERR codes refetched once per rerun
print(f"TODO fetch={len(todo)}", flush=True)
for i, (c, sdates) in enumerate(todo):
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
        print(f"STOP http={e.code} code={c} fetched_this_run={fetched} "
              f"logged_total={len(done_log)+fetched} (403/429 rule: stop, no bypass/retry)", flush=True)
        stopped = e.code; break
    except Exception as e:
        print(f"ERR code={c} {type(e).__name__}:{e}", flush=True)
        errs.append(c)
        lw.writerow([c, "ERR", "", "", "", f"{type(e).__name__}:{e}"]); lf.flush()
        fetched += 1
        if i + 1 < len(todo): time.sleep(INTERVAL)
        continue
    total_bytes += len(body)
    try:
        recs = json.loads(body).get("records") or []
    except Exception:
        recs = []
    swrows = sorted([x for x in recs if x.get("F002V") == "申银万国行业分类标准"],
                    key=lambda x: x.get("VARYDATE") or "")
    for x in swrows:
        rw.writerow([c, x.get("VARYDATE") or "", x.get("F004V") or "",
                     x.get("F005V") or "", x.get("F006V") or "", x.get("F007V") or ""])
    lw.writerow([c, status, len(recs), len(swrows), len(body), ""])
    rf.flush(); lf.flush()
    fetched += 1
    if fetched % 50 == 0 or fetched == len(todo):
        print(f"PROGRESS fetched_this_run={fetched}/{len(todo)} code={c} "
              f"elapsed_s={time.time()-t0:.1f}", flush=True)
    if i + 1 < len(todo):
        time.sleep(INTERVAL)
lf.close(); rf.close()
elapsed = time.time() - t0
print(f"FETCH this_run={fetched} stopped_http={stopped} errs={len(errs)} "
      f"elapsed_s={elapsed:.2f} per_stock_s={elapsed/max(fetched,1):.3f} bytes={total_bytes}", flush=True)

# --- acceptance from on-disk csvs (all runs combined) ---
log = {r["code"]: r for r in csv.DictReader(open(LOG))}
rows_by = {}
if os.path.exists(ROWS):
    for r in csv.DictReader(open(ROWS)):
        rows_by.setdefault(r["code"], []).append(r)
for c in rows_by:
    rows_by[c].sort(key=lambda r: r["VARYDATE"])
ok_codes = [c for c, _ in targets if log.get(c, {}).get("http") == "200"]
err_codes = [c for c, _ in targets if log.get(c, {}).get("http") == "ERR"]
missing = [c for c, _ in targets if c not in log]
with_sw = [c for c in ok_codes if rows_by.get(c)]
no_sw = [c for c in ok_codes if not rows_by.get(c)]
print(f"COVER_STOCKS targets={len(targets)} http200={len(ok_codes)} err={len(err_codes)} "
      f"not_fetched={len(missing)} with_sw_row={len(with_sw)} no_sw_row={len(no_sw)}", flush=True)
print(f"NO_SW_ROW codes={','.join(no_sw) if no_sw else 'NONE'}", flush=True)
print(f"ERR_CODES codes={','.join(err_codes) if err_codes else 'NONE'}", flush=True)
print(f"NOT_FETCHED codes={','.join(missing) if missing else 'NONE'}", flush=True)

# PIT assignment per unmapped candidate stock-day -> sw_map_1560.csv
pit_sd = menlei_sd = 0; tot_sd = 0
with open(MAP, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["code", "signal_date", "pit_varydate", "pit_menlei_F004V", "pit_F005V"])
    for c, sdates in targets:
        srows = rows_by.get(c, [])
        for d in sdates:
            tot_sd += 1
            elig_rows = [r for r in srows if r["VARYDATE"] and r["VARYDATE"] <= d]
            if elig_rows:
                r = elig_rows[-1]; pit_sd += 1
                if r["F004V_menlei"]: menlei_sd += 1
                w.writerow([c, d, r["VARYDATE"], r["F004V_menlei"], r["F005V"]])
            else:
                w.writerow([c, d, "", "", ""])
all_sd = int(sub.sum()); mapped_sd = all_sd - tot_sd
print(f"PIT_UNMAPPED_SD strict={pit_sd}/{tot_sd}={pit_sd/max(tot_sd,1):.4f} "
      f"with_menlei={menlei_sd}/{tot_sd}={menlei_sd/max(tot_sd,1):.4f} gate90={'PASS' if tot_sd and pit_sd/tot_sd>=0.9 else 'FAIL'}", flush=True)
print(f"PIT_ALL_SD sw_pit_only={pit_sd}/{all_sd}={pit_sd/all_sd:.4f} "
      f"combined_sina_mapped_plus_sw_pit={mapped_sd+pit_sd}/{all_sd}={(mapped_sd+pit_sd)/all_sd:.4f} "
      f"(sina_mapped_sd={mapped_sd} static non-PIT)", flush=True)
# per-prefix
for p in sorted(set(c[:3] for c, _ in targets)):
    sub_t = [(c, s) for c, s in targets if c[:3] == p]
    sd = sum(len(s) for _, s in sub_t)
    psd = sum(1 for c, s in sub_t for d in s
              if any(r["VARYDATE"] and r["VARYDATE"] <= d for r in rows_by.get(c, [])))
    ws = sum(1 for c, _ in sub_t if rows_by.get(c))
    print(f"PREFIX {p} stocks={len(sub_t)} with_sw={ws} sd={sd} pit_sd={psd}/{sd}={psd/max(sd,1):.4f}", flush=True)
allrows = [r for c in ok_codes for r in rows_by.get(c, [])]
firsts = sorted(rows_by[c][0]["VARYDATE"] for c in with_sw if rows_by[c][0]["VARYDATE"])
print(f"SW_ROWS total={len(allrows)} covered={len(with_sw)} multi={sum(len(rows_by[c])>1 for c in with_sw)} "
      f"varydate_min={min((r['VARYDATE'] for r in allrows), default='NONE')} "
      f"varydate_max={max((r['VARYDATE'] for r in allrows), default='NONE')}", flush=True)
print(f"SW_FIRST median={firsts[len(firsts)//2] if firsts else 'NONE'} "
      f"le_2024-03-14={sum(d<='2024-03-14' for d in firsts)}/{len(firsts)}", flush=True)
menlei = sorted(set(rows_by[c][-1]["F004V_menlei"] for c in with_sw if rows_by[c][-1]["F004V_menlei"]))
print(f"MENLEI_LAST distinct={len(menlei)} values={menlei}", flush=True)
# stocks whose first SW row is after some signal days (partial PIT)
partial = []
for c, sdates in targets:
    srows = rows_by.get(c, [])
    if srows:
        miss = sum(1 for d in sdates if not any(r["VARYDATE"] and r["VARYDATE"] <= d for r in srows))
        if miss: partial.append(f"{c}:{miss}/{len(sdates)}")
print(f"PARTIAL_PIT stocks={len(partial)} detail={','.join(partial) if partial else 'NONE'}", flush=True)
print("JSON " + json.dumps({
    "targets": len(targets), "http200": len(ok_codes), "err": len(err_codes),
    "not_fetched": len(missing), "with_sw": len(with_sw), "no_sw": no_sw,
    "unmapped_sd": tot_sd, "pit_sd": pit_sd, "menlei_sd": menlei_sd,
    "pit_share_unmapped": round(pit_sd/max(tot_sd,1), 4),
    "all_sd": all_sd, "combined_share_all": round((mapped_sd+pit_sd)/all_sd, 4),
    "stopped_http": stopped}, ensure_ascii=False), flush=True)
print("TRIALS completion_configs=1 backtest_configs=0 params_searched=0; "
      "VARYDATE semantics UNVERIFIED; no imputation for no-SW stocks", flush=True)
