#!/usr/bin/env python3
"""822 自测：自造21列正例 + 20列反例（+3个附加反例）跑 check_first_row.py。
用法: python3 run.py   （在本站目录下；临时csv写 /tmp，不落盘污染）"""
import csv
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from check_first_row import EXPECTED  # noqa: E402

CONV = ["CONVENTION_FROZEN_NOT_DATA"] + [""] * 19 + ["CONVENTION_FROZEN_2026-12-12_before_first_record_2026-12-14"]
ROW = ["2026-12-14", "2026-12-11", "1", "1", "1", "4000.0", "3950.0",
       "4010.0", "3955.0", "", "", "", "", "", "", "1.0", "1.0", "1.0",
       "1.0", "selftest_synthetic", "synthetic_no_candidate_day"]
assert len(CONV) == 21 and len(ROW) == 21


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)


def run_case(name, rows, expect_ok):
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as tf:
        path = tf.name
    try:
        write_csv(path, rows)
        p = subprocess.run([sys.executable, os.path.join(HERE, "check_first_row.py"), path],
                           capture_output=True, text=True)
        ok = (p.returncode == 0) == expect_ok
        print(f"case {name}: expect={'PASS' if expect_ok else 'FAIL'} "
              f"got_exit={p.returncode} -> {'PASS' if ok else 'FAIL'}")
        for line in p.stdout.strip().splitlines():
            print(f"  {line}")
        return ok
    finally:
        os.unlink(path)


def main():
    print("item=822_cold_first_readback cols=21 formal_nav_1pct_index=16")
    print("header=" + ",".join(EXPECTED))
    results = []
    # 正例：21列 + CONVENTION + 首数据行
    results.append(run_case("pos_21col", [EXPECTED, CONV, ROW], True))
    # 反例：20列（删 formal_nav_1pct 列，模拟误用792模板）
    drop = EXPECTED.index("formal_nav_1pct")
    rows20 = [[c for i, c in enumerate(r) if i != drop] for r in (EXPECTED, CONV, ROW)]
    results.append(run_case("neg_20col", rows20, False))
    # 附加反例：列序错位 / 缺CONVENTION / formal_nav_1pct非浮点
    swapped = EXPECTED[:]; swapped[15], swapped[16] = swapped[16], swapped[15]
    results.append(run_case("neg_swapped_nav_cols", [swapped, CONV, ROW], False))
    results.append(run_case("neg_no_convention", [EXPECTED, ROW], False))
    bad = ROW[:]; bad[16] = "NA"
    results.append(run_case("neg_formal_nav_1pct_not_float", [EXPECTED, CONV, bad], False))
    print(f"selftest_pass={sum(results)}/{len(results)}")
    print("verdict=" + ("PASS" if all(results) else "FAIL"))
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
