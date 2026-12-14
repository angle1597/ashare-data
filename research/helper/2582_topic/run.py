#!/usr/bin/env python3
"""HELPER_TODO 2582: cninfo SW industry-change history shard batch 2.
Sample next 500 codes systematically from 3446 panel (cache_full5_v2 syms),
excluding 600 already fetched in 1560/1565 AND 200 pilot codes of 2565
(non-overlapping). Interface identical to 1560/2565:
webapi.cninfo.com.cn/api/stock/p_stock2110, SW row = F002V == Shenwan
standard, serial 0.5s interval, STOP on 403/429 (no bypass/retry storm).
RemoteDisconnected = recorded failure, ZERO retry this batch (<=1 allowed;
0 keeps 2565 comparability, failures queued for later shard). Reports
success/SW coverage, extrapolates remaining 2346 (task caliber 2846-500)
and 2146 untouched (3446-600-200-500). Data only: no backtest/params/scan.
Resume: fetch_cache.json in this dir; rerun skips all attempted codes (no re-network).
"""
import base64, csv, json, math, os, subprocess, time
import urllib.parse, urllib.request, urllib.error
from collections import Counter
from datetime import date
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
H = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
NPZ = os.path.expanduser("~/workspace/18w-work/data/cache_full5_v2.npz")
CACHE = os.path.join(HERE, "fetch_cache.json")
INTERVAL = 0.5
N_SAMPLE = 500

z = np.load(NPZ, allow_pickle=True)
syms = [str(s) for s in z["syms"]]
panel = sorted(s[-6:] for s in syms)
assert len(panel) == 3446, len(panel)
done600 = set()
for p in [f"{H}/helper-1157-1213/1560_task/sw_rows_1560.csv",
          f"{H}/helper-1217-1213/1565_task/sw_rows_1565.csv"]:
    done600 |= {r["code"] for r in csv.DictReader(open(p))}
pilot200 = set(json.load(open(f"{H}/helper-1327/2565_topic/results.json"))["frame"]["sample_codes"])
assert len(pilot200) == 200 and not (pilot200 & done600)
remaining = [c for c in panel if c not in done600 and c not in pilot200]
step = len(remaining) / N_SAMPLE
sample = [remaining[int(i * step)] for i in range(N_SAMPLE)]
assert len(set(sample)) == N_SAMPLE
print(f"FRAME panel={len(panel)} done600={len(done600)} pilot200={len(pilot200)} remaining={len(remaining)} "
      f"sample={len(sample)} step={step:.3f} prefix={dict(sorted(Counter(c[:3] for c in sample).items()))}", flush=True)
print(f"SAMPLE first5={sample[:5]} last5={sample[-5:]}", flush=True)

cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
print(f"RESUME cached={len(cache)}", flush=True)

def enckey():
    key = b"1234567887654321"
    p = subprocess.run(["openssl", "enc", "-aes-128-cbc", "-K", key.hex(), "-iv", key.hex()],
                       input=str(int(time.time())).encode(), capture_output=True)
    return base64.b64encode(p.stdout).decode()

stopped = None; fetched = 0; t0 = time.time()
todo = [c for c in sample if c not in cache]  # failures recorded, not retried; cached rerun = no network
print(f"TODO fetch={len(todo)}", flush=True)
for i, c in enumerate(todo):
    url = "https://webapi.cninfo.com.cn/api/stock/p_stock2110?" + urllib.parse.urlencode(
        {"scode": c, "sdate": "2009-12-27", "edate": "2026-12-14"})
    req = urllib.request.Request(url, data=b"", headers={
        "Accept-Enckey": enckey(), "Referer": "https://webapi.cninfo.com.cn/",
        "Origin": "https://webapi.cninfo.com.cn", "User-Agent": "Mozilla/5.0",
        "X-Requested-With": "XMLHttpRequest"})
    ts = time.time()
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read(); status = resp.status
    except urllib.error.HTTPError as e:
        lat = time.time() - ts
        print(f"HTTPERR http={e.code} code={c} lat_s={lat:.3f} fetched_this_run={fetched}", flush=True)
        cache[c] = dict(http=e.code, latency_s=round(lat, 3), err=f"HTTPError:{e.code}")
        json.dump(cache, open(CACHE, "w"), ensure_ascii=False)
        fetched += 1
        if e.code in (403, 429):
            stopped = e.code
            print(f"STOP http={e.code} (403/429 rule: stop, no bypass/retry)", flush=True)
            break
        if i + 1 < len(todo): time.sleep(INTERVAL)
        continue
    except Exception as e:
        lat = time.time() - ts
        print(f"ERR code={c} {type(e).__name__}:{e} lat_s={lat:.3f}", flush=True)
        cache[c] = dict(http="ERR", latency_s=round(lat, 3), err=f"{type(e).__name__}:{e}")
        json.dump(cache, open(CACHE, "w"), ensure_ascii=False)
        fetched += 1
        if i + 1 < len(todo): time.sleep(INTERVAL)
        continue
    lat = time.time() - ts
    try:
        payload = json.loads(body); recs = payload.get("records") or []
    except Exception as e:
        recs = []; payload = {}
        print(f"PARSE_ERR code={c} {e} bytes={len(body)}", flush=True)
    sw = sorted([x for x in recs if x.get("F002V") == "申银万国行业分类标准"],
                key=lambda x: x.get("VARYDATE") or "")
    cache[c] = dict(http=status, latency_s=round(lat, 3), bytes=len(body),
        records=len(recs),
        standards=dict(Counter(x.get("F002V") or "" for x in recs)),
        record_keys=sorted(recs[0].keys()) if recs else [],
        sw_rows=[dict(VARYDATE=x.get("VARYDATE") or "", F004V=x.get("F004V") or "",
                      F005V=x.get("F005V") or "", F006V=x.get("F006V") or "",
                      F007V=x.get("F007V") or "") for x in sw],
        all_varydates=sorted(x.get("VARYDATE") or "" for x in recs))
    json.dump(cache, open(CACHE, "w"), ensure_ascii=False)
    fetched += 1
    if fetched % 50 == 0 or fetched == len(todo):
        print(f"PROGRESS fetched_this_run={fetched}/{len(todo)} code={c} elapsed_s={time.time()-t0:.1f}", flush=True)
    if i + 1 < len(todo): time.sleep(INTERVAL)
