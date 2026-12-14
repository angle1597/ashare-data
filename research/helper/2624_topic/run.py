#!/usr/bin/env python3
"""HELPER_TODO 2624: Shenwan shard batch 6, next 500 codes after 2614.
Order caliber: panel 3446 sorted by 6-digit code, exclude done600
(1560/1565) + pilot200 (2565) + batch2 500 (2582) + batch3 500 (2595) +
batch4 500 (2604) + batch5 500 (2614); chain recomputed locally and
batch3/batch4/batch5 samples reproduce embedded SAMPLE exactly, leaving
arithmetic untouched 646 (2622 caliber: cumulative attempted 2200,
task caliber 846 incl pilot200 double-count). Batch6 systematic sample
step=646/500=1.292, sample[i]=remaining646[int(i*step)], overlap with
attempted2200 = 0 and with done600 = 0. SAMPLE embedded below so rerun
needs no prior files. Interface identical to 2614: webapi.cninfo.com.cn
/api/stock/p_stock2110, SW row F002V==Shenwan standard,
sdate=2009-12-27 edate=2026-12-14. Serial INTERVAL=1.0s, timeout=15s,
one attempt per code, STOP immediately on 403/429 (no bypass/retry
storm). Resume fetch_cache.json. Coverage calibers as 2614:
with_sw/attempted, with_sw/http200, active (panel stale proxy)
attempted/http200. Remaining after batch: task caliber 346 (=846-500),
arithmetic untouched 146 (=646-500). Data only, formal_pass=0.
"""
import base64, csv, json, math, os, subprocess, time
import urllib.parse, urllib.request, urllib.error
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "fetch_cache.json")
INTERVAL = 1.0; TIMEOUT = 15
SAMPLE = ['000006', '000011', '000018', '000024', '000030', '000037', '000043', '000056', '000062', '000069', '000096', '000156', '000333', '000403', '000410', '000418', '000423', '000498', '000506', '000513', '000519', '000525', '000531', '000537', '000543', '000550', '000556', '000562', '000569', '000578', '000587', '000593', '000600', '000608', '000615', '000625', '000631', '000651', '000661', '000667', '000676', '000683', '000693', '000705', '000711', '000719', '000726', '000735', '000750', '000756', '000763', '000777', '000786', '000792', '000798', '000809', '000815', '000822', '000829', '000837', '000852', '000863', '000878', '000885', '000895', '000902', '000910', '000918', '000925', '000933', '000948', '000956', '000963', '000969', '000975', '000982', '000993', '001203', '001216', '001222', '001238', '001267', '001286', '001309', '001317', '001337', '001365', '001382', '001390', '001696', '002002', '002007', '002014', '002021', '002027', '002033', '002039', '002045', '002050', '002055', '002064', '002069', '002076', '002083', '002090', '002096', '002102', '002111', '002116', '002121', '002128', '002133', '002141', '002146', '002152', '002158', '002163', '002170', '002175', '002180', '002190', '002196', '002202', '002209', '002215', '002221', '002226', '002234', '002239', '002245', '002251', '002258', '002265', '002270', '002276', '002284', '002290', '002298', '002303', '002308', '002314', '002320', '002327', '002333', '002339', '002347', '002353', '002361', '002368', '002373', '002379', '002385', '002391', '002396', '002405', '002412', '002417', '002423', '002430', '002435', '002441', '002448', '002455', '002460', '002465', '002473', '002478', '002485', '002492', '002497', '002503', '002508', '002516', '002521', '002528', '002536', '002542', '002548', '002555', '002561', '002568', '002576', '002584', '002589', '002594', '002601', '002606', '002612', '002617', '002624', '002632', '002639', '002648', '002655', '002661', '002667', '002673', '002681', '002688', '002698', '002706', '002712', '002721', '002728', '002734', '002740', '002749', '002757', '002765', '002773', '002783', '002790', '002801', '002810', '002819', '002825', '002832', '002841', '002848', '002858', '002867', '002876', '002882', '002891', '002898', '002906', '002915', '002926', '002932', '002938', '002948', '002958', '002967', '002979', '002989', '002996', '003006', '003020', '003032', '003042', '600006', '600011', '600019', '600025', '600031', '600038', '600053', '600060', '600066', '600071', '600078', '600084', '600091', '600098', '600104', '600111', '600116', '600125', '600130', '600138', '600148', '600157', '600163', '600169', '600177', '600185', '600190', '600197', '600205', '600210', '600217', '600223', '600230', '600237', '600246', '600253', '600259', '600266', '600272', '600278', '600285', '600292', '600299', '600305', '600310', '600318', '600325', '600332', '600339', '600348', '600355', '600360', '600368', '600373', '600379', '600388', '600393', '600400', '600409', '600419', '600426', '600436', '600452', '600461', '600469', '600480', '600486', '600493', '600499', '600506', '600513', '600519', '600527', '600532', '600540', '600550', '600557', '600565', '600570', '600578', '600585', '600590', '600598', '600603', '600609', '600616', '600623', '600631', '600636', '600642', '600652', '600657', '600665', '600675', '600680', '600686', '600693', '600702', '600707', '600715', '600725', '600731', '600738', '600744', '600750', '600758', '600765', '600771', '600779', '600784', '600792', '600798', '600805', '600811', '600818', '600824', '600832', '600839', '600848', '600855', '600864', '600870', '600876', '600882', '600890', '600896', '600903', '600918', '600928', '600938', '600963', '600970', '600978', '600984', '600990', '600997', '601002', '601010', '601018', '601026', '601061', '601088', '601100', '601111', '601121', '601136', '601156', '601177', '601198', '601212', '601228', '601258', '601319', '601336', '601375', '601456', '601519', '601577', '601600', '601609', '601633', '601669', '601696', '601717', '601777', '601808', '601827', '601865', '601878', '601888', '601908', '601929', '601958', '601969', '601990', '603000', '603007', '603015', '603027', '603036', '603049', '603058', '603069', '603078', '603085', '603098', '603106', '603112', '603121', '603127', '603133', '603157', '603169', '603179', '603187', '603198', '603205', '603214', '603223', '603231', '603248', '603262', '603279', '603290', '603298', '603309', '603319', '603328', '603337', '603350', '603363', '603373', '603382', '603391', '603398', '603416', '603456', '603486', '603508', '603528', '603551', '603559', '603579', '603595', '603601', '603608', '603619', '603639', '603659', '603667', '603681', '603690', '603708', '603726', '603737', '603768', '603786', '603808', '603825', '603858', '603868', '603878', '603886', '603896', '603908', '603919', '603931', '603960', '603979', '603990', '603999', '605056', '605098', '605123', '605196', '605277', '605300', '605365', '605507', '605598']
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
print(f"FRAME panel=3446 done600=600 pilot200=200 batch2=500 batch3=500 batch4=500 batch5=500 attempted2200=2200 remaining_before=646 sample=500 step=1.292 cached={len(cache)} interval={INTERVAL} timeout={TIMEOUT}", flush=True)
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
res = dict(frame=dict(panel=3446, done600=600, pilot200=200, batch2_500=500, batch3_500=500, batch4_500=500, batch5_500=500, attempted2200=2200,
        remaining_before_batch=646, sample_n=500, step=1.292,
        sampling="sorted panel excl done600+pilot200+batch2+batch3+batch4+batch5 (chain recomputed, batch3/4/5 embedded SAMPLE reproduced exactly), systematic step 646/500, overlap_attempted2200=0, overlap_done600=0",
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
    remaining=dict(task_caliber=346, arithmetic_untouched=146,
        note="346=846-500 task caliber (incl pilot200 double-count, 2622 caliber); 146=646-500 arithmetic untouched; done600 coverage unverified",
        per_stock_wall_s=per_stock,
        task346_min=round(346*per_stock/60, 1) if per_stock else None,
        untouched146_min=round(146*per_stock/60, 1) if per_stock else None,
        task346_retry_adj_min=round(346*per_stock/60/succ, 1) if per_stock and succ else None,
        untouched146_retry_adj_min=round(146*per_stock/60/succ, 1) if per_stock and succ else None,
        est_note="serial latency_mean+1.0s; retry_adj divides by this-batch success rate; independence unverified"),
    formal_pass=0, kind="shard fetch data diagnostic, not backtest",
    trials="configs=1 backtest=0 params=0")
print("RESULT " + json.dumps({k: v for k, v in res.items() if k != "frame"}, ensure_ascii=False), flush=True)
print(f"BATCH6 attempted={len(attempted)}/500 http200={len(ok)} fail={len(fail)} not_fetched={len(notfetched)} with_sw={len(with_sw)} no_sw={len(no_sw)} empty={len(empty)} other={len(other)}", flush=True)
print(f"COVERAGE with_of_attempted={cov['with_of_attempted']} with_of_http200={cov['with_of_http200']}", flush=True)
if active is not None: print(f"ACTIVE {cov['active']}", flush=True)
print(f"REMAINING task346_min={res['remaining']['task346_min']} untouched146_min={res['remaining']['untouched146_min']} retry_adj346={res['remaining']['task346_retry_adj_min']}", flush=True)
with open(os.path.join(HERE, "sw_rows_2624.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["code", "VARYDATE", "F004V", "F005V", "F006V", "F007V"])
    for c in with_sw:
        for r in cache[c]["sw_rows"]:
            w.writerow([c, r["VARYDATE"], r["F004V"], r["F005V"], r["F006V"], r["F007V"]])
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=1)
print("DONE formal_pass=0", flush=True)
