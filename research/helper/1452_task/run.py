#!/usr/bin/env python3
"""1452 12-14三账fetch_ts字段并入预检: 按1447冻结口径核eps/maskA/W4三账
空表(1427空表/1432顺序/1442映射)fetch字段齐全性与标注一致性.
只预检+合成校验, 不实抓不联网不计数.
1447的13字段 = trade_date,code + 11个fetch并入字段. 三账身份字段为
book,symbol,row_id(symbol如sh600127), code须=symbol后6位, 不得另编.
arrival类字段(approx/first_arrival/by_deadline)只对W4竞价有定义(名义
09:25/截止09:29); eps/maskA为收盘账, 该三字段恒未核实, 不得套竞价口径.
"""
import copy, re
from datetime import datetime, timezone, timedelta

UNV = "未核实"
TZ8 = timezone(timedelta(hours=8))
TRADE_DATE = "2026-12-14"
NOMINAL = datetime(2026, 12, 14, 9, 25, 0, tzinfo=TZ8)
DEADLINE = datetime(2026, 12, 14, 9, 29, 0, tzinfo=TZ8)
LAG_LABEL = "approx_arrival_not_src_lag_未核实"
TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}\+08:00$")

EPS = ["sz001234"]
MASKA = ["sh603378", "sz001234", "sz002743", "sz002816"]
W4 = ["sh600127", "sh600149", "sh600396", "sh600682", "sh600706",
      "sh600719", "sh600818", "sh601086", "sh603696", "sh603755",
      "sh603825", "sh603991", "sh605011", "sz000759", "sz001219",
      "sz001230", "sz002162", "sz002432", "sz002623", "sz003039"]
BOOKS = {"eps": EPS, "maskA": MASKA, "W4": W4}

# 1432各账原字段(身份+原始+派生)
ORIG = {
 "eps": ["book", "symbol", "row_id", "traded_1214", "close_1214",
         "isST_1214", "sealed_LU_1214", "entry_eligible",
         "entry_price_close", "disposition"],
 "maskA": ["book", "symbol", "row_id", "traded_1214", "close_1214",
           "isST_1214", "sealed_LU_1214"],
 "W4": ["book", "symbol", "row_id", "prev_close_1211", "auction_price",
        "open_price", "open_ratio", "in_band", "disposition"],
}
# 1447的13字段: trade_date/code为映射核对, 其余11为并入字段
FETCH13 = ["trade_date", "code", "fetch_start_ts", "fetch_ts", "fetch_seq",
           "src_ts", "src_lag_s", "arrival_lag_approx_s", "lag_label",
           "first_arrival_fetch_ts", "first_arrival_seq",
           "arrival_by_deadline", "freshness_verdict"]
MERGE_RULES = [
 "M1 三账每行齐13字段(trade_date,code+11并入), 缺一/多一即整行未核实; code=symbol后6位",
 "M2 空表初态: fetch_start_ts/fetch_ts/fetch_seq/arrival四字段=未核实, src_ts/src_lag_s/freshness_verdict恒字面量未核实, lag_label恒approx_arrival_not_src_lag_未核实",
 "M3 fetch三件套同生同死: fetch_start_ts/fetch_ts/fetch_seq要么全未核实(未抓)要么全实填(ISO8601毫秒+08:00/int>=1), 不得半填",
 "M4 arrival_lag_approx_s/first_arrival_*/arrival_by_deadline只对W4竞价有定义; eps/maskA收盘账恒未核实, 填数值/bool即违规",
 "M5 同一轮询同源多行共享同一fetch_seq与fetch_ts(1447每轮每源一次); 同seq不得对应两个fetch_ts, seq全局严格递增",
 "M6 snapshot_ts(1432 S8)与fetch_ts是两个时刻, 不得互填; src_ts(1432 S1)并入后恒未核实, 不得因S1登记而填具体时刻",
 "M7 sz001234在eps/maskA两账: 原始收盘值须一致(1432 S7); fetch出处可同轮共享或分轮各记, 但seq不得冲突复用",
 "M8 W4未到齐/pending时fetch三件套可记本轮轮询, arrival四字段仍未核实, 不得用fetch_ts冒充first_arrival",
]