elapsed = time.time() - t0
print(f"FETCH this_run={fetched} stopped_http={stopped} elapsed_s={elapsed:.2f}", flush=True)

# --- analysis over sample (cache) ---
rows = [cache[c] for c in sample if c in cache]
ok = [c for c in sample if cache.get(c, {}).get("http") == 200]
fail = [c for c in sample if c in cache and cache[c].get("http") != 200]
notfetched = [c for c in sample if c not in cache]
with_sw = [c for c in ok if cache[c].get("sw_rows")]
no_sw = [c for c in ok if not cache[c].get("sw_rows")]
empty_rec = [c for c in ok if cache[c].get("records") == 0]
lats = sorted(cache[c]["latency_s"] for c in ok)
def q(a, p): return round(a[min(len(a)-1, int(p*len(a)))], 3) if a else None
lat_mean = round(sum(lats)/len(lats), 3) if lats else None
per_stock_wall = round((lat_mean + INTERVAL), 3) if lat_mean else None  # serial: latency+interval
def wilson(k, n):
    if n == 0: return [None, None]
    p = k/n; d = 1 + 1.96**2/n
    c = (p + 1.96**2/(2*n))/d; h = 1.96*math.sqrt(p*(1-p)/n + 1.96**2/(4*n*n))/d
    return [round(max(0, c-h), 4), round(min(1, c+h), 4)]
sw_all = [(c, r) for c in with_sw for r in cache[c]["sw_rows"]]
vd = [r["VARYDATE"] for _, r in sw_all if r["VARYDATE"]]
vd_counter = Counter(vd)
firsts = sorted(cache[c]["sw_rows"][0]["VARYDATE"] for c in with_sw if cache[c]["sw_rows"][0]["VARYDATE"])
weekday = Counter()
for d in vd:
    try: weekday[date.fromisoformat(d[:10]).weekday()] += 1
    except Exception: pass
