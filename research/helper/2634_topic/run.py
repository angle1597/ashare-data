#!/usr/bin/env python3
"""HELPER_TODO 2634: Shenwan shard batch 7 (final), arithmetic untouched 146.
List derivation (recomputed locally, verified): helper2614 sample_calc.json
rem5(1146)-b5(500)=remaining646; minus batch6 SAMPLE500 (2624 run.py embedded,
systematic step 646/500 reproduced exactly) = untouched146, overlap with
done600+pilot200+batch2..6 attempted = 0. Interface identical to 2624/2629:
webapi.cninfo.com.cn/api/stock/p_stock2110, SW row F002V==Shenwan standard,
sdate=2009-12-27 edate=2026-12-14. Serial INTERVAL=1.0s, timeout=15s,
one attempt per code, STOP immediately on 403/429 (no bypass/retry storm).
Resume fetch_cache.json. Coverage calibers as 2624. Closure: panel3446 =
done600 + attempted2700 (pilot200+batch2..6) + this146; after full attempt
arithmetic untouched=0, task caliber left 200 (=346-146, pilot double-count).
Data only, formal_pass=0.
"""
import base64, csv, json, math, os, subprocess, time
import urllib.parse, urllib.request, urllib.error
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "fetch_cache.json")
INTERVAL = 1.0; TIMEOUT = 15
SAMPLE = ['000025', '000045', '000099', '000404', '000501', '000520', '000538', '000563', '000588', '000616', '000652', '000685', '000712', '000736', '000778', '000799', '000830', '000866', '000903', '000926', '000957', '000983', '001217', '001287', '001338', '001872', '002015', '002034', '002056', '002077', '002103', '002122', '002147', '002164', '002181', '002210', '002228', '002252', '002271', '002291', '002315', '002334', '002362', '002380', '002406', '002424', '002443', '002466', '002486', '002509', '002530', '002556', '002578', '002595', '002618', '002640', '002668', '002689', '002723', '002741', '002766', '002803', '002826', '002859', '002884', '002916', '002939', '002969', '003007', '003816', '600026', '600054', '600072', '600099', '600117', '600150', '600170', '600198', '600218', '600238', '600267', '600287', '600311', '600333', '600361', '600380', '600401', '600438', '600470', '600500', '600520', '600551', '600571', '600592', '600617', '600637', '600666', '600687', '600717', '600739', '600759', '600785', '600806', '600833', '600856', '600884', '600905', '600941', '600985', '601003', '601065', '601112', '601158', '601229', '601339', '601579', '601636', '601778', '601866', '601916', '601991', '603018', '603060', '603087', '603122', '603158', '603189', '603225', '603266', '603310', '603338', '603383', '603418', '603516', '603580', '603609', '603668', '603712', '603788', '603859', '603887', '603933', '603992', '605133', '605305', '605599']
assert len(SAMPLE) == 146 and len(set(SAMPLE)) == 146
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
print(f"FRAME panel=3446 done600=600 attempted_before=2700(pilot200+batch2..6) untouched146=146 cached={len(cache)} interval={INTERVAL} timeout={TIMEOUT}", flush=True)
print(f"SAMPLE first5={SAMPLE[:5]} last5={SAMPLE[-5:]} prefix={dict(sorted(Counter(c[:3] for c in SAMPLE).items()))}", flush=True)
todo = [c for c in SAMPLE if c not in cache]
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
    for c in SAMPLE:
        col = arr[:, idx[c]]; fin = np.where(np.isfinite(col) & (col > 0))[0]
        active[c] = bool(len(fin) and fin[-1] == arr.shape[0]-1)
    print(f"PANEL key=C shape={arr.shape} active_in146={sum(active.values())}", flush=True)
except Exception as e:
    print(f"PANEL unavailable {type(e).__name__}:{e} active=unverified", flush=True); active = None
attempted = [c for c in SAMPLE if c in cache]
ok = [c for c in attempted if cache[c].get("http") == 200]
fail = [c for c in attempted if cache[c].get("http") != 200]
notfetched = [c for c in SAMPLE if c not in cache]
with_sw = [c for c in ok if cache[c].get("sw_rows")]
no_sw = [c for c in ok if not cache[c].get("sw_rows")]
empty = [c for c in ok if cache[c].get("records") == 0]
other = [c for c in no_sw if cache[c].get("records", 0) > 0]
lats = sorted(cache[c]["latency_s"] for c in ok)
def q(a, p): return round(a[min(len(a)-1, int(p*len(a)))], 3) if a else None
lat_mean = round(sum(lats)/len(lats), 3) if lats else None
per_stock = round(lat_mean+INTERVAL, 3) if lat_mean else None
succ = round(len(ok)/len(attempted), 4) if attempted else None
cov = dict(with_sw=len(with_sw), with_sw_codes=with_sw, no_sw=len(no_sw), no_sw_codes=no_sw,
    empty_records=len(empty), empty_codes=empty, other_nosw=len(other), other_codes=other,
    with_of_attempted=rate(len(with_sw), len(attempted)),
    with_of_http200=rate(len(with_sw), len(ok)),
    sw_rows_total=sum(len(cache[c]["sw_rows"]) for c in with_sw))
