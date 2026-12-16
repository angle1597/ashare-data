#!/usr/bin/env python3
"""HELPER 5638: 09:32 single-ticket snapshot collector, dry-run proof.

Per 5635: full-market Sina spot takes ~77s >> 09:32:00+-5s window, so
collection must be single-ticket / small candidate batch, retaining the
Sina buy/sell columns (买入=bid1, 卖出=ask1) that helper-02 dropped.
6/9 fields conditionally obtainable (bid1/ask1/snap_time/cum_vol/last_px/
cum_amt); bid1_vol/ask1_vol/open_vol unavailable locally -> left blank
(missing), never backfilled.

Default mode = DRY RUN: mock responses only, sockets blocked, no quote
fetch, no order. The live path exists but is double-gated (--live flag AND
inside the 09:32:00+-5s Asia/Shanghai window) and is NOT exercised here;
its endpoint response format is 未核实 until a real 09:32 small-loop test.

Fail-closed: timeout / missing / zero / crossed / stale (>5s off target)
=> price & derived fields left blank, valid_status=INVALID_*/MISSING_*,
count_in_30leg=0. Nothing is proxied or impersonated as measured.
"""
import csv
import io
import socket
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

TEMPLATE = Path.home() / "workspace/5630_task/slippage_template.csv"
HEADER = TEMPLATE.read_text(encoding="utf-8").splitlines()[0].split(",")
assert len(HEADER) == 37, len(HEADER)

TARGET_HMS = (9, 32, 0)
WINDOW_S = 5
TIMEOUT_S = 3.0  # single-ticket request budget; must fit inside +-5s window


def sina_symbol(code: str) -> str:
    return ("sh" if code.startswith(("6", "9")) else "sz") + code


def fetch_live_single(code: str) -> dict:
    """Live single-ticket fetch (NOT run in dry-run; format 未核实).

    Sina hq single-quote endpoint returns one line:
    var hq_str_sh600000="name,open,prev_close,last,high,low,bid1,ask1,
    cum_vol_shares,cum_amt,...,date,time,...";
    Mapped onto the same Chinese-column dict the akshare spot source uses
    (买入/卖出 retained, unlike helper-02's keep list).
    """
    import urllib.request
    url = f"https://hq.sinajs.cn/list={sina_symbol(code)}"
    req = urllib.request.Request(url, headers={"Referer": "https://finance.sina.com.cn"})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:  # timeout -> caller fail-closed
        raw = r.read().decode("gbk", errors="replace")
    payload = raw.split('"')[1].split(",")
    if len(payload) < 32:
        raise ValueError(f"short_payload fields={len(payload)}")
    return {
        "代码": sina_symbol(code), "名称": payload[0],
        "今开": payload[1], "昨收": payload[2], "最新价": payload[3],
        "买入": payload[6], "卖出": payload[7],          # bid1 / ask1 retained
        "成交量": payload[8], "成交额": payload[9],
        "时间戳": f"{payload[30]} {payload[31]}",
    }


