#!/usr/bin/env python3
"""1368 auction-fetch draft: Sina hq batch parser + retry/stop logic.
DRAFT ONLY: no network. Fetcher is injected; tests use synthetic samples.
Spec source: research/helper/1358_auction-source-spec/report.md
  main  : https://hq.sinajs.cn/list=<codes comma-joined>  Referer finance.sina.com.cn, 1 batch req
          fields name[0]/open[1]/prev_close[2]/current[3]/volume_raw[8]/date[30]/time[31] (GBK, comma)
          NOTE open[1]/volume[8] index+unit unverified in local code (1358) -> cross-check vs current[3]
  backup: https://qt.gtimg.cn/q=<codes>  '~' fields current[3]/prev_close[4]/datetime[30], try once only
  banned: push2 (rate-limited 2026-12-11) not used as 09:25 source
  times (Asia/Shanghai): first 09:25:10, retries 09:25:40/09:26:10, max 3 main attempts,
          judge cutoff 09:29:30, hard stop 09:30:00 (later price = audit only, never backfill entry)
  403/429: stop that source, no retry, no proxy/UA bypass; backup 403/429 -> all missing
  missing single: reject_reason=no_open_price, data_status=missing_auction, never judged band-out
  band: ratio=auction_price/template_prev_close in [0.960,0.970] inclusive (1356/1358)
"""
import re
from dataclasses import dataclass, field

BAND_LO, BAND_HI = 0.960, 0.970
ATTEMPT_TIMES = ["09:25:10", "09:25:40", "09:26:10"]  # main, max 3
CUTOFF = "09:29:30"
HARD_STOP = "09:30:00"
SINA_URL = "https://hq.sinajs.cn/list={codes}"
TENCENT_URL = "https://qt.gtimg.cn/q={codes}"
HEADERS_SINA = {"Referer": "https://finance.sina.com.cn"}  # draft only, not sent here


def sina_code(code: str) -> str:
    """6-digit code -> sina/qt prefixed code. 6/9->sh, 0/2/3->sz, else unknown."""
    if code.startswith(("6", "9")):
        return "sh" + code
    if code.startswith(("0", "2", "3")):
        return "sz" + code
    raise ValueError(f"unknown prefix for code {code}")


def build_batch_url(template: str, codes: list[str]) -> str:
    return template.format(codes=",".join(sina_code(c) for c in codes))


_LINE = re.compile(r'var\s+hq_str_(\w+)="([^"]*)";?')


def parse_sina_hq(text: str) -> dict[str, dict]:
    """Parse `var hq_str_sh600000="name,open,prev,current,...,volume[8],...,date[30],time[31]";`
    Empty payload (suspended/unknown) -> row present with empty fields.
    Malformed/short rows are kept as parse_error, never silently dropped."""
    out = {}
    for m in _LINE.finditer(text):
        prefixed, payload = m.group(1), m.group(2)
        code = prefixed[2:]
        if payload.strip() == "":
            out[code] = {"code": code, "parse_error": "empty_payload"}
            continue
        f = payload.split(",")
        if len(f) < 32:
            out[code] = {"code": code, "parse_error": f"short_fields_{len(f)}"}
            continue
        try:
            out[code] = {
                "code": code, "name": f[0],
                "open": float(f[1]), "prev_close": float(f[2]), "current": float(f[3]),
                "volume_raw": f[8], "volume_unit": "unit_unverified",
                "date": f[30], "time": f[31], "source": "sina_hq",
            }
        except ValueError:
            out[code] = {"code": code, "parse_error": "non_numeric_price"}
    return out


def parse_tencent(text: str) -> dict[str, dict]:
    """Backup: v_sh600000="1~name~code~current[3]~prev_close[4]~...~datetime[30]~...";
    Pre-09:30 current==auction print is an unverified assumption (1358)."""
    out = {}
    for m in re.finditer(r'v_(\w+)="([^"]*)";?', text):
        code, f = m.group(1)[2:], m.group(2).split("~")
        if len(f) < 31:
            out[code] = {"code": code, "parse_error": f"short_fields_{len(f)}"}
            continue
        try:
            dt = f[30]  # YYYYMMDDHHMMSS
            out[code] = {
                "code": code, "name": f[1], "open": float(f[3]),  # judged price = current
                "prev_close": float(f[4]), "current": float(f[3]),
                "volume_raw": "", "volume_unit": "unit_unverified",
                "date": f"{dt[0:4]}-{dt[4:6]}-{dt[6:8]}", "time": f"{dt[8:10]}:{dt[10:12]}:{dt[12:14]}",
                "source": "tencent_current_pre0930",
            }
        except (ValueError, IndexError):
            out[code] = {"code": code, "parse_error": "non_numeric_or_bad_datetime"}
    return out


