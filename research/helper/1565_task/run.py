#!/usr/bin/env python3
"""HELPER_TODO 1565: fetch cninfo SW rows for the 255 Sina-mapped candidates,
unify all 630 candidates under Shenwan PIT (F004V = SW L1, latest row with
VARYDATE <= signal date; VARYDATE announcement-vs-effective UNVERIFIED, as
447/452/1555/1560), then rerun 1535 leave-one-industry-out diagnostic only.
No filter adopted, no new params, no peak picking.
Candidate/engine verbatim 1534/1535/1550/1560: main board, price>=3, PIT isST
excluded, no |daily ret|>25% in 60d, >=60 traded days in panel, finite 20d
mean turnover; candidate = r20 top40% & amt20 lowest20% & drawdown-from-60d-
high deepest20%; 8 slots EW, T close signal, T+1 close buy (lag1), hold 10d
close sell, defer limit-down/suspended, market gate entry-day EW > 20d MA.
Exclusion is candidate-stock-day level using that day's PIT industry
(time-varying); eligibility/percentiles/gate unchanged.
Fetch: cninfo p_stock2110 as 1560, 0.5s interval serial, STOP on 403/429
(no bypass/retry storm); incremental fetch_log_1565.csv + sw_rows_1565.csv,
rerun skips http=200. 375 unmapped rows reused from 1560 local csv; if that
file is absent those codes are added to the fetch list instead.
Trials: 1 baseline + K present SW-L1 industries + (unmapped stratum if any)
configs x 3 costs x 30 seeds, all reported; base rule from ~15,000 prior sets.
Data: local 3y daily 2023-12-12..2026-12-11 unadjusted; isST missing last
3 days -> ineligible at entry (as 1534/1535).
"""
import base64, csv, hashlib, json, os, subprocess, time
import urllib.parse, urllib.request, urllib.error
import numpy as np, pandas as pd
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
IND_CSV = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv")
ROWS1560 = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv")
INTERVAL = 0.5
LOG = os.path.join(HERE, "fetch_log_1565.csv")
ROWS = os.path.join(HERE, "sw_rows_1565.csv")

df = pd.read_csv(F, usecols=["date", "symbol", "open", "high", "low", "close",
                             "volume", "isST", "turnover"])
print(f"COLUMNS {list(df.columns)} industry_column_present="
      f"{any(c in df.columns for c in ('industry','sector','sw'))}", flush=True)
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d: i for i, d in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
def mat(col):
    m = np.full((T, N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
O, H, L, C, V, TURN, ISST = (mat("open"), mat("high"), mat("low"), mat("close"),
                             mat("volume"), mat("turnover"), mat("isST"))
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)}", flush=True)
main = np.array([s[2:5] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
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
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0) & (ISST == 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0.0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

print(f"INPUT industry_csv sha256[:16]="
      f"{hashlib.sha256(open(IND_CSV,'rb').read()).hexdigest()[:16]}", flush=True)
mem_all = pd.read_csv(IND_CSV, dtype=str)
mem = mem_all[mem_all.sector_name != "次新股"]
mapped_codes = set(mem.code)
codes = np.array([s[-6:] for s in syms])
is_mapped = np.array([c in mapped_codes for c in codes])
S, E = 61, T - 1
sub = base_mask[S-1:E-1]; sig_days = days[S-1:E-1]
cand_any = sub.any(0)
print(f"SIGNAL window {sig_days[0]}..{sig_days[-1]} ({len(sig_days)} days)", flush=True)
print(f"CHECK cand_sd={int(sub.sum())} mapped_sd={int(sub[:,is_mapped].sum())} "
      f"unmapped_sd={int(sub[:,~is_mapped].sum())} cand_distinct={int(cand_any.sum())} "
      f"mapped_distinct={int((cand_any&is_mapped).sum())} "
      f"unmapped_distinct={int((cand_any&~is_mapped).sum())} "
      f"[1550/1560: 4928/1827/3101/630/255/375]", flush=True)
targets_mapped = sorted(codes[j] for j in range(N) if cand_any[j] and is_mapped[j])
targets_unm = sorted(codes[j] for j in range(N) if cand_any[j] and not is_mapped[j])
print(f"TARGETS mapped_to_fetch={len(targets_mapped)} "
      f"prefix={dict(sorted(Counter(c[:3] for c in targets_mapped).items()))}", flush=True)

# --- rows already have: 1560 (375 unmapped) + this run's incremental csv ---
rows_by = {}
def load_rows(path, source):
    n = 0
    if os.path.exists(path):
        for r in csv.DictReader(open(path)):
            rows_by.setdefault(r["code"], []).append(
                (r["VARYDATE"], r["F004V_menlei"], r["F005V"]))
            n += 1
    print(f"ROWS_LOAD {source} path_exists={os.path.exists(path)} rows={n}", flush=True)
    return n
n1560 = load_rows(ROWS1560, "1560_unmapped375")
have1560 = set(rows_by)
fetch_targets = list(targets_mapped)
if n1560 == 0:
    fetch_targets += [c for c in targets_unm if c not in have1560]
    print(f"ROWS1560 absent: fetch list extended to {len(fetch_targets)}", flush=True)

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
todo = [c for c in fetch_targets if done_log.get(c, {}).get("http") != "200"]
print(f"TODO fetch={len(todo)}", flush=True)
for i, c in enumerate(todo):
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
              f"(403/429 rule: stop, no bypass/retry)", flush=True)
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
      f"elapsed_s={elapsed:.2f} per_stock_s={elapsed/max(fetched,1):.3f} bytes={total_bytes}",
      flush=True)

