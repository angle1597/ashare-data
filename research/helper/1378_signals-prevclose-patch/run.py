#!/usr/bin/env python3
"""1378 signals prev_close 专列补丁稿兼容校验（纯本地合成，不联网、不改冻结模板）。

核实结论（1345 run.py / 1373 run.py 表头逐字）:
  1345 signals 30 列已含 prev_close 专列（open_price,prev_close,open_ratio），
  1373 折叠登记①是「1368 行不带 prev_close，映射器须另收 template_prev」，
  不是 signals 缺列。故补丁不重复加 prev_close（重名列破坏唯一性），
  改为在其后加来源专列 prev_close_source：30 -> 31 列。
  旧行迁移：prev_close 原样保留（原为空仍留空、不填0），prev_close_source 留空（来源未登记，不猜）。
用法: python3 run.py > output.txt 2>&1 ; 退出码 0=PASS。
"""
import csv, io, sys

OLD30 = ("signal_id,date,line,code,name,stage_reached,pass_universe,pass_pit_nonst,"
         "price_signal_day,pass_price_ge3,mask_a,eps_ttm,eps_pub_date,pass_eps_positive,"
         "gate_above_tminus1,ndn_tminus1,pass_panic_ndn_ge50,prev_limit_up,limit_up_two_days_ago,"
         "pass_no_lu_before,rp60,pass_rp60_le05,open_price,prev_close,open_ratio,pass_open_band,"
         "selected,reject_reason,source_snapshot,notes").split(",")
IDX = OLD30.index("prev_close")                     # 23 (0-based), 第24列
NEW31 = OLD30[:IDX+1] + ["prev_close_source"] + OLD30[IDX+1:]
SOURCE_ENUM = {"", "template_prev", "daily_prev_close", "missing"}  # 空=旧行未登记/不适用

def migrate(old_row):
    """旧30列行 -> 新31列行: 旧字段逐字保留, 新列留空不填0/不猜来源。"""
    assert list(old_row) == OLD30 or set(old_row) == set(OLD30)
    new = {}
    for col in NEW31:
        new[col] = "" if col == "prev_close_source" else old_row.get(col, "")
    return new

def validate(row):
    """新31列行校验, 返回错误列表。缺失留空不填0; 有值须类型/一致性过关。"""
    errs = []
    if list(row) != NEW31:
        errs.append("header_order")
    pc, op, ratio, band = row["prev_close"], row["open_price"], row["open_ratio"], row["pass_open_band"]
    if row["prev_close_source"] not in SOURCE_ENUM:
        errs.append("prev_close_source_enum")
    def pos_float(v):
        try: return float(v) > 0
        except ValueError: return False
    if pc != "" and not pos_float(pc):
        errs.append("prev_close_not_positive")       # 0/负数/非数一律拒, 缺失只能留空
    if op != "" and not pos_float(op):
        errs.append("open_price_not_positive")
    if pc == "" and (ratio != "" or band != ""):
        errs.append("ratio_band_without_prev_close") # 无分母不得有开盘比/落带判定
    if pc != "" and op != "":
        if ratio == "" or abs(float(ratio) - float(op)/float(pc)) > 5e-7:
            errs.append("open_ratio_mismatch")
        want_band = "1" if 0.960 <= float(op)/float(pc) <= 0.970 else "0"
        if band != want_band:
            errs.append("pass_open_band_mismatch")
    if pc != "" and row["prev_close_source"] == "missing":
        errs.append("source_missing_but_value_present")
    if pc == "" and row["line"] == "w4" and row["prev_close_source"] not in ("", "missing"):
        errs.append("source_claimed_but_value_blank")
    return errs

def old_row(**kw):
    r = {c: "" for c in OLD30}; r.update(kw); return r

