#!/usr/bin/env python3
"""HELPER_TODO #64: cold-pool candidates x 09:25 auction -> paper tracking (record only).

Reuses existing infra, builds nothing new:
- #2  crawl/auction.py + .github/workflows/crawl-auction.yml (09:30/16:30) writes
      auc_YYYYMM.parquet (date,code,auc_price,auc_vol_lots,auc_orders) to release `auction`.
- #63 research/helper/paper/cold_<signal>.json (candidates + prior_positions).
- #120 research/helper/paper/w4_<date>.json (W4 recorder; untouched here).

This script only joins the cold list to auction fields and writes
paper/cold_auction_<signal>.json (+ .csv next to it). Auction source priority:
1. --auction-parquet with real 09:25 auc_price  -> auction_source=real_0925
2. otherwise daily_bs open/preclose proxy       -> auction_source=proxy_open_not_0925_auction
   auction_price_0925 / auction_vol / unmatched stay null and are marked 未核实;
   the open price is NEVER presented as a 09:25 auction snapshot.
No orders, no email, no real money.
"""
import argparse, csv, json, statistics, sys
from pathlib import Path


def load_daily(path, codes):
    import pandas as pd
    db = pd.read_parquet(path, engine="fastparquet",
                         columns=["date", "code", "open", "preclose", "close", "isST", "tradestatus"])
    db["code6"] = db["code"].astype(str).str[-6:]
    db = db[db["code6"].isin(codes)]
    return {(str(r.date)[:10], r.code6): r for r in db.itertuples()}


