#!/usr/bin/env python3
"""1384 prev_close_source 枚举冻结 + 1368->1345(signals31) 映射器来源填充补丁稿。

承接: 1378 signals30 已含 prev_close(第24列), 补丁在其后加 prev_close_source(第25列)->31列,
      枚举当时为提议未核实; 1373 映射器 to_signal(row,date,template_prev标量) 只写 prev_close 值不写来源,
      且 template_prev 缺失时无路可走(1368 _judge 直接 template_prev[code], 缺键即崩)。
本稿: (1) 冻结枚举语义/优先级/冲突/留空规则(见 ENUM_FREEZE, 待父级签核后入正式模板);
      (2) 给映射器打补丁稿 to_signal_v2: 按码收 template_prev/daily_prev, 填充 prev_close+prev_close_source,
          ratio/band 由写入的分母重算并与 1368 ratio 交叉核对;
      (3) 合成校验。纯本地, 0联网 0回测, 不改 1345 冻结模板原件/1373 原件。
用法: python3 run.py > output.txt 2>&1 ; 退出码 0=PASS。
"""
import csv, io, math, sys

OLD30 = ("signal_id,date,line,code,name,stage_reached,pass_universe,pass_pit_nonst,"
         "price_signal_day,pass_price_ge3,mask_a,eps_ttm,eps_pub_date,pass_eps_positive,"
         "gate_above_tminus1,ndn_tminus1,pass_panic_ndn_ge50,prev_limit_up,limit_up_two_days_ago,"
         "pass_no_lu_before,rp60,pass_rp60_le05,open_price,prev_close,open_ratio,pass_open_band,"
         "selected,reject_reason,source_snapshot,notes").split(",")  # 1345/1373 逐字
IDX = OLD30.index("prev_close")                       # 23, 第24列
NEW31 = OLD30[:IDX+1] + ["prev_close_source"] + OLD30[IDX+1:]

# ---- 枚举冻结稿 (1384 冻结, 待父级签核; 值集合与 1378 提议一致, 本稿补齐语义) ----
# ""                : 仅旧行迁移(来源未登记)或非W4行不适用; 新 w4_auction 行禁止留空。
# "template_prev"   : prev_close = 映射器另收的模板前收, 且是 1368 判定实际用的分母(1373 口径)。
# "daily_prev_close": prev_close = 日线表前收, 仅当模板缺失/无效且在判定前作为分母供给时可用;
#                     禁止判定后拿日线值替换已算 ratio 的分母(须重算 ratio/band, 见补丁)。
# "missing"         : 无可用分母; prev_close/open_ratio/pass_open_band/selected 全留空(不填0)。
# 明确排除: 竞价源自带 prev_close(新浪[2]/腾讯[4])永不作来源值、不写入 prev_close,
#           与模板不一致只沿用 1368 notes 标签 prev_close_mismatch_template_kept。
ENUM_FREEZE = ("", "template_prev", "daily_prev_close", "missing")
SOURCE_ENUM = set(ENUM_FREEZE)
BAND_LO, BAND_HI = 0.960, 0.970
MISMATCH_TOL = 0.005          # 与 1368 prev_close_mismatch 阈值一致

def _usable(v):
    """可用分母: 可转 float、有限、>0。0/负/NaN/非数/None/'' 均不可用(缺失只能留空不填0)。"""
    if v is None or v == "":
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) and f > 0 else None

def resolve_prev_close(template_prev=None, daily_prev=None):
    """冻结优先级: template_prev > daily_prev_close > missing。
    返回 (written_value_str, source, notes_tags)。写入值 2 位小数(1373 先例);
    输入精度超过 2 位时打标签, ratio 以写入(舍入后)值为准重算。"""
    tags = []
    t, d = _usable(template_prev), _usable(daily_prev)
    if template_prev not in (None, "") and t is None:
        tags.append("prev_close_template_invalid")
    if daily_prev not in (None, "") and d is None:
        tags.append("prev_close_daily_invalid")
    if t is not None:
        if d is not None and abs(d - t) > MISMATCH_TOL:
            tags.append("prev_close_daily_mismatch_template_kept")
        val, src = t, "template_prev"
    elif d is not None:
        tags.append("prev_close_fallback_daily")
        val, src = d, "daily_prev_close"
    else:
        return "", "missing", tags
    written = f"{val:.2f}"
    if abs(float(written) - val) > 1e-9:
        tags.append("prev_close_rounded_2dp")
    return written, src, tags

def prefixed(code):  # 1373 原样
    return ("sh" if code[0] in "69" else "sz") + code

