#!/usr/bin/env python3
"""HELPER_TODO 2609: Shenwan batch4 disconnect retry, one round.
Retry the 113 RemoteDisconnected codes from 2604 (embedded below, from
2604 results.json fetch.fail_codes). Same interface/caliber as 2604:
webapi.cninfo.com.cn/api/stock/p_stock2110, SW row F002V==Shenwan
standard, sdate=2009-12-27 edate=2026-12-14. Serial INTERVAL=1.0s,
timeout=15s, one attempt per code this round, STOP immediately on
403/429 (no bypass/retry storm). Resume fetch_cache.json.
Merged batch4 coverage = 2604 baseline (attempted500 http200=387
with_sw=314 no_sw=73 empty=36 other=37 active_in500=457
active_http200=351 active_with=314) + this retry round.
Remaining: task caliber 1346, arithmetic untouched 1146 (2604 caliber,
unchanged by retry). Data only, formal_pass=0.
"""
import base64, csv, json, math, os, subprocess, time
import urllib.parse, urllib.request, urllib.error
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "fetch_cache.json")
INTERVAL = 1.0; TIMEOUT = 15
CODES = ['000009', '000060', '000504', '000528', '000547', '000567', '000585', '000709', '000760', '000783', '000818', '000826', '000882', '000915', '000922', '000930', '000967', '001220', '001257', '001314', '001376', '001979', '002005', '002037', '002131', '002144', '002168', '002199', '002213', '002224', '002255', '002268', '002301', '002306', '002318', '002324', '002337', '002394', '002415', '002446', '002452', '002458', '002471', '002495', '002501', '002534', '002540', '002545', '002553', '002565', '002582', '002709', '002747', '002752', '002787', '002816', '002823', '002888', '002922', '002956', '002962', '003004', '600095', '600193', '600201', '600251', '600329', '600345', '600353', '600366', '600525', '600568', '600576', '600583', '600607', '600634', '600705', '600711', '600734', '600742', '600756', '600880', '600968', '601021', '601117', '601128', '601168', '601236', '601368', '601398', '601700', '601900', '601952', '603031', '603131', '603165', '603202', '603306', '603369', '603378', '603444', '603599', '603629', '603656', '603663', '603766', '603778', '603817', '603917', '603950', '605111', '605168', '605580']
assert len(CODES) == 113 and len(set(CODES)) == 113
BASE = dict(attempted=500, http200=387, with_sw=314, no_sw=73, empty=36, other=37,
            active_in500=457, active_http200=351, active_with=314, sw_rows=366)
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
print(f"FRAME retry_of=2604 fail113 cached={len(cache)} interval={INTERVAL} timeout={TIMEOUT}", flush=True)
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
    print(f"PANEL key=C shape={arr.shape} active_in113={sum(active.values())}", flush=True)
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
    retry["active"] = dict(active_in113=sum(active.values()), active_http200=len(act_ok),
        active_with=len(act_with),
        note="active=stale_td==0 proxy 2604 caliber; true delist unverified")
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
            note="active=stale_td==0 proxy 2604 caliber; true delist unverified"))
else:
    retry["active"] = "unverified (panel unavailable)"; merged = "unverified (panel unavailable)"
res = dict(frame=dict(retry_of=2604, fail_n=113, interval_s=INTERVAL, timeout_s=TIMEOUT,
        one_attempt_each=True, stop_403_429=True,
        codes_prefix=dict(sorted(Counter(c[:3] for c in CODES).items())), codes=CODES,
        base_2604=BASE),
    retry=retry, merged_batch4=merged,
    remaining=dict(task_caliber=1346, arithmetic_untouched=1146,
        still_failed_in_batch4=len(fail)+len(notfetched),
        note="1346/1146 unchanged by retry (2604 caliber); done600 coverage unverified",
        per_stock_wall_s=per_stock,
        task1346_min=round(1346*per_stock/60, 1) if per_stock else None,
        untouched1146_min=round(1146*per_stock/60, 1) if per_stock else None,
        task1346_retry_adj_min=round(1346*per_stock/60/succ, 1) if per_stock and succ else None,
        untouched1146_retry_adj_min=round(1146*per_stock/60/succ, 1) if per_stock and succ else None,
        est_note="serial latency_mean(retry ok)+1.0s; retry_adj divides by retry success rate; independence unverified"),
    formal_pass=0, kind="shard fetch retry data diagnostic, not backtest",
    trials="configs=1 backtest=0 params=0")
print("RESULT " + json.dumps({k: v for k, v in res.items() if k != "frame"}, ensure_ascii=False), flush=True)
print(f"RETRY attempted={len(attempted)}/113 http200={len(ok)} fail={len(fail)} not_fetched={len(notfetched)} with_sw={len(with_sw)} no_sw={len(no_sw)} empty={len(empty)} other={len(other)}", flush=True)
if isinstance(merged, dict):
    print(f"MERGED_BATCH4 http200={merged['http200']}/500 still_failed={merged['still_failed']} with_sw={merged['with_sw']} with_of_attempted={merged['with_of_attempted']} with_of_http200={merged['with_of_http200']}", flush=True)
    print(f"MERGED_ACTIVE {merged['active']}", flush=True)
print(f"REMAINING task1346_min={res['remaining']['task1346_min']} untouched1146_min={res['remaining']['untouched1146_min']} retry_adj1346={res['remaining']['task1346_retry_adj_min']}", flush=True)
with open(os.path.join(HERE, "sw_rows_2609.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["code", "VARYDATE", "F004V", "F005V", "F006V", "F007V"])
    for c in with_sw:
        for r in cache[c]["sw_rows"]:
            w.writerow([c, r["VARYDATE"], r["F004V"], r["F005V"], r["F006V"], r["F007V"]])
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=1)
print("DONE formal_pass=0", flush=True)
