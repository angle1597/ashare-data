#!/usr/bin/env python3
"""HELPER_TODO 2595: Shenwan shard batch 3, next 500 codes.
Order caliber: panel 3446 sorted by 6-digit code, exclude done600
(1560/1565) + pilot200 (2565) + batch2 500 (2582), remaining 2146
untouched; systematic sample step=2146/500=4.292, sample[i]=
remaining[int(i*step)] (same caliber as 2565/2582). SAMPLE embedded
below so rerun needs no prior files. Interface identical to
2565/2582/2590: webapi.cninfo.com.cn/api/stock/p_stock2110, SW row
F002V==Shenwan standard, sdate=2009-12-27 edate=2026-12-14. Serial
INTERVAL=1.0s (2590 caliber), timeout=15s, one attempt per code,
STOP immediately on 403/429 (no bypass/retry storm). Resume
fetch_cache.json. Coverage calibers as 2590: with_sw/attempted,
with_sw/http200, active (panel stale proxy) attempted/http200.
Remaining after batch: task caliber 1846 (=2346-500), arithmetic
untouched 1646 (=2146-500). Data only, formal_pass=0.
"""
import base64, csv, json, math, os, subprocess, time
import urllib.parse, urllib.request, urllib.error
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "fetch_cache.json")
INTERVAL = 1.0; TIMEOUT = 15
SAMPLE = ['000003', '000008', '000014', '000021', '000027', '000034', '000039', '000048', '000059', '000065', '000088', '000150', '000158', '000400', '000407', '000415', '000420', '000426', '000503', '000508', '000516', '000522', '000527', '000533', '000540', '000546', '000552', '000558', '000566', '000571', '000584', '000590', '000596', '000602', '000611', '000620', '000628', '000635', '000656', '000663', '000671', '000680', '000687', '000700', '000708', '000716', '000722', '000728', '000738', '000752', '000759', '000767', '000780', '000789', '000795', '000802', '000811', '000817', '000825', '000833', '000848', '000860', '000869', '000881', '000887', '000899', '000906', '000912', '000921', '000928', '000937', '000950', '000959', '000966', '000971', '000979', '000988', '000997', '001207', '001219', '001233', '001248', '001270', '001296', '001312', '001323', '001356', '001369', '001387', '001393', '001965', '002004', '002009', '002018', '002024', '002030', '002036', '002041', '002047', '002052', '002061', '002066', '002071', '002079', '002086', '002093', '002099', '002106', '002113', '002118', '002125', '002130', '002135', '002143', '002149', '002155', '002160', '002166', '002172', '002177', '002184', '002192', '002198', '002204', '002212', '002218', '002223', '002230', '002236', '002241', '002248', '002254', '002261', '002267', '002273', '002280', '002287', '002293', '002300', '002305', '002311', '002317', '002323', '002330', '002336', '002342', '002349', '002355', '002364', '002370', '002376', '002382', '002387', '002393', '002400', '002409', '002414', '002419', '002426', '002432', '002438', '002445', '002450', '002457', '002462', '002470', '002475', '002481', '002488', '002494', '002500', '002505', '002511', '002518', '002523', '002533', '002539', '002544', '002551', '002558', '002564', '002570', '002580', '002586', '002591', '002598', '002603', '002608', '002614', '002621', '002627', '002636', '002643', '002651', '002657', '002664', '002670', '002675', '002683', '002692', '002702', '002708', '002714', '002725', '002731', '002737', '002746', '002751', '002759', '002768', '002779', '002786', '002792', '002806', '002815', '002822', '002828', '002835', '002845', '002850', '002864', '002870', '002878', '002886', '002895', '002902', '002908', '002919', '002928', '002935', '002945', '002955', '002961', '002971', '002985', '002992', '003000', '003009', '003022', '003035', '600002', '600008', '600015', '600021', '600028', '600035', '600048', '600056', '600062', '600068', '600075', '600080', '600086', '600094', '600101', '600108', '600113', '600120', '600127', '600132', '600143', '600152', '600159', '600166', '600172', '600182', '600187', '600192', '600200', '600207', '600213', '600220', '600226', '600233', '600240', '600250', '600256', '600261', '600269', '600275', '600282', '600289', '600295', '600301', '600307', '600315', '600321', '600328', '600336', '600343', '600352', '600357', '600363', '600370', '600376', '600385', '600390', '600396', '600405', '600415', '600422', '600432', '600444', '600458', '600466', '600477', '600482', '600488', '600496', '600502', '600509', '600516', '600522', '600529', '600535', '600547', '600553', '600559', '600567', '600575', '600582', '600587', '600594', '600600', '600606', '600612', '600619', '600625', '600633', '600639', '600647', '600654', '600661', '600671', '600677', '600683', '600690', '600695', '600704', '600710', '600720', '600727', '600733', '600741', '600746', '600755', '600761', '600767', '600775', '600781', '600789', '600795', '600801', '600808', '600815', '600821', '600826', '600835', '600842', '600851', '600861', '600867', '600872', '600879', '600886', '600893', '600898', '600908', '600925', '600930', '600958', '600967', '600973', '600980', '600987', '600993', '600999', '601006', '601012', '601020', '601038', '601069', '601091', '601106', '601116', '601127', '601138', '601163', '601186', '601200', '601222', '601233', '601298', '601328', '601366', '601390', '601512', '601555', '601595', '601606', '601618', '601665', '601678', '601699', '601727', '601799', '601816', '601838', '601869', '601881', '601899', '601919', '601939', '601965', '601985', '601996', '603003', '603009', '603020', '603030', '603042', '603053', '603063', '603072', '603081', '603092', '603100', '603108', '603117', '603124', '603130', '603137', '603161', '603171', '603181', '603194', '603200', '603207', '603219', '603228', '603236', '603258', '603270', '603285', '603293', '603305', '603312', '603322', '603333', '603341', '603357', '603368', '603377', '603388', '603393', '603406', '603439', '603459', '603500', '603518', '603533', '603556', '603566', '603588', '603598', '603605', '603612', '603628', '603650', '603662', '603678', '603687', '603698', '603716', '603728', '603759', '603776', '603799', '603816', '603833', '603863', '603871', '603881', '603889', '603899', '603915', '603922', '603938', '603967', '603986', '603996', '605011', '605080', '605108', '605167', '605222', '605289', '605333', '605377', '605577']
assert len(SAMPLE) == 500 and len(set(SAMPLE)) == 500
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
print(f"FRAME panel=3446 done600=600 pilot200=200 batch2=500 remaining_before=2146 sample=500 step=4.292 cached={len(cache)} interval={INTERVAL} timeout={TIMEOUT}", flush=True)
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
    print(f"PANEL key=C shape={arr.shape} active_in500={sum(active.values())}", flush=True)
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
    cov["active"] = dict(active_in500=sum(active.values()), active_attempted=len(act_att),
        active_http200=len(act_ok), active_with=len(act_with),
        with_of_active_attempted=rate(len(act_with), len(act_att)),
        with_of_active_http200=rate(len(act_with), len(act_ok)),
        note="active=stale_td==0 proxy 2586/2590 caliber; true delist unverified")
