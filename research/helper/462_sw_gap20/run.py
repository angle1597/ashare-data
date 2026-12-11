#!/usr/bin/env python3
"""462: re-pull cninfo F002V composition for the 20 active SW-gap stocks (457 B/C).

Source list: 457 sw_gap27.csv categories B_active_records4 + C_active_records5_6
(assert 20). Fetch method identical to 452 run.py: webapi.cninfo.com.cn
/api/stock/p_stock2110, sdate=2009-12-27 edate=2026-12-12, Accept-Enckey AES
header via openssl, 0.5s interval, serial, STOP on any HTTP error (403/429
rule: stop source, no bypass/retry). SW row = F002V == 申银万国行业分类标准
(452 definition). Saves per-record F002V/VARYDATE/F003V/F004V to
records_f002v.csv and per-stock composition to composition20.csv.
Coverage <90% (457) => no industry conclusion. Paper only, local only.
"""
import base64, csv, hashlib, json, os, subprocess, time, urllib.parse
import urllib.request, urllib.error
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
GAP457 = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-0717/457_sw_gap/sw_gap27.csv")
INTERVAL = 0.5
SW_NAME = "申银万国行业分类标准"

print(f"MANIFEST {GAP457} sha256={hashlib.sha256(open(GAP457,'rb').read()).hexdigest()} "
      f"bytes={os.path.getsize(GAP457)}")
rows457 = list(csv.DictReader(open(GAP457, encoding="utf-8")))
active = [r for r in rows457 if r["category"].startswith(("B_", "C_"))]
active.sort(key=lambda r: r["code"])
codes = [r["code"] for r in active]
prev_records = {r["code"]: int(r["records"]) for r in active}
print(f"FUNNEL gap27={len(rows457)} active_BC={len(active)} "
      f"B={sum(r['category'].startswith('B_') for r in active)} "
      f"C={sum(r['category'].startswith('C_') for r in active)} codes={','.join(codes)}")
assert len(active) == 20, "457 B/C must be 20, abort before fetch"
assert all(int(r["sw_rows"]) == 0 and not r["delisted_outDate"] for r in active)

def enckey():
    key = b"1234567887654321"
    p = subprocess.run(["openssl", "enc", "-aes-128-cbc", "-K", key.hex(), "-iv", key.hex()],
                       input=str(int(time.time())).encode(), capture_output=True)
    return base64.b64encode(p.stdout).decode()

