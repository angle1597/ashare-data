#!/usr/bin/env python3
"""832 冷门标注示例单列改错演练：单列改错覆盖矩阵。

基线 = 822 自测正例（21列812表头 + CONVENTION行 + 首数据行，
formal_nav_1pct=1.0）。每例只改一处，实跑 822 check_first_row.py
的 check() 逻辑（下方内嵌原文，源 research/helper/822_cold_first_readback/
check_first_row.py，git sha bff6b889c5bca3cd2b364b8326c5f053c537885a，
经827 upstream 原件复用；本地 sha256 d1405168...）。
822 实际只查：表头列数(20专报/须恰21)、列名顺序全等、formal_nav_1pct
在index16(与列名全等冗余)、CONVENTION行存在且21字段、首数据行21字段、
首数据行 formal_nav_1pct 可 float 解析。不查其他列数值/日期/门控、
不查第2数据行起、不查数值范围。不改792/812/822/827原文件。
预期分两类：应FAIL(拦截面内) 与 不拦截(已知盲区，预期PASS，如实标)。
verdict=PASS 只表示矩阵预期与实跑全对上，不表示校验拦截全部改错。
"""
import csv
import os
import sys
import tempfile

# ---- 822 check_first_row.py 内嵌原文（EXPECTED + check）----
EXPECTED = [
    "entry_date", "signal_date", "signal_gate_open", "entry_gate_open",
    "and_gate_open", "signal_index_level", "signal_ma20",
    "entry_index_level", "entry_ma20", "formal_candidates", "formal_buys",
    "shadow_and_buys", "shadow_entry_buys_descriptive", "blocked_by_and",
    "exits_due_today", "formal_nav_0.5pct", "formal_nav_1pct",
    "shadow_and_nav_0.5pct", "shadow_and_nav_1pct",
    "data_source_and_timestamp", "notes",
]
assert len(EXPECTED) == 21 and EXPECTED.index("formal_nav_1pct") == 16


def check(path):
    """返回 (ok, [消息...])。"""
    msgs = []
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.reader(f))
    except OSError as e:
        return False, [f"FAIL 无法读取 {path}: {e}"]
    if not rows:
        return False, ["FAIL 文件为空，无表头"]
    header = [c.strip() for c in rows[0]]
    if len(header) == 20:
        msgs.append(
            "FAIL 表头只有20列（疑似误用792旧模板，缺 formal_nav_1pct）。"
            "处置：当日用 mislabel_20col_template.md 标注（写明误用事实与日期），"
            "不得事后补造 formal_nav_1pct、不得事后改表头冒充21列首记；"
            "次日起改用812的21列模板 cold_shadow_template21.csv。")
        return False, msgs
    if len(header) != 21:
        return False, [f"FAIL 表头 {len(header)} 列，须恰21列"]
    if header != EXPECTED:
        for i, (got, exp) in enumerate(zip(header, EXPECTED)):
            if got != exp:
                msgs.append(f"FAIL index{i} 列名 {got!r} != 模板 {exp!r}")
        return False, msgs or ["FAIL 列名顺序与812模板不一致"]
    msgs.append("OK 表头恰21列且列名顺序与812模板一致")
    if header.index("formal_nav_1pct") != 16:
        return False, msgs + ["FAIL formal_nav_1pct 不在 index16"]
    msgs.append("OK formal_nav_1pct 在 index16")

    if len(rows) < 2 or not rows[1] or not rows[1][0].startswith("CONVENTION"):
        return False, msgs + ["FAIL 第2行 CONVENTION 行不存在（须保留模板 CONVENTION_FROZEN 行）"]
    if len(rows[1]) != 21:
        return False, msgs + [f"FAIL CONVENTION 行 {len(rows[1])} 字段，须21字段"]
    msgs.append("OK CONVENTION 行存在且21字段")

    data = [r for r in rows[2:] if any(c.strip() for c in r)]
    if not data:
        return False, msgs + ["FAIL 无首数据行（第3行起逐日一行，首记当日须有行）"]
    first = data[0]
    if len(first) != 21:
        return False, msgs + [f"FAIL 首数据行 {len(first)} 字段，须21字段"]
    msgs.append("OK 首数据行21字段")
    raw = first[16].strip()
    try:
        val = float(raw)
    except ValueError:
        return False, msgs + [f"FAIL 首数据行 formal_nav_1pct={raw!r} 不可解析为浮点"]
    msgs.append(f"OK 首数据行 formal_nav_1pct 可解析为浮点: {val}")
    return True, msgs