menlei_last = Counter(cache[c]["sw_rows"][-1]["F004V"] for c in with_sw)
res = dict(
    frame=dict(panel=3446, done600=len(done600), pilot200=len(pilot200), remaining_before_batch=len(remaining),
               untouched_after_batch=len(remaining)-N_SAMPLE, task_caliber_remaining=2346, overlap_with_pilot=len(set(sample)&pilot200), overlap_with_done600=len(set(sample)&done600),
               sample_n=N_SAMPLE, sampling="systematic step over sorted codes excl done600+pilot200 (2565 caliber, non-overlapping)", retry_policy="RemoteDisconnected recorded, 0 retry this batch",
               sample_prefix=dict(sorted(Counter(c[:3] for c in sample).items())),
               sample_codes=sample),
    fetch=dict(attempted=len(rows), http200=len(ok), failed=len(fail),
               fail_codes=fail, fail_detail={c: cache[c].get("err") for c in fail},
               not_fetched=len(notfetched), stopped_http=stopped,
               success_rate=round(len(ok)/len(rows), 4) if rows else None,
               failure_rate=round(len(fail)/len(rows), 4) if rows else None,
               failure_rate_wilson95=wilson(len(fail), len(rows)),
               elapsed_this_run_s=round(elapsed, 2), fetched_this_run=fetched,
               interval_s=INTERVAL,
               latency_s=dict(mean=lat_mean, median=q(lats, .5), p90=q(lats, .9),
                              max=max(lats) if lats else None, min=min(lats) if lats else None),
               bytes_total=sum(cache[c].get("bytes", 0) for c in ok),
               bytes_per_stock_mean=round(sum(cache[c].get("bytes",0) for c in ok)/len(ok),1) if ok else None),
    coverage=dict(with_sw=len(with_sw), no_sw=len(no_sw), no_sw_codes=no_sw,
                  empty_records=len(empty_rec), empty_codes=empty_rec,
                  with_sw_rate_of_ok=round(len(with_sw)/len(ok), 4) if ok else None,
                  with_sw_wilson95=wilson(len(with_sw), len(ok))),
    sw_rows=dict(total=len(sw_all),
                 per_stock_mean=round(len(sw_all)/len(with_sw), 3) if with_sw else None,
                 multi_row_stocks=sum(1 for c in with_sw if len(cache[c]["sw_rows"]) > 1),
                 varydate_min=min(vd) if vd else None, varydate_max=max(vd) if vd else None,
                 top_varydates=vd_counter.most_common(10),
                 share_2021_07_30=round(vd_counter.get("2021-07-30", 0)/len(vd), 4) if vd else None,
                 stocks_with_2021_07_30=sum(1 for c in with_sw
                     if any(r["VARYDATE"] == "2021-07-30" for r in cache[c]["sw_rows"])),
                 weekday_mon0=dict(sorted(weekday.items())),
                 weekend_share=round((weekday.get(5,0)+weekday.get(6,0))/len(vd), 4) if vd else None,
                 first_varydate_median=firsts[len(firsts)//2] if firsts else None,
                 first_le_2021_07_30=sum(1 for d in firsts if d <= "2021-07-30"),
                 menlei_last_distinct=len(menlei_last),
                 menlei_last_top=menlei_last.most_common(10)),
    standards_total=dict(Counter({k: sum(cache[c].get("standards", {}).get(k, 0) for c in ok)
                                  for k in set().union(*[set(cache[c].get("standards", {})) for c in ok])}) if ok else {}),
    record_keys_example=next((cache[c]["record_keys"] for c in ok if cache[c].get("record_keys")), []),
    extrapolate=dict(per_stock_wall_s=per_stock_wall,
        full_3446_min=round(3446*per_stock_wall/60, 1) if per_stock_wall else None,
        remaining_2346_task_caliber_min=round(2346*per_stock_wall/60, 1) if per_stock_wall else None,
        remaining_2146_untouched_min=round(2146*per_stock_wall/60, 1) if per_stock_wall else None,
        remaining_2346_retry_adj_min=round(2346*per_stock_wall/60/(len(ok)/len(rows)),1) if per_stock_wall and rows and ok else None,
        remaining_2146_retry_adj_min=round(2146*per_stock_wall/60/(len(ok)/len(rows)),1) if per_stock_wall and rows and ok else None,
        floor_interval_only_3446_min=round(3446*INTERVAL/60, 1),
        note="serial latency_mean+0.5s interval; excludes retries/parse/acceptance; failure/no-SW rates from pilot, Wilson95 in fetch/coverage"),
    varydate_semantics="未核实官方定义; 证据见sw_rows.top_varydates/share_2021_07_30/weekend_share: 若高度集中单一日期则更像分类版本生效/实施日而非逐股公告日, 仅为推断",
    formal_pass=0, kind="数据分片拉取非回测", trials="batch_configs=1 backtest=0 params=0")
print("RESULT " + json.dumps({k: v for k, v in res.items() if k != "frame"}, ensure_ascii=False), flush=True)
print(f"COVER http200={len(ok)}/{len(rows)} fail={len(fail)} not_fetched={len(notfetched)} "
      f"with_sw={len(with_sw)} no_sw={len(no_sw)} empty_rec={len(empty_rec)}", flush=True)
print(f"LAT mean={lat_mean} median={q(lats,.5)} p90={q(lats,.9)} max={max(lats) if lats else None} "
      f"per_stock_wall={per_stock_wall}s full3446_min={res['extrapolate']['full_3446_min']} "
      f"remaining2346_min={res['extrapolate']['remaining_2346_task_caliber_min']} remaining2146_min={res['extrapolate']['remaining_2146_untouched_min']}", flush=True)
print(f"VARYDATE total_sw_rows={len(sw_all)} top={vd_counter.most_common(5)} "
      f"share20210730={res['sw_rows']['share_2021_07_30']} weekend_share={res['sw_rows']['weekend_share']} "
      f"first_median={res['sw_rows']['first_varydate_median']}", flush=True)
with open(os.path.join(HERE, "sw_rows_2582.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["code","VARYDATE","F004V","F005V","F006V","F007V"])
    for c in with_sw:
        for r in cache[c]["sw_rows"]:
            w.writerow([c, r["VARYDATE"], r["F004V"], r["F005V"], r["F006V"], r["F007V"]])
res["cumulative_2565_2582"] = dict(attempted=200+len(rows), http200=159+len(ok),
    with_sw=129+len(with_sw), note="2565 pilot 200/159/129 + this batch; done600 excluded from both")
print(f"CUMULATIVE attempted={res['cumulative_2565_2582']['attempted']} http200={res['cumulative_2565_2582']['http200']} with_sw={res['cumulative_2565_2582']['with_sw']}", flush=True)
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=1)
print("DONE formal_pass=0", flush=True)
