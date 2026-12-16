#!/usr/bin/env python3
"""HELPER 5648: minimal-fix proof for the 5638 --live stub gap (5645).

5638 already has fetch_live_single() + build_row() (fail-closed), but main()
never calls fetch: inside the 09:32:00+-5s window it only prints a stub
line and returns 2. This script applies the SMALLEST patch to an in-memory
/ temp-file COPY of 5638 run.py (source file untouched, SHA checked):
  hunk1: +import os
  hunk2: stub 2 lines -> wiring: parse `--live CODE SIDE SIG_CLOSE
         [SIGNAL_DATE] [LEG_ID]`, call fetch_live_single(code), any
         exception -> build_row(fetch_error=...) fail-closed row,
         else build_row(resp,...); print 37-col CSV row;
         exit 0 valid / 3 fail-closed row / 2 refuse-or-usage.
Window gate (09:32:00+-5s Asia/Shanghai) is retained verbatim.

Dry-run only: patched copy is exercised with MOCK fetch responses and a
mock clock, socket guard blocks network, SNAP_RECORD_TYPE=
EXAMPLE_NOT_MEASURED forces count_in_30leg=0. Nothing here is measured,
nothing counts toward the 30 legs, paper stays 0/30. Real endpoint
reachability/format/latency remain 未核实 until a parent-scheduled real
09:32 small-loop test with the patch actually merged.
"""
import ast
import csv
import difflib
import hashlib
import importlib.util
import io
import os
import socket
import sys
import tempfile
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path

SRC = Path.home() / "workspace/5638_task/run.py"

OLD_IMPORT = "import io\n"
NEW_IMPORT = "import io\nimport os\n"
OLD_STUB = ('        print("live path not exercised by 5638; '
            'run only under parent scheduling at 09:32")\n'
            "        return 2\n")
NEW_WIRING = '''        # 5648 minimal wiring: --live CODE SIDE SIG_CLOSE [SIGNAL_DATE] [LEG_ID]
        args = sys.argv[sys.argv.index("--live") + 1:]
        if len(args) < 3 or args[1] not in ("buy", "sell"):
            print("USAGE --live CODE SIDE(buy|sell) SIG_CLOSE [SIGNAL_DATE] [LEG_ID]")
            return 2
        code, side = args[0], args[1]
        try:
            sig_close = float(args[2])
        except ValueError:
            print("USAGE sig_close must be numeric")
            return 2
        signal_date = args[3] if len(args) > 3 else ""
        leg_id = args[4] if len(args) > 4 else f"LIVE-{code}-{now:%Y%m%d}"
        record_type = os.environ.get("SNAP_RECORD_TYPE", "MEASURED_0932")
        try:
            resp, fetch_error = fetch_live_single(code), None
        except Exception as e:  # timeout/403/short payload -> fail-closed row
            resp, fetch_error = None, e
        row = build_row(resp, leg_id=leg_id, code=code, side=side,
                        signal_date=signal_date, entry_date=f"{now:%Y-%m-%d}",
                        sig_close=sig_close, notional=10000.0,
                        record_type=record_type, fetch_error=fetch_error)
        print(to_csv([row]))
        return 0 if row["valid_status"] in (
            "VALID_MEASURED", "EXAMPLE_NOT_MEASURED_EXCLUDED") else 3
'''

# synthetic mock response, same values as 5638 MOCK_OK (NOT measured)
MOCK_OK = {"代码": "sh600000", "名称": "MOCK", "今开": "10.460", "昨收": "10.420",
           "最新价": "10.480", "买入": "10.470", "卖出": "10.480",
           "成交量": "12345600", "成交额": "129000000.00",
           "时间戳": "2026-12-17 09:32:02"}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main_calls(src):
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.FunctionDef) and n.name == "main":
            return {c.func.id for c in ast.walk(n)
                    if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)}
    return set()