def main():
    checks = []
    def ck(name, ok, detail=""):
        checks.append(ok); print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())

    print(f"OLD30 fields={len(OLD30)} prev_close_count={OLD30.count('prev_close')} prev_close_col={IDX+1}")
    print(f"NEW31 fields={len(NEW31)} inserted=prev_close_source@{IDX+2} neighbours={NEW31[IDX]},{NEW31[IDX+1]},{NEW31[IDX+2]}")
    ck("old30_has_prev_close_exactly_once", len(OLD30) == 30 and OLD30.count("prev_close") == 1)
    ck("duplicate_prev_close_31_rejected", len(set(OLD30 + ["prev_close"])) == 30)  # 重名方案列名不唯一, 否决
    ck("new31_unique_and_order_preserved",
       len(NEW31) == 31 and len(set(NEW31)) == 31 and [c for c in NEW31 if c != "prev_close_source"] == OLD30)

    # 合成旧行3例: W4落带 / W4缺失竞价(prev_close仍登记) / eps行prev_close原为空
    olds = [
        old_row(signal_id="s1", date="2026-12-14", line="w4", code="sh600000",
                open_price="9.65", prev_close="10.00", open_ratio="0.965000", pass_open_band="1"),
        old_row(signal_id="s2", date="2026-12-14", line="w4", code="sh600001",
                prev_close="10.00", reject_reason="no_open_price"),
        old_row(signal_id="s3", date="2026-12-14", line="eps_cold", code="sz000001"),
    ]
    news = [migrate(r) for r in olds]
    for n in news:
        print("MIGRATED", {k: n[k] for k in ("signal_id", "line", "open_price", "prev_close",
                                             "prev_close_source", "open_ratio", "pass_open_band", "reject_reason")})
    ck("migrate_old_values_verbatim",
       all(all(n[c] == o[c] for c in OLD30) for n, o in zip(news, olds)))
    ck("migrate_source_blank_not_zero_not_guessed", all(n["prev_close_source"] == "" for n in news))
    ck("old_blank_prev_close_stays_blank_not_zero", news[2]["prev_close"] == "" and news[2]["prev_close"] != "0")
    ck("missing_auction_prev_close_kept_blanks_kept",
       news[1]["prev_close"] == "10.00" and news[1]["open_price"] == "" and news[1]["open_ratio"] == ""
       and news[1]["pass_open_band"] == "" and news[1]["reject_reason"] == "no_open_price")
    ck("migrated_rows_validate", all(validate(n) == [] for n in news),
       str([validate(n) for n in news]))

    # 新行: 来源登记 template_prev (1373 另收 template_prev 的落点)
    fresh = migrate(olds[0]); fresh["prev_close_source"] = "template_prev"
    ck("new_row_template_prev_validates", validate(fresh) == [])
    fresh_missing = migrate(olds[1]); fresh_missing["prev_close"] = ""; fresh_missing["prev_close_source"] = "missing"
    ck("new_row_source_missing_blank_value_validates", validate(fresh_missing) == [])

    # 负例: 填0 / ratio不一致 / 无prev_close却有ratio / 来源枚举外 / 来源与值矛盾
    bad = []
    r = migrate(olds[2]); r["prev_close"] = "0"; bad.append(("zero_prev_close", r))
    r = migrate(olds[0]); r["open_ratio"] = "0.990000"; bad.append(("ratio_mismatch", r))
    r = migrate(olds[0]); r["prev_close"] = ""; bad.append(("ratio_without_prev_close", r))
    r = migrate(olds[0]); r["prev_close_source"] = "guessed"; bad.append(("source_enum", r))
    r = migrate(olds[0]); r["prev_close_source"] = "missing"; bad.append(("source_missing_with_value", r))
    for name, r in bad:
        errs = validate(r); print(f"NEG {name} errors={errs}")
        ck(f"reject_{name}", len(errs) > 0)

    # CSV 回读: 表头逐字、空值不丢、不变0
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=NEW31); w.writeheader(); w.writerows(news + [fresh])
    back = list(csv.DictReader(io.StringIO(buf.getvalue())))
    ck("csv_roundtrip_header_and_blanks",
       list(back[0]) == NEW31 and back[2]["prev_close"] == "" and back[0]["prev_close_source"] == ""
       and back[3]["prev_close_source"] == "template_prev" and back[1]["open_price"] == "")

    print(f"SUMMARY1378 checks={sum(checks)}/{len(checks)} {'PASS' if all(checks) else 'FAIL'} "
          f"old_fields=30 new_fields=31 inserted=prev_close_source duplicate_prev_close=rejected network=0 backtest=0")
    print("RESULT", "PASS" if all(checks) else "FAIL")
    return 0 if all(checks) else 1

if __name__ == "__main__":
    sys.exit(main())
