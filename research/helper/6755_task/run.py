#!/usr/bin/env python3
"""HELPER 6755: 本地日线主文件完整性复核（只读，不改主文件，不推送）。
机制: 12-21判定分母依赖主文件未被改动; 与 manifest.md 2026-12-18 增量记录比对
大小/sha256/总行数, 并流式计数 12-18 行数与 (date,symbol) 重复数。
"""
import csv
import gzip
import hashlib
import os
import re
import sys

MAIN = os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
MANIFEST = os.path.expanduser("~/workspace/data-3y/manifest.md")

# 任务给定/manifest 2026-12-18 增量记录期望值
EXPECTED_SIZE = 88247206
EXPECTED_SHA256 = "7d4c768e3b040808f6fa9e8f7ea1f95221f19a52c98b712362ee4461f96a0b53"
EXPECTED_TOTAL_ROWS = 2329189
EXPECTED_1218_ROWS = 3190  # manifest: 新增行 3190, 2026-12-18 有行股票 3190 只
TARGET_DATE = "2026-12-18"


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def manifest_1218_record(path):
    """从 manifest.md 抽 2026-12-18 增量段的大小/sha256/追加后行数(抽不到记未核实)。"""
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError as e:
        return None, f"manifest 读取失败: {e}"
    idx = text.rfind("增量记录 2026-12-18")
    if idx < 0:
        return None, "manifest 无 2026-12-18 增量记录段"
    seg = text[idx:]
    size = re.search(r"追加后文件大小\s*([\d,]+)\s*字节", seg)
    sha = re.search(r"sha256\s*\n?\s*([0-9a-f]{64})", seg)
    rows = re.search(r"追加后\s*([\d,]+)\s*行", seg)
    rec = {
        "size": int(size.group(1).replace(",", "")) if size else None,
        "sha256": sha.group(1) if sha else None,
        "total_rows": int(rows.group(1).replace(",", "")) if rows else None,
    }
    return rec, None


def main():
    print("=== HELPER 6755 主文件完整性复核 ===")
    print(f"main_file={MAIN}")
    print(f"manifest={MANIFEST}")

    # 漏斗 1: 文件存在/大小/sha256
    if not os.path.exists(MAIN):
        print("funnel: file_exists=0")
        print("verdict=FAIL 主文件不存在")
        print("formal_pass=0")
        return 1
    size = os.path.getsize(MAIN)
    sha = sha256_of(MAIN)
    print(f"funnel: file_exists=1 size={size} expected_size={EXPECTED_SIZE} "
          f"size_match={int(size == EXPECTED_SIZE)}")
    print(f"funnel: sha256={sha}")
    print(f"funnel: expected_sha256={EXPECTED_SHA256} "
          f"sha256_match={int(sha == EXPECTED_SHA256)}")

    rec, err = manifest_1218_record(MANIFEST)
    if rec is None:
        print(f"manifest_1218_record=未核实 ({err})")
        manifest_match = 0
    else:
        print(f"manifest_1218_record: size={rec['size']} sha256={rec['sha256']} "
              f"total_rows={rec['total_rows']}")
        manifest_match = int(
            rec["size"] == EXPECTED_SIZE
            and rec["sha256"] == EXPECTED_SHA256
            and rec["total_rows"] == EXPECTED_TOTAL_ROWS)
        print(f"manifest_vs_task_expected_match={manifest_match}")

    # 漏斗 2: 流式计数(逐行 csv, 不全量载入)
    total = 0
    target_rows = 0
    seen = set()
    dup = 0
    min_date = None
    max_date = None
    header = None
    with gzip.open(MAIN, "rt", newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        # date=col0, symbol=col2 (以表头校验, 不符则报错退出)
        if not header or header[0] != "date" or len(header) < 3 or header[2] != "symbol":
            print(f"header_unexpected={header}")
            print("verdict=FAIL 表头与预期不符, 计数口径未核实")
            print("formal_pass=0")
            return 1
        for row in reader:
            if not row:
                continue
            total += 1
            d, sym = row[0], row[2]
            if d == TARGET_DATE:
                target_rows += 1
            key = (d, sym)
            if key in seen:
                dup += 1
            else:
                seen.add(key)
            if min_date is None or d < min_date:
                min_date = d
            if max_date is None or d > max_date:
                max_date = d
    print(f"header={','.join(header)}")
    print(f"funnel: total_rows={total} expected_total_rows={EXPECTED_TOTAL_ROWS} "
          f"total_match={int(total == EXPECTED_TOTAL_ROWS)}")
    print(f"funnel: rows_{TARGET_DATE}={target_rows} "
          f"expected_rows_{TARGET_DATE}={EXPECTED_1218_ROWS} "
          f"target_match={int(target_rows == EXPECTED_1218_ROWS)}")
    print(f"funnel: unique_date_symbol={len(seen)} duplicate_date_symbol={dup}")
    print(f"funnel: date_range={min_date}..{max_date}")

    ok = (size == EXPECTED_SIZE and sha == EXPECTED_SHA256
          and total == EXPECTED_TOTAL_ROWS
          and target_rows == EXPECTED_1218_ROWS and dup == 0
          and manifest_match == 1)
    print(f"integrity_ok={int(ok)}")
    if ok:
        print("verdict=PASS 主文件与 manifest 2026-12-18 增量记录一致, 未被改动迹象; "
              "12-21判定分母可按此文件计")
    else:
        print("verdict=FAIL 与 manifest 记录不一致, 12-21判定分母须先排查差异, 不得直接用")
    # 本项为完整性复核, 非策略过线判定; 按任务要求恒 formal_pass=0
    print("formal_pass=0")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
