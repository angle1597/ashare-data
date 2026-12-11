#!/usr/bin/env python3
"""Item 60: unified paper-tracking entry (record only, no orders, no email).

Reuses item 63 (63_paper_track/paper_track.py, cold-pool D+gate lag1) for
candidate generation + ledger marking; does NOT rewrite its rule. This layer adds:
 1) one-command daily run: invoke 63 -> newest paper/cold_<signal>.json
 2) backfill: expired positions (sell_date<=latest) checked closed/deferred;
    prior candidates whose entry day has arrived get observed entry close
    (daily_bs, if available) + sealed-limit-up check, gate stays 未核实
    unless 63 confirmed entry_price -> not counted as a position
 3) cumulative stats over ALL tracked positions: tracked/closed/open n,
    win rate, mean/median net ret (0.5% round-trip), equity + max drawdown
 4) unified output paper/<signal_date>.json (item-60 format, distinct from
    63's cold_<date>.json which is left untouched)
Unverified numbers are null / 未核实, never invented.
Usage:
  python3 run.py --paper-dir ../paper --seed-candidates <62 candidates.csv> \
      [--paper-track ../63_paper_track/paper_track.py] [--data-dir ~/workspace/18w-work] \
      [--skip-generate] [--self-test]
"""
import argparse, datetime as dt, glob, json, os, statistics, subprocess, sys

ap = argparse.ArgumentParser()
HERE = os.path.dirname(os.path.abspath(__file__))
ap.add_argument("--paper-dir", default=os.path.join(HERE, "..", "paper"))
ap.add_argument("--paper-track", default=os.path.join(HERE, "..", "63_paper_track", "paper_track.py"))
ap.add_argument("--seed-candidates", default=None)
ap.add_argument("--data-dir", default=os.path.expanduser("~/workspace/18w-work"))
ap.add_argument("--cost", type=float, default=0.005)
ap.add_argument("--skip-generate", action="store_true", help="only backfill+stats on existing cold_*.json")
ap.add_argument("--self-test", action="store_true", help="synthetic backfill/stats check, no files written")
args = ap.parse_args()
PAPER = os.path.abspath(args.paper_dir)

def cumulative(positions, equity_curve):
    closed = [p for p in positions if p.get("status") == "closed" and p.get("net_ret") is not None]
    nets = [p["net_ret"] for p in closed]
    vals = (equity_curve or {}).get("values") or []
    mdd = None
    if vals:
        pk, mdd = vals[0], 0.0
        for v in vals:
            pk = max(pk, v); mdd = min(mdd, v / pk - 1 if pk else 0.0)
    return dict(tracked_n=len(positions), closed_n=len(closed),
                open_n=sum(1 for p in positions if p.get("status") == "open"),
                expired_unclosed_n=sum(1 for p in positions if p.get("backfill") == "expired_unclosed_未核实"),
                win_rate=(round(sum(1 for x in nets if x > 0) / len(nets), 4) if nets else None),
                mean_net_ret=(round(statistics.mean(nets), 4) if nets else None),
                median_net_ret=(round(statistics.median(nets), 4) if nets else None),
                sum_net_ret_8slot=(round(sum(nets) / 8, 4) if nets else None),
                equity_latest=(vals[-1] if vals else None),
                equity_max_drawdown=(round(mdd, 4) if mdd is not None else None),
                cost_assumed=args.cost,
                note="closed_n=0 时胜率/收益 null（未核实，不编）；equity=8槽等权空槽现金(63口径)")

def backfill(positions, latest_day):
    """Mark expiry state; 63 already closes sellable expired trades."""
    for p in positions:
        if p.get("status") == "closed":
            p["backfill"] = "closed_backfilled" if p.get("exit_date") else "closed_未核实"
        elif p.get("sell_date") and latest_day and p["sell_date"] <= latest_day:
            p["backfill"] = "expired_unclosed_未核实"  # limit-down/suspension defer or data gap
        else:
            p["backfill"] = "not_due"
    return positions

if args.self_test:
    demo = [dict(sym="sz000001", status="closed", sell_date="2026-01-10", exit_date="2026-01-10", net_ret=0.095),
            dict(sym="sz000002", status="closed", sell_date="2026-01-10", exit_date="2026-01-10", net_ret=-0.055),
            dict(sym="sz000003", status="open", sell_date="2026-01-09"),
            dict(sym="sz000004", status="open", sell_date="2026-02-01")]
    backfill(demo, "2026-01-15")
    c = cumulative(demo, {"values": [1.0, 1.02, 0.99, 1.01]})
    print("SELFTEST positions", json.dumps(demo, ensure_ascii=False))
    print("SELFTEST cumulative", json.dumps(c, ensure_ascii=False))
    assert c["tracked_n"] == 4 and c["closed_n"] == 2 and c["win_rate"] == 0.5
    assert c["expired_unclosed_n"] == 1 and abs(c["equity_max_drawdown"] - (0.99/1.02-1)) < 1e-4
    print("SELFTEST PASS"); sys.exit(0)