def parse_ts(s):
    if not isinstance(s, str) or not TS_RE.match(s):
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S.%f%z")
    except ValueError:
        return None

def empty_row(book, symbol, idx):
    r = {f: UNV for f in ORIG[book]}
    r.update({"book": book, "symbol": symbol, "row_id": f"{book}-{idx+1:02d}",
              "trade_date": TRADE_DATE, "code": symbol[2:],
              "fetch_start_ts": UNV, "fetch_ts": UNV, "fetch_seq": UNV,
              "src_ts": UNV, "src_lag_s": UNV, "arrival_lag_approx_s": UNV,
              "lag_label": LAG_LABEL, "first_arrival_fetch_ts": UNV,
              "first_arrival_seq": UNV, "arrival_by_deadline": UNV,
              "freshness_verdict": UNV})
    if book == "eps":
        r["entry_price_close"] = ""  # 1432: 留空, 不得默认
    return r

def empty_books():
    return {b: [empty_row(b, s, i) for i, s in enumerate(syms)]
            for b, syms in BOOKS.items()}

def validate_row(r):
    fails = []
    book = r.get("book")
    if book not in BOOKS:
        return [f"bad_book:{book}"]
    expect = set(ORIG[book]) | set(FETCH13)
    if set(r) != expect:
        fails.append(f"field_set_mismatch:{book}/{r.get('symbol')}:{sorted(set(r)^expect)}")
        return fails
    if r["symbol"] not in BOOKS[book]:
        fails.append(f"symbol_not_in_book:{book}/{r['symbol']}")
    if r["trade_date"] != TRADE_DATE:
        fails.append("trade_date_mismatch")
    if r["code"] != r["symbol"][2:] or not re.fullmatch(r"\d{6}", r["code"]):
        fails.append(f"code_symbol_mismatch:{r['code']}vs{r['symbol']}")
    # 恒字面量标注(三账一致)
    if r["src_ts"] != UNV: fails.append("src_ts_fabricated")
    if r["src_lag_s"] != UNV: fails.append("src_lag_numeric_fabricated")
    if r["freshness_verdict"] != UNV: fails.append("freshness_asserted")
    if r["lag_label"] != LAG_LABEL: fails.append("lag_label_missing_or_rewritten")
    # fetch三件套同生同死
    trio = [r["fetch_start_ts"], r["fetch_ts"], r["fetch_seq"]]
    if all(v == UNV for v in trio):
        pass
    elif any(v == UNV for v in trio):
        fails.append("fetch_trio_half_filled")
    else:
        fs, fe = parse_ts(r["fetch_start_ts"]), parse_ts(r["fetch_ts"])
        if fs is None: fails.append("fetch_start_ts_format")
        if fe is None: fails.append("fetch_ts_format")
        if fs and fe and fe < fs: fails.append("fetch_ts_before_start")
        if not (isinstance(r["fetch_seq"], int)
                and not isinstance(r["fetch_seq"], bool) and r["fetch_seq"] >= 1):
            fails.append("fetch_seq_bad")
    # arrival类: 仅W4可实填
    arr = [r["arrival_lag_approx_s"], r["first_arrival_fetch_ts"],
           r["first_arrival_seq"], r["arrival_by_deadline"]]
    if book != "W4":
        if any(v != UNV for v in arr):
            fails.append(f"arrival_fields_on_close_book:{book}")
    else:
        if all(v == UNV for v in arr):
            pass  # 未到齐/pending
        elif any(v == UNV for v in arr):
            fails.append("arrival_half_filled")
        else:
            fat = parse_ts(r["first_arrival_fetch_ts"])
            if fat is None:
                fails.append("first_arrival_format")
            else:
                if fat < NOMINAL: fails.append("arrival_before_0925")
                if r["arrival_lag_approx_s"] != round((fat - NOMINAL).total_seconds(), 1):
                    fails.append("approx_value_mismatch")
                if r["arrival_by_deadline"] != (fat <= DEADLINE):
                    fails.append("deadline_verdict_mismatch")
            if not (isinstance(r["first_arrival_seq"], int) and r["first_arrival_seq"] >= 1):
                fails.append("first_seq_bad")
    return fails

