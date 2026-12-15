#!/usr/bin/env python3
"""4694: 62入账前 isST 补数方案——实测缺口 + 校验门自测。

只读主面板，不写数据、不补数、不前向填充。合成候选仅用于校验门自测。
"""
import csv
import gzip
import collections
import statistics

PANEL = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
BASELINE_DATE = "2026-12-08"
FORBIDDEN_METHODS = {"forward_fill", "ffill", "prev_day_copy", "name_guess", "ret_inferred"}

# ---- 校验门阈值（校准依据见 output 的 calibration 行）----
MAX_DAILY_ST_JUMP = 5        # 近60个已知日 |dST| 最大值的数倍；12月非年报ST季
MAX_CUM_ST_DRIFT = 10        # 相对 12-08 基线 ST 码数的累计偏离
MAX_DAILY_FLIPS = 10         # 相邻日 ST 身份翻转码数（两日都在面板内）
RET_SOFT_RATE_MAX = 0.25     # 候选 ST 中 |ret|>5.5% 占比上限（抽查门，非5%硬门，见报告）
RET_HARD = 0.12              # 候选 ST 中 |ret|>12% 逐码隔离复核（计数>0 即 REVIEW）


def validate(candidate, expected_keys, baseline_st, ret_map):
    """candidate: list of dict(date,code,isST,source,captured_at,method)。
    返回 (verdict, reasons)。verdict in {REJECT, REVIEW, PASS_GATE}。fail-closed。"""
    reasons = []
    keys = [(r["date"], r["code"]) for r in candidate]
    key_set = set(keys)
    # G1 覆盖率 100%：缺一拒、多一拒
    missing = expected_keys - key_set
    extra = key_set - expected_keys
    if missing:
        reasons.append(f"G1_coverage_missing={len(missing)}")
    if extra:
        reasons.append(f"G1_coverage_extra={len(extra)}")
    # G2 重复键 0
    dup = len(keys) - len(key_set)
    if dup:
        reasons.append(f"G2_duplicate_keys={dup}")
    # G3 值域 + 出处：禁止前向填充/猜测，source 与抓取时间必填
    bad_val = sum(1 for r in candidate if r["isST"] not in (0, 1))
    if bad_val:
        reasons.append(f"G3_bad_isST_value={bad_val}")
    no_src = sum(1 for r in candidate if not r.get("source") or not r.get("captured_at"))
    if no_src:
        reasons.append(f"G3_missing_source_or_captured_at={no_src}")
    ffill = sum(1 for r in candidate
                if str(r.get("method", "")).lower() in FORBIDDEN_METHODS
                or str(r.get("source", "")).lower() in FORBIDDEN_METHODS)
    if ffill:
        reasons.append(f"G3_forward_fill_declared={ffill}")
    if reasons:
        return "REJECT", reasons
    # G4 ST 码数跳变 + 身份翻转（与 12-08 基线衔接，逐日链式）
    by_date = collections.defaultdict(set)
    for r in candidate:
        if r["isST"] == 1:
            by_date[r["date"]].add(r["code"])
    prev_st, prev_date = set(baseline_st), BASELINE_DATE
    for d in sorted(by_date):
        st = by_date[d]
        if abs(len(st) - len(prev_st)) > MAX_DAILY_ST_JUMP:
            reasons.append(f"G4_st_jump {prev_date}->{d} {len(prev_st)}->{len(st)}")
        if abs(len(st) - len(baseline_st)) > MAX_CUM_ST_DRIFT:
            reasons.append(f"G4_st_cum_drift {d} st={len(st)} baseline={len(baseline_st)}")
        flips = len(st ^ prev_st)
        if flips > MAX_DAILY_FLIPS:
            reasons.append(f"G4_st_flips {prev_date}->{d} flips={flips}")
        prev_st, prev_date = st, d
    # G5 |ret| 与 5% 限幅一致性抽查（软门：占比超阈拒；极端值隔离复核）
    st_rows = [r for r in candidate if r["isST"] == 1]
    if st_rows:
        gt55 = sum(1 for r in st_rows if abs(ret_map[(r["date"], r["code"])]) > 0.055)
        rate = gt55 / len(st_rows)
        if rate > RET_SOFT_RATE_MAX:
            reasons.append(f"G5_ret_gt5.5pct_rate={rate:.4f} gt55={gt55}/{len(st_rows)}")
        hard = sum(1 for r in st_rows if abs(ret_map[(r["date"], r["code"])]) > RET_HARD)
        if hard:
            reasons.append(f"G5_ret_gt12pct_quarantine={hard}")
    if any(r.startswith(("G4", "G5_ret_gt5")) for r in reasons):
        return "REJECT", reasons
    # 出处复核旗：5 日 ST 集合与基线逐日完全相同——形状过门但须人工核出处，
    # 防“把基线抄过来冒充补数”；值本身无法证明出处。
    codes_by_date = collections.defaultdict(set)
    for d, c in expected_keys:
        codes_by_date[d].add(c)
    if by_date and all(by_date[d] == set(baseline_st) & codes_by_date[d] for d in by_date):
        reasons.append("REVIEW_st_set_identical_to_baseline_all_days_provenance_check")
        return "REVIEW", reasons
    if reasons:
        return "REVIEW", reasons
    return "PASS_GATE", reasons