def _f(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x else None  # NaN -> None


def build_row(resp, *, leg_id, code, side, signal_date, entry_date,
              sig_close, notional, record_type, fetch_error=None):
    """Normalize one Sina-column dict into a 5630-template row, fail-closed."""
    row = {c: "" for c in HEADER}
    row.update(leg_id=leg_id, code=code, side=side, signal_date=signal_date,
               entry_date=entry_date, sig_close=f"{sig_close:.4f}",
               notional=f"{notional:.2f}", record_type=record_type,
               count_in_30leg="0", bench_source="", sim_fill_source="")

    def invalid(status, reason):
        # blank every measured/derived field; never proxy
        for c in ("open_px", "open_vol", "snap_time", "last_px", "bid1", "ask1",
                  "bid1_vol", "ask1_vol", "cum_vol", "cum_amt", "bench_mid",
                  "sim_fill", "slip_exec", "drift_vs_sigclose", "drift_vs_open",
                  "participation_rate"):
            row[c] = ""
        row["valid_status"] = status
        row["note"] = f"{record_type}; fail_closed={reason}; fields_blank_not_proxied"
        return row

    if fetch_error is not None:
        kind = "MISSING_TIMEOUT" if isinstance(fetch_error, TimeoutError) else "MISSING_FETCH_ERROR"
        return invalid(kind, f"{type(fetch_error).__name__}:{fetch_error}")
    if not isinstance(resp, dict) or not resp:
        return invalid("MISSING_EMPTY_RESPONSE", "empty")
    if str(resp.get("代码", ""))[-6:] != code:
        return invalid("INVALID_CODE_MISMATCH", f"resp_code={resp.get('代码')}")

    bid1, ask1 = _f(resp.get("买入")), _f(resp.get("卖出"))   # retained columns
    last, open_px = _f(resp.get("最新价")), _f(resp.get("今开"))
    cum_vol, cum_amt = _f(resp.get("成交量")), _f(resp.get("成交额"))
    snap_raw = str(resp.get("时间戳", "")).strip()
    try:
        snap = datetime.strptime(snap_raw, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return invalid("MISSING_SNAP_TIME", f"snap_time={snap_raw!r}")
    target = snap.replace(hour=TARGET_HMS[0], minute=TARGET_HMS[1], second=TARGET_HMS[2])
    if snap.date().isoformat() != entry_date:
        return invalid("INVALID_SNAP_DATE", f"snap={snap_raw} entry={entry_date}")
    if abs((snap - target).total_seconds()) > WINDOW_S:
        return invalid("INVALID_STALE_SNAP", f"snap={snap_raw} off_target_s={(snap-target).total_seconds():.0f}")
    if bid1 is None or ask1 is None:
        return invalid("MISSING_BID_ASK", f"bid1={resp.get('买入')!r} ask1={resp.get('卖出')!r}")
    if bid1 <= 0 or ask1 <= 0:
        return invalid("INVALID_BID_ASK_ZERO", f"bid1={bid1} ask1={ask1} (suspended/sealed?)")
    if bid1 > ask1:
        return invalid("INVALID_CROSSED_BOOK", f"bid1={bid1} ask1={ask1}")
    if last is None or last <= 0 or open_px is None or open_px <= 0:
        return invalid("MISSING_LAST_OPEN", f"last={resp.get('最新价')!r} open={resp.get('今开')!r}")
    if cum_vol is None or cum_amt is None or cum_amt <= 0:
        return invalid("MISSING_CUM_VOL_AMT", f"cum_vol={resp.get('成交量')!r} cum_amt={resp.get('成交额')!r}")

    bench_mid = (bid1 + ask1) / 2.0
    sim_fill = ask1 if side == "buy" else bid1
    slip = sim_fill / bench_mid - 1.0 if side == "buy" else 1.0 - sim_fill / bench_mid
    row.update(
        open_px=f"{open_px:.4f}", open_vol="",          # open_vol unavailable (5635): blank
        snap_time=snap_raw, last_px=f"{last:.4f}",
        bid1=f"{bid1:.4f}", ask1=f"{ask1:.4f}",
        bid1_vol="", ask1_vol="",                        # unavailable locally (5635): blank
        cum_vol=f"{cum_vol:.0f}", cum_amt=f"{cum_amt:.2f}",
        bench_mid=f"{bench_mid:.4f}", sim_fill=f"{sim_fill:.4f}",
        slip_exec=f"{slip:.6f}",
        drift_vs_sigclose=f"{bench_mid / sig_close - 1.0:.6f}",
        drift_vs_open=f"{bench_mid / open_px - 1.0:.6f}",
        participation_rate=f"{notional / cum_amt:.6f}",
        bench_source="SINA_0932_MID_BID_ASK", sim_fill_source="SINA_0932_ASK1" if side == "buy" else "SINA_0932_BID1",
        valid_status="EXAMPLE_NOT_MEASURED_EXCLUDED" if record_type == "EXAMPLE_NOT_MEASURED" else "VALID_MEASURED",
        note=(f"{record_type}; mock_dry_run_not_measured; bid1_vol/ask1_vol/open_vol=missing_blank(5635); "
              f"snap_off_target_s={(snap-target).total_seconds():+.0f}"),
    )
    if record_type != "EXAMPLE_NOT_MEASURED":
        row["count_in_30leg"] = "1"
    return row


def to_csv(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=HEADER)
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().strip()


# ---------------- dry-run mocks (synthetic values, NOT measured) ----------------
BASE = dict(leg_id="EXAMPLE-5638-01", code="600000", side="buy",
            signal_date="2026-12-16", entry_date="2026-12-17",
            sig_close=10.4200, notional=10000.0, record_type="EXAMPLE_NOT_MEASURED")
MOCK_OK = {"代码": "sh600000", "名称": "MOCK", "今开": "10.460", "昨收": "10.420",
           "最新价": "10.480", "买入": "10.470", "卖出": "10.480",
           "成交量": "12345600", "成交额": "129000000.00",
           "时间戳": "2026-12-17 09:32:02"}


def dry_run():
    # prove no network: any socket connect attempt raises
    orig = socket.create_connection
    socket.create_connection = lambda *a, **k: (_ for _ in ()).throw(
        AssertionError("network attempted in dry-run"))
    cases = []
    try:
        t0 = time.perf_counter()
        cases.append(("mock_ok", build_row(MOCK_OK, **BASE)))
        parse_ms = (time.perf_counter() - t0) * 1000
        cases.append(("mock_timeout", build_row(None, fetch_error=TimeoutError(f">{TIMEOUT_S}s"),
                                                **{**BASE, "leg_id": "EXAMPLE-5638-02"})))
        cases.append(("mock_missing_ask", build_row({**MOCK_OK, "卖出": ""},
                                                    **{**BASE, "leg_id": "EXAMPLE-5638-03"})))
        cases.append(("mock_zero_bid_sealed_or_suspended", build_row({**MOCK_OK, "买入": "0.000"},
                                                                      **{**BASE, "leg_id": "EXAMPLE-5638-04"})))
        cases.append(("mock_stale_snap_093215", build_row({**MOCK_OK, "时间戳": "2026-12-17 09:32:15"},
                                                          **{**BASE, "leg_id": "EXAMPLE-5638-05"})))
        cases.append(("mock_crossed_book", build_row({**MOCK_OK, "买入": "10.490"},
                                                     **{**BASE, "leg_id": "EXAMPLE-5638-06"})))
    finally:
        socket.create_connection = orig

    ok = cases[0][1]
    assert ok["record_type"] == "EXAMPLE_NOT_MEASURED" and ok["count_in_30leg"] == "0"
    assert ok["bid1"] == "10.4700" and ok["ask1"] == "10.4800"
    assert ok["bid1_vol"] == ok["ask1_vol"] == ok["open_vol"] == ""
    assert abs(float(ok["bench_mid"]) - 10.475) < 1e-9
    assert abs(float(ok["slip_exec"]) - (10.48 / 10.475 - 1)) < 1e-6
    for name, r in cases[1:]:
        assert r["count_in_30leg"] == "0" and r["bench_mid"] == "" and r["slip_exec"] == "", name
        assert r["valid_status"].startswith(("MISSING_", "INVALID_")), (name, r["valid_status"])

    print("MODE dry_run mock_only network=blocked(socket_guard) order=none")
    print(f"HEADER cols={len(HEADER)} source=5630_task/slippage_template.csv exact_match=1")
    print(f"PARSE_VALIDATE_MS {parse_ms:.3f} (mock parse only; live single-ticket latency 未核实)")
    for name, r in cases:
        print(f"CASE {name} valid_status={r['valid_status']} count_in_30leg={r['count_in_30leg']} "
              f"bid1={r['bid1'] or 'blank'} ask1={r['ask1'] or 'blank'} bench_mid={r['bench_mid'] or 'blank'} "
              f"slip_exec={r['slip_exec'] or 'blank'}")
    print(f"MOCK_OK snap_time={ok['snap_time']} last_px={ok['last_px']} cum_vol={ok['cum_vol']} "
          f"cum_amt={ok['cum_amt']} bench_mid={ok['bench_mid']} sim_fill={ok['sim_fill']} "
          f"slip_exec={ok['slip_exec']} drift_vs_sigclose={ok['drift_vs_sigclose']} "
          f"drift_vs_open={ok['drift_vs_open']} participation_rate={ok['participation_rate']}")
    print("MISSING_BLANK bid1_vol,ask1_vol,open_vol (5635 local-unavailable, not proxied)")
    print("--- template row (mock_ok, EXAMPLE_NOT_MEASURED) ---")
    print(to_csv([ok]))
    print("--- fail-closed rows ---")
    print(to_csv([r for _, r in cases[1:]]))
    print(f"SUMMARY cases={len(cases)} ok_mock=1 fail_closed={len(cases)-1} counted_in_30leg=0 paper=0/30")
    print("formal_pass=0")
    return 0


def main():
    if "--live" in sys.argv:
        from zoneinfo import ZoneInfo
        now = datetime.now(ZoneInfo("Asia/Shanghai")).replace(tzinfo=None)
        target = now.replace(hour=TARGET_HMS[0], minute=TARGET_HMS[1], second=TARGET_HMS[2], microsecond=0)
        if abs((now - target).total_seconds()) > WINDOW_S:
            print(f"REFUSE live outside 09:32:00+-{WINDOW_S}s window now={now:%H:%M:%S}")
            return 2
        print("live path not exercised by 5638; run only under parent scheduling at 09:32")
        return 2
    return dry_run()


if __name__ == "__main__":
    sys.exit(main())