# ---- 内嵌原文结束 ----

CONV = ["CONVENTION_FROZEN_NOT_DATA"] + [""] * 19 + \
    ["CONVENTION_FROZEN_2026-12-12_before_first_record_2026-12-14"]
ROW = ["2026-12-14", "2026-12-11", "1", "1", "1", "4000.0", "3950.0",
       "4010.0", "3955.0", "", "", "", "", "", "", "1.0", "1.0", "1.0",
       "1.0", "selftest_synthetic", "synthetic_no_candidate_day"]
assert len(CONV) == 21 and len(ROW) == 21


def base():
    return [EXPECTED[:], CONV[:], ROW[:]]


def drop_col(rows, i):
    return [[c for j, c in enumerate(r) if j != i] for r in rows]


# 每例: (id, 类别, 单列改错说明, 应FAIL?, 构造)
CASES = []


def case(cid, cat, desc, should_fail, fn):
    CASES.append((cid, cat, desc, should_fail, fn))


case("BASE", "对照", "无改错基线正例", False, lambda: base())
# A 列数
case("A1", "列数", "删notes列(表头20列,formal_nav_1pct仍在)", True,
     lambda: drop_col(base(), 20))
case("A2", "列数", "删formal_nav_1pct列(表头20列,827同款)", True,
     lambda: drop_col(base(), 16))
def a3():
    r = base(); [x.append("extra") for x in r]; r[0][21] = "extra_col"; return r
case("A3", "列数", "表头加extra_col列(22列)", True, a3)
def a4():
    r = base(); r[2] = r[2][:-1]; return r
case("A4", "列数", "首数据行删1字段(20字段,表头21)", True, a4)
def a5():
    r = base(); r[2] = r[2] + ["extra"]; return r
case("A5", "列数", "首数据行加1字段(22字段,表头21)", True, a5)
def a6():
    r = base(); r[1] = r[1][:-1]; return r
case("A6", "列数", "CONVENTION行删1字段(20字段)", True, a6)
# B 列名
def b(i, v):
    def f():
        r = base(); r[0][i] = v; return r
    return f
case("B1", "列名", "notes改名为note", True, b(20, "note"))
case("B2", "列名", "formal_nav_1pct拼写改formal_nav_1_pct", True, b(16, "formal_nav_1_pct"))
case("B3", "列名", "formal_nav_1pct大小写改Formal_Nav_1pct", True, b(16, "Formal_Nav_1pct"))
case("B4", "列名", "formal_nav_1pct首尾加空格(校验strip)", False, b(16, " formal_nav_1pct "))
case("B5", "列名", "notes列名改空字符串", True, b(20, ""))
def b6():
    r = base(); r[0][5], r[0][7] = r[0][7], r[0][5]; return r
case("B6", "列名", "signal_index_level与entry_index_level列名互换", True, b6)
# C formal_nav_1pct 位置/缺失/重名
def c1():
    r = base(); r[0][15], r[0][16] = r[0][16], r[0][15]; return r
case("C1", "formal位置", "formal_nav_1pct与formal_nav_0.5pct互换(移到index15)", True, c1)
def c2():
    r = base(); r[0].append(r[0].pop(16)); return r
case("C2", "formal位置", "formal_nav_1pct移到表尾index20", True, c2)
case("C3", "formal位置", "formal_nav_1pct缺失但以extra_col凑满21列", True, b(16, "extra_col"))
case("C4", "formal位置", "formal_nav_1pct重名(顶替shadow_and_nav_1pct,index18)", True,
     b(18, "formal_nav_1pct"))
case("C5", "formal位置", "formal_nav_1pct重名(顶替formal_nav_0.5pct,index15)", True,
     b(15, "formal_nav_1pct"))
# D formal_nav_1pct 数值格式 (index16 首数据行)
def d(v):
    def f():
        r = base(); r[2][16] = v; return r
    return f