def validate_books(books):
    fails = []
    counts = {b: len(books.get(b, [])) for b in BOOKS}
    if counts != {"eps": 1, "maskA": 4, "W4": 20}:
        fails.append(f"counts_wrong:{counts}")
    for b, rows in books.items():
        if sorted(r["symbol"] for r in rows) != sorted(BOOKS[b]):
            fails.append(f"symbols_mismatch:{b}")
        for r in rows:
            fails += validate_row(r)
    # seq全局: 同seq同fetch_ts(同轮共享), 不同seq不得同为一轮冒充
    seq_ts = {}
    for rows in books.values():
        for r in rows:
            if r["fetch_seq"] != UNV:
                if r["fetch_seq"] in seq_ts and seq_ts[r["fetch_seq"]] != r["fetch_ts"]:
                    fails.append(f"seq_reused_diff_ts:{r['fetch_seq']}")
                seq_ts.setdefault(r["fetch_seq"], r["fetch_ts"])
    # sz001234两账原始收盘一致(仅当两边都实填符号值时核)
    e = books["eps"][0]
    m = [r for r in books["maskA"] if r["symbol"] == "sz001234"][0]
    for f in ("traded_1214", "close_1214", "isST_1214", "sealed_LU_1214"):
        if e[f] != UNV and m[f] != UNV and e[f] != m[f]:
            fails.append(f"maskA_eps_raw_mismatch:{f}")
    return fails

def synth_filled():
    """合成实填例(非实抓): W4一轮到齐共享seq1; eps/maskA收盘一轮共享seq2."""
    books = empty_books()
    for r in books["W4"]:
        r.update({"fetch_start_ts": "2026-12-14T09:25:05.000+08:00",
                  "fetch_ts": "2026-12-14T09:25:06.250+08:00", "fetch_seq": 1,
                  "arrival_lag_approx_s": 6.2,
                  "first_arrival_fetch_ts": "2026-12-14T09:25:06.250+08:00",
                  "first_arrival_seq": 1, "arrival_by_deadline": True,
                  "auction_price": "SYNTH_PRESENT"})
    for b in ("eps", "maskA"):
        for r in books[b]:
            r.update({"fetch_start_ts": "2026-12-14T15:05:00.000+08:00",
                      "fetch_ts": "2026-12-14T15:05:01.500+08:00", "fetch_seq": 2,
                      "traded_1214": "SYNTH_PRESENT", "close_1214": "SYNTH_PRESENT",
                      "sealed_LU_1214": "SYNTH_PRESENT"})  # isST仍未核实, arrival恒未核实
    return books

def synth_pending():
    """W4轮询了但未到齐: fetch三件套实填, arrival全未核实."""
    books = empty_books()
    for r in books["W4"]:
        r.update({"fetch_start_ts": "2026-12-14T09:29:30.000+08:00",
                  "fetch_ts": "2026-12-14T09:29:31.000+08:00", "fetch_seq": 1})
    return books