@dataclass
class FetchResult:
    rows: dict = field(default_factory=dict)      # code -> judged/missing record
    main_attempts: int = 0
    backup_attempts: int = 0
    stopped_sources: list = field(default_factory=list)
    log: list = field(default_factory=list)


def _judge(codes, template_prev, parsed, expect_date):
    """Return (rows, batch_stale). Single missing -> no_open_price, others judged."""
    rows, stale_votes = {}, 0
    for code in codes:
        prev = template_prev[code]
        r = parsed.get(code)
        if r is None or "parse_error" in r or r.get("open", 0) <= 0:
            rows[code] = {"code": code, "auction_price": None, "open_ratio": None,
                          "pass_open_band": None, "reject_reason": "no_open_price",
                          "data_status": "missing_auction",
                          "notes": (r or {}).get("parse_error") or ("missing_row" if r is None else "open_le_zero")}
            continue
        if r["date"] != expect_date or r["time"] < "09:25:00":
            stale_votes += 1
            rows[code] = {"code": code, "auction_price": None, "open_ratio": None,
                          "pass_open_band": None, "reject_reason": "no_open_price",
                          "data_status": "missing_auction", "notes": "stale"}
            continue
        ratio = r["open"] / prev
        notes = []
        if abs(r["open"] - r["current"]) > 0.005:
            notes.append("open_current_mismatch")  # still judge by open (1358)
        if abs(r["prev_close"] - prev) > 0.005:
            notes.append("prev_close_mismatch_template_kept")
        rows[code] = {"code": code, "auction_price": r["open"], "auction_time": r["time"],
                      "auction_volume": r["volume_raw"], "volume_unit": r["volume_unit"],
                      "open_ratio": round(ratio, 6),
                      "pass_open_band": BAND_LO <= ratio <= BAND_HI,
                      "reject_reason": "" if BAND_LO <= ratio <= BAND_HI else "outside_band",
                      "data_status": "ok", "source": r["source"], "notes": ";".join(notes)}
    # whole batch stale/empty -> caller may retry; partial stale stays missing
    batch_stale = stale_votes == len(codes) or len(parsed) == 0
    return rows, batch_stale


def fetch_auction(codes, template_prev, fetcher, expect_date="2026-12-14", now="09:25:10"):
    """fetcher(source, url, attempt_time) -> (status:int, text:str); may raise TimeoutError.
    Injected so draft never touches network. Logic per 1358 exactly."""
    res = FetchResult()
    if now > CUTOFF:
        res.log.append(f"refused_after_cutoff now={now} cutoff={CUTOFF} audit_only_no_entry_judgement")
        for code in codes:
            res.rows[code] = {"code": code, "auction_price": None, "pass_open_band": None,
                              "reject_reason": "no_open_price", "data_status": "missing_auction",
                              "notes": "after_cutoff_not_fetched"}
        return res

    def try_backup(reason):
        res.log.append(f"backup_once reason={reason}")
        res.backup_attempts += 1
        try:
            status, text = fetcher("tencent", build_batch_url(TENCENT_URL, codes), ATTEMPT_TIMES[min(res.main_attempts, 2)])
        except TimeoutError:
            res.log.append("backup_timeout_all_missing"); return None
        if status in (403, 429):
            res.stopped_sources.append(f"tencent_{status}")
            res.log.append(f"backup_http_{status}_stop_all_missing"); return None
        if status != 200 or not text.strip():
            res.log.append(f"backup_bad_status_{status}_all_missing"); return None
        rows, stale = _judge(codes, template_prev, parse_tencent(text), expect_date)
        return None if stale else rows

    for i, t in enumerate(ATTEMPT_TIMES):
        res.main_attempts += 1
        try:
            status, text = fetcher("sina", build_batch_url(SINA_URL, codes), t)
        except TimeoutError:
            res.log.append(f"main_attempt{i+1}_{t}_timeout"); continue
        if status in (403, 429):
            res.stopped_sources.append(f"sina_{status}")
            res.log.append(f"main_http_{status}_stop_source_no_retry")
            rows = try_backup(f"sina_{status}")
            break
        if status != 200 or not text.strip():
            res.log.append(f"main_attempt{i+1}_{t}_bad_status_{status}_or_empty"); continue
        rows, stale = _judge(codes, template_prev, parse_sina_hq(text), expect_date)
        if stale:
            res.log.append(f"main_attempt{i+1}_{t}_stale_or_empty_batch"); continue
        res.log.append(f"main_attempt{i+1}_{t}_ok")
        break
    else:
        rows = try_backup("main_3_attempts_exhausted")

    if rows is None:  # all missing: band events must stay blank upstream, not 0 (1358)
        rows = {c: {"code": c, "auction_price": None, "open_ratio": None, "pass_open_band": None,
                    "reject_reason": "no_open_price", "data_status": "missing_auction",
                    "notes": "auction_missing_all"} for c in codes}
    n_missing = sum(1 for r in rows.values() if r["data_status"] == "missing_auction")
    if 0 < n_missing < len(codes):
        for r in rows.values():
            r["notes"] = (r.get("notes", "") + f";partial_missing_{n_missing}/{len(codes)}").strip(";")
    res.rows = rows
    return res


