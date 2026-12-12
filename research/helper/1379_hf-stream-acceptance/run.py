"""1379 HF首批10只流式执行验收规格:可执行校验门(合成例),只规格不下载HF。

承1374真实名单(82.6224MB/116股日)+1365逐票流式脚本稿(KEEP_COLS 6列,
小样本15->10行PASS;pyarrow/HF真实流式未核实)+1360整文件流式口径。
真实执行时把每票实测 dict 喂给 check_ticket / check_batch;本稿只跑合成例。
403/429:立即停整个批次,不重试、不绕过、不换UA/代理,登记后剩余票 not_attempted。
"""
KEEP_COLS = ["datetime", "open", "high", "low", "close", "volume"]  # 1365

# 1374名单:槽位,代码,交易所,层,股日,HF文件字节(1349清单元数据),hf_path
MANIFEST = [
    ("P01", "603353", "SH", "COLD+W4", 7, 4977493, "data/stock_1m/SH/603353.parquet"),
    ("P02", "002778", "SZ", "COLD+W4", 39, 7643045, "data/stock_1m/SZ/002778.parquet"),
    ("P03", "002231", "SZ", "W4", 3, 10724573, "data/stock_1m/SZ/002231.parquet"),
    ("P04", "600969", "SH", "W4", 3, 10808229, "data/stock_1m/SH/600969.parquet"),
    ("P05", "002246", "SZ", "W4", 6, 11151189, "data/stock_1m/SZ/002246.parquet"),
    ("P06", "603325", "SH", "COLD", 6, 2207771, "data/stock_1m/SH/603325.parquet"),
    ("P07", "002364", "SZ", "COLD", 4, 12021246, "data/stock_1m/SZ/002364.parquet"),
    ("P08", "603324", "SH", "COLD", 14, 4399015, "data/stock_1m/SH/603324.parquet"),
    ("P09", "002490", "SZ", "COLD", 16, 10808119, "data/stock_1m/SZ/002490.parquet"),
    ("P10", "603315", "SH", "COLD", 18, 7881694, "data/stock_1m/SH/603315.parquet"),
]
TOTAL_BYTES = 82622374          # 82.6224MB,1374
TOTAL_STOCKDAYS = 116           # 1374
BARS_PER_DAY_EXPECT = 240       # 1370/1374假设,HF口径未核实(可能241含09:30)
BARS_PER_DAY_MIN, BARS_PER_DAY_MAX = 200, 241   # 硬带:带外 escalate,不自动扩批
RET_B_PER_ROW_HI = 34.10        # 1374留存估上界B/行,未核实
RET_CAP_MULT = 2.0              # 留存硬上限=估上界2倍,超=疑列/行泄漏
STOP_STATUSES = (403, 429)      # 停源:整批停,不重试不绕过

FAIL_FIELDS = ["slot", "code", "stage", "http_status", "expected_bytes", "got_bytes",
               "expected_dates", "found_dates", "kept_rows", "retained_bytes",
               "action", "ts"]  # 失败登记必填字段,缺一登记不合格


def retention_cap(n_stockdays):
    return int(n_stockdays * BARS_PER_DAY_EXPECT * RET_B_PER_ROW_HI * RET_CAP_MULT)


def check_ticket(spec, obs):
    """spec=MANIFEST行;obs实测:got_bytes,http_status,cols,dates_found(list),
    dates_expected(list,来自1349 manifest_stockdays逐票日期),bars_per_day(dict),
    kept_rows,retained_bytes,dup_datetimes,ohlc_bad,neg_volume,non_target_rows,
    source_deleted。返回 (verdict, [失败原因]) verdict in PASS/WARN/FAIL/STOP。"""
    slot, code, _ex, _layer, n_days, exp_bytes, _path = spec
    fails, warns = [], []
    if obs.get("http_status") in STOP_STATUSES:
        return "STOP", [f"http_{obs['http_status']}_stop_source"]
    if obs.get("http_status") not in (200, None):
        fails.append(f"http_{obs.get('http_status')}")
    # G1 下载字节:与清单元数据逐字节相等,总盘量另在check_batch卡
    if obs.get("got_bytes") != exp_bytes:
        fails.append(f"bytes_mismatch exp={exp_bytes} got={obs.get('got_bytes')}")
    # G2 股日集合:期望日期集(1349清单)与留存日期集完全相等,116总门在batch层
    exp_d, got_d = set(obs.get("dates_expected") or []), set(obs.get("dates_found") or [])
    if len(exp_d) != n_days:
        fails.append(f"manifest_dates_count exp={n_days} got={len(exp_d)}")
    if exp_d - got_d:
        fails.append(f"missing_dates={sorted(exp_d - got_d)}")
    if got_d - exp_d:
        fails.append(f"extra_dates={sorted(got_d - exp_d)}")
    # G3 留存行:每股日根数硬带[200,241];!=240只WARN登记分布(HF口径未核实)
    bpd = obs.get("bars_per_day") or {}
    for d in sorted(got_d & exp_d):
        n = bpd.get(d, 0)
        if not (BARS_PER_DAY_MIN <= n <= BARS_PER_DAY_MAX):
            fails.append(f"bars_out_of_band {d}={n}")
        elif n != BARS_PER_DAY_EXPECT:
            warns.append(f"bars_ne240 {d}={n}")
    if obs.get("kept_rows") != sum(bpd.get(d, 0) for d in got_d & exp_d):
        fails.append("kept_rows_ne_sum_bars_per_day")
    # G4 列与内容完整性(1365六列)
    if obs.get("cols") != KEEP_COLS:
        fails.append(f"cols_mismatch={obs.get('cols')}")
    for k in ("dup_datetimes", "ohlc_bad", "neg_volume", "non_target_rows"):
        if obs.get(k):
            fails.append(f"{k}={obs[k]}")
    # G5 留存字节上限+源文件已删(峰值盘=单文件+留存,逐票串行)
    if (obs.get("retained_bytes") or 0) > retention_cap(n_days):
        fails.append(f"retained_over_cap cap={retention_cap(n_days)} got={obs.get('retained_bytes')}")
    if not obs.get("source_deleted"):
        fails.append("source_not_deleted")
    return ("FAIL" if fails else "WARN" if warns else "PASS"), fails + warns