load_rows(ROWS, "1565_mapped255")
for c in rows_by:
    # dedup exact rows (1560/1565 overlap only if refetched), sort by date
    rows_by[c] = sorted(set(rows_by[c]))
log = {r["code"]: r for r in csv.DictReader(open(LOG))} if os.path.exists(LOG) else {}
ok_mapped = [c for c in targets_mapped if log.get(c, {}).get("http") == "200"]
err_mapped = [c for c in targets_mapped if log.get(c, {}).get("http") == "ERR"]
missing_mapped = [c for c in targets_mapped if c not in log]
with_sw_mapped = [c for c in ok_mapped if rows_by.get(c)]
no_sw_mapped = [c for c in ok_mapped if not rows_by.get(c)]
print(f"COVER_MAPPED targets={len(targets_mapped)} http200={len(ok_mapped)} "
      f"err={len(err_mapped)} not_fetched={len(missing_mapped)} "
      f"with_sw_row={len(with_sw_mapped)} no_sw_row={len(no_sw_mapped)}", flush=True)
print(f"NO_SW_ROW_MAPPED codes={','.join(no_sw_mapped) if no_sw_mapped else 'NONE'}", flush=True)
print(f"ERR_MAPPED codes={','.join(err_mapped) if err_mapped else 'NONE'}", flush=True)
print(f"NOT_FETCHED_MAPPED codes={','.join(missing_mapped) if missing_mapped else 'NONE'}",
      flush=True)
all_cand = sorted(targets_mapped + targets_unm)
with_sw_all = [c for c in all_cand if rows_by.get(c)]
print(f"COVER_ALL630 with_sw_row={len(with_sw_all)}/{len(all_cand)} "
      f"sw_rows_total={sum(len(rows_by.get(c,[])) for c in all_cand)} "
      f"multi_row={sum(len(rows_by.get(c,[]))>1 for c in all_cand)}", flush=True)

# --- unified SW PIT industry matrix (signal-day assignment, all panel days) ---
# ind_pit[t,j] = index into industries or -1; only candidate stocks assigned.
pit_name = {}  # (t,j) -> F004V for candidate stock-days
for j in range(N):
    if not cand_any[j]:
        continue
    srows = [(d, f4) for d, f4, f5 in rows_by.get(codes[j], []) if d]
    for tt in range(len(sig_days)):
        if sub[tt, j]:
            elig_rows = [f4 for d, f4 in srows if d <= sig_days[tt]]
            pit_name[(tt, j)] = elig_rows[-1] if elig_rows else ""
industries = sorted(set(v for v in pit_name.values() if v))
ind_i = {s: k for k, s in enumerate(industries)}
ind_pit = np.full((T, N), -2, dtype=int)  # -2 not candidate-day, -1 no PIT industry
for (tt, j), v in pit_name.items():
    ind_pit[S-1+tt, j] = ind_i[v] if v else -1
tot_sd = int(sub.sum())
pit_sd = sum(1 for v in pit_name.values() if v)
print(f"PIT_ALL_SD strict={pit_sd}/{tot_sd}={pit_sd/tot_sd:.4f} "
      f"no_pit_sd={tot_sd-pit_sd} industries_present={len(industries)} {industries}",
      flush=True)