def to_signal_v2(row, date, template_prev=None, daily_prev=None):
    """1373 to_signal 补丁稿: 多收 daily_prev(按码标量, 调用方按码传), 多填 prev_close_source。
    与 1373 差异: (a) prev_close 来源按冻结优先级解析并登记; (b) open_ratio/pass_open_band
    由写入的 prev_close 重算(不盲信 1368 ratio), 与 1368 ratio 差>5e-7 打
    ratio_denominator_mismatch 标签留审计; (c) 分母 missing 时 ratio/band 留空,
    竞价价存在则 reject_reason=no_prev_close(提议新值, 未核实), 竞价亦缺失则 no_open_price 优先。"""
    s = {k: "" for k in NEW31}
    code = prefixed(row["code"])
    written, source, tags = resolve_prev_close(template_prev, daily_prev)
    s.update(signal_id=f"{date.replace('-','')}-w4_auction-{code}", date=date, line="w4_auction",
             code=code, stage_reached="auction", prev_close=written, prev_close_source=source)
    tags = [f"data_status={row['data_status']}"] + tags
    if row["auction_price"] is not None:
        s["open_price"] = f"{row['auction_price']:.2f}"
        s["source_snapshot"] = f"{row.get('source','')}@{date} {row.get('auction_time','')}"
        tags.append(f"auction_volume={row.get('auction_volume','')};volume_unit={row.get('volume_unit','')}")
        if written != "":
            ratio = row["auction_price"] / float(written)
            s["open_ratio"] = f"{ratio:.6f}"
            s["pass_open_band"] = "1" if BAND_LO <= ratio <= BAND_HI else "0"
            s["reject_reason"] = "" if s["pass_open_band"] == "1" else "outside_band"
            if row.get("open_ratio") is not None and abs(row["open_ratio"] - ratio) > 5e-7:
                tags.append("ratio_denominator_mismatch")
        else:
            s["reject_reason"] = "no_prev_close"   # 提议值, 待父级冻结; ratio/band/selected 留空
    else:
        s["reject_reason"] = "no_open_price"       # 竞价缺失优先于分母缺失(1373 先例)
        # prev_close/source 照常登记(模板在则登记, 1373 missing_prev_close_kept_template 先例)
    if row.get("notes"):
        tags.append(row["notes"])
    s["notes"] = ";".join(tags)
    return s

def validate31(row, new_w4_row=False):
    """31列校验(1378 validate 收紧版): new_w4_row=True 时来源禁止留空(冻结规则)。"""
    errs = []
    if list(row) != NEW31:
        errs.append("header_order")
    pc, op, ratio, band, src = (row["prev_close"], row["open_price"], row["open_ratio"],
                                row["pass_open_band"], row["prev_close_source"])
    if src not in SOURCE_ENUM:
        errs.append("prev_close_source_enum")
    if new_w4_row and src == "":
        errs.append("new_w4_source_blank_forbidden")
    if pc != "" and _usable(pc) is None:
        errs.append("prev_close_not_positive")
    if op != "" and _usable(op) is None:
        errs.append("open_price_not_positive")
    if pc == "" and (ratio != "" or band != ""):
        errs.append("ratio_band_without_prev_close")
    if _usable(pc) is not None and _usable(op) is not None:
        try:
            ratio_ok = ratio != "" and abs(float(ratio) - float(op)/float(pc)) <= 5e-7
        except ValueError:
            ratio_ok = False
        if not ratio_ok:
            errs.append("open_ratio_mismatch")
        if band != ("1" if BAND_LO <= float(op)/float(pc) <= BAND_HI else "0"):
            errs.append("pass_open_band_mismatch")
    if src == "missing" and pc != "":
        errs.append("source_missing_but_value_present")
    if src in ("template_prev", "daily_prev_close") and pc == "":
        errs.append("source_claimed_but_value_blank")
    if src == "" and pc != "" and new_w4_row:
        errs.append("value_without_source_new_row")
    return errs

def migrate(old_row):  # 1378 原样: 旧值逐字保留, 来源留空不猜
    new = {}
    for col in NEW31:
        new[col] = "" if col == "prev_close_source" else old_row.get(col, "")
    return new