# ---------------- synthetic samples (invented prices, NOT market data) ----------------
def sina_line(prefixed, name, open_, prev, current, volume="123456", date="2026-12-14", time="09:25:03"):
    f = ["0"] * 33
    f[0], f[1], f[2], f[3], f[8], f[30], f[31] = name, f"{open_:.2f}", f"{prev:.2f}", f"{current:.2f}", volume, date, time
    return f'var hq_str_{prefixed}="{",".join(f)}";'


def tencent_line(prefixed, name, code, current, prev, dt="20261214092503"):
    f = ["0"] * 50
    f[1], f[2], f[3], f[4], f[30] = name, code, f"{current:.2f}", f"{prev:.2f}", dt
    return f'v_{prefixed}="{"~".join(f)}";'


def main():
    codes = ["600000", "000001", "600001", "000002", "600002"]
    prev = {c: 10.00 for c in codes}
    checks = []
    def chk(name, cond, detail=""):
        checks.append(cond)
        print(f"CHECK1368 {name} {'PASS' if cond else 'FAIL'} {detail}")

    print("1368 auction-fetch draft, synthetic samples only, 0 network, 0 backtest")
    print(f"spec main=sina_hq_batch backup=tencent_qt_once push2=banned attempts={ATTEMPT_TIMES} cutoff={CUTOFF} hard_stop={HARD_STOP} band=[{BAND_LO},{BAND_HI}]")
    print(f"batch_url_example {build_batch_url(SINA_URL, codes)}")

    # Case1 parse+judge: in-band 9.65, out 9.90, missing row, open=0, mismatch in-band 9.60 edge
    sample = "\n".join([
        sina_line("sh600000", "SYN_A", 9.65, 10.00, 9.65),
        sina_line("sz000001", "SYN_B", 9.90, 10.00, 9.90),
        # 600001 row absent
        sina_line("sz000002", "SYN_D", 0.00, 10.00, 0.00),
        sina_line("sh600002", "SYN_E", 9.60, 10.00, 9.80),
        'var hq_str_sh999999="";',
    ])
    parsed = parse_sina_hq(sample)
    chk("parse_fields", parsed["600000"]["open"] == 9.65 and parsed["600000"]["prev_close"] == 10.00
        and parsed["600000"]["date"] == "2026-12-14" and parsed["600000"]["time"] == "09:25:03"
        and parsed["600000"]["volume_raw"] == "123456", f"600000={parsed['600000']}")
    chk("parse_empty_payload", parsed["999999"]["parse_error"] == "empty_payload")
    r = fetch_auction(codes, prev, lambda s, u, t: (200, sample))
    for c in codes:
        print(f"case1 {c} {r.rows[c]}")
    chk("case1_in_band", r.rows["600000"]["pass_open_band"] is True and r.rows["600000"]["open_ratio"] == 0.965)
    chk("case1_out_band", r.rows["000001"]["pass_open_band"] is False and r.rows["000001"]["reject_reason"] == "outside_band")
    chk("case1_missing_row_no_open_price", r.rows["600001"]["reject_reason"] == "no_open_price"
        and r.rows["600001"]["pass_open_band"] is None)
    chk("case1_open_zero_no_open_price", r.rows["000002"]["reject_reason"] == "no_open_price")
    chk("case1_edge_mismatch_judged_by_open", r.rows["600002"]["pass_open_band"] is True
        and "open_current_mismatch" in r.rows["600002"]["notes"] and "partial_missing_2/5" in r.rows["600002"]["notes"])
    chk("case1_one_attempt", r.main_attempts == 1 and r.backup_attempts == 0, f"log={r.log}")

    # Case2 stale then ok -> retry within 3
    stale = sina_line("sh600000", "SYN_A", 9.65, 10.00, 9.65, date="2026-12-11")
    good = "\n".join(sina_line(sina_code(c), "SYN", 9.65, 10.00, 9.65) for c in codes)
    seq = iter([(200, stale), (200, good)])
    # stale sample has 1 of 5 rows stale + 4 missing -> not whole-batch stale by votes;
    # use full stale batch to exercise retry path as spec intends (whole batch stale)
    stale_full = "\n".join(sina_line(sina_code(c), "SYN", 9.65, 10.00, 9.65, date="2026-12-11") for c in codes)
    seq = iter([(200, stale_full), (200, good)])
    r = fetch_auction(codes, prev, lambda s, u, t: next(seq))
    print(f"case2 log={r.log} attempts={r.main_attempts}")
    chk("case2_stale_retry_then_ok", r.main_attempts == 2 and all(v["pass_open_band"] for v in r.rows.values()))

    # Case3 403 main -> stop, no main retry, backup once ok
    tenc = "\n".join(tencent_line(sina_code(c), "SYN", c, 9.70, 10.00) for c in codes)
    calls = []
    def f3(s, u, t):
        calls.append(s); return (403, "") if s == "sina" else (200, tenc)
    r = fetch_auction(codes, prev, f3)
    print(f"case3 calls={calls} log={r.log} 600000={r.rows['600000']}")
    chk("case3_403_stop_backup_once", calls == ["sina", "tencent"] and r.stopped_sources == ["sina_403"]
        and r.rows["600000"]["pass_open_band"] is True and r.rows["600000"]["source"] == "tencent_current_pre0930")

    # Case4 429 main + 403 backup -> all missing, no further tries
    calls = []
    def f4(s, u, t):
        calls.append(s); return (429, "") if s == "sina" else (403, "")
    r = fetch_auction(codes, prev, f4)
    print(f"case4 calls={calls} log={r.log}")
    chk("case4_both_rate_limited_all_missing", calls == ["sina", "tencent"]
        and all(v["reject_reason"] == "no_open_price" for v in r.rows.values()))

    # Case5 timeout x3 -> cap, backup timeout -> all missing
    calls = []
    def f5(s, u, t):
        calls.append((s, t)); raise TimeoutError
    r = fetch_auction(codes, prev, f5)
    print(f"case5 calls={calls} log={r.log}")
    chk("case5_retry_cap_3_plus_backup1", r.main_attempts == 3 and r.backup_attempts == 1
        and [t for s, t in calls if s == "sina"] == ATTEMPT_TIMES
        and all(v["data_status"] == "missing_auction" for v in r.rows.values()))

    # Case6 after cutoff: fetcher must not be called
    calls = []
    r = fetch_auction(codes, prev, lambda s, u, t: calls.append(s) or (200, good), now="09:29:31")
    print(f"case6 calls={calls} log={r.log}")
    chk("case6_after_cutoff_no_fetch", calls == [] and all(v["reject_reason"] == "no_open_price" for v in r.rows.values()))

    # Case7 malformed short row kept as missing, not crash / not band-out
    bad = 'var hq_str_sh600000="SYN,9.65,10.00";'
    r = fetch_auction(["600000"], {"600000": 10.00}, lambda s, u, t: (200, bad))
    print(f"case7 row={r.rows['600000']} log={r.log}")
    chk("case7_short_row_missing", r.rows["600000"]["reject_reason"] == "no_open_price"
        and "short_fields" in r.rows["600000"]["notes"] or r.rows["600000"]["data_status"] == "missing_auction")

    print(f"SUMMARY1368 checks={sum(checks)}/{len(checks)} PASS synthetic_codes=5 cases=7 network=0 backtest=0")
    print("unverified: sina open[1]/volume[8] index+unit, tencent current=auction print, 09:25:10 settle lag, live fetch never run")
    assert all(checks), "FAIL"


if __name__ == "__main__":
    main()