comp = {s: int(((ind_pit[S-1:E-1] == k) & sub).sum()) for k, s in enumerate(industries)}
comp["UNMAPPED_SW"] = int(((ind_pit[S-1:E-1] == -1) & sub).sum())
for s in sorted(comp, key=lambda s: -comp[s]):
    print(f"COMP {s} cand_sd={comp[s]} share={comp[s]/tot_sd:.4f}", flush=True)

COSTS = np.array([0.0025, 0.005, 0.01]); Hd = 10
print(f"ENTRY window {days[S]}..{days[E]} ({E-S+1} days) gate_open_days={int(above[S:E].sum())}/{E-S}",
      flush=True)
elig_cnt = elig[S-1:E].sum(1)
print(f"FUNNEL elig/day median={np.median(elig_cnt):.0f} mean={elig_cnt.mean():.1f}", flush=True)
cand_days = sub.sum(1)
print(f"FUNNEL baseline cand_stockdays={tot_sd} cand/day median={np.median(cand_days):.1f} "
      f"mean={cand_days.mean():.2f} zero_days={int((cand_days==0).sum())}/{len(cand_days)}",
      flush=True)

def run(mask_, nsim=30, seed0=0):
    cands = [None] * T
    for t in range(S, E):
        if not above[t]:
            continue
        idx = np.where(mask_[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx):
            cands[t] = idx
    nc = len(COSTS); curves = np.zeros((nsim, E-S+1, nc)); ntr = np.zeros(nsim)
    for k in range(nsim):
        rng = np.random.default_rng(seed0 + k)
        cap = np.full((8, nc), 1.0/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8; ntl = 0
        for t in range(S, E+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == E):
                    r = P[t, i] / P[ent[j], i] - 1; cap[j] *= (1 + r - COSTS); hold[j] = -1; ntl += 1
            if t < E and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = {h for h in hold if h >= 0}
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
            eq = cap.sum(0).copy()
            for j in range(8):
                if hold[j] >= 0:
                    eq += cap[j] * (P[t, hold[j]] / P[ent[j], hold[j]] - 1)
            curves[k, t-S] = eq
        ntr[k] = ntl
    return curves, ntr

def summ(curves):
    fin = curves[:, -1, :]; out = {}
    for ci, c in enumerate(COSTS):
        v = fin[:, ci]
        out[str(c)] = dict(med=round(float(np.median(v)), 4),
                           p10=round(float(np.percentile(v, 10)), 4),
                           p90=round(float(np.percentile(v, 90)), 4))
    med_curve = np.median(curves[:, :, 1], axis=0)
    mdds = [(curves[k, :, 1] / np.maximum.accumulate(curves[k, :, 1]) - 1).min()
            for k in range(curves.shape[0])]
    out["mdd_seedmed_05"] = round(float(np.median(mdds)), 4)
    def ratio(d0, d1):
        i0 = max(i for i, d in enumerate(days) if d <= d0) - S
        i1 = max(i for i, d in enumerate(days) if d <= d1) - S
        base = np.ones(curves.shape[0]) if i0 < 0 else curves[:, i0, 1]
        return round(float(np.median(curves[:, i1, 1] / base)), 4)
    out["seg_2024_2025_05"] = round(float(np.median(
        curves[:, max(i for i, d in enumerate(days) if d <= "2025-12-31") - S, 1])), 4)
    out["seg_2026_05"] = ratio("2025-12-31", days[E])
    out["year_2024_partial_05"] = round(float(np.median(
        curves[:, max(i for i, d in enumerate(days) if d <= "2024-12-31") - S, 1])), 4)
    out["year_05"] = {str(y): ratio(f"{y-1}-12-31", f"{y}-12-31") for y in (2025, 2026)}
    wk = pd.Series(med_curve, index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    ew = pd.Series(lvl[S:E+1], index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    d = (wk.pct_change() - ew.pct_change()).dropna()
    out["weekly_t_vs_ew"] = round(float(d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))), 3) \
        if len(d) > 2 and d.std(ddof=1) > 0 else None
    out["weeks"] = int(len(d)); out["wk_excess_mean"] = round(float(d.mean()), 5)
    return out

ew_fin = float(lvl[E] / lvl[S-1]); ew_curve = lvl[S:E+1] / lvl[S-1]
ew_mdd = float((ew_curve / np.maximum.accumulate(ew_curve) - 1).min())
print(f"CONTROL equal_weight fin={ew_fin:.4f} mdd={ew_mdd:.4f} window {days[S]}..{days[E]} (gross)",
      flush=True)

curves_b, ntr_b = run(base_mask); sb = summ(curves_b); fin_b = curves_b[:, -1, 1]
print(f"\nBASELINE ntr_med={np.median(ntr_b):.0f} ({int(ntr_b.min())}-{int(ntr_b.max())}) "
      f"fin_med 0.25/0.5/1% = {sb['0.0025']['med']}/{sb['0.005']['med']}/{sb['0.01']['med']} "
      f"p10_05={sb['0.005']['p10']} p90_05={sb['0.005']['p90']} "
      f"p10_025={sb['0.0025']['p10']} p90_025={sb['0.0025']['p90']} "
      f"p10_1={sb['0.01']['p10']} p90_1={sb['0.01']['p90']} mdd05={sb['mdd_seedmed_05']} "
      f"seg24-25={sb['seg_2024_2025_05']} seg26={sb['seg_2026_05']} "
      f"y2024p={sb['year_2024_partial_05']} y2025={sb['year_05']['2025']} y2026={sb['year_05']['2026']} "
      f"wk_t={sb['weekly_t_vs_ew']} weeks={sb['weeks']} wk_excess={sb['wk_excess_mean']} "
      f"(1535 baseline replication: 2.4993/2.2559/1.837)", flush=True)

results = {}
for k, sname in enumerate(industries):
    mask_ = base_mask & (ind_pit != k)
    curves, ntr = run(mask_); s = summ(curves); fin = curves[:, -1, 1]
    distinct = len(set(codes[j] for (tt, j), v in pit_name.items() if v == sname))
    s.update(cand_stockdays=comp[sname], cand_share=round(comp[sname]/tot_sd, 4),
             cand_distinct_pit=distinct, ntr_med=float(np.median(ntr)),
             delta_med_05=round(s["0.005"]["med"] - sb["0.005"]["med"], 4),
             paired_diff_med_05=round(float(np.median(fin - fin_b)), 4),
             paired_ratio_med_05=round(float(np.median(fin / fin_b)), 4),
             pct_seeds_above_base=round(float((fin > fin_b).mean()), 4))
    results[sname] = s
    print(f"EXCL {sname}: cand={comp[sname]} ({s['cand_share']:.4f}) distinct={distinct} "
          f"ntr_med={s['ntr_med']:.0f} fin_med {s['0.0025']['med']}/{s['0.005']['med']}/{s['0.01']['med']} "
          f"delta05={s['delta_med_05']:+.4f} paired_diff={s['paired_diff_med_05']:+.4f} "
          f"ratio={s['paired_ratio_med_05']:.4f} above={s['pct_seeds_above_base']:.3f} "
          f"mdd05={s['mdd_seedmed_05']} seg24-25={s['seg_2024_2025_05']} seg26={s['seg_2026_05']} "
          f"wk_t={s['weekly_t_vs_ew']}", flush=True)

su = None
if comp["UNMAPPED_SW"] > 0:
    mask_u = base_mask & (ind_pit != -1)
    curves_u, ntr_u = run(mask_u); su = summ(curves_u); fin_u = curves_u[:, -1, 1]
    su.update(cand_stockdays=comp["UNMAPPED_SW"],
              cand_share=round(comp["UNMAPPED_SW"]/tot_sd, 4),
              ntr_med=float(np.median(ntr_u)),
              delta_med_05=round(su["0.005"]["med"] - sb["0.005"]["med"], 4),
              paired_diff_med_05=round(float(np.median(fin_u - fin_b)), 4),
              paired_ratio_med_05=round(float(np.median(fin_u / fin_b)), 4),
              pct_seeds_above_base=round(float((fin_u > fin_b).mean()), 4))
    print(f"EXCL UNMAPPED_SW(stratum,not industry): cand={comp['UNMAPPED_SW']} "
          f"({su['cand_share']:.4f}) ntr_med={su['ntr_med']:.0f} "
          f"fin_med {su['0.0025']['med']}/{su['0.005']['med']}/{su['0.01']['med']} "
          f"delta05={su['delta_med_05']:+.4f} paired_diff={su['paired_diff_med_05']:+.4f} "
          f"above={su['pct_seeds_above_base']:.3f} mdd05={su['mdd_seedmed_05']} "
          f"seg24-25={su['seg_2024_2025_05']} seg26={su['seg_2026_05']} wk_t={su['weekly_t_vs_ew']}",
          flush=True)
else:
    print("EXCL UNMAPPED_SW none: no candidate stock-day without PIT industry", flush=True)

curves_r, ntr_r = run(elig.copy()); sr = summ(curves_r)
print(f"CONTROL random_elig_H10_gate ntr_med={np.median(ntr_r):.0f} fin_med "
      f"{sr['0.0025']['med']}/{sr['0.005']['med']}/{sr['0.01']['med']} "
      f"p10_05={sr['0.005']['p10']} p90_05={sr['0.005']['p90']} mdd05={sr['mdd_seedmed_05']} "
      f"wk_t={sr['weekly_t_vs_ew']}", flush=True)

deltas = np.array([results[s]["delta_med_05"] for s in industries])
shares = np.array([results[s]["cand_share"] for s in industries])
order = np.argsort(-deltas)
print(f"\nSUMMARY industries_present={len(industries)} delta05 median={np.median(deltas):+.4f} "
      f"mean={deltas.mean():+.4f} min={deltas.min():+.4f} ({industries[int(np.argmin(deltas))]}) "
      f"max={deltas.max():+.4f} ({industries[int(np.argmax(deltas))]}) "
      f"excl_raises_fin={int((deltas>0).sum())} excl_lowers_fin={int((deltas<0).sum())} "
      f"zero={int((deltas==0).sum())} |delta|<=0.05: {int((np.abs(deltas)<=0.05).sum())} "
      f"|delta|>0.2: {int((np.abs(deltas)>0.2).sum())}", flush=True)
print(f"SUMMARY corr(cand_share,delta05)={np.corrcoef(shares,deltas)[0,1]:.4f} "
      f"corr(cand_share,|delta05|)={np.corrcoef(shares,np.abs(deltas))[0,1]:.4f}", flush=True)
print("TOP5 excl-raises-most: " + "; ".join(
    f"{industries[i]} delta={deltas[i]:+.4f} cand_share={shares[i]:.4f} "
    f"fin05={results[industries[i]]['0.005']['med']} wk_t={results[industries[i]]['weekly_t_vs_ew']}"
    for i in order[:5]), flush=True)
print("BOTTOM5 excl-lowers-most: " + "; ".join(
    f"{industries[i]} delta={deltas[i]:+.4f} cand_share={shares[i]:.4f} "
    f"fin05={results[industries[i]]['0.005']['med']} wk_t={results[industries[i]]['weekly_t_vs_ew']}"
    for i in order[-5:][::-1]), flush=True)
fin05 = np.array([results[s]["0.005"]["med"] for s in industries])
print(f"SUMMARY excl fin05 range {fin05.min():.4f}..{fin05.max():.4f} vs baseline {sb['0.005']['med']} "
      f"vs EW {ew_fin:.4f}; all_above_EW={bool((fin05>ew_fin).all())} "
      f"mdd05 range {min(results[s]['mdd_seedmed_05'] for s in industries)}.."
      f"{max(results[s]['mdd_seedmed_05'] for s in industries)} "
      f"seg26 range {min(results[s]['seg_2026_05'] for s in industries)}.."
      f"{max(results[s]['seg_2026_05'] for s in industries)} "
      f"wk_t range {min(results[s]['weekly_t_vs_ew'] for s in industries)}.."
      f"{max(results[s]['weekly_t_vs_ew'] for s in industries)} baseline_wk_t={sb['weekly_t_vs_ew']}",
      flush=True)
n_configs = 1 + len(industries) + (1 if su else 0)
print("\nJSON " + json.dumps({
    "mapped_targets": len(targets_mapped), "mapped_http200": len(ok_mapped),
    "mapped_with_sw": len(with_sw_mapped), "no_sw_mapped": no_sw_mapped,
    "stopped_http": stopped, "all630_with_sw": len(with_sw_all),
    "pit_sd": pit_sd, "tot_sd": tot_sd, "industries": industries, "comp": comp,
    "ew_fin": round(ew_fin, 4), "ew_mdd": round(ew_mdd, 4),
    "baseline": sb, "baseline_ntr_med": float(np.median(ntr_b)),
    "random_H10": sr, "unmapped_sw_excl": su, "excl": results},
    ensure_ascii=False), flush=True)
print(f"TRIALS configs={n_configs} (baseline+{len(industries)} SW-L1 present"
      f"{'+unmapped stratum' if su else ''}) x 3 costs x 30 seeds; all reported, "
      f"diagnostic only, no industry filter adopted; VARYDATE semantics UNVERIFIED", flush=True)