def check_batch(results):
    """results=[(spec,obs)]按P01..P10顺序。403/429后其后票必须not_attempted。
    返回 (batch_verdict, [原因]) in PASS/PARTIAL_STOP/FAIL。"""
    reasons, stopped = [], False
    total_got = total_days = total_kept = 0
    for spec, obs in results:
        if stopped:
            if obs.get("attempted"):
                reasons.append(f"{spec[0]} attempted_after_stop")
            continue
        v, why = check_ticket(spec, obs)
        total_got += obs.get("got_bytes") or 0
        total_days += len(set(obs.get("dates_found") or []) &
                          set(obs.get("dates_expected") or []))
        total_kept += obs.get("kept_rows") or 0
        if v == "STOP":
            stopped = True
            reasons.append(f"{spec[0]} {why[0]}")
        elif v == "FAIL":
            reasons.append(f"{spec[0]} FAIL {why}")
    if not stopped:
        if total_got != TOTAL_BYTES:
            reasons.append(f"total_bytes exp={TOTAL_BYTES} got={total_got}")
        if total_days != TOTAL_STOCKDAYS:
            reasons.append(f"total_stockdays exp={TOTAL_STOCKDAYS} got={total_days}")
        lo, hi = TOTAL_STOCKDAYS * BARS_PER_DAY_MIN, TOTAL_STOCKDAYS * BARS_PER_DAY_MAX
        if not (lo <= total_kept <= hi):
            reasons.append(f"total_kept_rows {total_kept} outside [{lo},{hi}]")
    if stopped:
        return ("FAIL" if any("attempted_after_stop" in r for r in reasons)
                else "PARTIAL_STOP"), reasons
    return ("FAIL" if reasons else "PASS"), reasons


def check_fail_register(row):
    return [f for f in FAIL_FIELDS if row.get(f) in (None, "")]


def synth_obs(spec, bars=240, **over):
    n = spec[4]
    dates = [f"D{i:03d}" for i in range(n)]  # 合成日期占位,真实用1349清单日期
    obs = dict(attempted=True, http_status=200, got_bytes=spec[5], cols=list(KEEP_COLS),
               dates_expected=dates, dates_found=list(dates),
               bars_per_day={d: bars for d in dates}, kept_rows=n * bars,
               retained_bytes=int(n * bars * 30), dup_datetimes=0, ohlc_bad=0,
               neg_volume=0, non_target_rows=0, source_deleted=True)
    obs.update(over)
    return obs


