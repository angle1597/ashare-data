#!/usr/bin/env python3
"""2694 amount/turnover current-day snapshot anti-recurrence validation.
Sina Market_Center.getHQNodeData small sample: pagination/fields/coverage/rate-limit.
Serial >=1.0s, stop on 403/429, no full pull, no panel change, no history backfill.
"""
import csv, gzip, json, os, time, urllib.request, urllib.error
from collections import Counter

BASE = ("https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
        "Market_Center.getHQNodeData?page={page}&num={num}&sort=symbol&asc=1"
        "&node={node}&symbol=&_s_r_a=page")
COUNT = ("https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
         "Market_Center.getHQNodeStockCount?node={node}")
HDR = {"User-Agent": "Mozilla/5.0", "Referer": "https://finance.sina.com.cn"}
PANEL = os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")

out, res = [], {"formal_pass": 0, "trials": 1, "network_calls": 0,
                "stopped_403_429": False, "calls": []}
def say(s=""):
    print(s); out.append(str(s))

def fetch(url, label):
    """Return (status, parsed_or_text). Stop flag on 403/429."""
    if res["stopped_403_429"]:
        say(f"{label} SKIP stopped_403_429"); return None, None
    time.sleep(1.2)
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers=HDR)
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read().decode("gbk", errors="replace")
            status = r.status
    except urllib.error.HTTPError as e:
        status, body = e.code, ""
        if e.code in (403, 429):
            res["stopped_403_429"] = True
    except Exception as e:
        status, body = f"error:{type(e).__name__}:{e}", ""
    res["network_calls"] += 1
    dt = round(time.time() - t0, 2)
    res["calls"].append({"label": label, "status": status, "elapsed_s": dt,
                         "bytes": len(body)})
    say(f"{label} http={status} elapsed_s={dt} bytes={len(body)}")
    if status != 200:
        return status, None
    try:
        return status, json.loads(body)
    except Exception:
        return status, body.strip()[:200]

say("== 2694 Sina Market_Center current-day snapshot small-sample probe ==")
say(f"probe_local_time={time.strftime('%Y-%m-%d %H:%M:%S %Z')}")

# 1) node counts (coverage denominator; unverified if endpoint fails)
counts = {}
for node in ["hs_a", "sh_a", "sz_a"]:
    st, v = fetch(COUNT.format(node=node), f"count node={node}")
    counts[node] = v
    say(f"  count[{node}]={v!r}")
res["node_counts"] = counts

# 2) pagination: hs_a num=100 pages 1..3, sort=symbol asc
pages = {}
for p in [1, 2, 3]:
    st, rows = fetch(BASE.format(page=p, num=100, node="hs_a"),
                     f"hs_a num=100 page={p}")
    if isinstance(rows, list):
        pages[p] = rows
        syms = [r.get("symbol") for r in rows]
        say(f"  page{p} rows={len(rows)} first={syms[0] if syms else None} "
            f"last={syms[-1] if syms else None} sorted={syms == sorted(syms)}")
for a, b in [(1, 2), (2, 3), (1, 3)]:
    if a in pages and b in pages:
        sa = {r["symbol"] for r in pages[a]}; sb = {r["symbol"] for r in pages[b]}
        say(f"overlap page{a}&page{b}={len(sa & sb)}")
res["page_rows"] = {str(k): len(v) for k, v in pages.items()}
res["page_first_last"] = {str(k): [v[0]["symbol"], v[-1]["symbol"]]
                          for k, v in pages.items() if v}
res["overlap_1_2"] = (len({r['symbol'] for r in pages[1]} &
                          {r['symbol'] for r in pages[2]})
                      if 1 in pages and 2 in pages else None)

# 3) larger page size num=1000 page=1 (daily-pull call-count estimate)
st, big = fetch(BASE.format(page=1, num=1000, node="hs_a"), "hs_a num=1000 page=1")
big_rows = big if isinstance(big, list) else []
say(f"  num=1000 rows_returned={len(big_rows)}"
    + (f" first={big_rows[0]['symbol']} last={big_rows[-1]['symbol']}" if big_rows else ""))
if big_rows and 1 in pages:
    say(f"  num1000_first100_eq_num100_page1="
        f"{[r['symbol'] for r in big_rows[:100]] == [r['symbol'] for r in pages[1]]}")
res["num1000_rows"] = len(big_rows)

# 3b) mainboard nodes + tail page + page-size cap confirmation
extra = {}
for label, node, page, num in [("sh_a num=100 page=1", "sh_a", 1, 100),
                               ("sz_a num=100 page=1", "sz_a", 1, 100),
                               ("hs_a num=100 page=56(tail)", "hs_a", 56, 100),
                               ("hs_a num=200 page=1", "hs_a", 1, 200)]:
    st, rows = fetch(BASE.format(page=page, num=num, node=node), label)
    if isinstance(rows, list):
        extra[label] = rows
        say(f"  {label} rows={len(rows)}"
            + (f" first={rows[0]['symbol']} last={rows[-1]['symbol']}" if rows else ""))
res["extra_rows"] = {k: len(v) for k, v in extra.items()}
res["extra_first_last"] = {k: [v[0]["symbol"], v[-1]["symbol"]]
                           for k, v in extra.items() if v}

# 4) field completeness on all sampled rows (dedup by symbol)
sample = {}
for rows in list(pages.values()) + [big_rows] + list(extra.values()):
    for r in rows:
        sample[r["symbol"]] = r
