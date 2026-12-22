#!/usr/bin/env python3
"""548 formal candidate producer (7279).

Gap closed: em548_daily.funnel() only prints counts -- it writes no
candidates CSV for formal_append_548_632_v3.py (7276 V3 assumes a CSV
exists), and its flip list applies neither the frozen low-cold gate
(pos60<=0.40 and ret20<=0 at buy-1) nor the frozen 180-day per-code
dedup (18w-work/548_qturn_lowcold.py). Hand-copying its flips into the
formal ledger would book non-low-cold / duplicate legs toward the 30.

This producer, run by the 17:40 writer after em548_daily --daily:
- flips: same TTM sign reconstruction as em548_daily (statDate month in
  {3,6,9}, prev report period TTM<0, current TTM>0), NOTICE_DATE=pubDate,
  only pubDate >= WIRED_FROM and pubDate == --date (default today
  Asia/Shanghai; stale pubDates are counted, never emitted -- the 7269
  append guard would reject them late anyway, and emitting them invites
  recorded_at forgery).
- dedup180: drop if same code has a 548 ledger leg (any status except
  rejected_*) or an earlier emitted candidate with pubDate within
  180 days (frozen: keep only if (d-last).days > 180).
- lowcold at buy-1: buy = first trade day > pubDate, buy-1 = last trade
  day <= pubDate. pos60 over the 60 global trade days ending buy-1
  (close forward-filled over suspensions, mirroring frozen Cf),
  ret20 = close[buy-1]/close[buy-21]-1. Need >=61 global days and a
  finite close at buy-21..buy-1 window start, else drop as
  insufficient_history (reported, never guessed).
- Entry buyable gates (isST/prev_close<3/sealed open) cannot be judged
  at pubDate evening; settle_all_v3.py (7279) applies them at fill time,
  exactly like 632 in 7270.
- Always writes the candidates CSV (header even when zero rows) so a
  stale file from a previous day can never be appended (7273 trap).
Output columns: line,signal_date,code,note (append v3 format).
"""
import argparse, datetime as dt, os, sys
import pandas as pd

WIRED_FROM = "2026-12-21"
INC_DEFAULT = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/disclosure-wiring/em_yjbb_increment.csv")
LEDGER_DEFAULT = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
DAILY_DEFAULT = os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")


def ttm_sign(inc_by_code, code, stat_date):
    """Same reconstruction as em548_daily.ttm_sign. None if a period missing."""
    d = dt.date.fromisoformat(stat_date)
    keys = (stat_date, f"{d.year-1}-12-31", f"{d.year-1}-{stat_date[5:]}")
    sub = inc_by_code.get(code, {})
    vals = []
    for k in keys:
        v = sub.get(k)
        if v is None or pd.isna(v):
            return None
        vals.append(float(v))
    ttm = vals[0] + vals[1] - vals[2]
    return (ttm > 0) - (ttm < 0)


def find_flips(inc):
    """All epsTTM neg->pos flips in the increment table (em548 semantics)."""
    inc_by_code = {}
    for code, sub in inc.groupby("code"):
        inc_by_code[code] = dict(zip(sub["statDate"], sub["PARENT_NETPROFIT"]))
    flips = []
    for _, r in inc.iterrows():
        if int(r.statDate[5:7]) not in (3, 6, 9):
            continue
        cur = ttm_sign(inc_by_code, r.code, r.statDate)
        d = dt.date.fromisoformat(r.statDate)
        prev_q = {3: f"{d.year-1}-12-31", 6: f"{d.year}-03-31",
                  9: f"{d.year}-06-30"}[d.month]
        prev = (ttm_sign(inc_by_code, r.code, prev_q)
                if int(prev_q[5:7]) in (3, 6, 9) else None)
        if cur and prev and prev < 0 and cur > 0:
            flips.append((str(r.code).zfill(6), r.statDate,
                          str(r.NOTICE_DATE)[:10]))
    # frozen: same code+statDate earliest pubDate
    flips.sort(key=lambda x: x[2])
    seen, out = set(), []
    for code, stat, pub in flips:
        if (code, stat) in seen:
            continue
        seen.add((code, stat))
        out.append((code, stat, pub))
    return out