def main():
    assert sum(m[5] for m in MANIFEST) == TOTAL_BYTES
    assert sum(m[4] for m in MANIFEST) == TOTAL_STOCKDAYS
    assert len({m[1] for m in MANIFEST}) == 10
    from collections import Counter
    assert Counter(m[2] for m in MANIFEST) == {"SH": 5, "SZ": 5}
    assert Counter(m[3] for m in MANIFEST) == {"COLD+W4": 2, "W4": 3, "COLD": 5}
    print(f"FUNNEL manifest=10 SH/SZ=5/5 layer=2/3/5 bytes={TOTAL_BYTES} "
          f"({TOTAL_BYTES/1e6:.4f}MB) stockdays={TOTAL_STOCKDAYS}")
    print(f"GATES kept_rows_expect={TOTAL_STOCKDAYS*BARS_PER_DAY_EXPECT} "
          f"band=[{TOTAL_STOCKDAYS*BARS_PER_DAY_MIN},{TOTAL_STOCKDAYS*BARS_PER_DAY_MAX}] "
          f"retention_est_MB=0.6890-0.9493 cap_MB={retention_cap(TOTAL_STOCKDAYS)/1e6:.4f} "
          f"max_single_MB={max(m[5] for m in MANIFEST)/1e6:.4f}")
    for m in MANIFEST:
        print(f"TICKET {m[0]} {m[1]} {m[2]} {m[3]} days={m[4]} bytes={m[5]} "
              f"kept_expect={m[4]*BARS_PER_DAY_EXPECT} ret_cap_B={retention_cap(m[4])} {m[6]}")

    cases = []
    good = [(m, synth_obs(m)) for m in MANIFEST]
    cases.append(("good_batch_240", check_batch(good), "PASS"))
    warn = [(m, synth_obs(m, bars=241)) for m in MANIFEST]  # 241口径只WARN不FAIL
    v, _ = check_ticket(MANIFEST[0], warn[0][1])
    cases.append(("bars241_ticket_warn", (v, []), "WARN"))
    cases.append(("bars241_batch", check_batch(warn), "PASS"))
    bad = [(m, synth_obs(m)) for m in MANIFEST]
    bad[2] = (MANIFEST[2], synth_obs(MANIFEST[2], got_bytes=MANIFEST[2][5] - 1))
    cases.append(("byte_mismatch", check_batch(bad), "FAIL"))
    o = synth_obs(MANIFEST[5]); o["dates_found"] = o["dates_found"][:-1]
    o["kept_rows"] -= 240
    cases.append(("missing_date", check_ticket(MANIFEST[5], o), "FAIL"))
    o = synth_obs(MANIFEST[5]); o["dates_found"] += ["D999"]
    cases.append(("extra_date", check_ticket(MANIFEST[5], o), "FAIL"))
    o = synth_obs(MANIFEST[5], bars=199)
    cases.append(("bars199_out_of_band", check_ticket(MANIFEST[5], o), "FAIL"))
    o = synth_obs(MANIFEST[5], retained_bytes=retention_cap(6) + 1)
    cases.append(("retained_over_cap", check_ticket(MANIFEST[5], o), "FAIL"))
    o = synth_obs(MANIFEST[5], cols=KEEP_COLS + ["amount"])
    cases.append(("cols_leak", check_ticket(MANIFEST[5], o), "FAIL"))
    o = synth_obs(MANIFEST[5], dup_datetimes=1)
    cases.append(("dup_datetime", check_ticket(MANIFEST[5], o), "FAIL"))
    o = synth_obs(MANIFEST[5], source_deleted=False)
    cases.append(("source_not_deleted", check_ticket(MANIFEST[5], o), "FAIL"))
    # 403于P04:其后not_attempted -> PARTIAL_STOP;若继续尝试 -> FAIL
    stop = [(m, synth_obs(m)) for m in MANIFEST[:3]]
    stop.append((MANIFEST[3], synth_obs(MANIFEST[3], http_status=403, got_bytes=0)))
    stop += [(m, {"attempted": False}) for m in MANIFEST[4:]]
    cases.append(("403_stop_rest_not_attempted", check_batch(stop), "PARTIAL_STOP"))
    stop_bad = stop[:4] + [(m, synth_obs(m)) for m in MANIFEST[4:]]
    cases.append(("403_then_continued", check_batch(stop_bad), "FAIL"))
    stop429 = [(MANIFEST[0], synth_obs(MANIFEST[0], http_status=429, got_bytes=0))] + \
              [(m, {"attempted": False}) for m in MANIFEST[1:]]
    cases.append(("429_first_ticket", check_batch(stop429), "PARTIAL_STOP"))
    reg = {f: "x" for f in FAIL_FIELDS}
    cases.append(("fail_register_complete",
                  ("PASS" if not check_fail_register(reg) else "FAIL", []), "PASS"))
    reg2 = dict(reg); del reg2["action"]
    cases.append(("fail_register_missing_action",
                  ("PASS" if not check_fail_register(reg2) else "FAIL", []), "FAIL"))

    n_pass = 0
    for name, (verdict, why), expect in cases:
        ok = verdict == expect
        n_pass += ok
        print(f"CASE {name} verdict={verdict} expect={expect} {'OK' if ok else 'MISMATCH'} {why[:2]}")
    print(f"RESULT cases={n_pass}/{len(cases)} "
          f"{'PASS' if n_pass == len(cases) else 'FAIL'}")
    print("NOTE spec only; no HF download performed; pyarrow/HF streaming unverified")
    assert n_pass == len(cases)


if __name__ == "__main__":
    main()