def main():
    total = 0
    dates = []
    seen_keys = set()
    dup_keys = 0
    isst_vals = collections.Counter()
    source_dist = collections.Counter()
    miss_by_date = collections.Counter()
    miss_by_source = collections.Counter()
    miss_keys = set()
    miss_ret = {}
    miss_code_days = collections.Counter()
    miss_code_dates = collections.defaultdict(list)
    amt_miss_total = amt_miss_known = amt_miss_overlap = turnover_miss_overlap = 0
    daily_st = {}          # date -> set(ST codes), 仅 isST 已知日
    daily_rows = collections.Counter()
    baseline_codes, baseline_st = set(), set()
    # ret 一致性统计：ST 已知行按时段
    ret_stat = collections.defaultdict(lambda: [0, 0, 0])  # period -> [n, gt55, gt105]
    miss_gt55 = miss_gt105 = 0

    with gzip.open(PANEL, "rt", newline="") as f:
        for row in csv.DictReader(f):
            total += 1
            d, code = row["date"], row["code"]
            dates.append(d) if total == 1 else None
            key = (d, code)
            if key in seen_keys:
                dup_keys += 1
            seen_keys.add(key)
            daily_rows[d] += 1
            isst_vals[row["isST"]] += 1
            source_dist[row["source"]] += 1
            amt_missing = row["amount"] in ("", "nan", "NaN", "None")
            if amt_missing:
                amt_miss_total += 1
            try:
                ret = float(row["close"]) / float(row["prev_close"]) - 1.0
            except (ValueError, ZeroDivisionError):
                ret = None
            if row["isST"] in ("", "nan", "NaN", "None"):
                miss_by_date[d] += 1
                miss_by_source[row["source"]] += 1
                miss_keys.add(key)
                miss_code_days[code] += 1
                miss_code_dates[code].append(d)
                if amt_missing:
                    amt_miss_overlap += 1
                if row["turnover"] in ("", "nan", "NaN", "None"):
                    turnover_miss_overlap += 1
                if ret is not None:
                    miss_ret[key] = ret
                    miss_gt55 += abs(ret) > 0.055
                    miss_gt105 += abs(ret) > 0.105
            else:
                if amt_missing:
                    amt_miss_known += 1
                if row["isST"] == "1":
                    daily_st.setdefault(d, set()).add(code)
                    if ret is not None:
                        period = "st_2026-07-01..2026-12-08" if d >= "2026-07-01" else "st_before_2026-07-01"
                        s = ret_stat[period]
                        s[0] += 1
                        s[1] += abs(ret) > 0.055
                        s[2] += abs(ret) > 0.105
                else:
                    daily_st.setdefault(d, set())
            if d == BASELINE_DATE:
                baseline_codes.add(code)
                if row["isST"] == "1":
                    baseline_st.add(code)

    all_dates = sorted(daily_rows)
    miss_dates = sorted(miss_by_date)
    print("item=4694")
    print(f"panel={PANEL}")
    print(f"total_rows={total} date_min={all_dates[0]} date_max={all_dates[-1]} trading_days={len(all_dates)}")
    print(f"duplicate_keys_panel={dup_keys}")
    print(f"isST_value_dist={dict(isst_vals)}")
    print(f"source_dist={dict(source_dist)}")
    print(f"isST_missing_total={sum(miss_by_date.values())} missing_dates={miss_dates}")
    for d in miss_dates:
        print(f"missing date={d} rows={daily_rows[d]} isST_missing={miss_by_date[d]}")
    print(f"isST_missing_by_source={dict(miss_by_source)}")
    print(f"amount_missing_total={amt_miss_total} amount_missing_isST_known={amt_miss_known} "
          f"amount_missing_overlap_isST_missing={amt_miss_overlap} turnover_missing_overlap={turnover_miss_overlap}")

    # 缺失窗口每码覆盖
    cov = collections.Counter(miss_code_days.values())
    print(f"missing_window_codes={len(miss_code_days)} per_code_day_count_dist={dict(sorted(cov.items()))}")
    for code in sorted(miss_code_dates):
        if miss_code_days[code] != len(miss_dates):
            print(f"partial_code={code} present_dates={miss_code_dates[code]}")
    miss_codes = set(miss_code_days)
    print(f"baseline_date={BASELINE_DATE} baseline_rows={daily_rows[BASELINE_DATE]} "
          f"baseline_codes={len(baseline_codes)} baseline_st={len(baseline_st)}")
    print(f"codes_in_missing_not_in_baseline={sorted(miss_codes - baseline_codes)}")
    print(f"codes_in_baseline_not_in_missing_window={sorted(baseline_codes - miss_codes)} "
          f"baseline_st_among_them={sorted((baseline_codes - miss_codes) & baseline_st)}")
    # 逐日相对基线的新增/消失码数（面板构成变化，非 ST 变化）
    # （用 miss_keys 反推逐日码集）
    by_date_codes = collections.defaultdict(set)
    for d, c in miss_keys:
        by_date_codes[d].add(c)
    for d in miss_dates:
        print(f"panel_composition date={d} codes={len(by_date_codes[d])} "
              f"not_in_baseline={len(by_date_codes[d]-baseline_codes)} "
              f"baseline_absent={len(baseline_codes-by_date_codes[d])}")

    # 校准：已知日 ST 码数日变化 / 身份翻转
    known_dates = sorted(daily_st)
    dst, flips_hist = [], []
    for a, b in zip(known_dates, known_dates[1:]):
        dst.append((b, len(daily_st[b]) - len(daily_st[a])))
        flips_hist.append((b, len(daily_st[b] ^ daily_st[a])))
    last60_dst = [abs(v) for _, v in dst[-60:]]
    last60_flips = [v for _, v in flips_hist[-60:]]
    print(f"calibration known_days={len(known_dates)} last_known_date={known_dates[-1]}")
    print(f"calibration st_count_last60 min={min(len(daily_st[d]) for d in known_dates[-60:])} "
          f"max={max(len(daily_st[d]) for d in known_dates[-60:])}")
    print(f"calibration abs_dst_last60 max={max(last60_dst)} mean={statistics.mean(last60_dst):.4f}")
    print(f"calibration flips_last60 max={max(last60_flips)} mean={statistics.mean(last60_flips):.4f}")
    print(f"calibration abs_dst_all max={max(abs(v) for _, v in dst)} "
          f"days_abs_dst_gt5={sum(1 for _, v in dst if abs(v) > 5)} "
          f"gt5_dates={[(d, v) for d, v in dst if abs(v) > 5]}")
    for period in sorted(ret_stat):
        n, g55, g105 = ret_stat[period]
        print(f"ret_check {period} st_rows={n} abs_ret_gt5.5pct={g55} rate={g55/n:.4f} gt10.5pct={g105}")
    print(f"ret_check missing_window rows={len(miss_ret)} abs_ret_gt5.5pct={miss_gt55} "
          f"rate={miss_gt55/len(miss_ret):.4f} gt10.5pct={miss_gt105}")

    # ---- 校验门自测（合成候选，仅测门，不作补数）----
    def synth(st_by_date, method="synthetic_test", source="synthetic_test",
              captured="2026-12-16T00:00:00+08:00"):
        return [{"date": d, "code": c, "isST": 1 if c in st_by_date.get(d, set()) else 0,
                 "source": source, "captured_at": captured, "method": method}
                for d, c in sorted(miss_keys)]

    base_by_date = {d: set(baseline_st) & by_date_codes[d] for d in miss_dates}
    tests = []
    # A 形状完整、末日 1 码翻转（模拟真实小变化）→ 应 PASS_GATE
    a = {d: set(s) for d, s in base_by_date.items()}
    flip_code = sorted(c for c in by_date_codes[miss_dates[-1]] - baseline_st
                       if abs(miss_ret[(miss_dates[-1], c)]) <= 0.055)[0]
    a[miss_dates[-1]].add(flip_code)
    tests.append(("A_complete_small_change", synth(a), "PASS_GATE"))
    # A2 与基线逐日完全相同 → REVIEW（出处复核），不得直接解锁
    tests.append(("A2_identical_to_baseline", synth(base_by_date), "REVIEW"))
    # B 缺 1 行 → REJECT
    tests.append(("B_missing_one_row", synth(a)[:-1], "REJECT"))
    # C ST 跳变：首日多标 100 码 → REJECT
    c = {d: set(s) for d, s in base_by_date.items()}
    extra100 = sorted(by_date_codes[miss_dates[0]] - baseline_st)[:100]
    for d in miss_dates:
        c[d] |= set(extra100) & by_date_codes[d]
    tests.append(("C_st_jump_plus100", synth(c), "REJECT"))
    # D 重复键 → REJECT
    dup_cand = synth(a) + [dict(synth(a)[0])]
    tests.append(("D_duplicate_key", dup_cand, "REJECT"))
    # E 声明前向填充 → REJECT（哪怕形状完整）
    tests.append(("E_forward_fill_declared",
                  synth(a, method="forward_fill", source="forward_fill"), "REJECT"))
    # F ret 不一致：把 ST 标到 |ret| 最大的 140 码/日 → REJECT 且含 G5
    f_by_date = {}
    for d in miss_dates:
        ranked = sorted(by_date_codes[d], key=lambda c: -abs(miss_ret[(d, c)]))
        f_by_date[d] = set(ranked[:len(baseline_st)])
    tests.append(("F_ret_inconsistent_st_labels", synth(f_by_date), "REJECT"))
    # G 多 1 个窗口外键 → REJECT
    g_cand = synth(a) + [{"date": BASELINE_DATE, "code": sorted(baseline_codes)[0],
                          "isST": 0, "source": "synthetic_test",
                          "captured_at": "2026-12-16T00:00:00+08:00", "method": "synthetic_test"}]
    tests.append(("G_extra_key", g_cand, "REJECT"))
    # H 无出处/抓取时间 → REJECT
    tests.append(("H_no_provenance", synth(a, source="", captured=""), "REJECT"))

    all_ok = True
    for name, cand, expect in tests:
        verdict, reasons = validate(cand, miss_keys, baseline_st, miss_ret)
        ok = verdict == expect
        all_ok &= ok
        print(f"selftest {name} expect={expect} verdict={verdict} ok={ok} reasons={reasons}")
    print(f"selftest_all_ok={all_ok}")
    print("verdict=HOLD paper=0/30 booked=0 (isST未补齐前不入账)")
    print("formal_pass=0 trials=1")


if __name__ == "__main__":
    main()
