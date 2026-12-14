#!/usr/bin/env python3
"""HELPER_TODO 2644: Shenwan batch7 second retry round, one serial round.
Retry list = 2639 results.json retry.fail_codes (12, all
RemoteDisconnected). Interface identical to 2634/2629:
webapi.cninfo.com.cn/api/stock/p_stock2110, SW row F002V==Shenwan
standard, sdate=2009-12-27 edate=2026-12-14. Serial INTERVAL=1.0s,
timeout=15s, one attempt per code this round, STOP immediately on
403/429 (no bypass/retry storm). Resume fetch_cache.json.
Batch7 baseline (2639 merged): attempted146 http200=134 with_sw=116
empty=11 other=7 active_in146=135 active_http200=123 active_with=116.
Round1 (2639): attempted39 http200=27 with_sw=24. Marginal rescue judged vs round1.
Merged coverage calibers as 2634/2629. Attempt closure already True
(2634, arithmetic untouched=0); data closure judged from known gaps:
this-batch still-fail + merged empty/other (UNMAPPED) + batch6 still
fail 38 (2629); other batches still-fail total and done600 coverage
unverified. Data only, formal_pass=0.
"""
import base64, csv, json, math, os, subprocess, time
import urllib.parse, urllib.request, urllib.error
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "fetch_cache.json")
INTERVAL = 1.0; TIMEOUT = 15
RETRY = ['000025', '000685', '000712', '001287', '002486', '002578', '002723', '002826', '002859', '600500', '603189', '603933']
assert len(RETRY) == 12 and len(set(RETRY)) == 12
BASE = dict(attempted=146, http200=134, with_sw=116, empty=11, other=7,
            active_in146=135, active_http200=123, active_with=116)
ROUND1 = dict(attempted=39, http200=27, with_sw=24)
def enckey():
    key = b"1234567887654321"
    p = subprocess.run(["openssl", "enc", "-aes-128-cbc", "-K", key.hex(), "-iv", key.hex()],
                       input=str(int(time.time())).encode(), capture_output=True)
    return base64.b64encode(p.stdout).decode()
def wilson(k, n):
    if n == 0: return [None, None]
    p = k/n; d = 1+1.96**2/n; c = (p+1.96**2/(2*n))/d
    h = 1.96*math.sqrt(p*(1-p)/n+1.96**2/(4*n*n))/d
    return [round(max(0, c-h), 4), round(min(1, c+h), 4)]
def rate(k, n):
    return dict(k=k, n=n, rate=round(k/n, 4) if n else None, wilson95=wilson(k, n))
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
print(f"FRAME batch7_retry2=12 base_http200=134 base_with=116 active_in146=135 cached={len(cache)} interval={INTERVAL} timeout={TIMEOUT}", flush=True)
print(f"RETRY first5={RETRY[:5]} last5={RETRY[-5:]} prefix={dict(sorted(Counter(c[:3] for c in RETRY).items()))}", flush=True)
todo = [c for c in RETRY if c not in cache]
print(f"TODO fetch={len(todo)}", flush=True)
stopped = None; fetched = 0; t0 = time.time()
for i, c in enumerate(todo):
    url = "https://webapi.cninfo.com.cn/api/stock/p_stock2110?" + urllib.parse.urlencode(
        {"scode": c, "sdate": "2009-12-27", "edate": "2026-12-14"})
    req = urllib.request.Request(url, data=b"", headers={
        "Accept-Enckey": enckey(), "Referer": "https://webapi.cninfo.com.cn/",
        "Origin": "https://webapi.cninfo.com.cn", "User-Agent": "Mozilla/5.0",
        "X-Requested-With": "XMLHttpRequest"})
    ts = time.time()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read(); status = resp.status
    except urllib.error.HTTPError as e:
        lat = time.time()-ts
        print(f"HTTPERR http={e.code} code={c} lat_s={lat:.3f}", flush=True)
        cache[c] = dict(http=e.code, latency_s=round(lat, 3), err=f"HTTPError:{e.code}")
        json.dump(cache, open(CACHE, "w"), ensure_ascii=False); fetched += 1
        if e.code in (403, 429):
            stopped = e.code; print(f"STOP http={e.code} (403/429 rule)", flush=True); break
        if i+1 < len(todo): time.sleep(INTERVAL)
        continue
    except Exception as e:
        lat = time.time()-ts
        print(f"ERR code={c} {type(e).__name__}:{e} lat_s={lat:.3f}", flush=True)
        cache[c] = dict(http="ERR", latency_s=round(lat, 3), err=f"{type(e).__name__}:{e}")
        json.dump(cache, open(CACHE, "w"), ensure_ascii=False); fetched += 1
        if i+1 < len(todo): time.sleep(INTERVAL)
        continue
    lat = time.time()-ts
    try:
        payload = json.loads(body); recs = payload.get("records") or []
    except Exception as e:
        recs = []; print(f"PARSE_ERR code={c} {e} bytes={len(body)}", flush=True)
    sw = sorted([x for x in recs if x.get("F002V") == "\u7533\u94f6\u4e07\u56fd\u884c\u4e1a\u5206\u7c7b\u6807\u51c6"],
                key=lambda x: x.get("VARYDATE") or "")
    cache[c] = dict(http=status, latency_s=round(lat, 3), bytes=len(body), records=len(recs),
        standards=dict(Counter(x.get("F002V") or "" for x in recs)),
        sw_rows=[dict(VARYDATE=x.get("VARYDATE") or "", F004V=x.get("F004V") or "",
                      F005V=x.get("F005V") or "", F006V=x.get("F006V") or "",
                      F007V=x.get("F007V") or "") for x in sw])
    json.dump(cache, open(CACHE, "w"), ensure_ascii=False); fetched += 1
    if fetched % 20 == 0 or fetched == len(todo):
        print(f"PROGRESS {fetched}/{len(todo)} code={c} elapsed_s={time.time()-t0:.1f}", flush=True)
    if i+1 < len(todo): time.sleep(INTERVAL)