results, stopped = {}, None
t0 = time.time(); total_bytes = 0
for i, c in enumerate(codes):
    url = "https://webapi.cninfo.com.cn/api/stock/p_stock2110?" + urllib.parse.urlencode(
        {"scode": c, "sdate": "2009-12-27", "edate": "2026-12-12"})
    req = urllib.request.Request(url, data=b"", headers={
        "Accept-Enckey": enckey(), "Referer": "https://webapi.cninfo.com.cn/",
        "Origin": "https://webapi.cninfo.com.cn", "User-Agent": "Mozilla/5.0",
        "X-Requested-With": "XMLHttpRequest"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read(); status = resp.status
    except urllib.error.HTTPError as e:
        print(f"STOP http={e.code} code={c} at_i={i} (403/429 rule: stop source, no bypass/retry)")
        stopped = e.code; break
    except Exception as e:
        print(f"ERR code={c} {type(e).__name__}:{e}")
        results[c] = dict(ok=False, recs=[], bytes=0); time.sleep(INTERVAL); continue
    total_bytes += len(body)
    try:
        payload = json.loads(body); recs = payload.get("records") or []
    except Exception as e:
        print(f"PARSE_ERR code={c} {type(e).__name__}:{e} bytes={len(body)}")
        recs = []
    results[c] = dict(ok=(status == 200), recs=recs, bytes=len(body))
    comp = Counter((x.get("F002V") or "<EMPTY>") for x in recs)
    sw = [x for x in recs if x.get("F002V") == SW_NAME]
    print(f"ROW {c} http={status} records={len(recs)} prev_records457={prev_records[c]} "
          f"delta={len(recs)-prev_records[c]} sw_rows={len(sw)} bytes={len(body)} "
          f"f002v_comp={dict(sorted(comp.items()))}")
    for x in sorted(recs, key=lambda z: (z.get("F002V") or "", z.get("VARYDATE") or "")):
        print(f"  REC {c} F002V={x.get('F002V')} VARYDATE={x.get('VARYDATE')} "
              f"F003V={x.get('F003V')} F004V={x.get('F004V')}")
    if i + 1 < len(codes):
        time.sleep(INTERVAL)
elapsed = time.time() - t0
done = [c for c in codes if c in results and results[c]["ok"]]
print(f"FETCH attempted={len(results)} ok={len(done)}/{len(codes)} stopped_http={stopped} "
      f"elapsed_s={elapsed:.2f} total_bytes={total_bytes} interval_s={INTERVAL}")

# aggregate composition over fetched-ok stocks only
all_recs = [(c, x) for c in done for x in results[c]["recs"]]
by_std_rows = Counter((x.get("F002V") or "<EMPTY>") for _, x in all_recs)
by_std_stocks = Counter()
for c in done:
    for s in {(x.get("F002V") or "<EMPTY>") for x in results[c]["recs"]}:
        by_std_stocks[s] += 1
print(f"COMPOSITION total_records={len(all_recs)} distinct_F002V={len(by_std_rows)}")
for s in sorted(by_std_rows):
    print(f"STD F002V={s} rows={by_std_rows[s]} stocks_with={by_std_stocks[s]}/{len(done)}")
keys = Counter()
for _, x in all_recs:
    keys.update(x.keys())
print(f"RECORD_KEYS {dict(sorted(keys.items()))}")
sw_stocks = [c for c in done if any(x.get("F002V") == SW_NAME for x in results[c]["recs"])]
print(f"SW_NOW stocks_with_sw_row={len(sw_stocks)}/{len(done)} codes={','.join(sw_stocks) or 'NONE'}")
rec_dist = Counter(len(results[c]["recs"]) for c in done)
print(f"RECORDS_DIST_NOW {dict(sorted(rec_dist.items()))} "
      f"match_prev457={sum(len(results[c]['recs'])==prev_records[c] for c in done)}/{len(done)}")
# per-stock standard-set patterns
patterns = Counter()
for c in done:
    patterns["|".join(sorted({(x.get("F002V") or "<EMPTY>") for x in results[c]["recs"]}))] += 1
for pat, n in patterns.most_common():
    print(f"PATTERN n={n} standards={pat}")
# varydate range per standard
for s in sorted(by_std_rows):
    ds = sorted((x.get("VARYDATE") or "") for _, x in all_recs if (x.get("F002V") or "<EMPTY>") == s)
    print(f"STD_DATES F002V={s} min={ds[0] if ds else 'NONE'} max={ds[-1] if ds else 'NONE'}")

with open(f"{HERE}/records_f002v.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["code", "prev_records457", "records_now", "F002V", "VARYDATE", "F003V", "F004V"])
    for c in codes:
        for x in sorted(results.get(c, {}).get("recs", []),
                        key=lambda z: (z.get("F002V") or "", z.get("VARYDATE") or "")):
            w.writerow([c, prev_records[c], len(results[c]["recs"]),
                        x.get("F002V"), x.get("VARYDATE"), x.get("F003V"), x.get("F004V")])
with open(f"{HERE}/composition20.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["code", "category457", "first_entry", "prev_records457", "records_now",
                "sw_rows_now", "f002v_composition", "cause"])
    cat = {r["code"]: (r["category"], r["first_entry"]) for r in active}
    for c in codes:
        recs = results.get(c, {}).get("recs", [])
        comp = Counter((x.get("F002V") or "<EMPTY>") for x in recs)
        w.writerow([c, cat[c][0], cat[c][1], prev_records[c],
                    len(recs) if c in results else "",
                    sum(x.get("F002V") == SW_NAME for x in recs) if c in results else "",
                    ";".join(f"{k}:{v}" for k, v in sorted(comp.items())),
                    "UNVERIFIED_why_no_sw_row" if c in done and not any(
                        x.get("F002V") == SW_NAME for x in recs) else "see_report"])
print(f"CSV records_f002v.csv rows={len(all_recs)} composition20.csv rows={len(codes)}")
print("CITED457 stock_cov=204/231=0.8831 signal_cov=220/247=0.8907 strict_pit=211/247=0.8543 "
      "active20_records_median=4.0 range=4-6 covered_records_median=9.0")
print("RULE coverage<90% => no industry conclusion; why cninfo lacks SW row for these = UNVERIFIED "
      "unless composition itself shows it")
print("NOTE paper only; local only; no repo push; HELPER_TODO untouched")
