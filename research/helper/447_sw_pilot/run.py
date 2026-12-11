#!/usr/bin/env python3
"""447: cninfo per-stock industry-change pilot for Shenwan (SW) row coverage.
Endpoint: webapi.cninfo.com.cn/api/stock/p_stock2110 (akshare stock_industry_change_cninfo,
akshare 1.20.77 source inspected 2026-12-12). Accept-Enckey = AES-128-CBC(epoch_seconds,
key=iv=b'1234567887654321') base64, via openssl CLI (same as akshare cninfo.js getResCode1).
Sample: deterministic stratified main-board sample from local meta.csv (3397) x Sina proxy
mapped/unmapped x delisted(outDate)/active. Oversamples delisted+unmapped on purpose;
strata reported separately + meta-weighted panel estimate. 0.5s interval, stop on 403/429.
No fabricated mapping; coverage <90% => no industry conclusion.
"""
import base64, csv, json, os, random, subprocess, time, urllib.parse, urllib.request, urllib.error
from collections import Counter

H45 = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-45")
META = os.path.expanduser("~/workspace/18w-work/data/meta.csv")
INTERVAL = 0.5

meta = list(csv.DictReader(open(META, encoding="utf-8-sig")))
sina = {r["code"] for r in csv.DictReader(open(f"{H45}/sina_industry_members.csv", encoding="utf-8-sig"))
        if r["sector_name"] != "次新股"}
sw_l1 = [r["行业名称"] for r in csv.DictReader(open(f"{H45}/index_first_info_sw.csv", encoding="utf-8-sig"))]
code = lambda r: r["code"][-6:]
main = [r for r in meta if code(r)[:3] in ("600","601","603","605","000","001","002","003")]
print(f"FRAME meta_rows={len(meta)} main_board={len(main)} sina_mapped_excl_xingu={sum(code(r) in sina for r in main)} "
      f"unmapped={sum(code(r) not in sina for r in main)} delisted_outDate={sum(bool(r['outDate']) for r in main)} "
      f"SW_L1_names={len(sw_l1)} note=panel3446_vs_meta{len(main)}_diff_unverified")
strata = {}
for r in main:
    k = ("delisted" if r["outDate"] else "active", "mapped" if code(r) in sina else "unmapped")
    strata.setdefault(k, []).append(r)
for k in sorted(strata): print(f"STRATUM {k[0]}_{k[1]} frame_n={len(strata[k])}")
alloc = {("active","mapped"):20, ("active","unmapped"):20, ("delisted","mapped"):10, ("delisted","unmapped"):10}
rng = random.Random(447)
sample = []
for k in sorted(alloc):
    pool = sorted(strata[k], key=code)
    pick = rng.sample(pool, alloc[k])
    for r in pick: sample.append((k, r))
    print(f"SAMPLE {k[0]}_{k[1]} n={alloc[k]} codes={','.join(sorted(code(r) for r in pick))}")
print(f"SAMPLE total={len(sample)} seed=447 interval_s={INTERVAL}")

def enckey():
    key = b"1234567887654321"
    p = subprocess.run(["openssl","enc","-aes-128-cbc","-K",key.hex(),"-iv",key.hex()],
                       input=str(int(time.time())).encode(), capture_output=True)
    return base64.b64encode(p.stdout).decode()

results, stopped = [], None
t0 = time.time(); total_bytes = 0
for i, (k, r) in enumerate(sample):
    c = code(r)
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
        results.append(dict(stratum=k, code=c, ok=False, sw=[], n=0)); time.sleep(INTERVAL); continue
    total_bytes += len(body)
    try: recs = json.loads(body).get("records") or []
    except Exception: recs = []
    sw = [x for x in recs if x.get("F002V") == "申银万国行业分类标准"]
    sw_sorted = sorted(sw, key=lambda x: x.get("VARYDATE") or "")
    results.append(dict(stratum=k, code=c, ok=(status == 200), sw=sw_sorted, n=len(recs), bytes=len(body)))
    print(f"ROW {c} {k[0]}_{k[1]} http={status} records={len(recs)} sw_rows={len(sw)} "
          f"sw_first={sw_sorted[0]['VARYDATE'] if sw else 'NONE'} sw_last={sw_sorted[-1]['VARYDATE'] if sw else 'NONE'} "
          f"sw_code_last={sw_sorted[-1].get('F003V') if sw else 'NONE'} menlei_last={sw_sorted[-1].get('F004V') if sw else 'NONE'} bytes={len(body)}")
    if i + 1 < len(sample): time.sleep(INTERVAL)
