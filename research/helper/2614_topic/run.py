#!/usr/bin/env python3
"""HELPER_TODO 2614: Shenwan shard batch 5, next 500 codes.
Order caliber: panel 3446 sorted by 6-digit code, exclude done600
(1560/1565) + pilot200 (2565) + batch2 500 (2582) + batch3 500 (2595) +
batch4 500 (2604), remaining 1146 untouched; systematic sample
step=1146/500=2.292, sample[i]=remaining[int(i*step)] (same caliber as
2565/2582/2595/2604; verified pilot/batch2/batch3/batch4 samples reproduce
exactly, batch5 overlap with all prior = 0). SAMPLE embedded
below so rerun needs no prior files. Interface identical to
2565/2582/2590: webapi.cninfo.com.cn/api/stock/p_stock2110, SW row
F002V==Shenwan standard, sdate=2009-12-27 edate=2026-12-14. Serial
INTERVAL=1.0s (2590 caliber), timeout=15s, one attempt per code,
STOP immediately on 403/429 (no bypass/retry storm). Resume
fetch_cache.json. Coverage calibers as 2590: with_sw/attempted,
with_sw/http200, active (panel stale proxy) attempted/http200.
Remaining after batch: task caliber 846 (=1346-500), arithmetic
untouched 646 (=1146-500). Data only, formal_pass=0.
"""
import base64, csv, json, math, os, subprocess, time
import urllib.parse, urllib.request, urllib.error
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "fetch_cache.json")
INTERVAL = 1.0; TIMEOUT = 15
SAMPLE = ['000005', '000010', '000017', '000023', '000029', '000036', '000042', '000055', '000061', '000068', '000090', '000155', '000301', '000402', '000409', '000417', '000422', '000488', '000505', '000511', '000518', '000524', '000530', '000536', '000542', '000549', '000555', '000561', '000568', '000573', '000586', '000592', '000599', '000606', '000613', '000623', '000630', '000650', '000659', '000666', '000673', '000682', '000692', '000703', '000710', '000718', '000725', '000733', '000748', '000755', '000762', '000776', '000785', '000791', '000797', '000807', '000813', '000821', '000828', '000836', '000851', '000862', '000877', '000883', '000893', '000901', '000909', '000917', '000923', '000932', '000939', '000952', '000962', '000968', '000973', '000981', '000990', '001201', '001215', '001221', '001237', '001266', '001285', '001308', '001316', '001330', '001359', '001381', '001389', '001399', '002001', '002006', '002013', '002020', '002026', '002032', '002038', '002044', '002049', '002054', '002063', '002068', '002075', '002081', '002089', '002095', '002101', '002110', '002115', '002120', '002127', '002132', '002139', '002145', '002151', '002157', '002162', '002169', '002174', '002179', '002189', '002195', '002201', '002208', '002214', '002220', '002225', '002233', '002238', '002244', '002250', '002256', '002264', '002269', '002275', '002283', '002289', '002297', '002302', '002307', '002313', '002319', '002326', '002332', '002338', '002345', '002352', '002360', '002367', '002372', '002378', '002384', '002390', '002395', '002402', '002411', '002416', '002422', '002429', '002434', '002440', '002447', '002454', '002459', '002464', '002472', '002477', '002484', '002491', '002496', '002502', '002507', '002515', '002520', '002527', '002535', '002541', '002547', '002554', '002560', '002567', '002573', '002583', '002588', '002593', '002600', '002605', '002611', '002616', '002623', '002630', '002638', '002647', '002654', '002660', '002666', '002672', '002680', '002685', '002697', '002705', '002711', '002719', '002727', '002733', '002739', '002748', '002756', '002763', '002772', '002782', '002788', '002797', '002808', '002818', '002824', '002831', '002840', '002847', '002852', '002866', '002875', '002881', '002889', '002897', '002905', '002913', '002925', '002931', '002937', '002947', '002957', '002966', '002978', '002988', '002995', '003005', '003019', '003031', '003040', '600005', '600010', '600018', '600023', '600030', '600037', '600051', '600059', '600064', '600070', '600077', '600083', '600090', '600096', '600103', '600110', '600115', '600123', '600129', '600136', '600146', '600155', '600162', '600168', '600176', '600184', '600189', '600196', '600203', '600209', '600216', '600222', '600229', '600236', '600243', '600252', '600258', '600265', '600271', '600277', '600284', '600291', '600298', '600303', '600309', '600317', '600323', '600331', '600338', '600346', '600354', '600359', '600367', '600372', '600378', '600387', '600392', '600399', '600408', '600418', '600425', '600435', '600449', '600460', '600468', '600479', '600485', '600491', '600498', '600505', '600512', '600518', '600526', '600531', '600537', '600549', '600556', '600563', '600569', '600577', '600584', '600589', '600597', '600602', '600608', '600614', '600622', '600630', '600635', '600641', '600651', '600656', '600664', '600674', '600679', '600685', '600692', '600701', '600706', '600713', '600723', '600730', '600737', '600743', '600748', '600757', '600764', '600770', '600777', '600783', '600791', '600797', '600804', '600810', '600817', '600823', '600831', '600838', '600845', '600854', '600863', '600869', '600875', '600881', '600888', '600895', '600901', '600917', '600927', '600935', '600961', '600969', '600977', '600982', '600989', '600996', '601001', '601009', '601016', '601022', '601059', '601083', '601099', '601108', '601118', '601133', '601155', '601169', '601188', '601211', '601226', '601238', '601318', '601333', '601369', '601399', '601518', '601568', '601599', '601608', '601628', '601668', '601689', '601702', '601766', '601801', '601825', '601860', '601877', '601886', '601901', '601928', '601956', '601968', '601989', '601998', '603005', '603014', '603026', '603035', '603045', '603056', '603068', '603077', '603083', '603097', '603105', '603111', '603120', '603126', '603132', '603156', '603167', '603175', '603186', '603197', '603203', '603212', '603222', '603230', '603238', '603260', '603278', '603288', '603297', '603308', '603318', '603327', '603336', '603348', '603360', '603370', '603381', '603390', '603396', '603408', '603448', '603477', '603507', '603527', '603536', '603558', '603569', '603590', '603600', '603607', '603618', '603638', '603658', '603666', '603680', '603689', '603707', '603721', '603733', '603767', '603779', '603806', '603823', '603855', '603867', '603877', '603885', '603893', '603906', '603918', '603929', '603956', '603977', '603989', '603998', '605020', '605090', '605117', '605179', '605266', '605299', '605358', '605499', '605589']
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
print(f"FRAME panel=3446 done600=600 pilot200=200 batch2=500 batch3=500 batch4=500 remaining_before=1146 sample=500 step=2.292 cached={len(cache)} interval={INTERVAL} timeout={TIMEOUT}", flush=True)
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
res = dict(frame=dict(panel=3446, done600=600, pilot200=200, batch2_500=500, batch3_500=500, batch4_500=500,
        remaining_before_batch=1146, sample_n=500, step=2.292,
        sampling="sorted panel excl done600+pilot200+batch2+batch3+batch4, systematic step (2565/2582/2595/2604 caliber), overlap_prior=0",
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
    remaining=dict(task_caliber=846, arithmetic_untouched=646,
        note="846=1346-500 task caliber; 646=1146-500 arithmetic untouched; done600 coverage unverified",
        per_stock_wall_s=per_stock,
        task846_min=round(846*per_stock/60, 1) if per_stock else None,
        untouched646_min=round(646*per_stock/60, 1) if per_stock else None,
        task846_retry_adj_min=round(846*per_stock/60/succ, 1) if per_stock and succ else None,
        untouched646_retry_adj_min=round(646*per_stock/60/succ, 1) if per_stock and succ else None,
        est_note="serial latency_mean+1.0s; retry_adj divides by this-batch success rate; independence unverified"),
    formal_pass=0, kind="shard fetch data diagnostic, not backtest",
    trials="configs=1 backtest=0 params=0")
print("RESULT " + json.dumps({k: v for k, v in res.items() if k != "frame"}, ensure_ascii=False), flush=True)
print(f"BATCH5 attempted={len(attempted)}/500 http200={len(ok)} fail={len(fail)} not_fetched={len(notfetched)} with_sw={len(with_sw)} no_sw={len(no_sw)} empty={len(empty)} other={len(other)}", flush=True)
print(f"COVERAGE with_of_attempted={cov['with_of_attempted']} with_of_http200={cov['with_of_http200']}", flush=True)
if active is not None: print(f"ACTIVE {cov['active']}", flush=True)
print(f"REMAINING task846_min={res['remaining']['task846_min']} untouched646_min={res['remaining']['untouched646_min']} retry_adj846={res['remaining']['task846_retry_adj_min']}", flush=True)
with open(os.path.join(HERE, "sw_rows_2614.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["code", "VARYDATE", "F004V", "F005V", "F006V", "F007V"])
    for c in with_sw:
        for r in cache[c]["sw_rows"]:
            w.writerow([c, r["VARYDATE"], r["F004V"], r["F005V"], r["F006V"], r["F007V"]])
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=1)
print("DONE formal_pass=0", flush=True)
