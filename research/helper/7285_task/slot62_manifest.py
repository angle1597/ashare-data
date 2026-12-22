#!/usr/bin/env python3
"""62 八槽选腿机器可读清单（7285）。

冻结口径（2026-12-22 晚，62-slot-freeze-2026-12-22.md）此前只有散文：
账本 33 候选全记正式腿、无 slot 标记，settle 会把非入选候选一并闭合，
判生死时若按账本行数计数会把 33 候选冒充 30 闭合槽。本脚本按冻结算法
sha256("62|seed0|<signal_date>|<code>") 摘要升序、每信号日取前 8，
从账本确定性重算入选槽，输出清单并只按入选槽计闭合数。
只读账本，不改账；与冻结文件已公布的 12-21/12-22 入选名单不一致时退出码 2。
"""
import argparse, csv, hashlib, json, sys
from collections import defaultdict

FREEZE = {
    "2026-12-21": ["002295", "603092", "603655", "603810",
                   "001234", "001336", "605069", "002869"],
    "2026-12-22": ["001234", "603937", "001336", "603089",
                   "001368", "002295", "603376", "603615"],
}
SLOTS_PER_DAY = 8


def digest(signal_date, code):
    return hashlib.sha256(f"62|seed0|{signal_date}|{code}".encode()).hexdigest()


def build(rows):
    by_day = defaultdict(list)
    for r in rows:
        if r.get("line") == "62":
            by_day[r["signal_date"]].append(r)
    manifest = []
    for day in sorted(by_day):
        ranked = sorted(by_day[day], key=lambda r: digest(day, r["code"]))
        for i, r in enumerate(ranked, 1):
            manifest.append({
                "leg_id": r["leg_id"], "signal_date": day, "code": r["code"],
                "rank": i, "slot_selected": 1 if i <= SLOTS_PER_DAY else 0,
                "status": r.get("status", ""), "digest": digest(day, r["code"]),
            })
    return manifest


def summarize(manifest):
    sel = [m for m in manifest if m["slot_selected"]]
    closed = [m for m in sel if m["status"] == "closed"]
    return {
        "candidates": len(manifest),
        "slots": len(sel),
        "distinct_slot_codes": len({m["code"] for m in sel}),
        "signal_days": len({m["signal_date"] for m in manifest}),
        "closed_slots": len(closed),
        "closed_nonslot_not_counted": sum(
            1 for m in manifest if not m["slot_selected"] and m["status"] == "closed"),
        "judge_at_closed_slots": 30,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--out", help="manifest csv 输出路径（不写则只打印汇总）")
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.ledger, newline="")))
    manifest = build(rows)
    # 冻结名单对账：账本含该信号日时，入选集合必须与冻结文件一致
    for day, expected in FREEZE.items():
        got = [m["code"] for m in manifest
               if m["signal_date"] == day and m["slot_selected"]]
        if got and sorted(got) != sorted(expected):
            print(f"FREEZE_MISMATCH {day} got={sorted(got)} expected={sorted(expected)}")
            return 2
    if a.out:
        with open(a.out, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(manifest[0]) if manifest else
                               ["leg_id", "signal_date", "code", "rank",
                                "slot_selected", "status", "digest"])
            w.writeheader()
            w.writerows(manifest)
    print(json.dumps(summarize(manifest), ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