if active is not None:
    act_att = [c for c in attempted if active.get(c)]
    act_ok = [c for c in ok if active.get(c)]
    act_with = [c for c in with_sw if active.get(c)]
    cov["active"] = dict(active_in146=sum(active.values()), active_attempted=len(act_att),
        active_http200=len(act_ok), active_with=len(act_with),
        with_of_active_attempted=rate(len(act_with), len(act_att)),
        with_of_active_http200=rate(len(act_with), len(act_ok)),
        note="active=stale_td==0 proxy 2586/2590 caliber; true delist unverified")
else:
    cov["active"] = "unverified (panel unavailable)"
res = dict(frame=dict(panel=3446, done600=600, attempted_before=2700,
        attempted_before_note="pilot200+batch2_500+batch3_500+batch4_500+batch5_500+batch6_500",
        sample_n=146,
        sampling="rem5(1146, helper2614 sample_calc.json)-b5(500)=remaining646; minus batch6 SAMPLE500 (2624 embedded, systematic step646/500 reproduced exactly)=untouched146; overlap with done600+attempted2700=0 (verified locally)",
        interval_s=INTERVAL, timeout_s=TIMEOUT, one_attempt_each=True, stop_403_429=True,
        sample_prefix=dict(sorted(Counter(c[:3] for c in SAMPLE).items())), sample_codes=SAMPLE),
    fetch=dict(attempted=len(attempted), http200=len(ok), failed=len(fail), fail_codes=fail,
        fail_detail={c: cache[c].get("err") for c in fail},
        fail_kinds=dict(Counter(cache[c].get("err", "") for c in fail)),
        not_fetched=len(notfetched), not_fetched_codes=notfetched, stopped_http=stopped,
        success_rate=succ, success_wilson95=wilson(len(ok), len(attempted)),
        elapsed_this_run_s=round(elapsed, 2), fetched_this_run=fetched,
        latency_s=dict(mean=lat_mean, median=q(lats, .5), p90=q(lats, .9),
                       max=max(lats) if lats else None, min=min(lats) if lats else None)),
    coverage=cov,
    closure=dict(panel=3446, done600=600, attempted_before=2700,
        this_batch_attempted=len(attempted), this_batch_n=146,
        cumulative_attempted=2700+len(attempted),
        arithmetic_untouched_after=146-len(attempted),
        task_caliber_after=346-len(attempted),
        task_note="346 task caliber before (2624/2629, incl pilot200 double-count); full attempt leaves 200=pilot double-count, not real untouched",
        batch6_still_fail_known=38,
        batch6_note="2629 merged batch6 still disconnected 38; other batches still-fail total unverified here",
        attempt_closure=bool(len(attempted)==146 and stopped is None),
        data_closure=False,
        verdict=("attempt_closure=True (146/146 attempted, arithmetic untouched=0, full-panel attempt done incl done600) but data_closure=False: this-batch fail + batch6 still_fail38 + empty/other gaps remain, retry/UNMAPPED rounds still needed" if len(attempted)==146 and stopped is None else "attempt_closure=False: not all 146 attempted or stopped on 403/429; arithmetic untouched>0, full-panel attempt NOT closed"),
        per_stock_wall_s=per_stock),
    formal_pass=0, kind="shard fetch data diagnostic, not backtest",
    trials="configs=1 backtest=0 params=0")
print("RESULT " + json.dumps({k: v for k, v in res.items() if k != "frame"}, ensure_ascii=False), flush=True)
print(f"BATCH7 attempted={len(attempted)}/146 http200={len(ok)} fail={len(fail)} not_fetched={len(notfetched)} with_sw={len(with_sw)} no_sw={len(no_sw)} empty={len(empty)} other={len(other)}", flush=True)
print(f"COVERAGE with_of_attempted={cov['with_of_attempted']} with_of_http200={cov['with_of_http200']}", flush=True)
if active is not None: print(f"ACTIVE {cov['active']}", flush=True)
print(f"CLOSURE {res['closure']}", flush=True)
with open(os.path.join(HERE, "sw_rows_2634.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["code", "VARYDATE", "F004V", "F005V", "F006V", "F007V"])
    for c in with_sw:
        for r in cache[c]["sw_rows"]:
            w.writerow([c, r["VARYDATE"], r["F004V"], r["F005V"], r["F006V"], r["F007V"]])
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=1)
print("DONE formal_pass=0", flush=True)