rows = list(sample.values())
say(f"\n== field completeness sampled_unique={len(rows)} ==")
fields = sorted(rows[0].keys()) if rows else []
say(f"fields={fields}")
def numv(r, k):
    try: return float(r.get(k))
    except Exception: return None
comp = {}
for k in ["symbol", "code", "name", "trade", "settlement", "open", "high",
          "low", "volume", "amount", "turnoverratio", "ticktime", "mktcap", "nmc"]:
    nonnull = sum(1 for r in rows if r.get(k) not in (None, "", 0, "0", "0.000"))
    comp[k] = [nonnull, len(rows)]
    say(f"  {k} nonnull_nonzero={nonnull}/{len(rows)}")
res["field_completeness"] = comp
say(f"ticktime_dist={Counter(r.get('ticktime') for r in rows).most_common(5)}")
say(f"prefix2_dist={Counter(r['symbol'][:2] for r in rows)}")
say(f"code3_dist_top={Counter(r['symbol'][2:5] for r in rows).most_common(10)}")
st_names = [r["symbol"] + ":" + r["name"] for r in rows
            if "ST" in (r.get("name") or "")]
say(f"ST_name_in_sample={len(st_names)} examples={st_names[:5]}")
res["st_name_in_sample"] = len(st_names)
# amount semantics: amount / (volume*trade) should be ~VWAP/close in [low,high]/trade
ratios = []
for r in rows:
    v, a, t = numv(r, "volume"), numv(r, "amount"), numv(r, "trade")
    if v and a and t:
        ratios.append(a / (v * t))
if ratios:
    ratios.sort()
    say(f"amount/(volume*trade) n={len(ratios)} min={ratios[0]:.4f} "
        f"median={ratios[len(ratios)//2]:.4f} max={ratios[-1]:.4f}")
    res["amount_ratio"] = {"n": len(ratios), "min": round(ratios[0], 4),
                           "median": round(ratios[len(ratios)//2], 4),
                           "max": round(ratios[-1], 4)}
turns = [numv(r, "turnoverratio") for r in rows if numv(r, "turnoverratio")]
if turns:
    turns.sort()
    say(f"turnoverratio n={len(turns)} min={turns[0]} median={turns[len(turns)//2]} "
        f"max={turns[-1]} (unit=% presumed, unverified vs baostock turn)")
    res["turnoverratio_sample"] = {"n": len(turns), "min": turns[0],
                                   "median": turns[len(turns)//2], "max": turns[-1]}

# 5) cross-check vs local panel latest day (close/volume) for sampled mainboard
say("\n== cross-check vs local panel (latest date in file) ==")
panel = {}
latest = None
if os.path.exists(PANEL):
    with gzip.open(PANEL, "rt") as f:
        for row in csv.DictReader(f):
            if latest is None or row["date"] > latest:
                latest = row["date"]; panel = {}
            if row["date"] == latest:
                panel[row["symbol"]] = row
say(f"panel_latest={latest} panel_rows={len(panel)}")
chk = {"matched": 0, "close_eq": 0, "volume_eq": 0, "close_maxdiff": 0.0,
       "vol_ratio_examples": []}
for sym, r in sample.items():
    p = panel.get(sym)
    if not p:
        continue
    chk["matched"] += 1
    t, c = numv(r, "trade"), float(p["close"]) if p["close"] else None
    v, pv = numv(r, "volume"), float(p["volume"]) if p["volume"] else None
    if t is not None and c is not None:
        chk["close_maxdiff"] = max(chk["close_maxdiff"], abs(t - c))
        if abs(t - c) < 0.005: chk["close_eq"] += 1
    if v and pv:
        if v == pv: chk["volume_eq"] += 1
        elif len(chk["vol_ratio_examples"]) < 5:
            chk["vol_ratio_examples"].append([sym, v, pv])
say(f"matched={chk['matched']} close_eq={chk['close_eq']} "
    f"close_maxdiff={chk['close_maxdiff']:.4f} volume_eq={chk['volume_eq']} "
    f"vol_mismatch_examples={chk['vol_ratio_examples']}")
res["panel_crosscheck"] = chk; res["panel_latest"] = latest
res["panel_rows_latest"] = len(panel)

# 6) coverage estimate for daily snapshot (arithmetic only, not a full pull)
say("\n== daily snapshot coverage estimate (arithmetic) ==")
try:
    total = int(str(counts.get("hs_a")).strip().strip('"'))
except Exception:
    total = None
res["hs_a_total"] = total
if total:
    # observed cap: num=200/1000 both return 100 rows -> effective page=100
    say(f"  hs_a_total={total} effective_num=100(capped) "
        f"pages_needed={-(-total // 100)} "
        f"serial_1.2s_min_minutes={round(-(-total // 100) * 1.2 / 60, 2)}")
    for node in ["sh_a", "sz_a"]:
        try:
            c = int(str(counts.get(node)).strip().strip('"'))
            say(f"  {node}_total={c} pages_needed={-(-c // 100)}")
        except Exception:
            say(f"  {node} total unverified")
    res["pages_needed"] = {"hs_a_num100": -(-total // 100)}
else:
    say("  hs_a total unverified (count endpoint did not return int); "
        "pages_needed unverified")
say("mainboard_filter: symbol sh60*/sz00* approx; exact universe mapping "
    "vs 3446 panel unverified in this small sample")
say(f"\nnetwork_calls={res['network_calls']} stopped_403_429={res['stopped_403_429']} "
    f"formal_pass=0")

here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "output.txt"), "w") as f:
    f.write("\n".join(out) + "\n")
with open(os.path.join(here, "results.json"), "w") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
