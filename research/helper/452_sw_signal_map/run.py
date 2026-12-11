#!/usr/bin/env python3
"""452: cninfo Shenwan (SW) full mapping for the 231 W4 signal stocks.

Signal list: reconstructed locally with the exact 432 engine prefix
(helper-loop/stage/432_industry/run.py): main board, t-1 limit-up >=9.5%,
t-2 not LU, PIT non-ST at t-1, prev close>=3, rp60<=0.5, entry t open /
prev close in [0.96,0.97], entry 2021-01-04<=t<2026-11-30. Asserts the
432 funnel (247 signals / 186 entry days / 231 unique stocks / 92 unique
Sina-unmapped) before any fetch; mismatch aborts (no fabricated list).

Fetch: webapi.cninfo.com.cn/api/stock/p_stock2110 per stock (akshare
stock_industry_change_cninfo method, as verified in 447), Accept-Enckey
AES header via openssl, 0.5s interval, serial, STOP on 403/429 (any HTTP
error stops the source; no bypass/retry). SW rows = F002V ==
申银万国行业分类标准. PIT per signal: latest SW row with VARYDATE <= entry
date; first row after entry = not strict PIT. Coverage <90% => no
industry conclusion. Delisted gap marked UNVERIFIED. Paper only.
Outputs sw_signal_map.csv (per stock) + signals_pit.csv (per signal).
"""
import base64, csv, hashlib, json, os, subprocess, time, urllib.parse
import urllib.request, urllib.error
from collections import Counter, defaultdict
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
H45 = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-45")
META = f"{W}/data/meta.csv"
INTERVAL = 0.5

for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
          f"{H45}/sina_industry_members.csv", f"{H45}/index_first_info_sw.csv", META):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")

# ---- reconstruct W4 signals (432 engine prefix, verbatim logic) ----
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0]} (t<2026-11-30) days={e0-s0+1}")
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)

mem = pd.read_csv(f"{H45}/sina_industry_members.csv", dtype=str)
mem = mem[mem.sector_name != "次新股"]
sina = set(mem.code)
sw_l1 = [r["行业名称"] for r in csv.DictReader(open(f"{H45}/index_first_info_sw.csv", encoding="utf-8-sig"))]
meta = {r["code"][-6:]: r for r in csv.DictReader(open(META, encoding="utf-8-sig"))}