else:
    cov["active"] = "unverified (panel unavailable)"
res = dict(frame=dict(panel=3446, done600=600, pilot200=200, batch2_500=500,
        remaining_before_batch=2146, sample_n=500, step=4.292,
        sampling="sorted panel excl done600+pilot200+batch2, systematic step (2565/2582 caliber)",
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
    remaining=dict(task_caliber=1846, arithmetic_untouched=1646,
        note="1846=2346-500 task caliber; 1646=2146-500 arithmetic untouched; done600 coverage unverified",
        per_stock_wall_s=per_stock,
        task1846_min=round(1846*per_stock/60, 1) if per_stock else None,
        untouched1646_min=round(1646*per_stock/60, 1) if per_stock else None,
        task1846_retry_adj_min=round(1846*per_stock/60/succ, 1) if per_stock and succ else None,
        untouched1646_retry_adj_min=round(1646*per_stock/60/succ, 1) if per_stock and succ else None,
        est_note="serial latency_mean+1.0s; retry_adj divides by this-batch success rate; independence unverified"),
    formal_pass=0, kind="shard fetch data diagnostic, not backtest",
    trials="configs=1 backtest=0 params=0")
print("RESULT " + json.dumps({k: v for k, v in res.items() if k != "frame"}, ensure_ascii=False), flush=True)
print(f"BATCH3 attempted={len(attempted)}/500 http200={len(ok)} fail={len(fail)} not_fetched={len(notfetched)} with_sw={len(with_sw)} no_sw={len(no_sw)} empty={len(empty)} other={len(other)}", flush=True)
print(f"COVERAGE with_of_attempted={cov['with_of_attempted']} with_of_http200={cov['with_of_http200']}", flush=True)
if active is not None: print(f"ACTIVE {cov['active']}", flush=True)
print(f"REMAINING task1846_min={res['remaining']['task1846_min']} untouched1646_min={res['remaining']['untouched1646_min']} retry_adj1846={res['remaining']['task1846_retry_adj_min']}", flush=True)
with open(os.path.join(HERE, "sw_rows_2595.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["code", "VARYDATE", "F004V", "F005V", "F006V", "F007V"])
    for c in with_sw:
        for r in cache[c]["sw_rows"]:
            w.writerow([c, r["VARYDATE"], r["F004V"], r["F005V"], r["F006V"], r["F007V"]])
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=1)
print("DONE formal_pass=0", flush=True)
