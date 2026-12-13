#!/usr/bin/env python3
"""1457 12-14三账fetch字段实填干跑: 按1452并入规则(M1-M8)合成fetch_ts
回填顺序与标注一致性演练. 只干跑不实抓不联网不计数; 全部时刻/到齐
批次为合成(SYNTH), 不是12-14真实fetch_ts, 真实fetch_ts=0条.
回填顺序: S0空表 -> S1 W4竞价轮询未到齐 -> S2/S3/S4 W4分批到齐
(first_arrival一经锁定不得被后续轮询覆盖) -> S5收盘账eps/maskA同轮
共享seq -> S6收盘复抓只更新fetch三件套. 每步全量校验1452规则+
跨步顺序不变量(见SEQ_RULES).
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
ORIG = {
 "eps": ["book", "symbol", "row_id", "traded_1214", "close_1214",
         "isST_1214", "sealed_LU_1214", "entry_eligible",
         "entry_price_close", "disposition"],
 "maskA": ["book", "symbol", "row_id", "traded_1214", "close_1214",
           "isST_1214", "sealed_LU_1214"],
 "W4": ["book", "symbol", "row_id", "prev_close_1211", "auction_price",
        "open_price", "open_ratio", "in_band", "disposition"],
}
FETCH13 = ["trade_date", "code", "fetch_start_ts", "fetch_ts", "fetch_seq",
           "src_ts", "src_lag_s", "arrival_lag_approx_s", "lag_label",
           "first_arrival_fetch_ts", "first_arrival_seq",
           "arrival_by_deadline", "freshness_verdict"]
SEQ_RULES = [
 "Q1 回填按seq全局严格递增推进: 每步新轮询seq=上一步+1, 同轮同源多行共享同一seq与fetch_ts(1452 M5)",
 "Q2 seq与fetch_ts同序: seq越大fetch_ts不得越小; 同seq不得对应两个fetch_ts",
 "Q3 每行fetch_seq跨步非递减, fetch三件套每步同生同死(1452 M3), 不得回退到未核实",
 "Q4 W4 arrival四字段只许未核实->实填一次: first_arrival一经锁定, 后续轮询只更新fetch三件套, 不得覆盖/回填改写",
 "Q5 first_arrival_seq<=当前fetch_seq且其fetch_ts须等于该seq轮询的fetch_ts; approx=(first_arrival-09:25:00)秒, by_deadline=(first_arrival<=09:29:00)",
 "Q6 eps/maskA收盘账arrival四字段全程恒未核实(1452 M4), 收盘轮询seq排在W4竞价轮询之后, 不得倒填竞价时刻",
 "Q7 标注全程恒定: src_ts/src_lag_s/freshness_verdict恒未核实, lag_label恒approx_arrival_not_src_lag_未核实, 不因到齐/收盘/复抓改写",
 "Q8 sz001234两账同轮共享seq且原始收盘值一致(1452 M7); 复抓只更新fetch三件套, 原始值与标注不变",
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
        r["entry_price_close"] = ""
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
        return [f"field_set_mismatch:{book}/{r.get('symbol')}:{sorted(set(r)^expect)}"]
    if r["symbol"] not in BOOKS[book]:
        fails.append(f"symbol_not_in_book:{book}/{r['symbol']}")
    if r["trade_date"] != TRADE_DATE:
        fails.append("trade_date_mismatch")
    if r["code"] != r["symbol"][2:] or not re.fullmatch(r"\d{6}", r["code"]):
        fails.append(f"code_symbol_mismatch:{r['code']}vs{r['symbol']}")
    if r["src_ts"] != UNV: fails.append("src_ts_fabricated")
    if r["src_lag_s"] != UNV: fails.append("src_lag_numeric_fabricated")
    if r["freshness_verdict"] != UNV: fails.append("freshness_asserted")
    if r["lag_label"] != LAG_LABEL: fails.append("lag_label_missing_or_rewritten")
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
    arr = [r["arrival_lag_approx_s"], r["first_arrival_fetch_ts"],
           r["first_arrival_seq"], r["arrival_by_deadline"]]
    if book != "W4":
        if any(v != UNV for v in arr):
            fails.append(f"arrival_fields_on_close_book:{book}")
    else:
        if all(v == UNV for v in arr):
            pass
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
            if r["fetch_seq"] == UNV:
                fails.append("arrival_without_fetch")
            elif isinstance(r["first_arrival_seq"], int) and r["first_arrival_seq"] > r["fetch_seq"]:
                fails.append("first_seq_after_fetch_seq")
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
    seq_ts = {}
    for rows in books.values():
        for r in rows:
            if r["fetch_seq"] != UNV:
                if r["fetch_seq"] in seq_ts and seq_ts[r["fetch_seq"]] != r["fetch_ts"]:
                    fails.append(f"seq_reused_diff_ts:{r['fetch_seq']}")
                seq_ts.setdefault(r["fetch_seq"], r["fetch_ts"])
    e = books["eps"][0]
    m = [r for r in books["maskA"] if r["symbol"] == "sz001234"][0]
    for f in ("traded_1214", "close_1214", "isST_1214", "sealed_LU_1214"):
        if e[f] != UNV and m[f] != UNV and e[f] != m[f]:
            fails.append(f"maskA_eps_raw_mismatch:{f}")
    return fails

def validate_history(hist):
    """hist: 每步books快照列表. 跨步顺序+标注不变量."""
    fails = []
    for i, books in enumerate(hist):
        fails += [f"step{i}:{f}" for f in validate_books(books)]
    # Q2 seq->ts全局一致且同序
    seq_ts = {}
    for books in hist:
        for rows in books.values():
            for r in rows:
                if r["fetch_seq"] != UNV:
                    if r["fetch_seq"] in seq_ts and seq_ts[r["fetch_seq"]] != r["fetch_ts"]:
                        fails.append(f"hist_seq_reused_diff_ts:{r['fetch_seq']}")
                    seq_ts.setdefault(r["fetch_seq"], r["fetch_ts"])
    ordered = [parse_ts(seq_ts[s]) for s in sorted(seq_ts)]
    if any(ordered[i] > ordered[i+1] for i in range(len(ordered)-1)):
        fails.append("seq_ts_order_inverted")
    # Q3/Q4/Q5/Q7 逐行跨步
    for b in BOOKS:
        for idx in range(len(BOOKS[b])):
            prev = None
            for books in hist:
                r = books[b][idx]
                if prev is not None:
                    if prev["fetch_seq"] != UNV and r["fetch_seq"] == UNV:
                        fails.append(f"fetch_retracted:{b}/{r['symbol']}")
                    if prev["fetch_seq"] != UNV and r["fetch_seq"] != UNV \
                            and r["fetch_seq"] < prev["fetch_seq"]:
                        fails.append(f"fetch_seq_regressed:{b}/{r['symbol']}")
                    pa = (prev["arrival_lag_approx_s"], prev["first_arrival_fetch_ts"],
                          prev["first_arrival_seq"], prev["arrival_by_deadline"])
                    ca = (r["arrival_lag_approx_s"], r["first_arrival_fetch_ts"],
                          r["first_arrival_seq"], r["arrival_by_deadline"])
                    if all(v != UNV for v in pa) and ca != pa:
                        fails.append(f"first_arrival_rewritten:{b}/{r['symbol']}")
                if r["first_arrival_seq"] != UNV:
                    if seq_ts.get(r["first_arrival_seq"]) != r["first_arrival_fetch_ts"]:
                        fails.append(f"first_arrival_ts_not_seq_ts:{b}/{r['symbol']}")
                prev = r
    return fails

def poll_w4(books, seq, start, ts, arrive_idx):
    for i, r in enumerate(books["W4"]):
        r.update({"fetch_start_ts": start, "fetch_ts": ts, "fetch_seq": seq})
        if i in arrive_idx and r["first_arrival_seq"] == UNV:
            fat = parse_ts(ts)
            r.update({"arrival_lag_approx_s": round((fat - NOMINAL).total_seconds(), 1),
                      "first_arrival_fetch_ts": ts, "first_arrival_seq": seq,
                      "arrival_by_deadline": fat <= DEADLINE,
                      "auction_price": "SYNTH_PRESENT"})

def poll_close(books, seq, start, ts):
    for b in ("eps", "maskA"):
        for r in books[b]:
            r.update({"fetch_start_ts": start, "fetch_ts": ts, "fetch_seq": seq,
                      "traded_1214": "SYNTH_PRESENT", "close_1214": "SYNTH_PRESENT",
                      "sealed_LU_1214": "SYNTH_PRESENT"})  # isST/arrival恒未核实

def build_history():
    books = empty_books()
    hist = [copy.deepcopy(books)]
    poll_w4(books, 1, "2026-12-14T09:25:05.000+08:00",
            "2026-12-14T09:25:06.250+08:00", set())          # S1 未到齐
    hist.append(copy.deepcopy(books))
    poll_w4(books, 2, "2026-12-14T09:25:30.000+08:00",
            "2026-12-14T09:25:31.000+08:00", set(range(12)))  # S2 到12
    hist.append(copy.deepcopy(books))
    poll_w4(books, 3, "2026-12-14T09:28:58.500+08:00",
            "2026-12-14T09:28:59.500+08:00", set(range(12, 17)))  # S3 到17
    hist.append(copy.deepcopy(books))
    poll_w4(books, 4, "2026-12-14T09:29:30.000+08:00",
            "2026-12-14T09:29:31.000+08:00", set(range(17, 20)))  # S4 到20(逾截止)
    hist.append(copy.deepcopy(books))
    poll_close(books, 5, "2026-12-14T15:05:00.000+08:00",
               "2026-12-14T15:05:01.500+08:00")               # S5 收盘
    hist.append(copy.deepcopy(books))
    poll_close(books, 6, "2026-12-14T15:06:00.000+08:00",
               "2026-12-14T15:06:01.000+08:00")               # S6 收盘复抓
    hist.append(copy.deepcopy(books))
    return hist

def main():
    hist = build_history()
    for rule in SEQ_RULES:
        print(f"RULE1457 {rule}")
    labels = ["S0_empty", "S1_w4_polled_none_arrived", "S2_w4_arrived12",
              "S3_w4_arrived17", "S4_w4_arrived20_late3",
              "S5_close_fetched", "S6_close_refetched"]
    step_ok = []
    for i, (books, lab) in enumerate(zip(hist, labels)):
        f = validate_books(books)
        step_ok.append(int(not f))
        arrived = sum(1 for r in books["W4"] if r["first_arrival_seq"] != UNV)
        by_dl = sum(1 for r in books["W4"] if r["arrival_by_deadline"] is True)
        late = sum(1 for r in books["W4"] if r["arrival_by_deadline"] is False)
        seqs = sorted({r["fetch_seq"] for rows in books.values() for r in rows
                       if r["fetch_seq"] != UNV})
        close_arr = sum(1 for b in ("eps", "maskA") for r in books[b]
                        if r["arrival_by_deadline"] != UNV)
        annot = sum(1 for rows in books.values() for r in rows
                    if r["src_ts"] == UNV and r["src_lag_s"] == UNV
                    and r["freshness_verdict"] == UNV and r["lag_label"] == LAG_LABEL)
        print(f"STEP1457 {lab} ok={int(not f)} fails={f} w4_arrived={arrived}/20 "
              f"by_deadline={by_dl} late={late} seqs={seqs} "
              f"close_arrival_filled={close_arr} annot_ok_rows={annot}/25")
    hf = validate_history(hist)
    fin = hist[-1]
    batches = {}
    for r in fin["W4"]:
        batches.setdefault(r["first_arrival_seq"], []).append(r)
    for seq in sorted(batches):
        rs = batches[seq]
        print(f"BATCH1457 first_seq={seq} n={len(rs)} approx_s={rs[0]['arrival_lag_approx_s']} "
              f"by_deadline={rs[0]['arrival_by_deadline']} "
              f"first_ts={rs[0]['first_arrival_fetch_ts']}")
    print(f"HIST1457 steps={len(hist)} ok={int(not hf)} fails={hf} "
          f"w4_fetch_seq_final={fin['W4'][0]['fetch_seq']} "
          f"close_fetch_seq_final={fin['eps'][0]['fetch_seq']} "
          f"sz001234_eps_seq={fin['eps'][0]['fetch_seq']} "
          f"sz001234_maskA_seq={[r for r in fin['maskA'] if r['symbol']=='sz001234'][0]['fetch_seq']}")

    def mut(fn):
        h = copy.deepcopy(hist)
        fn(h)
        return int(bool(validate_history(h)))
    muts = {}
    muts["first_arrival_overwritten_by_later_poll"] = mut(
        lambda h: h[4]["W4"][0].update(
            {"first_arrival_fetch_ts": "2026-12-14T09:29:31.000+08:00",
             "first_arrival_seq": 4, "arrival_lag_approx_s": 271.0,
             "arrival_by_deadline": False}))
    muts["arrival_retracted_to_unverified"] = mut(
        lambda h: h[3]["W4"][0].update(
            {"arrival_lag_approx_s": UNV, "first_arrival_fetch_ts": UNV,
             "first_arrival_seq": UNV, "arrival_by_deadline": UNV}))
    muts["seq_reused_diff_ts"] = mut(
        lambda h: h[5]["eps"][0].update(
            {"fetch_start_ts": "2026-12-14T15:07:00.000+08:00",
             "fetch_ts": "2026-12-14T15:07:01.000+08:00", "fetch_seq": 2}))
    muts["seq_ts_order_inverted"] = mut(
        lambda h: [r.update({"fetch_start_ts": "2026-12-14T09:24:00.000+08:00",
                             "fetch_ts": "2026-12-14T09:24:01.000+08:00"})
                   for r in h[5]["eps"] + h[5]["maskA"]])
    muts["fetch_seq_regressed"] = mut(
        lambda h: h[4]["W4"][0].update(
            {"fetch_start_ts": "2026-12-14T09:25:30.000+08:00",
             "fetch_ts": "2026-12-14T09:25:31.000+08:00", "fetch_seq": 2}))
    muts["fetch_retracted"] = mut(
        lambda h: h[2]["W4"][0].update(
            {"fetch_start_ts": UNV, "fetch_ts": UNV, "fetch_seq": UNV}))
    muts["first_seq_after_fetch_seq"] = mut(
        lambda h: h[2]["W4"][0].__setitem__("first_arrival_seq", 3))
    muts["first_ts_not_seq_ts"] = mut(
        lambda h: h[2]["W4"][0].update(
            {"first_arrival_fetch_ts": "2026-12-14T09:25:32.000+08:00",
             "arrival_lag_approx_s": 32.0}))
    muts["approx_wrong"] = mut(
        lambda h: h[2]["W4"][0].__setitem__("arrival_lag_approx_s", 1.0))
    muts["deadline_verdict_flipped_late"] = mut(
        lambda h: h[4]["W4"][19].__setitem__("arrival_by_deadline", True))
    muts["arrival_half_filled_midway"] = mut(
        lambda h: h[2]["W4"][12].__setitem__("arrival_by_deadline", False))
    muts["src_ts_filled_at_close"] = mut(
        lambda h: h[5]["eps"][0].__setitem__("src_ts", "2026-12-14T15:05:00.000+08:00"))
    muts["lag_label_rewritten_on_refetch"] = mut(
        lambda h: h[6]["maskA"][0].__setitem__("lag_label", "src_lag"))
    muts["freshness_pass_after_arrival"] = mut(
        lambda h: h[4]["W4"][0].__setitem__("freshness_verdict", "pass"))
    muts["close_arrival_filled"] = mut(
        lambda h: h[5]["maskA"][0].__setitem__("arrival_by_deadline", True))
    muts["sz001234_raw_mismatch"] = mut(
        lambda h: h[5]["eps"][0].__setitem__("close_1214", "SYNTH_OTHER"))
    muts["fetch_trio_half_at_transition"] = mut(
        lambda h: h[1]["W4"][0].__setitem__("fetch_seq", UNV))
    muts["trade_date_drift"] = mut(
        lambda h: h[6]["eps"][0].__setitem__("trade_date", "2026-12-15"))
    for k, v in muts.items():
        print(f"MUT1457 {k} caught={v}")
    caught = sum(muts.values())
    print(f"SUMMARY1457 steps_ok={sum(step_ok)}/{len(step_ok)} hist_ok={int(not hf)} "
          f"mutations_caught={caught}/{len(muts)} rows=25 fetch_fields=13 "
          f"seq_rules={len(SEQ_RULES)} w4_arrived_final=20 by_deadline=17 late=3 "
          f"real_fetch=0 orders=0 counted=0 dryrun_only=1 synth=1")

if __name__ == "__main__":
    main()
