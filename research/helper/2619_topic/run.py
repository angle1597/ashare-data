#!/usr/bin/env python3
"""HELPER_TODO 2619: Shenwan batch5 disconnect retry, one round.
Retry the 137 RemoteDisconnected codes from 2614 (embedded below, from
2614 results.json fetch.fail_codes). Same interface/caliber as 2614/2609:
webapi.cninfo.com.cn/api/stock/p_stock2110, SW row F002V==Shenwan
standard, sdate=2009-12-27 edate=2026-12-14. Serial INTERVAL=1.0s,
timeout=15s, one attempt per code this round, STOP immediately on
403/429 (no bypass/retry storm). Resume fetch_cache.json.
Merged batch5 coverage = 2614 baseline (attempted500 http200=363
with_sw=287 no_sw=76 empty=40 other=36 active_in500=454
active_http200=323 active_with=287 sw_rows=328) + this retry round.
Remaining: task caliber 846, arithmetic untouched 646 (2614 caliber,
unchanged by retry). Data only, formal_pass=0.
"""
import base64, csv, json, math, os, subprocess, time
import urllib.parse, urllib.request, urllib.error
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "fetch_cache.json")
INTERVAL = 1.0; TIMEOUT = 15
CODES = ['000005', '000010', '000023', '000036', '000068', '000402', '000488', '000511', '000536', '000555', '000561', '000573', '000592', '000606', '000710', '000725', '000776', '000791', '000862', '000962', '000968', '000973', '001266', '002006', '002013', '002020', '002169', '002174', '002179', '002244', '002256', '002275', '002297', '002302', '002352', '002360', '002367', '002372', '002402', '002422', '002454', '002484', '002515', '002520', '002541', '002560', '002583', '002588', '002593', '002611', '002623', '002654', '002660', '002697', '002719', '002756', '002763', '002788', '002875', '002881', '002897', '002931', '002947', '003031', '600018', '600030', '600103', '600110', '600129', '600176', '600216', '600243', '600258', '600265', '600284', '600291', '600323', '600354', '600491', '600549', '600556', '600602', '600630', '600679', '600685', '600706', '600743', '600757', '600770', '600783', '600854', '600863', '600895', '600935', '600982', '601001', '601009', '601118', '601133', '601169', '601188', '601211', '601226', '601318', '601518', '601568', '601608', '601901', '601928', '603126', '603197', '603203', '603222', '603336', '603360', '603370', '603390', '603507', '603527', '603536', '603558', '603600', '603638', '603680', '603707', '603733', '603779', '603806', '603877', '603885', '603956', '603977', '603989', '605090', '605117', '605179', '605299']
assert len(CODES) == 137 and len(set(CODES)) == 137
BASE = dict(attempted=500, http200=363, with_sw=287, no_sw=76, empty=40, other=36,
            active_in500=454, active_http200=323, active_with=287, sw_rows=328)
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
print(f"FRAME retry_of=2614 fail137 cached={len(cache)} interval={INTERVAL} timeout={TIMEOUT}", flush=True)
print(f"CODES first5={CODES[:5]} last5={CODES[-5:]} prefix={dict(sorted(Counter(c[:3] for c in CODES).items()))}", flush=True)
todo = [c for c in CODES if c not in cache]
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
    sw = sorted([x for x in recs if x.get("F002V") == "申银万国行业分类标准"],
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
    for c in CODES:
        col = arr[:, idx[c]]; fin = np.where(np.isfinite(col) & (col > 0))[0]
        active[c] = bool(len(fin) and fin[-1] == arr.shape[0]-1)
    print(f"PANEL key=C shape={arr.shape} active_in137={sum(active.values())}", flush=True)
except Exception as e:
    print(f"PANEL unavailable {type(e).__name__}:{e} active=unverified", flush=True); active = None
attempted = [c for c in CODES if c in cache]
ok = [c for c in attempted if cache[c].get("http") == 200]
fail = [c for c in attempted if cache[c].get("http") != 200]
notfetched = [c for c in CODES if c not in cache]
with_sw = [c for c in ok if cache[c].get("sw_rows")]
no_sw = [c for c in ok if not cache[c].get("sw_rows")]
empty = [c for c in ok if cache[c].get("records") == 0]
other = [c for c in no_sw if cache[c].get("records", 0) > 0]
lats = sorted(cache[c]["latency_s"] for c in ok)
def q(a, p): return round(a[min(len(a)-1, int(p*len(a)))], 3) if a else None
lat_mean = round(sum(lats)/len(lats), 3) if lats else None
per_stock = round(lat_mean+INTERVAL, 3) if lat_mean else None
succ = round(len(ok)/len(attempted), 4) if attempted else None
retry = dict(attempted=len(attempted), http200=len(ok), failed=len(fail), fail_codes=fail,
    fail_detail={c: cache[c].get("err") for c in fail},
    fail_kinds=dict(Counter(cache[c].get("err", "") for c in fail)),
    not_fetched=len(notfetched), not_fetched_codes=notfetched, stopped_http=stopped,
    success_rate=succ, success_wilson95=wilson(len(ok), len(attempted)),
    elapsed_this_run_s=round(elapsed, 2), fetched_this_run=fetched,
    latency_s=dict(mean=lat_mean, median=q(lats, .5), p90=q(lats, .9),
                   max=max(lats) if lats else None, min=min(lats) if lats else None),
    with_sw=len(with_sw), with_sw_codes=with_sw, no_sw=len(no_sw), no_sw_codes=no_sw,
    empty_records=len(empty), empty_codes=empty, other_nosw=len(other), other_codes=other,
    sw_rows_total=sum(len(cache[c]["sw_rows"]) for c in with_sw))
merged = None
if active is not None:
    act_ok = [c for c in ok if active.get(c)]; act_with = [c for c in with_sw if active.get(c)]
    retry["active"] = dict(active_in137=sum(active.values()), active_http200=len(act_ok),
        active_with=len(act_with),
        note="active=stale_td==0 proxy 2614 caliber; true delist unverified")
    m_http = BASE["http200"]+len(ok); m_with = BASE["with_sw"]+len(with_sw)
    m_act_http = BASE["active_http200"]+len(act_ok); m_act_with = BASE["active_with"]+len(act_with)
    merged = dict(attempted=BASE["attempted"], http200=m_http, still_failed=len(fail)+len(notfetched),
        with_sw=m_with, no_sw=BASE["no_sw"]+len(no_sw), empty=BASE["empty"]+len(empty),
        other=BASE["other"]+len(other), sw_rows_total=BASE["sw_rows"]+retry["sw_rows_total"],
        with_of_attempted=rate(m_with, BASE["attempted"]),
        with_of_http200=rate(m_with, m_http),
        active=dict(active_in500=BASE["active_in500"], active_http200=m_act_http,
            active_with=m_act_with,
            with_of_active_attempted=rate(m_act_with, BASE["active_in500"]),
            with_of_active_http200=rate(m_act_with, m_act_http),
            note="active=stale_td==0 proxy 2614 caliber; true delist unverified"))
else:
    retry["active"] = "unverified (panel unavailable)"; merged = "unverified (panel unavailable)"
res = dict(frame=dict(retry_of=2614, fail_n=137, interval_s=INTERVAL, timeout_s=TIMEOUT,
        one_attempt_each=True, stop_403_429=True,
        codes_prefix=dict(sorted(Counter(c[:3] for c in CODES).items())), codes=CODES,
        base_2614=BASE),
    retry=retry, merged_batch5=merged,
    remaining=dict(task_caliber=846, arithmetic_untouched=646,
        still_failed_in_batch5=len(fail)+len(notfetched),
        note="846/646 unchanged by retry (2614 caliber); done600 coverage unverified",
        per_stock_wall_s=per_stock,
        task846_min=round(846*per_stock/60, 1) if per_stock else None,
        untouched646_min=round(646*per_stock/60, 1) if per_stock else None,
        task846_retry_adj_min=round(846*per_stock/60/succ, 1) if per_stock and succ else None,
        untouched646_retry_adj_min=round(646*per_stock/60/succ, 1) if per_stock and succ else None,
        est_note="serial latency_mean(retry ok)+1.0s; retry_adj divides by retry success rate; independence unverified"),
    formal_pass=0, kind="shard fetch retry data diagnostic, not backtest",
    trials="configs=1 backtest=0 params=0")
print("RESULT " + json.dumps({k: v for k, v in res.items() if k != "frame"}, ensure_ascii=False), flush=True)
print(f"RETRY attempted={len(attempted)}/137 http200={len(ok)} fail={len(fail)} not_fetched={len(notfetched)} with_sw={len(with_sw)} no_sw={len(no_sw)} empty={len(empty)} other={len(other)}", flush=True)
if isinstance(merged, dict):
    print(f"MERGED_BATCH5 http200={merged['http200']}/500 still_failed={merged['still_failed']} with_sw={merged['with_sw']} with_of_attempted={merged['with_of_attempted']} with_of_http200={merged['with_of_http200']}", flush=True)
    print(f"MERGED_ACTIVE {merged['active']}", flush=True)
print(f"REMAINING task846_min={res['remaining']['task846_min']} untouched646_min={res['remaining']['untouched646_min']} retry_adj846={res['remaining']['task846_retry_adj_min']}", flush=True)
with open(os.path.join(HERE, "sw_rows_2619.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["code", "VARYDATE", "F004V", "F005V", "F006V", "F007V"])
    for c in with_sw:
        for r in cache[c]["sw_rows"]:
            w.writerow([c, r["VARYDATE"], r["F004V"], r["F005V"], r["F006V"], r["F007V"]])
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=1)
print("DONE formal_pass=0", flush=True)