def main():
    checks = []
    def ck(name, ok, detail=""):
        checks.append(bool(ok)); print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())

    print(f"OLD30 fields={len(OLD30)} prev_close_col={IDX+1} NEW31 fields={len(NEW31)} "
          f"prev_close_source_col={IDX+2} neighbours={NEW31[IDX]},{NEW31[IDX+1]},{NEW31[IDX+2]}")
    print(f"ENUM_FREEZE={list(ENUM_FREEZE)} excluded=auction_source_prev_close(sina[2]/tencent[4])")
    ck("header31_unique_order_preserved",
       len(NEW31) == 31 and len(set(NEW31)) == 31
       and [c for c in NEW31 if c != "prev_close_source"] == OLD30)
    ck("enum_freeze_exact_4_values", ENUM_FREEZE == ("", "template_prev", "daily_prev_close", "missing"))

    date = "2026-12-14"
    def arow(code, price, ratio, band, reject, status, notes="", **kw):
        r = {"code": code, "auction_price": price, "open_ratio": ratio, "pass_open_band": band,
             "reject_reason": reject, "data_status": status, "notes": notes}
        if price is not None:
            r.update(auction_time="09:25:03", auction_volume="123456",
                     volume_unit="unit_unverified", source="sina_hq")
        r.update(kw); return r

    # 合成例: 1368 形状行 x 分母来源组合
    cases = {}
    cases["c1_template_inband"] = to_signal_v2(
        arow("600000", 9.65, 0.965, True, "", "ok"), date, template_prev=10.00)
    cases["c2_template_outband"] = to_signal_v2(
        arow("000001", 9.90, 0.99, False, "outside_band", "ok"), date, template_prev=10.00)
    cases["c3_auction_missing_template_kept"] = to_signal_v2(
        arow("600001", None, None, None, "no_open_price", "missing_auction", "missing_row"),
        date, template_prev=10.00)
    cases["c4_daily_fallback"] = to_signal_v2(   # 1368 ratio 按日线分母 10.00 判定前供给
        arow("600002", 9.65, 0.965, True, "", "ok"), date, template_prev=None, daily_prev=10.00)
    cases["c5_both_missing_auction_present"] = to_signal_v2(
        arow("000002", 9.65, None, None, "", "ok"), date)
    cases["c6_both_missing_auction_missing"] = to_signal_v2(
        arow("600003", None, None, None, "no_open_price", "missing_auction", "missing_row"), date)
    cases["c7_template_daily_conflict"] = to_signal_v2(
        arow("600004", 9.65, 0.965, True, "", "ok"), date, template_prev=10.00, daily_prev=10.50)
    cases["c8_template_invalid_zero_daily_fallback"] = to_signal_v2(
        arow("600005", 9.65, 0.965, True, "", "ok"), date, template_prev=0, daily_prev=10.00)
    cases["c9_ratio_denominator_mismatch"] = to_signal_v2(  # 1368 ratio 用了别的分母(9.65/10.50)
        arow("600006", 9.65, round(9.65/10.50, 6), False, "outside_band", "ok"),
        date, template_prev=10.00)
    for name, s in cases.items():
        print("CASE", name, {k: s[k] for k in ("code", "open_price", "prev_close", "prev_close_source",
                                               "open_ratio", "pass_open_band", "reject_reason")},
              "notes=", s["notes"])

    c = cases
    ck("c1_template_source_inband",
       c["c1_template_inband"]["prev_close_source"] == "template_prev"
       and c["c1_template_inband"]["prev_close"] == "10.00"
       and c["c1_template_inband"]["pass_open_band"] == "1")
    ck("c2_template_source_outband",
       c["c2_template_outband"]["prev_close_source"] == "template_prev"
       and c["c2_template_outband"]["pass_open_band"] == "0"
       and c["c2_template_outband"]["reject_reason"] == "outside_band")
    ck("c3_auction_missing_prev_and_source_kept_blanks_kept",
       c["c3_auction_missing_template_kept"]["prev_close"] == "10.00"
       and c["c3_auction_missing_template_kept"]["prev_close_source"] == "template_prev"
       and c["c3_auction_missing_template_kept"]["open_price"] == ""
       and c["c3_auction_missing_template_kept"]["open_ratio"] == ""
       and c["c3_auction_missing_template_kept"]["reject_reason"] == "no_open_price")
    ck("c4_daily_fallback_source_and_tag",
       c["c4_daily_fallback"]["prev_close_source"] == "daily_prev_close"
       and "prev_close_fallback_daily" in c["c4_daily_fallback"]["notes"]
       and c["c4_daily_fallback"]["pass_open_band"] == "1")
    ck("c5_missing_source_blanks_not_zero_no_prev_close",
       c["c5_both_missing_auction_present"]["prev_close"] == ""
       and c["c5_both_missing_auction_present"]["prev_close_source"] == "missing"
       and c["c5_both_missing_auction_present"]["open_price"] == "9.65"
       and c["c5_both_missing_auction_present"]["open_ratio"] == ""
       and c["c5_both_missing_auction_present"]["pass_open_band"] == ""
       and c["c5_both_missing_auction_present"]["reject_reason"] == "no_prev_close")
    ck("c6_both_missing_no_open_price_precedence",
       c["c6_both_missing_auction_missing"]["prev_close_source"] == "missing"
       and c["c6_both_missing_auction_missing"]["prev_close"] == ""
       and c["c6_both_missing_auction_missing"]["reject_reason"] == "no_open_price")
    ck("c7_conflict_template_wins_tagged",
       c["c7_template_daily_conflict"]["prev_close"] == "10.00"
       and c["c7_template_daily_conflict"]["prev_close_source"] == "template_prev"
       and "prev_close_daily_mismatch_template_kept" in c["c7_template_daily_conflict"]["notes"])
    ck("c8_invalid_template_falls_back_daily_tagged",
       c["c8_template_invalid_zero_daily_fallback"]["prev_close_source"] == "daily_prev_close"
       and "prev_close_template_invalid" in c["c8_template_invalid_zero_daily_fallback"]["notes"]
       and c["c8_template_invalid_zero_daily_fallback"]["prev_close"] == "10.00")
    ck("c9_ratio_recomputed_mismatch_tagged",
       c["c9_ratio_denominator_mismatch"]["open_ratio"] == "0.965000"
       and c["c9_ratio_denominator_mismatch"]["pass_open_band"] == "1"
       and "ratio_denominator_mismatch" in c["c9_ratio_denominator_mismatch"]["notes"])
    ck("all_cases_validate_new_w4",
       all(validate31(s, new_w4_row=True) == [] for s in cases.values()),
       str({k: validate31(v, new_w4_row=True) for k, v in cases.items() if validate31(v, new_w4_row=True)}))

    # 旧行迁移兼容(1378): 来源留空合法, 但按新行标准必须被拒(冻结收紧)
    old = {k: "" for k in OLD30}
    old.update(signal_id="s_old", date=date, line="w4", code="sh600000",
               open_price="9.65", prev_close="10.00", open_ratio="0.965000", pass_open_band="1")
    mig = migrate(old)
    ck("legacy_migrate_blank_source_valid_as_legacy",
       mig["prev_close_source"] == "" and validate31(mig, new_w4_row=False) == [])
    ck("legacy_blank_source_rejected_as_new_w4",
       "new_w4_source_blank_forbidden" in validate31(mig, new_w4_row=True))

    # 负例: 枚举外(含竞价源冒充来源)/missing却有值/声称来源却无值/填0
    bad = []
    r = dict(cases["c1_template_inband"]); r["prev_close_source"] = "sina_prev_close"
    bad.append(("auction_source_as_source_enum", r))
    r = dict(cases["c1_template_inband"]); r["prev_close_source"] = "missing"
    bad.append(("missing_with_value", r))
    r = dict(cases["c5_both_missing_auction_present"]); r["prev_close_source"] = "daily_prev_close"
    bad.append(("claimed_source_blank_value", r))
    r = dict(cases["c1_template_inband"]); r["prev_close"] = "0"
    bad.append(("zero_prev_close", r))
    for name, r in bad:
        errs = validate31(r, new_w4_row=True); print(f"NEG {name} errors={errs}")
        ck(f"reject_{name}", len(errs) > 0)

    # CSV 回读: 31列表头逐字、来源列与空值不丢不变0
    rows = list(cases.values()) + [mig]
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=NEW31); w.writeheader(); w.writerows(rows)
    back = list(csv.DictReader(io.StringIO(buf.getvalue())))
    ck("csv_roundtrip_31_header_source_blanks",
       list(back[0]) == NEW31 and back[0]["prev_close_source"] == "template_prev"
       and back[3]["prev_close_source"] == "daily_prev_close"
       and back[4]["prev_close"] == "" and back[4]["prev_close_source"] == "missing"
       and back[-1]["prev_close_source"] == "")

    print(f"SUMMARY1384 checks={sum(checks)}/{len(checks)} {'PASS' if all(checks) else 'FAIL'} "
          f"cases={len(cases)} neg={len(bad)} enum=4 old_fields=30 new_fields=31 network=0 backtest=0")
    print("unverified: parent sign-off on enum freeze, reject_reason=no_prev_close proposed value, "
          "template_prev upstream producer/timing, daily_prev_close upstream field, >2dp input precision")
    print("RESULT", "PASS" if all(checks) else "FAIL")
    return 0 if all(checks) else 1

if __name__ == "__main__":
    sys.exit(main())
