#!/usr/bin/env python3
"""4042 baostock同日对照小闭环可行性：装库/登录/样本股isST对照的卡点清单与最小验证步骤。

只验通道不启用信号；403/429立刻停、不重试风暴；失败如实记录错误原文，不造数。
规格依据4037：连续20日同日mismatch=0+变更>=3解锁，当前0日不启用。
样本：4033快照 name_has_ST=1 前3只 + =0 前3只（按symbol排序，确定性）。
输出打印并写入同目录 output.txt。
"""
import csv
import os
import signal
import subprocess
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
SNAPSHOT = os.path.expanduser("~/workspace/4033_task/snapshot_2026-12-15.csv")
VENDOR = "/tmp/4042_vendor"
PIP_TIMEOUT_S = 180
BAOSTOCK_TIMEOUT_S = 90
QUERY_START = "2026-12-01"
QUERY_END = "2026-12-15"

LINES = []


def log(s=""):
    print(s, flush=True)
    LINES.append(str(s))


def flush_output():
    with open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(LINES) + "\n")


def has_403_429(text):
    return ("403" in text) or ("429" in text)


def load_samples():
    with open(SNAPSHOT, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    st = sorted([r for r in rows if r["name_has_ST"] == "1"], key=lambda r: r["symbol"])[:3]
    normal = sorted([r for r in rows if r["name_has_ST"] == "0"], key=lambda r: r["symbol"])[:3]
    log(f"SNAPSHOT rows={len(rows)} name_has_ST1={sum(1 for r in rows if r['name_has_ST']=='1')} "
        f"name_has_ST0={sum(1 for r in rows if r['name_has_ST']=='0')} date={rows[0]['date']}")
    for r in st + normal:
        log(f"SAMPLE symbol={r['symbol']} name={r['name']} name_has_ST={r['name_has_ST']}")
    return st + normal


def try_import():
    try:
        import baostock as bs
        log(f"IMPORT ok version={getattr(bs, '__version__', 'unknown')} path={getattr(bs, '__file__', 'unknown')}")
        return bs
    except Exception as e:
        log(f"IMPORT_FAIL {type(e).__name__}: {e}")
        return None


def pip_install_once():
    """单次限时 pip install 到 /tmp vendor 目录（避开系统 externally-managed 限制，不改系统环境）。"""
    cmd = [sys.executable, "-m", "pip", "install", "--target", VENDOR,
           "--no-input", "--disable-pip-version-check", "baostock"]
    log(f"PIP_CMD {' '.join(cmd)} timeout_s={PIP_TIMEOUT_S}")
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=PIP_TIMEOUT_S)
        elapsed = time.time() - t0
        out = (p.stdout or "") + (p.stderr or "")
        log(f"PIP_RESULT returncode={p.returncode} elapsed_s={elapsed:.1f}")
        for line in out.strip().splitlines()[-15:]:
            log(f"PIP_OUT {line}")
        if has_403_429(out):
            log("STOP_403_429 pip output contains 403/429, stop, no retry")
            return "stop_403_429"
        if p.returncode != 0:
            return "pip_failed"
        if VENDOR not in sys.path:
            sys.path.insert(0, VENDOR)
        return "pip_ok"
    except subprocess.TimeoutExpired as e:
        elapsed = time.time() - t0
        out = ((e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")) + \
              ((e.stderr or b"").decode(errors="replace") if isinstance(e.stderr, bytes) else (e.stderr or ""))
        log(f"PIP_TIMEOUT elapsed_s={elapsed:.1f} timeout_s={PIP_TIMEOUT_S}")
        for line in out.strip().splitlines()[-15:]:
            log(f"PIP_OUT {line}")
        if has_403_429(out):
            log("STOP_403_429 pip output contains 403/429, stop, no retry")
            return "stop_403_429"
        return "pip_timeout"


class BaostockTimeout(Exception):
    pass


def _alarm(signum, frame):
    raise BaostockTimeout(f"baostock phase exceeded {BAOSTOCK_TIMEOUT_S}s")


def baostock_phase(bs, samples):
    """login + 样本股 query_history_k_data_plus isST，与快照对照计数。返回 dict。"""
    result = {"login_ok": 0, "queried": 0, "compared": 0, "match": 0, "mismatch": 0,
              "same_day_compared": 0, "same_day_match": 0, "same_day_mismatch": 0,
              "latest_dates": []}
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(BAOSTOCK_TIMEOUT_S)
    try:
        lg = bs.login()
        log(f"LOGIN error_code={lg.error_code} error_msg={lg.error_msg}")
        if str(lg.error_code) != "0":
            if has_403_429(str(lg.error_code) + str(lg.error_msg)):
                log("STOP_403_429 login response contains 403/429, stop, no retry")
            return result
        result["login_ok"] = 1
        for r in samples:
            sym = r["symbol"]  # e.g. sh600053 -> sh.600053
            code = f"{sym[:2]}.{sym[2:]}"
            rs = bs.query_history_k_data_plus(
                code, "date,code,isST",
                start_date=QUERY_START, end_date=QUERY_END,
                frequency="d", adjustflag="3")
            log(f"QUERY symbol={sym} code={code} error_code={rs.error_code} error_msg={rs.error_msg}")
            if str(rs.error_code) != "0":
                if has_403_429(str(rs.error_code) + str(rs.error_msg)):
                    log("STOP_403_429 query response contains 403/429, stop, no retry")
                    break
                continue
            rows = []
            while rs.next():
                rows.append(rs.get_row_data())
            result["queried"] += 1
            if not rows:
                log(f"ROW symbol={sym} rows=0 latest_date=none isST=none "
                    f"name_has_ST={r['name_has_ST']} compare=unavailable")
                continue
            latest = rows[-1]  # [date, code, isST]
            result["latest_dates"].append(latest[0])
            isst_raw = latest[2]
            try:
                isst = int(float(isst_raw)) if str(isst_raw).strip() != "" else None
            except ValueError:
                isst = None
            snap = int(r["name_has_ST"])
            same_day = 1 if latest[0] == r["date"] else 0
            if isst is None:
                log(f"ROW symbol={sym} rows={len(rows)} latest_date={latest[0]} isST_raw={isst_raw!r} "
                    f"name_has_ST={snap} same_day_as_snapshot={same_day} compare=unavailable")
                continue
            eq = 1 if isst == snap else 0
            result["compared"] += 1
            result["match"] += eq
            result["mismatch"] += (1 - eq)
            if same_day:
                result["same_day_compared"] += 1
                result["same_day_match"] += eq
                result["same_day_mismatch"] += (1 - eq)
            log(f"ROW symbol={sym} rows={len(rows)} latest_date={latest[0]} isST={isst} "
                f"name_has_ST={snap} same_day_as_snapshot={same_day} match={eq}")
        try:
            lo = bs.logout()
            log(f"LOGOUT error_code={lo.error_code} error_msg={lo.error_msg}")
        except Exception as e:
            log(f"LOGOUT_FAIL {type(e).__name__}: {e}")
    except BaostockTimeout as e:
        log(f"BAOSTOCK_TIMEOUT {e}")
    except Exception as e:
        log(f"BAOSTOCK_FAIL {type(e).__name__}: {e}")
        for line in traceback.format_exc().strip().splitlines()[-8:]:
            log(f"TRACE {line}")
        if has_403_429(str(e)):
            log("STOP_403_429 exception contains 403/429, stop, no retry")
    finally:
        signal.alarm(0)
    return result


def main():
    log("TASK 4042 baostock same-day crosscheck small-loop feasibility (channel only, signal not enabled)")
    log(f"PYTHON {sys.version.split()[0]} executable={sys.executable}")
    samples = load_samples()

    bs = try_import()
    pip_status = "already_installed" if bs is not None else None
    if bs is None:
        pip_status = pip_install_once()
        log(f"PIP_STATUS {pip_status}")
        if pip_status == "pip_ok":
            bs = try_import()
    log(f"BAOSTOCK_AVAILABLE {1 if bs is not None else 0} pip_status={pip_status}")

    if bs is None:
        log("COMPARE compared=0 match=0 mismatch=0 same_day_compared=0 login_ok=0 queried=0")
        log("VERDICT channel_verified=0 signal_enabled=0 consecutive_pass_days=0 formal_pass=0")
        flush_output()
        return

    res = baostock_phase(bs, samples)
    latest = ",".join(sorted(set(res["latest_dates"]))) if res["latest_dates"] else "none"
    log(f"COMPARE compared={res['compared']} match={res['match']} mismatch={res['mismatch']} "
        f"same_day_compared={res['same_day_compared']} same_day_match={res['same_day_match']} "
        f"same_day_mismatch={res['same_day_mismatch']} login_ok={res['login_ok']} "
        f"queried={res['queried']}/6 latest_dates={latest} query_range={QUERY_START}..{QUERY_END}")
    channel = 1 if (res["login_ok"] == 1 and res["compared"] > 0) else 0
    log(f"VERDICT channel_verified={channel} signal_enabled=0 consecutive_pass_days=0 formal_pass=0")
    flush_output()


if __name__ == "__main__":
    main()
