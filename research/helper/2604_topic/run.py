#!/usr/bin/env python3
"""HELPER_TODO 2604: Shenwan shard batch 4, next 500 codes.
Order caliber: panel 3446 sorted by 6-digit code, exclude done600
(1560/1565) + pilot200 (2565) + batch2 500 (2582) + batch3 500 (2595),
remaining 1646 untouched; systematic sample step=1646/500=3.292, sample[i]=
remaining[int(i*step)] (same caliber as 2565/2582/2595; verified pilot/batch2/batch3 samples reproduce exactly, batch4 overlap with all prior = 0). SAMPLE embedded
below so rerun needs no prior files. Interface identical to
2565/2582/2590: webapi.cninfo.com.cn/api/stock/p_stock2110, SW row
F002V==Shenwan standard, sdate=2009-12-27 edate=2026-12-14. Serial
INTERVAL=1.0s (2590 caliber), timeout=15s, one attempt per code,
STOP immediately on 403/429 (no bypass/retry storm). Resume
fetch_cache.json. Coverage calibers as 2590: with_sw/attempted,
with_sw/http200, active (panel stale proxy) attempted/http200.
Remaining after batch: task caliber 1346 (=1846-500), arithmetic
untouched 1146 (=1646-500). Data only, formal_pass=0.
"""
import base64, csv, json, math, os, subprocess, time
import urllib.parse, urllib.request, urllib.error
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "fetch_cache.json")
INTERVAL = 1.0; TIMEOUT = 15
SAMPLE = ['000004', '000009', '000015', '000022', '000028', '000035', '000040', '000050', '000060', '000066', '000089', '000153', '000159', '000401', '000408', '000416', '000421', '000429', '000504', '000510', '000517', '000523', '000528', '000534', '000541', '000547', '000554', '000559', '000567', '000572', '000585', '000591', '000598', '000603', '000612', '000622', '000629', '000636', '000657', '000665', '000672', '000681', '000690', '000701', '000709', '000717', '000723', '000729', '000739', '000753', '000760', '000768', '000783', '000790', '000796', '000806', '000812', '000818', '000826', '000835', '000850', '000861', '000876', '000882', '000888', '000900', '000908', '000915', '000922', '000930', '000938', '000951', '000961', '000967', '000972', '000980', '000989', '000998', '001213', '001220', '001236', '001257', '001279', '001301', '001314', '001325', '001358', '001376', '001388', '001395', '001979', '002005', '002010', '002019', '002025', '002031', '002037', '002043', '002048', '002053', '002062', '002067', '002073', '002080', '002087', '002094', '002100', '002108', '002114', '002119', '002126', '002131', '002137', '002144', '002150', '002156', '002161', '002168', '002173', '002178', '002185', '002194', '002199', '002206', '002213', '002219', '002224', '002232', '002237', '002243', '002249', '002255', '002262', '002268', '002274', '002281', '002288', '002296', '002301', '002306', '002312', '002318', '002324', '002331', '002337', '002344', '002351', '002358', '002366', '002371', '002377', '002383', '002388', '002394', '002401', '002410', '002415', '002420', '002428', '002433', '002439', '002446', '002452', '002458', '002463', '002471', '002476', '002482', '002489', '002495', '002501', '002506', '002514', '002519', '002526', '002534', '002540', '002545', '002553', '002559', '002565', '002572', '002582', '002587', '002592', '002599', '002604', '002609', '002615', '002622', '002628', '002637', '002646', '002653', '002659', '002665', '002671', '002676', '002684', '002695', '002703', '002709', '002716', '002726', '002732', '002738', '002747', '002752', '002761', '002770', '002781', '002787', '002793', '002807', '002816', '002823', '002829', '002837', '002846', '002851', '002865', '002872', '002879', '002888', '002896', '002903', '002911', '002922', '002929', '002936', '002946', '002956', '002962', '002972', '002987', '002993', '003004', '003015', '003029', '003039', '600004', '600009', '600016', '600022', '600029', '600036', '600050', '600058', '600063', '600069', '600076', '600081', '600087', '600095', '600102', '600109', '600114', '600122', '600128', '600133', '600145', '600153', '600160', '600167', '600175', '600183', '600188', '600193', '600201', '600208', '600215', '600221', '600227', '600235', '600242', '600251', '600257', '600262', '600270', '600276', '600283', '600290', '600297', '600302', '600308', '600316', '600322', '600329', '600337', '600345', '600353', '600358', '600366', '600371', '600377', '600386', '600391', '600397', '600406', '600416', '600423', '600433', '600448', '600459', '600467', '600478', '600483', '600489', '600497', '600503', '600511', '600517', '600525', '600530', '600536', '600548', '600555', '600560', '600568', '600576', '600583', '600588', '600596', '600601', '600607', '600613', '600621', '600627', '600634', '600640', '600649', '600655', '600662', '600673', '600678', '600684', '600691', '600696', '600705', '600711', '600721', '600728', '600734', '600742', '600747', '600756', '600763', '600769', '600776', '600782', '600790', '600796', '600802', '600809', '600816', '600822', '600827', '600837', '600843', '600853', '600862', '600868', '600873', '600880', '600887', '600894', '600900', '600916', '600926', '600933', '600959', '600968', '600975', '600981', '600988', '600995', '601000', '601008', '601015', '601021', '601058', '601077', '601096', '601107', '601117', '601128', '601139', '601168', '601187', '601208', '601225', '601236', '601299', '601330', '601368', '601398', '601515', '601558', '601598', '601607', '601619', '601666', '601686', '601700', '601728', '601800', '601818', '601857', '601872', '601882', '601900', '601921', '601952', '601966', '601988', '601997', '603004', '603010', '603025', '603031', '603043', '603055', '603067', '603075', '603082', '603096', '603103', '603109', '603118', '603125', '603131', '603153', '603165', '603173', '603185', '603195', '603202', '603210', '603220', '603229', '603237', '603259', '603273', '603286', '603296', '603306', '603317', '603323', '603334', '603345', '603358', '603369', '603378', '603389', '603395', '603407', '603444', '603466', '603501', '603520', '603535', '603557', '603567', '603589', '603599', '603606', '603613', '603629', '603656', '603663', '603679', '603688', '603699', '603719', '603730', '603766', '603778', '603803', '603817', '603843', '603866', '603876', '603882', '603890', '603901', '603917', '603927', '603950', '603969', '603987', '603997', '605018', '605081', '605111', '605168', '605259', '605296', '605339', '605488', '605580']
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
print(f"FRAME panel=3446 done600=600 pilot200=200 batch2=500 batch3=500 remaining_before=1646 sample=500 step=3.292 cached={len(cache)} interval={INTERVAL} timeout={TIMEOUT}", flush=True)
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
res = dict(frame=dict(panel=3446, done600=600, pilot200=200, batch2_500=500, batch3_500=500,
        remaining_before_batch=1646, sample_n=500, step=3.292,
        sampling="sorted panel excl done600+pilot200+batch2+batch3, systematic step (2565/2582/2595 caliber), overlap_prior=0",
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
    remaining=dict(task_caliber=1346, arithmetic_untouched=1146,
        note="1346=1846-500 task caliber; 1146=1646-500 arithmetic untouched; done600 coverage unverified",
        per_stock_wall_s=per_stock,
        task1346_min=round(1346*per_stock/60, 1) if per_stock else None,
        untouched1146_min=round(1146*per_stock/60, 1) if per_stock else None,
        task1346_retry_adj_min=round(1346*per_stock/60/succ, 1) if per_stock and succ else None,
        untouched1146_retry_adj_min=round(1146*per_stock/60/succ, 1) if per_stock and succ else None,
        est_note="serial latency_mean+1.0s; retry_adj divides by this-batch success rate; independence unverified"),
    formal_pass=0, kind="shard fetch data diagnostic, not backtest",
    trials="configs=1 backtest=0 params=0")
print("RESULT " + json.dumps({k: v for k, v in res.items() if k != "frame"}, ensure_ascii=False), flush=True)
print(f"BATCH4 attempted={len(attempted)}/500 http200={len(ok)} fail={len(fail)} not_fetched={len(notfetched)} with_sw={len(with_sw)} no_sw={len(no_sw)} empty={len(empty)} other={len(other)}", flush=True)
print(f"COVERAGE with_of_attempted={cov['with_of_attempted']} with_of_http200={cov['with_of_http200']}", flush=True)
if active is not None: print(f"ACTIVE {cov['active']}", flush=True)
print(f"REMAINING task1346_min={res['remaining']['task1346_min']} untouched1146_min={res['remaining']['untouched1146_min']} retry_adj1346={res['remaining']['task1346_retry_adj_min']}", flush=True)
with open(os.path.join(HERE, "sw_rows_2604.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["code", "VARYDATE", "F004V", "F005V", "F006V", "F007V"])
    for c in with_sw:
        for r in cache[c]["sw_rows"]:
            w.writerow([c, r["VARYDATE"], r["F004V"], r["F005V"], r["F006V"], r["F007V"]])
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=1)
print("DONE formal_pass=0", flush=True)