case("D1", "数值格式", "formal_nav_1pct=NA非数字", True, d("NA"))
case("D2", "数值格式", "formal_nav_1pct=空", True, d(""))
case("D3", "数值格式", "formal_nav_1pct=1.0%百分号", True, d("1.0%"))
case("D4", "数值格式", "formal_nav_1pct=1,000.0千分位(引号内单字段)", True, d("1,000.0"))
case("D5", "数值格式", "formal_nav_1pct=nan(float可解析)", False, d("nan"))
case("D6", "数值格式", "formal_nav_1pct=inf(float可解析)", False, d("inf"))
case("D7", "数值格式", "formal_nav_1pct=-1.0负净值(无范围查)", False, d("-1.0"))
case("D8", "数值格式", "formal_nav_1pct=0零净值(无范围查)", False, d("0"))
case("D9", "数值格式", "formal_nav_1pct=1_0下划线(float=10.0)", False, d("1_0"))
case("D10", "数值格式", "formal_nav_1pct=全角１.０(float可解析)", False, d("１.０"))
case("D11", "数值格式", "formal_nav_1pct=空格包1.0(strip后可解析)", False, d(" 1.0 "))
case("D12", "数值格式", "formal_nav_1pct=1e0科学计数(合法float)", False, d("1e0"))
# E 其他列/行数值格式 (822不查)
def e(i, v):
    def f():
        r = base(); r[2][i] = v; return r
    return f
case("E1", "其他列", "formal_nav_0.5pct=NA(不查)", False, e(15, "NA"))
case("E2", "其他列", "shadow_and_nav_1pct=空(不查)", False, e(18, ""))
case("E3", "其他列", "signal_index_level=abc(不查)", False, e(5, "abc"))
case("E4", "其他列", "entry_date=not-a-date(不查)", False, e(0, "not-a-date"))
case("E5", "其他列", "signal_gate_open=9(不查门控取值)", False, e(2, "9"))
def e6():
    r = base(); bad = ROW[:]; bad[0] = "2026-12-15"; bad[16] = "NA"
    r.append(bad); return r
case("E6", "其他列", "第2数据行formal_nav_1pct=NA(只查首数据行)", False, e6)


def run_one(rows):
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False,
                                     newline="", encoding="utf-8") as tf:
        path = tf.name
    try:
        with open(path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(rows)
        ok, msgs = check(path)
        return (0 if ok else 1), msgs
    finally:
        os.unlink(path)


def main():
    print("item=832_cold_drill_matrix drill=true real_first_record=false")
    print("source822_check=research/helper/822_cold_first_readback/check_first_row.py "
          "git_sha=bff6b889c5bca3cd2b364b8326c5f053c537885a embedded_verbatim=true")
    print("baseline=21col812_header+CONVENTION+first_row formal_nav_1pct=1.0 "
          "single_change_per_case=true")
    print("checker_scope=header_cols+header_names_order+formal_index16+"
          "convention_row+first_row_fields+first_row_formal_float_only")
    n_should = n_intercepted = n_blind = n_blind_ok = n_match = 0
    blind_ids = []
    for cid, cat, desc, should_fail, fn in CASES:
        exit_code, msgs = run_one(fn())
        got_fail = exit_code == 1
        match = got_fail == should_fail
        n_match += match
        if should_fail:
            n_should += 1
            n_intercepted += got_fail
            expect = "FAIL(应拦截)"
        else:
            expect = "PASS(不拦截/盲区)" if cid != "BASE" else "PASS(对照)"
            if cid != "BASE":
                n_blind += 1
                n_blind_ok += not got_fail
                if not got_fail:
                    blind_ids.append(cid)
        print(f"case {cid} [{cat}] {desc}: expect={expect} got_exit={exit_code} "
              f"-> {'MATCH' if match else 'MISMATCH'}")
        for m in msgs:
            print(f"  {m}")
    print(f"cases_total={len(CASES)} prediction_match={n_match}/{len(CASES)}")
    print(f"should_fail_intercepted={n_intercepted}/{n_should}")
    print(f"blind_not_intercepted={n_blind_ok}/{n_blind} ids={','.join(blind_ids)}")
    print("note=verdict_PASS_means_matrix_predictions_match_actual_not_full_interception")
    verdict = n_match == len(CASES)
    print("verdict=" + ("PASS" if verdict else "FAIL"))
    return 0 if verdict else 1


if __name__ == "__main__":
    sys.exit(main())