def main():
    books = empty_books()
    for b in ("eps", "maskA", "W4"):
        print(f"BOOK1452 book={b} rows={len(books[b])} orig_fields={len(ORIG[b])} "
              f"fetch13={len(FETCH13)} total_fields={len(ORIG[b])+len(FETCH13)} "
              f"arrival_applicable={int(b=='W4')}")
    for rule in MERGE_RULES:
        print(f"RULE1452 {rule}")
    ef = validate_books(books)
    print(f"EMPTY1452 rows=25 eps=1 maskA=4 W4=20 ok={int(not ef)} fails={ef}")
    sf = validate_books(synth_filled())
    print(f"SYNTH1452 case=w4_arrived_plus_close_fetched ok={int(not sf)} fails={sf} "
          f"w4_approx=6.2 w4_by_deadline=True close_arrival=未核实 freshness=未核实")
    pf = validate_books(synth_pending())
    print(f"SYNTH1452 case=w4_pending_polled_not_arrived ok={int(not pf)} fails={pf} "
          f"fetch_recorded=1 arrival=未核实")

    def mut(name, fn, base="empty"):
        bk = empty_books() if base == "empty" else synth_filled()
        fn(bk)
        return int(bool(validate_books(bk)))
    muts = {}
    muts["drop_fetch_ts_w4"] = mut("x", lambda bk: bk["W4"][0].pop("fetch_ts"))
    muts["drop_lag_label_maskA"] = mut("x", lambda bk: bk["maskA"][0].pop("lag_label"))
    muts["extra_snapshot_as_fetch"] = mut("x", lambda bk: bk["eps"][0].__setitem__(
        "snapshot_ts", "2026-12-14T15:10:00.000+08:00"))
    muts["code_symbol_mismatch"] = mut("x", lambda bk: bk["W4"][0].__setitem__("code", "600128"))
    muts["trade_date_wrong_eps"] = mut("x", lambda bk: bk["eps"][0].__setitem__("trade_date", "2026-12-11"))
    muts["src_ts_fabricated_w4"] = mut("x", lambda bk: bk["W4"][0].__setitem__(
        "src_ts", "2026-12-14T09:25:00.000+08:00"))
    muts["src_lag_numeric_maskA"] = mut("x", lambda bk: bk["maskA"][1].__setitem__("src_lag_s", 6.2))
    muts["freshness_pass_eps"] = mut("x", lambda bk: bk["eps"][0].__setitem__("freshness_verdict", "pass"))
    muts["lag_label_rewritten_w4"] = mut("x", lambda bk: bk["W4"][0].__setitem__("lag_label", "src_lag"))
    muts["arrival_approx_on_eps"] = mut("x", lambda bk: bk["eps"][0].__setitem__("arrival_lag_approx_s", 6.2))
    muts["by_deadline_on_maskA"] = mut("x", lambda bk: bk["maskA"][0].__setitem__("arrival_by_deadline", True))
    muts["first_arrival_on_eps"] = mut("x", lambda bk: bk["eps"][0].__setitem__(
        "first_arrival_fetch_ts", "2026-12-14T15:05:01.500+08:00"))
    muts["fetch_trio_half_filled"] = mut("x", lambda bk: bk["W4"][0].__setitem__(
        "fetch_ts", "2026-12-14T09:25:06.250+08:00"))
    muts["fetch_ts_no_tz_maskA"] = mut("x", lambda bk: bk["maskA"][0].update(
        {"fetch_start_ts": "2026-12-14T15:05:00.000+08:00",
         "fetch_ts": "2026-12-14T15:05:01.500", "fetch_seq": 2}))
    muts["fetch_seq_zero"] = mut("x", lambda bk: bk["W4"][0].update(
        {"fetch_start_ts": "2026-12-14T09:25:05.000+08:00",
         "fetch_ts": "2026-12-14T09:25:06.250+08:00", "fetch_seq": 0}))
    muts["seq_reused_diff_ts"] = mut("x", lambda bk: bk["eps"][0].update(
        {"fetch_start_ts": "2026-12-14T15:06:00.000+08:00",
         "fetch_ts": "2026-12-14T15:06:01.000+08:00", "fetch_seq": 1}), base="synth")
    muts["approx_value_wrong_w4"] = mut("x", lambda bk: bk["W4"][0].__setitem__(
        "arrival_lag_approx_s", 1.0), base="synth")
    muts["arrival_half_filled_w4"] = mut("x", lambda bk: bk["W4"][0].__setitem__(
        "first_arrival_seq", UNV), base="synth")
    muts["maskA_eps_raw_mismatch"] = mut("x", lambda bk: bk["eps"][0].__setitem__(
        "close_1214", "SYNTH_OTHER"), base="synth")
    muts["w4_row_dropped"] = mut("x", lambda bk: bk["W4"].pop())
    for k, v in muts.items():
        print(f"MUT1452 {k} caught={v}")
    caught = sum(muts.values())
    print(f"SUMMARY1452 empty_ok={int(not ef)} synth_ok={int(not sf)} pending_ok={int(not pf)} "
          f"mutations_caught={caught}/{len(muts)} rows=25 fetch_fields=13 merge_rules={len(MERGE_RULES)} "
          f"real_fetch=0 orders=0 counted=0 precheck_only=1")

if __name__ == "__main__":
    main()
