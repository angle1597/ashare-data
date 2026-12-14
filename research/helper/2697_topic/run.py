#!/usr/bin/env python3
"""2697 Sina current-day snapshot daily dump: small closed loop + reusable daily script.

Per 2694: Market_Center.getHQNodeData, nodes sh_a+sz_a, num=100 (capped),
sort=symbol asc, serial >=1.2s, stop immediately on 403/429 (record, no retry storm).
Writes snapshot CSV.gz + manifest JSON locally (big file stays local, never pushed),
prints funnel: node counts -> fetched -> dedup -> mainboard-prefix -> 3446-universe map,
amount/turnoverratio nonzero rates, ticktime cross-day checks, panel close/volume check.
No cron wiring, no panel modification, no history backfill (payload has no date field;
snapshot date is stamped by fetcher, ticktime kept per row).

Daily use (after close, >=15:40 CST):
  python3 run.py [--date YYYY-MM-DD] [--outdir ~/workspace/sina-snapshot]
                 [--universe ~/workspace/data-3y/gap_20261214_done.txt]
                 [--panel ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz]
Snapshot format: <outdir>/snapshot_YYYYMMDD.csv.gz, one row per symbol, columns:
  snapshot_date,fetch_time_cst,symbol,code,name,trade,settlement,open,high,low,
  volume,amount,turnoverratio,ticktime,changepercent,pricechange,mktcap,nmc,per,pb,buy,sell
plus <outdir>/snapshot_YYYYMMDD.manifest.json (funnel + checks + stopped flag).
Zero-trade rows are kept (possible suspension, reason unverified), never dropped.
Exit code 0 only if funnel reconciles (fetched==node counts, dedup==fetched);
otherwise snapshot is still written but manifest usable=false (fail-closed).
"""
import argparse, csv, gzip, hashlib, json, os, sys, time
import urllib.request, urllib.error
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo

CST = ZoneInfo("Asia/Shanghai")
BASE = ("https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
        "Market_Center.getHQNodeData?page={page}&num={num}&sort=symbol&asc=1"
        "&node={node}&symbol=&_s_r_a=page")
COUNT = ("https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
         "Market_Center.getHQNodeStockCount?node={node}")
HDR = {"User-Agent": "Mozilla/5.0", "Referer": "https://finance.sina.com.cn"}
MAINBOARD_PREFIX = ("sh600", "sh601", "sh603", "sh605",
                    "sz000", "sz001", "sz002", "sz003")
COLS = ["snapshot_date", "fetch_time_cst", "symbol", "code", "name", "trade",
        "settlement", "open", "high", "low", "volume", "amount",
        "turnoverratio", "ticktime", "changepercent", "pricechange",
        "mktcap", "nmc", "per", "pb", "buy", "sell"]

ap = argparse.ArgumentParser()
ap.add_argument("--date", default=datetime.now(CST).strftime("%Y-%m-%d"))
ap.add_argument("--outdir", default=os.path.expanduser("~/workspace/sina-snapshot"))
ap.add_argument("--universe", default=os.path.expanduser(
    "~/workspace/data-3y/gap_20261214_done.txt"))
ap.add_argument("--panel", default=os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
ap.add_argument("--interval", type=float, default=1.2)
args = ap.parse_args()

out, res = [], {"formal_pass": 0, "trials": 1, "network_calls": 0,
                "stopped_403_429": False, "snapshot_date": args.date, "calls": []}
def say(s=""):
    print(s, flush=True); out.append(str(s))

def fetch(url, label):
    if res["stopped_403_429"]:
        say(f"{label} SKIP stopped_403_429"); return None, None
    time.sleep(args.interval)
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers=HDR)
        with urllib.request.urlopen(req, timeout=20) as r:
            body = r.read().decode("gbk", errors="replace"); status = r.status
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

def numv(r, k):
    try: return float(r.get(k))
    except Exception: return None