elapsed = time.time() - t0
done = [x for x in results if x["ok"]]
print(f"FETCH attempted={len(results)} ok={len(done)} stopped_http={stopped} elapsed_s={elapsed:.2f} "
      f"per_stock_s={elapsed/max(len(results),1):.3f} total_bytes={total_bytes} bytes_per_stock={total_bytes/max(len(done),1):.1f}")

def cov(rows, pred=lambda x: bool(x["sw"])):
    return f"{sum(pred(x) for x in rows)}/{len(rows)}={sum(pred(x) for x in rows)/len(rows):.4f}" if rows else "0/0"
print(f"COVERAGE_SW_ROW overall_sample {cov(done)}")
for k in sorted(alloc):
    rows = [x for x in done if x["stratum"] == k]
    print(f"COVERAGE_SW_ROW {k[0]}_{k[1]} {cov(rows)}")
# meta-weighted panel estimate (strata weights from frame)
wcov = sum(len(strata[k]) * (sum(bool(x['sw']) for x in done if x['stratum']==k) /
           max(len([x for x in done if x['stratum']==k]),1)) for k in alloc) / len(main)
print(f"COVERAGE_SW_ROW meta_weighted_panel_est={wcov:.4f} (frame={len(main)}, oversample-corrected)")
# PIT usability: an SW row with VARYDATE <= cutoff exists
for cut in ("2021-01-04", "2024-01-02", "2026-11-30"):
    pred = lambda x, cut=cut: any((s.get("VARYDATE") or "9999") <= cut for s in x["sw"])
    print(f"PIT_SW_ROW_BY {cut} overall {cov(done, pred)} active_unmapped {cov([x for x in done if x['stratum']==('active','unmapped')], pred)} "
          f"delisted {cov([x for x in done if x['stratum'][0]=='delisted'], pred)}")
swrows = [s for x in done for s in x["sw"]]
print(f"SW_ROWS total={len(swrows)} per_covered_stock={len(swrows)/max(sum(bool(x['sw']) for x in done),1):.2f} "
      f"varydate_min={min((s['VARYDATE'] for s in swrows), default='NONE')} varydate_max={max((s['VARYDATE'] for s in swrows), default='NONE')} "
      f"multi_sw_stocks={sum(len(x['sw'])>1 for x in done)}")
menlei = Counter(s.get("F004V") for x in done if x["sw"] for s in [x["sw"][-1]])
print(f"MENLEI_LAST distinct={len(menlei)} in_SW_L1_31={sum(v for k2,v in menlei.items() if k2 in sw_l1)}/{sum(menlei.values())} "
      f"not_in_list={ {k2:v for k2,v in menlei.items() if k2 not in sw_l1} }")
print(f"SW_CODE pattern_S_digits={sum(1 for s in swrows if str(s.get('F003V','')).startswith('S'))}/{len(swrows)} "
      f"examples={sorted(set(str(s.get('F003V')) for s in swrows))[:8]}")
# cost extrapolation at measured per-stock time (incl. 0.5s interval); also pure-interval floor
per = elapsed / max(len(results), 1)
for label, n in (("W4_unmapped_stocks",92), ("W4_signal_stocks",231), ("panel_unmapped_444",1185), ("panel_all_444",3446)):
    print(f"COST_EST {label} n={n} minutes_at_measured={n*per/60:.1f} minutes_interval_floor={n*INTERVAL/60:.1f} "
          f"MB_at_measured_bytes={n*(total_bytes/max(len(done),1))/1e6:.2f}")
print("CITED432_444 coverage_proxy_W4=151/247=0.6113 panel=2261/3446=0.6561 unmapped_signals=96 unique_unmapped_stocks=92 "
      "chem_net05_share=0.3798 signal_share=0.0648 HHI_mapped=0.0500 bounds=[0.0187,0.1698] "
      "excl_chem_0.5pct 3.6568->1.9657 base_p10p90=(2.7526,4.9086) dd=-0.3314")
print("RULE coverage<90% => no industry conclusion; pilot strata are estimates, full pull must verify each stock")
print("NOTE paper only; no repo push; endpoint public webapi via akshare-documented method")