sig = {}; stage = dict(lu_fresh=0, elig=0, rp60=0, band=0)
for t in range(2, T):
    if t < s0 or t >= e0: continue
    a = LU[t-1] & ~LU[t-2]
    stage["lu_fresh"] += int((a & main).sum())
    b = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
    stage["elig"] += int(b.sum())
    cand = np.where(b & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    stage["rp60"] += len(cand)
    if len(cand):
        op = O[t, cand]/Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        stage["band"] += len(keep)
        if len(keep): sig[t] = keep.astype(int)
signals = [(days[t], syms[i][-6:]) for t in sorted(sig) for i in sig[t]]
codes = sorted({c for _, c in signals})
unmapped_codes = [c for c in codes if c not in sina]
print(f"FUNNEL main_LU_fresh={stage['lu_fresh']} after_PITnonST_valid_ge3={stage['elig']} "
      f"after_rp60le0.5={stage['rp60']} after_band={stage['band']} entry_days={len(sig)}")
print(f"SIGNALS n={len(signals)} unique_stocks={len(codes)} entry_range={signals[0][0]}..{signals[-1][0]} "
      f"sina_mapped_stocks={len(codes)-len(unmapped_codes)} sina_unmapped_stocks={len(unmapped_codes)} "
      f"sina_mapped_signals={sum(c in sina for _, c in signals)} sina_unmapped_signals={sum(c not in sina for _, c in signals)}")
assert (len(signals), len(sig), len(codes), len(unmapped_codes)) == (247, 186, 231, 92), \
    "432 anchor mismatch: signal list NOT verified, abort before fetch"
print("ANCHOR432 OK 247 signals / 186 entry days / 231 unique stocks / 92 sina-unmapped stocks")
entries = defaultdict(list)
for dt, c in signals: entries[c].append(dt)
delisted = {c: (meta.get(c, {}).get("outDate") or "") for c in codes}
print(f"META signal_stocks_in_meta={sum(c in meta for c in codes)}/{len(codes)} "
      f"delisted_outDate_nonempty={sum(bool(delisted[c]) for c in codes)} "
      f"delisted_codes={','.join(c for c in codes if delisted[c]) or 'NONE'}")

# ---- fetch cninfo industry-change history per signal stock (447 method) ----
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
        results[c] = dict(ok=False, sw=[], n=0); time.sleep(INTERVAL); continue
    total_bytes += len(body)
    try: recs = json.loads(body).get("records") or []
    except Exception: recs = []
    sw = sorted([x for x in recs if x.get("F002V") == "申银万国行业分类标准"],
                key=lambda x: x.get("VARYDATE") or "")
    results[c] = dict(ok=(status == 200), sw=sw, n=len(recs), bytes=len(body))
    print(f"ROW {c} entries={len(entries[c])} first_entry={entries[c][0]} sina={'mapped' if c in sina else 'unmapped'} "
          f"delisted={delisted[c] or 'no'} http={status} records={len(recs)} sw_rows={len(sw)} "
          f"sw_first={sw[0]['VARYDATE'] if sw else 'NONE'} sw_last={sw[-1]['VARYDATE'] if sw else 'NONE'} "
          f"sw_code_last={sw[-1].get('F003V') if sw else 'NONE'} menlei_last={sw[-1].get('F004V') if sw else 'NONE'} bytes={len(body)}")
    if i + 1 < len(codes): time.sleep(INTERVAL)
elapsed = time.time() - t0
done = [c for c in codes if c in results and results[c]["ok"]]
print(f"FETCH attempted={len(results)} ok={len(done)} stopped_http={stopped} elapsed_s={elapsed:.2f} "
      f"per_stock_s={elapsed/max(len(results),1):.3f} total_bytes={total_bytes} "
      f"bytes_per_stock={total_bytes/max(len(done),1):.1f} interval_s={INTERVAL}")

def cov(rows, pred):
    return f"{sum(pred(c) for c in rows)}/{len(rows)}={sum(pred(c) for c in rows)/len(rows):.4f}" if rows else "0/0"
has_sw = lambda c: bool(results.get(c, {}).get("sw"))
print(f"COVERAGE_SW_ROW stocks_overall {cov(done, has_sw)} (denominator=fetched_ok; target universe=231)")
print(f"COVERAGE_SW_ROW stocks_sina_mapped {cov([c for c in done if c in sina], has_sw)}")
print(f"COVERAGE_SW_ROW stocks_sina_unmapped {cov([c for c in done if c not in sina], has_sw)}")
print(f"COVERAGE_SW_ROW stocks_active {cov([c for c in done if not delisted[c]], has_sw)}")
print(f"COVERAGE_SW_ROW stocks_delisted {cov([c for c in done if delisted[c]], has_sw)} delisted_gap=UNVERIFIED")
sig_done = [(dt, c) for dt, c in signals if c in results and results[c]["ok"]]
print(f"COVERAGE_SW_ROW signals {sum(has_sw(c) for _, c in sig_done)}/{len(sig_done)}="
      f"{sum(has_sw(c) for _, c in sig_done)/max(len(sig_done),1):.4f}")
print(f"UNCOVERED_STOCKS n={sum(not has_sw(c) for c in done)} codes={','.join(c for c in done if not has_sw(c)) or 'NONE'}")
print(f"EMPTY_RECORDS stocks_records0={sum(results[c]['n']==0 for c in done)}/{len(done)} "
      f"codes={','.join(c for c in done if results[c]['n']==0) or 'NONE'}")

# PIT alignment per signal
def pit_row(c, dt):
    rows = [s for s in results.get(c, {}).get("sw", []) if (s.get("VARYDATE") or "9999") <= dt]
    return rows[-1] if rows else None
pit = [(dt, c, pit_row(c, dt)) for dt, c in sig_done]
n_pit = sum(p is not None for _, _, p in pit)
n_late = sum(p is None and has_sw(c) for _, c, p in pit)
n_none = sum(not has_sw(c) for _, c, p in pit)
print(f"PIT_SIGNALS strict_pit_row_le_entry={n_pit}/{len(pit)}={n_pit/max(len(pit),1):.4f} "
      f"sw_row_only_after_entry={n_late} no_sw_row={n_none}")
for lab, sub in (("entry_le_2021-07-30", [x for x in pit if x[0] <= "2021-07-30"]),
                 ("entry_gt_2021-07-30", [x for x in pit if x[0] > "2021-07-30"]),
                 ("entry_2021-23", [x for x in pit if x[0][:4] in ("2021","2022","2023")]),
                 ("entry_2024-26", [x for x in pit if x[0][:4] in ("2024","2025","2026")])):
    k = sum(p is not None for _, _, p in sub)
    print(f"PIT_SIGNALS {lab} {k}/{len(sub)}={k/max(len(sub),1):.4f}")
firsts = [results[c]["sw"][0]["VARYDATE"] for c in done if has_sw(c)]
buckets = Counter()
for c in done:
    if not has_sw(c): buckets["none"] += 1
    else:
        f = results[c]["sw"][0]["VARYDATE"]
        buckets["le_2021-01-04" if f <= "2021-01-04" else
                "2021-01-05..2021-07-30" if f <= "2021-07-30" else "gt_2021-07-30"] += 1
print(f"FIRST_SW_DATE buckets={dict(sorted(buckets.items()))} exact_2021-07-30={sum(f=='2021-07-30' for f in firsts)} "
      f"min={min(firsts) if firsts else 'NONE'} max={max(firsts) if firsts else 'NONE'}")
for cut in ("2021-01-04", "2021-07-30", "2024-01-02", "2026-11-30"):
    print(f"PIT_SW_ROW_BY {cut} stocks {cov(done, lambda c, cut=cut: any((s.get('VARYDATE') or '9999') <= cut for s in results[c]['sw']))}")
swrows = [s for c in done for s in results[c]["sw"]]
print(f"SW_ROWS total={len(swrows)} per_covered_stock={len(swrows)/max(sum(has_sw(c) for c in done),1):.2f} "
      f"multi_sw_stocks={sum(len(results[c]['sw'])>1 for c in done)} "
      f"varydate_min={min((s['VARYDATE'] for s in swrows), default='NONE')} "
      f"varydate_max={max((s['VARYDATE'] for s in swrows), default='NONE')}")
menlei_last = Counter(results[c]["sw"][-1].get("F004V") for c in done if has_sw(c))
print(f"MENLEI_LAST distinct={len(menlei_last)} in_SW_L1_31={sum(v for k, v in menlei_last.items() if k in sw_l1)}/{sum(menlei_last.values())} "
      f"not_in_list={ {k: v for k, v in menlei_last.items() if k not in sw_l1} }")
print("MENLEI_LAST_DIST " + "; ".join(f"{k}={v}" for k, v in menlei_last.most_common()))
menlei_pit = Counter(p.get("F004V") for _, _, p in pit if p is not None)
print(f"MENLEI_PIT_AT_ENTRY signals={sum(menlei_pit.values())} distinct={len(menlei_pit)} "
      f"in_SW_L1_31={sum(v for k, v in menlei_pit.items() if k in sw_l1)}/{sum(menlei_pit.values())}")
print("MENLEI_PIT_DIST " + "; ".join(f"{k}={v}" for k, v in menlei_pit.most_common()))
print(f"SW_CODE pattern_S={sum(1 for s in swrows if str(s.get('F003V','')).startswith('S'))}/{len(swrows)}")

# CSV outputs (per stock + per signal PIT)
with open(f"{HERE}/sw_signal_map.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["code", "n_signals", "first_entry", "last_entry", "sina_mapped",
                "delisted_outDate", "records", "sw_rows", "sw_first", "sw_last",
                "sw_code_last", "menlei_last", "sw_all_varydates"])
    for c in codes:
        r = results.get(c, {})
        sw = r.get("sw", [])
        w.writerow([c, len(entries[c]), entries[c][0], entries[c][-1], int(c in sina),
                    delisted[c], r.get("n", ""), len(sw),
                    sw[0]["VARYDATE"] if sw else "", sw[-1]["VARYDATE"] if sw else "",
                    sw[-1].get("F003V", "") if sw else "", sw[-1].get("F004V", "") if sw else "",
                    "|".join(s.get("VARYDATE", "") for s in sw)])