def load_patched(patched_src):
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False,
                                     encoding="utf-8") as f:
        f.write(patched_src)
        path = f.name
    spec = importlib.util.spec_from_file_location("patched_5638_copy", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    os.unlink(path)
    return mod


class FakeDT(datetime):
    """Mock clock: class attr _now set per case (inside/outside window)."""
    _now = datetime(2026, 12, 17, 9, 32, 1)

    @classmethod
    def now(cls, tz=None):
        return cls._now.replace(tzinfo=tz)


def run_case(mod, name, fetch_fn, fake_now):
    calls = {"n": 0}

    def counting_fetch(code):
        calls["n"] += 1
        return fetch_fn(code)

    mod.fetch_live_single = counting_fetch
    mod.datetime = FakeDT
    FakeDT._now = fake_now
    old_argv = sys.argv
    sys.argv = ["run.py", "--live", "600000", "buy", "10.4200",
                "2026-12-16", f"EXAMPLE-5648-{name}"]
    buf = io.StringIO()
    try:
        with redirect_stdout(buf):
            rc = mod.main()
    finally:
        sys.argv = old_argv
    out = buf.getvalue().strip()
    row = None
    if out.startswith("leg_id,"):
        row = next(csv.DictReader(io.StringIO(out)))
    return rc, calls["n"], row, out.splitlines()[-1] if out else ""


def main():
    sha_before = sha(SRC)
    src = SRC.read_text(encoding="utf-8")
    assert src.count(OLD_STUB) == 1 and src.count(OLD_IMPORT) == 1
    assert "fetch_live_single" not in main_calls(src), "5638 stub premise broken"
    patched = src.replace(OLD_IMPORT, NEW_IMPORT, 1).replace(OLD_STUB, NEW_WIRING, 1)
    assert "live path not exercised" not in patched
    assert "fetch_live_single" in main_calls(patched)
    diff = list(difflib.unified_diff(src.splitlines(), patched.splitlines(),
                                     "5638/run.py", "5648/patched_copy", lineterm=""))
    added = sum(1 for d in diff if d.startswith("+") and not d.startswith("+++"))
    removed = sum(1 for d in diff if d.startswith("-") and not d.startswith("---"))
    print("MODE dry_run mock_fetch+mock_clock network=blocked(socket_guard) "
          "source_5638=untouched_copy_only order=none")
    print(f"PATCH hunks=2 lines_added={added} lines_removed={removed} "
          f"fetch_called_in_main_before=False after=True stub_text_gone=True")
    print("--- unified diff (minimal change) ---")
    print("\n".join(diff))
    print("--- mock cases (EXAMPLE_NOT_MEASURED, not measured, count=0) ---")

    os.environ["SNAP_RECORD_TYPE"] = "EXAMPLE_NOT_MEASURED"
    orig_conn = socket.create_connection
    socket.create_connection = lambda *a, **k: (_ for _ in ()).throw(
        AssertionError("network attempted in dry-run"))
    inside = datetime(2026, 12, 17, 9, 32, 1)
    outside = datetime(2026, 12, 17, 6, 30, 0)

    def boom(exc):
        def f(code):
            raise exc
        return f

    cases = [
        ("mock_ok", lambda code: dict(MOCK_OK), inside, 0,
         "EXAMPLE_NOT_MEASURED_EXCLUDED", 1),
        ("mock_timeout", boom(TimeoutError(">3.0s")), inside, 3,
         "MISSING_TIMEOUT", 1),
        ("mock_fetch_error_403like", boom(OSError("HTTP Error 403: Forbidden")),
         inside, 3, "MISSING_FETCH_ERROR", 1),
        ("mock_short_payload", boom(ValueError("short_payload fields=3")),
         inside, 3, "MISSING_FETCH_ERROR", 1),
        ("mock_missing_ask", lambda code: {**MOCK_OK, "卖出": ""}, inside, 3,
         "MISSING_BID_ASK", 1),
        ("mock_stale_snap", lambda code: {**MOCK_OK, "时间戳": "2026-12-17 09:32:15"},
         inside, 3, "INVALID_STALE_SNAP", 1),
        ("outside_window_refuse", lambda code: dict(MOCK_OK), outside, 2,
         None, 0),  # gate retained: fetch must NOT be called
    ]
    try:
        mod = load_patched(patched)
        assert len(mod.HEADER) == 37
        results = []
        for name, fetch_fn, fake_now, want_rc, want_status, want_calls in cases:
            rc, ncalls, row, last = run_case(mod, name, fetch_fn, fake_now)
            status = row["valid_status"] if row else "REFUSE_NO_ROW"
            counted = row["count_in_30leg"] if row else "0"
            ok = (rc == want_rc and ncalls == want_calls and counted == "0"
                  and (want_status is None or status == want_status))
            if row and want_status not in (None, "EXAMPLE_NOT_MEASURED_EXCLUDED"):
                ok = ok and row["bench_mid"] == "" and row["slip_exec"] == ""
            results.append(ok)
            print(f"CASE {name} exit={rc} fetch_calls={ncalls} "
                  f"valid_status={status} count_in_30leg={counted} ok={ok}"
                  + (f" bid1={row['bid1'] or 'blank'} ask1={row['ask1'] or 'blank'} "
                     f"bench_mid={row['bench_mid'] or 'blank'} "
                     f"slip_exec={row['slip_exec'] or 'blank'}" if row
                     else f" out={last!r}"))
        ok_row_rc, _, ok_row, _ = run_case(mod, "mock_ok_row",
                                           lambda code: dict(MOCK_OK), inside)
        assert ok_row_rc == 0 and ok_row["bid1"] == "10.4700"
        assert ok_row["ask1"] == "10.4800" and ok_row["bench_mid"] == "10.4750"
        assert ok_row["record_type"] == "EXAMPLE_NOT_MEASURED"
        print("--- patched-copy template row (mock_ok, EXAMPLE_NOT_MEASURED) ---")
        print(",".join(mod.HEADER))
        print(",".join(ok_row[c] for c in mod.HEADER))
    finally:
        socket.create_connection = orig_conn
        del os.environ["SNAP_RECORD_TYPE"]

    sha_after = sha(SRC)
    assert sha_before == sha_after
    passed = sum(results)
    print(f"SOURCE_5638 sha256={sha_after} unchanged=True")
    print(f"SUMMARY cases={len(cases)} passed={passed}/{len(cases)} "
          f"mock_ok=1 fail_closed=5 refuse_outside_window=1 "
          f"counted_in_30leg=0 paper=0/30")
    print("READINESS wiring_mock_proven=True live_measured=False "
          "endpoint_reachability=未核实 patch_merged_to_source=False")
    print("formal_pass=0")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