fetch_start = datetime.now(CST)
say("== 2697 Sina Market_Center full current-day snapshot dump (sh_a+sz_a) ==")
say(f"snapshot_date={args.date} fetch_start_cst={fetch_start:%Y-%m-%d %H:%M:%S} "
    f"interval_s={args.interval} outdir={args.outdir}")

# 1) node counts = funnel denominator
counts = {}
for node in ["sh_a", "sz_a"]:
    st, v = fetch(COUNT.format(node=node), f"count node={node}")
    try: counts[node] = int(str(v).strip().strip('"'))
    except Exception: counts[node] = None
    say(f"  count[{node}]={counts[node]}")
res["node_counts"] = counts

# 2) serial full pagination
rows_by_symbol, fetched, dup = {}, 0, 0
for node in ["sh_a", "sz_a"]:
    total = counts.get(node)
    pages = -(-total // 100) if total else 0
    node_rows = 0
    for p in range(1, pages + 1):
        if res["stopped_403_429"]:
            say(f"{node} page={p} SKIP stopped_403_429"); break
        st, rows = fetch(BASE.format(page=p, num=100, node=node),
                         f"{node} num=100 page={p}/{pages}")
        if not isinstance(rows, list):
            say(f"  {node} page={p} BAD payload type={type(rows).__name__} abort node")
            break
        node_rows += len(rows); fetched += len(rows)
        for r in rows:
            if r["symbol"] in rows_by_symbol: dup += 1
            rows_by_symbol[r["symbol"]] = r
        say(f"  {node} page={p} rows={len(rows)} cum_node={node_rows} "
            f"first={rows[0]['symbol'] if rows else None} "
            f"last={rows[-1]['symbol'] if rows else None}")
    say(f"funnel node={node} count={total} fetched={node_rows}")
    res.setdefault("node_fetched", {})[node] = node_rows

fetch_end = datetime.now(CST)
rows = [rows_by_symbol[k] for k in sorted(rows_by_symbol)]
say(f"\n== funnel ==\ncounts_sum={sum(c for c in counts.values() if c)} "
    f"fetched_rows={fetched} dedup_rows={len(rows)} dup_rows={dup} "
    f"fetch_window_cst={fetch_start:%H:%M:%S}~{fetch_end:%H:%M:%S} "
    f"elapsed_s={round((fetch_end-fetch_start).total_seconds(),1)}")
res.update(fetched_rows=fetched, dedup_rows=len(rows), dup_rows=dup,
           fetch_start_cst=f"{fetch_start:%Y-%m-%d %H:%M:%S}",
           fetch_end_cst=f"{fetch_end:%Y-%m-%d %H:%M:%S}")

# 3) mainboard prefix + 3446 universe mapping
mb = [r for r in rows if r["symbol"].startswith(MAINBOARD_PREFIX)]
say(f"mainboard_prefix_rows={len(mb)} prefix_dist="
    f"{dict(sorted(Counter(r['symbol'][:5] for r in mb).items()))}")
say(f"non_mainboard_rows={len(rows)-len(mb)} prefix_dist_top="
    f"{Counter(r['symbol'][:5] for r in rows if not r['symbol'].startswith(MAINBOARD_PREFIX)).most_common(8)}")
res["mainboard_prefix_rows"] = len(mb)
universe = []
if os.path.exists(args.universe):
    universe = [s.strip() for s in open(args.universe) if s.strip()]
say(f"universe_file={args.universe} universe_n={len(universe)}")
if universe:
    uset, mbset = set(universe), {r["symbol"] for r in mb}
    matched, snap_only, uni_only = uset & mbset, mbset - uset, uset - mbset
    say(f"map3446 matched={len(matched)}/{len(uset)} "
        f"snapshot_mainboard_not_in_universe={len(snap_only)} "
        f"universe_not_in_snapshot={len(uni_only)}")
    say(f"  snapshot_not_in_universe_examples={sorted(snap_only)[:15]}")
    say(f"  universe_not_in_snapshot_examples={sorted(uni_only)[:15]}")
    say(f"  universe_not_in_snapshot_prefix="
        f"{dict(sorted(Counter(s[:5] for s in uni_only).items()))}")
    res["map3446"] = {"universe_n": len(uset), "matched": len(matched),
                      "snapshot_not_in_universe": len(snap_only),
                      "universe_not_in_snapshot": len(uni_only),
                      "snapshot_not_in_universe_examples": sorted(snap_only)[:15],
                      "universe_not_in_snapshot_examples": sorted(uni_only)[:15]}
else:
    say("map3446 unverified (universe file missing)"); res["map3446"] = None

# 4) amount / turnoverratio nonzero rates
def rate(sub, label):
    d = {}
    for k in ["trade", "volume", "amount", "turnoverratio"]:
        nz = sum(1 for r in sub if numv(r, k))
        d[k] = [nz, len(sub)]
        say(f"  {label} {k} nonzero={nz}/{len(sub)}"
            f"({nz/len(sub)*100:.2f}%)" if sub else f"  {label} {k} n=0")
    vol_pos = [r for r in sub if numv(r, "volume")]
    for k in ["amount", "turnoverratio"]:
        nz = sum(1 for r in vol_pos if numv(r, k))
        d[k + "_given_volume_pos"] = [nz, len(vol_pos)]
        say(f"  {label} {k} nonzero_given_volume_pos={nz}/{len(vol_pos)}")
    zero = [r["symbol"] for r in sub if not numv(r, "trade")]
    d["zero_trade_n"] = len(zero); d["zero_trade_examples"] = zero[:15]
    say(f"  {label} zero_trade={len(zero)} examples={zero[:15]}")
    return d
say("\n== nonzero rates ==")
res["nonzero_all"] = rate(rows, "all")
res["nonzero_mainboard"] = rate(mb, "mainboard")
if universe:
    res["nonzero_matched3446"] = rate(
        [r for r in mb if r["symbol"] in set(universe)], "matched3446")
st_names = [r["symbol"] for r in mb if "ST" in (r.get("name") or "")]
say(f"mainboard_ST_name_n={len(st_names)} (name semantics vs isST unverified, obs only)")
res["mainboard_st_name_n"] = len(st_names)
ratios = sorted(numv(r, "amount") / (numv(r, "volume") * numv(r, "trade"))
                for r in mb if numv(r, "amount") and numv(r, "volume") and numv(r, "trade"))
if ratios:
    say(f"mainboard amount/(volume*trade) n={len(ratios)} min={ratios[0]:.4f} "
        f"median={ratios[len(ratios)//2]:.4f} max={ratios[-1]:.4f}")
    res["amount_ratio_mainboard"] = {"n": len(ratios), "min": round(ratios[0], 4),
        "median": round(ratios[len(ratios)//2], 4), "max": round(ratios[-1], 4)}

# 5) ticktime cross-day checks (payload has NO date field)
say("\n== ticktime cross-day checks (no date field in payload) ==")
tt = Counter(r.get("ticktime") for r in rows)
say(f"ticktime_distinct={len(tt)} top={tt.most_common(8)}")
valid = sorted(t for t in tt if t and len(str(t)) == 8)
say(f"ticktime_min={valid[0] if valid else None} ticktime_max={valid[-1] if valid else None} "
    f"empty_or_bad={sum(c for t, c in tt.items() if not t or len(str(t)) != 8)}")
for label, sub in [("all", rows), ("mainboard", mb)]:
    c = Counter()
    for r in sub:
        t = str(r.get("ticktime") or "")
        c["lt_0930" if t < "09:30:00" else "0930_1130" if t <= "11:30:00"
          else "1130_1500" if t <= "15:00:00" else "gt_1500"] += 1
    say(f"  {label} ticktime_buckets={dict(sorted(c.items()))}")
    res[f"ticktime_buckets_{label}"] = dict(c)
res["ticktime_distinct"] = len(tt)
res["ticktime_min"] = valid[0] if valid else None
res["ticktime_max"] = valid[-1] if valid else None
say(f"fetch_date_cst={fetch_start:%Y-%m-%d} snapshot_date_arg={args.date} "
    f"same_day={fetch_start.strftime('%Y-%m-%d') == args.date} "
    f"after_close_fetch={fetch_start.strftime('%H:%M') >= '15:40'}")

# 6) panel cross-check for snapshot date (close/volume equality = anti cross-day evidence)
say("\n== panel cross-check ==")
panel = {}
if os.path.exists(args.panel):
    with gzip.open(args.panel, "rt") as f:
        for row in csv.DictReader(f):
            if row["date"] == args.date:
                panel[row["symbol"]] = row
say(f"panel_file={args.panel} panel_rows_on_snapshot_date={len(panel)}")
chk = {"panel_rows": len(panel), "matched": 0, "close_eq": 0, "volume_eq": 0,
       "close_maxdiff": 0.0, "mismatch_examples": []}
for r in mb:
    p = panel.get(r["symbol"])
    if not p: continue
    chk["matched"] += 1
    t = numv(r, "trade"); c = float(p["close"]) if p["close"] else None
    v = numv(r, "volume"); pv = float(p["volume"]) if p["volume"] else None
    if t is not None and c is not None:
        chk["close_maxdiff"] = max(chk["close_maxdiff"], abs(t - c))
        if abs(t - c) < 0.005: chk["close_eq"] += 1
        elif len(chk["mismatch_examples"]) < 10:
            chk["mismatch_examples"].append([r["symbol"], t, c, v, pv])
    if v is not None and pv is not None and v == pv: chk["volume_eq"] += 1
say(f"matched={chk['matched']} close_eq={chk['close_eq']} "
    f"close_maxdiff={chk['close_maxdiff']:.4f} volume_eq={chk['volume_eq']} "
    f"mismatch_examples={chk['mismatch_examples']}")
panel_only = set(panel) - {r["symbol"] for r in mb}
say(f"panel_rows_not_in_snapshot_mainboard={len(panel_only)} "
    f"examples={sorted(panel_only)[:10]}")
chk["panel_not_in_snapshot"] = len(panel_only)
res["panel_crosscheck"] = chk

# 7) dump snapshot + manifest (local only)
os.makedirs(args.outdir, exist_ok=True)
snap_path = os.path.join(args.outdir, f"snapshot_{args.date.replace('-', '')}.csv.gz")
with gzip.open(snap_path, "wt", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS); w.writeheader()
    for r in rows:
        w.writerow({**{k: r.get(k, "") for k in COLS},
                    "snapshot_date": args.date,
                    "fetch_time_cst": f"{fetch_start:%Y-%m-%d %H:%M:%S}"})
sha = hashlib.sha256(open(snap_path, "rb").read()).hexdigest()
usable = (not res["stopped_403_429"] and dup == 0
          and all(counts.get(n) == res["node_fetched"].get(n) for n in counts)
          and len(rows) == fetched)
say(f"\nsnapshot_path={snap_path} bytes={os.path.getsize(snap_path)} sha256={sha} "
    f"rows={len(rows)} usable={usable}")
res.update(snapshot_path=snap_path, snapshot_bytes=os.path.getsize(snap_path),
           snapshot_sha256=sha, usable=usable)
manifest_path = snap_path.replace(".csv.gz", ".manifest.json")
with open(manifest_path, "w") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
say(f"manifest_path={manifest_path}")
say(f"network_calls={res['network_calls']} stopped_403_429={res['stopped_403_429']} "
    f"formal_pass=0")

here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "output.txt"), "w") as f:
    f.write("\n".join(out) + "\n")
with open(os.path.join(here, "results.json"), "w") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
sys.exit(0 if usable else 2)