with open(f"{HERE}/signals_pit.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["entry_date", "code", "sina_mapped", "delisted_outDate",
                "pit_sw_varydate", "pit_sw_code", "pit_menlei", "first_sw_varydate"])
    for dt, c in signals:
        p = pit_row(c, dt) if c in results else None
        sw = results.get(c, {}).get("sw", [])
        w.writerow([dt, c, int(c in sina), delisted[c],
                    p.get("VARYDATE", "") if p else "", p.get("F003V", "") if p else "",
                    p.get("F004V", "") if p else "", sw[0]["VARYDATE"] if sw else ""])
print(f"CSV sw_signal_map.csv rows={len(codes)} signals_pit.csv rows={len(signals)}")
print("CITED447 pilot60 active_unmapped=20/20=1.0000 active_mapped=16/20=0.8000 delisted=0/20=0.0000 "
      "meta_weighted_panel_est=0.8196 pit_by_2021-01-04=10/60=0.1667")
print("CITED432_444 coverage_proxy_W4=151/247=0.6113 unique_unmapped_stocks=92 chem_net05_share=0.3798 "
      "FULL_BASE_0.5pct=3.6568 FULL_EXCL_LARGEST_0.5pct=1.9657")
print("RULE coverage<90% => no industry conclusion; delisted gap UNVERIFIED; "
      "entry before first SW row is not strict PIT")
print("NOTE paper only; no repo push; no HELPER_TODO edit; endpoint public webapi via akshare-documented method")