def load_auction(path):
    """Real 09:25 snapshot from crawl/auction.py auc_YYYYMM.parquet."""
    import pandas as pd
    a = pd.read_parquet(path, engine="fastparquet")
    out = {}
    for r in a.itertuples():
        code = str(r.code)[-6:]
        out[(str(r.date)[:10], code)] = {
            "auction_price_0925": float(r.auc_price) if r.auc_price == r.auc_price else None,
            "auction_vol_lots": float(r.auc_vol_lots) if getattr(r, "auc_vol_lots", None) == getattr(r, "auc_vol_lots", None) else None,
            "auction_orders": float(r.auc_orders) if getattr(r, "auc_orders", None) == getattr(r, "auc_orders", None) else None,
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cold-json", required=True, help="research/helper/paper/cold_<signal>.json (#63)")
    ap.add_argument("--daily-bs", default="~/workspace/18w-work/data/daily_bs.parquet")
    ap.add_argument("--auction-parquet", default=None, help="real auc_YYYYMM.parquet from #2; omit = open proxy, 未核实")
    ap.add_argument("--paper-dir", default="../paper")
    args = ap.parse_args()

    cold = json.loads(Path(args.cold_json).expanduser().read_text(encoding="utf-8"))
    signal = cold["signal_date"]
    rows_in = []
    for c in cold.get("next_day_candidates", []):
        rows_in.append(dict(role="candidate", code=str(c.get("code") or c["sym"][-6:]), name=c.get("name"),
                            signal_date=signal, target_date=cold.get("entry_date_est")))
    for p in cold.get("prior_positions", []):
        rows_in.append(dict(role="position", code=str(p["code"]), name=p.get("name"),
                            signal_date=p.get("signal_date"), target_date=p.get("entry_date"),
                            entry_price_close=p.get("entry_price"), sell_date=p.get("sell_date")))
    codes = {r["code"] for r in rows_in}
    daily = load_daily(Path(args.daily_bs).expanduser(), codes) if codes else {}
    auction = load_auction(Path(args.auction_parquet).expanduser()) if args.auction_parquet else {}

    rows, gaps = [], []
    for r in rows_in:
        d = daily.get((r["target_date"], r["code"]))
        a = auction.get((r["target_date"], r["code"]))
        proxy_open = float(d.open) if d is not None and d.open == d.open else None
        preclose = float(d.preclose) if d is not None and d.preclose == d.preclose else None
        gap = round((proxy_open / preclose - 1) * 100, 4) if proxy_open and preclose else None
        if gap is not None:
            gaps.append(gap)
        rows.append({**r,
            "auction_source": "real_0925" if a and a["auction_price_0925"] else "proxy_open_not_0925_auction",
            "auction_price_0925": a["auction_price_0925"] if a else None,
            "auction_vol_lots": a["auction_vol_lots"] if a else None,
            "auction_orders": a["auction_orders"] if a else None,
            "auction_unmatched_vol": None,  # no source yet: 未核实, never fabricated
            "proxy_open": proxy_open, "preclose": preclose, "gap_pct_proxy": gap,
            "isST_target": int(d.isST) if d is not None else None,
            "status": ("real_0925" if a and a["auction_price_0925"] else
                       "proxy_only_auction_未核实" if gap is not None else "missing_daily_未核实")})

    stats = {"n_rows": len(rows), "n_candidate": sum(r["role"] == "candidate" for r in rows),
             "n_position": sum(r["role"] == "position" for r in rows),
             "n_real_0925": sum(r["auction_source"] == "real_0925" for r in rows),
             "n_proxy_gap": len(gaps), "n_missing_gap": len(rows) - len(gaps),
             "gap_pct_median": round(statistics.median(gaps), 4) if gaps else None,
             "gap_pct_mean": round(statistics.mean(gaps), 4) if gaps else None,
             "gap_pct_min": min(gaps) if gaps else None, "gap_pct_max": max(gaps) if gaps else None,
             "n_gap_gt_5pct": sum(g > 5 for g in gaps), "n_gap_lt_minus_5pct": sum(g < -5 for g in gaps),
             "n_gap_abs_ge_9p5pct_sealed_like": sum(abs(g) >= 9.5 for g in gaps)}
    out = {"item": 64, "signal_date": signal, "cold_source": Path(args.cold_json).name,
           "data_latest_trading_day": cold.get("data_latest_trading_day"),
           "auction_snapshot": args.auction_parquet or "none supplied: open-price proxy only, 09:25 auction 未核实",
           "infra_reused": "#2 crawl/auction.py + crawl-auction.yml 09:30/16:30; #63 cold json; #120 w4 recorder untouched",
           "data_gaps": cold.get("data_gaps", []) + [
               "09:25 auction price/vol/unmatched: 未核实 until first real snapshot lands (2026-12-14 per #2)",
               "2026-12-10/2026-12-11 daily bars not in local daily_bs (max 2026-12-09): 未核实"],
           "gap_stats": stats, "rows": rows,
           "disclaimer": "只记录不下单；proxy_open 是日线开盘价代理，不是 9:25 竞价快照"}
    paper = Path(args.paper_dir).expanduser(); paper.mkdir(parents=True, exist_ok=True)
    jp = paper / f"cold_auction_{signal}.json"; cp = paper / f"cold_auction_{signal}.csv"
    jp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    with cp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["code"]); w.writeheader(); w.writerows(rows)
    print(f"signal={signal} rows={stats['n_rows']} candidate={stats['n_candidate']} position={stats['n_position']}")
    print(f"real_0925={stats['n_real_0925']} proxy_gap={stats['n_proxy_gap']} missing_gap={stats['n_missing_gap']}")
    print(f"gap_pct median={stats['gap_pct_median']} mean={stats['gap_pct_mean']} min={stats['gap_pct_min']} max={stats['gap_pct_max']} "
          f"gt5={stats['n_gap_gt_5pct']} lt-5={stats['n_gap_lt_minus_5pct']} sealed_like={stats['n_gap_abs_ge_9p5pct_sealed_like']}")
    for r in rows:
        print(f"{r['code']} {r['name']} role={r['role']} target={r['target_date']} proxy_open={r['proxy_open']} "
              f"preclose={r['preclose']} gap_pct_proxy={r['gap_pct_proxy']} auction_0925={r['auction_price_0925']} status={r['status']}")
    print(f"wrote {jp} and {cp}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