def lowcold(code, pub, daily_by_code, trade_days):
    """(ok, reason, pos60, ret20) at buy-1 = last trade day <= pub."""
    prior = [t for t in trade_days if t <= pub]
    if len(prior) < 61:
        return False, "insufficient_history", None, None
    window = prior[-61:]  # buy-61 .. buy-1; need close[buy-21] and 60d range
    rows = daily_by_code.get(code, {})
    closes, last = [], None
    # forward-fill from the code's last close at/before window start
    before = [t for t in trade_days if t < window[0] and t in rows]
    if before:
        last = rows[before[-1]]
    for t in window:
        if t in rows and pd.notna(rows[t]) and float(rows[t]) > 0:
            last = float(rows[t])
        closes.append(last)
    if any(c is None for c in closes):
        return False, "insufficient_history", None, None
    seg = closes[-60:]
    mn, mx = min(seg), max(seg)
    if mx <= mn:
        return False, "flat_range", None, None
    pos60 = (closes[-1] - mn) / (mx - mn)
    ret20 = closes[-1] / closes[-21] - 1
    if pos60 > 0.40:
        return False, "not_low_pos60", pos60, ret20
    if ret20 > 0:
        return False, "not_cold_ret20", pos60, ret20
    return True, "lowcold", pos60, ret20


def judge(flips, ledger, daily_by_code, trade_days, date):
    """Return (candidates, drops list of (code,pub,reason)). Pure."""
    last_leg = {}
    if len(ledger):
        m = ledger[(ledger["line"].astype(str) == "548")
                   & ~ledger["status"].astype(str).str.startswith("rejected_")]
        for _, r in m.iterrows():
            c = str(r["code"]).zfill(6)
            sd = str(r["signal_date"])[:10]
            if c not in last_leg or sd > last_leg[c]:
                last_leg[c] = sd
    cands, drops = [], []
    for code, stat, pub in sorted(flips, key=lambda x: (x[2], x[0])):
        if pub < WIRED_FROM:
            drops.append((code, pub, "before_wired_from")); continue
        if pub != date:
            drops.append((code, pub, "stale_pubdate_not_emitted")); continue
        prev = last_leg.get(code)
        if prev and (dt.date.fromisoformat(pub)
                     - dt.date.fromisoformat(prev)).days <= 180:
            drops.append((code, pub, f"dedup180 last={prev}")); continue
        ok, reason, pos60, ret20 = lowcold(code, pub, daily_by_code, trade_days)
        if not ok:
            drops.append((code, pub, reason)); continue
        cands.append({"line": "548", "signal_date": pub, "code": code,
                      "note": f"stat={stat};pos60={pos60:.4f};ret20={ret20:.4f};"
                              "funnel548_7279"})
        last_leg[code] = pub
    return cands, drops


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=None,
                    help="pubDate to emit, default today Asia/Shanghai")
    ap.add_argument("--increment", default=INC_DEFAULT)
    ap.add_argument("--ledger", default=LEDGER_DEFAULT)
    ap.add_argument("--daily", default=DAILY_DEFAULT)
    ap.add_argument("--out", required=True, help="candidates CSV (always written)")
    a = ap.parse_args()
    date = a.date or dt.datetime.now(
        dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%d")
    inc = pd.read_csv(a.increment, dtype={"code": str})
    inc["code"] = inc["code"].str.zfill(6)
    ledger = pd.read_csv(a.ledger, dtype=str, keep_default_na=False)
    daily = pd.read_csv(a.daily, usecols=["date", "code", "close"],
                        dtype={"code": str})
    daily["code"] = daily["code"].str.zfill(6)
    trade_days = sorted(daily["date"].unique())
    daily_by_code = {c: dict(zip(s["date"], s["close"]))
                     for c, s in daily.groupby("code")}
    flips = find_flips(inc)
    cands, drops = judge(flips, ledger, daily_by_code, trade_days, date)
    for code, pub, reason in drops:
        if pub >= WIRED_FROM:
            print(f"DROP548 {code} pub={pub} {reason}")
    pd.DataFrame(cands, columns=["line", "signal_date", "code", "note"]).to_csv(
        a.out, index=False)
    print(f"FUNNEL548_CANDIDATES date={date} flips={len(flips)} "
          f"candidates={len(cands)} drops={len(drops)} "
          f"inc_notice_max={inc.NOTICE_DATE.max()} out={a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