elapsed = time.time()-t0
print(f"FETCH this_run={fetched} stopped_http={stopped} elapsed_s={elapsed:.2f}", flush=True)
active = None
try:
    import numpy as np
    NPZ = os.path.expanduser("~/workspace/18w-work/data/cache_full5_v2.npz")
    z = np.load(NPZ, allow_pickle=True); syms = [str(s) for s in z["syms"]]
    arr = z["C"]; idx = {s[-6:]: j for j, s in enumerate(syms)}; active = {}
    for c in RETRY:
        col = arr[:, idx[c]]; fin = np.where(np.isfinite(col) & (col > 0))[0]
        active[c] = bool(len(fin) and fin[-1] == arr.shape[0]-1)
    print(f"PANEL key=C shape={arr.shape} active_in12={sum(active.values())}", flush=True)
except Exception as e:
    print(f"PANEL unavailable {type(e).__name__}:{e} active=unverified", flush=True); active = None
attempted = [c for c in RETRY if c in cache]
ok = [c for c in attempted if cache[c].get("http") == 200]
fail = [c for c in attempted if cache[c].get("http") != 200]
notfetched = [c for c in RETRY if c not in cache]
with_sw = [c for c in ok if cache[c].get("sw_rows")]
no_sw = [c for c in ok if not cache[c].get("sw_rows")]
empty = [c for c in ok if cache[c].get("records") == 0]
other = [c for c in no_sw if cache[c].get("records", 0) > 0]
lats = sorted(cache[c]["latency_s"] for c in ok)
def q(a, p): return round(a[min(len(a)-1, int(p*len(a)))], 3) if a else None
lat_mean = round(sum(lats)/len(lats), 3) if lats else None
per_stock = round(lat_mean+INTERVAL, 3) if lat_mean else None
succ = round(len(ok)/len(attempted), 4) if attempted else None
retry_cov = dict(with_sw=len(with_sw), with_sw_codes=with_sw, no_sw=len(no_sw), no_sw_codes=no_sw,
    empty_records=len(empty), empty_codes=empty, other_nosw=len(other), other_codes=other,
    sw_rows_total=sum(len(cache[c]["sw_rows"]) for c in with_sw))
merged = None
if active is not None:
    act_ok = [c for c in ok if active.get(c)]
    act_with = [c for c in with_sw if active.get(c)]
    retry_cov["active"] = dict(active_in12=sum(active.values()),
        active_http200=len(act_ok), active_with=len(act_with),
        note="active=stale_td==0 proxy; true delist unverified")
    m_with = BASE["with_sw"] + len(with_sw)
    m_http = BASE["http200"] + len(ok)
    m_act_http = BASE["active_http200"] + len(act_ok)
    m_act_with = BASE["active_with"] + len(act_with)
    merged = dict(with_sw=m_with, http200=m_http, still_fail=len(fail)+len(notfetched),
        empty=BASE["empty"]+len(empty), other=BASE["other"]+len(other),
        active_in146=BASE["active_in146"], active_http200=m_act_http, active_with=m_act_with,
        with_of_attempted=rate(m_with, 146), with_of_http200=rate(m_with, m_http),
        with_of_active_attempted=rate(m_act_with, BASE["active_in146"]),
        with_of_active_http200=rate(m_act_with, m_act_http),
        baseline_2639=dict(with_of_attempted=rate(116,146), with_of_http200=rate(116,134),
            with_of_active_attempted=rate(116,135), with_of_active_http200=rate(116,123)))
else:
    retry_cov["active"] = "unverified (panel unavailable)"