os.makedirs(PAPER, exist_ok=True)
if not args.skip_generate:
    cmd = [sys.executable, args.paper_track, "--paper-dir", PAPER,
           "--data-dir", args.data_dir, "--cost", str(args.cost)]
    if args.seed_candidates:
        cmd += ["--seed-candidates", args.seed_candidates]
    print("STEP1 generate via item63:", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, text=True, capture_output=True)
    print(r.stdout, end="")
    if r.stderr:
        print("[63 stderr]\n" + r.stderr, end="")
    if r.returncode != 0:
        print(f"STEP1 FAILED rc={r.returncode}"); sys.exit(r.returncode)

files = sorted(glob.glob(os.path.join(PAPER, "cold_*.json")))
if not files:
    print("NO cold_*.json in paper dir; nothing to unify (未核实)"); sys.exit(1)
docs = []
for f in files:
    try: docs.append((f, json.load(open(f))))
    except Exception as e: print(f"skip unreadable {f}: {e}")
latest_file, latest = docs[-1]
SIG = latest["signal_date"]; LATEST = latest.get("data_latest_trading_day", SIG)
print(f"STEP2 backfill: files={len(docs)} latest={os.path.basename(latest_file)} signal={SIG} data_latest={LATEST}")

# positions: 63 ledger in newest file is the rebuilt full ledger (seed+prior)
positions = backfill([dict(p) for p in latest.get("prior_positions", [])], LATEST)
for p in positions:
    print("POSITION", json.dumps(p, ensure_ascii=False))

# entry-confirmation queue: prior candidates, entry day arrived, unconfirmed
queue = []
db = None
daily = os.path.join(args.data_dir, "data", "daily_bs.parquet")
for f, doc in docs:
    for c in doc.get("next_day_candidates", []):
        if c.get("entry_price") is not None:
            continue  # 63-confirmed, already in ledger
        est = c.get("entry_date_est")
        q = dict(sym=c["sym"], code=c.get("code"), name=c.get("name"),
                 signal_date=doc["signal_date"], entry_date_est=est,
                 status=("entry_due_unconfirmed" if est and est <= LATEST else "entry_pending"),
                 observed_entry_close=None, sealed_limit_up=None, gate="未核实",
                 note="门(入场日等权>20日线)未核实前不计入持仓；观察价仅回填记录")
        if q["status"] == "entry_due_unconfirmed" and os.path.exists(daily):
            try:
                if db is None:
                    import pandas as pd
                    db = pd.read_parquet(daily, engine="fastparquet",
                                         columns=["date", "code", "open", "high", "close", "isST"])
                    db["code2"] = db["code"].str.replace(".", "", regex=False)
                rows = db[(db["code2"] == c["sym"]) & (db["date"] <= est)].sort_values("date")
                if len(rows) and rows.iloc[-1]["date"] == est:
                    r0 = rows.iloc[-1]; q["observed_entry_close"] = round(float(r0["close"]), 2)
                    if len(rows) >= 2:
                        prev = float(rows.iloc[-2]["close"])
                        q["sealed_limit_up"] = bool(r0["close"] / prev - 1 >= 0.095
                                                    and r0["close"] >= float(r0["high"]) * 0.999)
                else:
                    q["note"] += "；daily_bs无入场日行（未核实）"
            except Exception as e:
                q["note"] += f"；daily_bs读取失败未核实: {e}"
        queue.append(q)
for q in queue:
    print("ENTRY_QUEUE", json.dumps(q, ensure_ascii=False))
print(f"ENTRY_QUEUE n={len(queue)} due_unconfirmed={sum(1 for q in queue if q['status']=='entry_due_unconfirmed')}")

cum = cumulative(positions, latest.get("equity_curve"))
print("CUMULATIVE", json.dumps(cum, ensure_ascii=False))
print(f"CANDIDATES signal={SIG} n={len(latest.get('next_day_candidates', []))} "
      f"funnel={json.dumps(latest.get('funnel', {}), ensure_ascii=False)}")
print("DATA_GAPS", json.dumps(latest.get("data_gaps", []), ensure_ascii=False))

out = dict(item=60, system="统一纸面跟踪入口（复用63候选生成/账本，60做回填+累计；只记录不下单）",
           rule=latest.get("rule"), signal_date=SIG, run_date=dt.date.today().isoformat(),
           data_latest_trading_day=LATEST, source63_file=os.path.basename(latest_file),
           data_gaps=latest.get("data_gaps", []), funnel=latest.get("funnel", {}),
           next_day_candidates=latest.get("next_day_candidates", []),
           entry_confirmation_queue=queue, positions=positions, cumulative=cum,
           equity_curve=latest.get("equity_curve", {}),
           disclaimer="只记录不下单不发邮件；未到期/未确认写未核实，不编")
path = os.path.join(PAPER, f"{SIG}.json")
json.dump(out, open(path, "w"), ensure_ascii=False, indent=1)
print(f"WROTE {path} candidates={len(out['next_day_candidates'])} tracked={cum['tracked_n']} "
      f"closed={cum['closed_n']} open={cum['open_n']} win_rate={cum['win_rate']}")