res = dict(frame=dict(batch=7, retry_n=12, round=2, source="2639 results.json retry.fail_codes",
        baseline_2639=BASE, round1_2639=ROUND1, interval_s=INTERVAL, timeout_s=TIMEOUT,
        one_attempt_each=True, stop_403_429=True,
        retry_prefix=dict(sorted(Counter(c[:3] for c in RETRY).items())), retry_codes=RETRY),
    retry=dict(attempted=len(attempted), http200=len(ok), failed=len(fail), fail_codes=fail,
        fail_detail={c: cache[c].get("err") for c in fail},
        fail_kinds=dict(Counter(cache[c].get("err", "") for c in fail)),
        not_fetched=len(notfetched), not_fetched_codes=notfetched, stopped_http=stopped,
        success_rate=succ, success_wilson95=wilson(len(ok), len(attempted)),
        elapsed_this_run_s=round(elapsed, 2), fetched_this_run=fetched,
        latency_s=dict(mean=lat_mean, median=q(lats, .5), p90=q(lats, .9),
                       max=max(lats) if lats else None, min=min(lats) if lats else None)),
    retry_coverage=retry_cov, merged_batch7=merged,
    marginal=dict(round1_http_rate=round(27/39,4), round1_with_rate=round(24/39,4),
        round2_http_rate=round(len(ok)/len(attempted),4) if attempted else None,
        round2_with_rate=round(len(with_sw)/len(attempted),4) if attempted else None,
        round2_http_wilson95=wilson(len(ok),len(attempted)),
        round2_with_wilson95=wilson(len(with_sw),len(attempted)),
        delta_http_pp=round((len(ok)/len(attempted)-27/39)*100,2) if attempted else None,
        delta_with_pp=round((len(with_sw)/len(attempted)-24/39)*100,2) if attempted else None,
        cumulative_http_of39=rate(27+len(ok),39), cumulative_with_of39=rate(24+len(with_sw),39),
        coverage_gain_attempted_pp=round(len(with_sw)/146*100,2),
        coverage_gain_active_attempted_pp=round((len([c for c in with_sw if active.get(c)])/135*100) if active else 0,2),
        note="marginal=round2 rescue among 12 still-disconnected after round1; conditional on prior failure, not comparable as iid to round1 unconditional; small n=12 Wilson wide"),
    closure=dict(attempt_closure=True, arithmetic_untouched=0,
        attempt_note="2634/2639: 146/146 attempted, panel3446=done600+attempted2846; retry does not change",
        batch7_still_fail=(merged["still_fail"] if merged else len(fail)+len(notfetched)),
        batch7_empty=(merged["empty"] if merged else None),
        batch7_other=(merged["other"] if merged else None),
        batch7_gap_no_sw=(146-merged["with_sw"] if merged else None),
        batch6_still_fail_known=38,
        known_still_fail_min=((merged["still_fail"] if merged else len(fail)+len(notfetched))+38),
        other_batches_still_fail="unverified (not aggregated here)",
        done600_coverage="unverified",
        data_closure=False,
        verdict="data_closure=False: batch7 still-fail + merged empty/other UNMAPPED gap + batch6 still_fail38 remain; other batches still-fail total and done600 coverage unverified, so full-panel Shenwan data not closed",
        per_stock_wall_s=per_stock,
        known_still_fail_next_round_min=(round(((merged["still_fail"] if merged else len(fail)+len(notfetched))+38)*per_stock/60, 1) if per_stock else None),
        est_note="serial latency_mean+1.0s x known_still_fail_min; independence/next-round disconnect rate unverified"),
    formal_pass=0, kind="shard fetch retry data diagnostic, not backtest",
    trials="configs=1 backtest=0 params=0")
print("RESULT " + json.dumps({k: v for k, v in res.items() if k != "frame"}, ensure_ascii=False), flush=True)
print(f"RETRY attempted={len(attempted)}/12 http200={len(ok)} fail={len(fail)} not_fetched={len(notfetched)} new_with_sw={len(with_sw)} no_sw={len(no_sw)} empty={len(empty)} other={len(other)}", flush=True)
if merged: print(f"MERGED batch7 with={merged['with_sw']} http200={merged['http200']} still_fail={merged['still_fail']} active_attempted={merged['with_of_active_attempted']} active_http200={merged['with_of_active_http200']}", flush=True)
print(f"CLOSURE {res['closure']}", flush=True)
with open(os.path.join(HERE, "sw_rows_2644.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["code", "VARYDATE", "F004V", "F005V", "F006V", "F007V"])
    for c in with_sw:
        for r in cache[c]["sw_rows"]:
            w.writerow([c, r["VARYDATE"], r["F004V"], r["F005V"], r["F006V"], r["F007V"]])
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=1)
print("DONE formal_pass=0", flush=True)
