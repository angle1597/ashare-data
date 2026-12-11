#!/usr/bin/env python3
"""第471项:124预演清单完整性校验。只校验清单结构,不执行124、不跑记录器、不下单、不改规则。"""
import csv, collections, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
FIELDS = ["id","chain","recorder","step","expected","evidence_file","pass_criteria","fail_action","result"]
MIN_CHAIN = {"准备":6,"候选生成":8,"竞价快照":8,"到期回填":6,"串联冒烟":2,"汇总":3}
ALLOWED_RESULT = {"未核实","12-14待验"}  # 预置阶段禁止出现通过/失败,防未跑先报

def main() -> int:
    rows = list(csv.DictReader((HERE/"checklist.csv").open(encoding="utf-8", newline="")))
    md = (HERE/"checklist.md").read_text(encoding="utf-8")
    problems = []
    print(f"total_items: {len(rows)}")
    by_chain = collections.Counter(r["chain"] for r in rows)
    for c in sorted(by_chain): print(f"  {c}: {by_chain[c]}")
    print("by_result:", dict(collections.Counter(r["result"] for r in rows)))
    ids = [r["id"] for r in rows]
    if len(ids) != len(set(ids)): problems.append("duplicate ids")
    for r in rows:
        for f in FIELDS:
            if not (r.get(f) or "").strip(): problems.append(f"{r.get('id','?')}: empty {f}")
        if r["result"] not in ALLOWED_RESULT: problems.append(f"{r['id']}: preset result not allowed: {r['result']}")
        if "不改" not in r["fail_action"] and r["id"] not in ("P03","P04","P06","B06","C01","C06","D03","D05"):
            problems.append(f"{r['id']}: fail_action lacks 不改规则约束")
    for c, n in MIN_CHAIN.items():
        ok = by_chain.get(c, 0) >= n
        print(f"chain_min {c}: {by_chain.get(c,0)}>={n} [{'OK' if ok else 'MISSING'}]")
        if not ok: problems.append(f"chain {c} below min {n}")
    # 三链路每项必须有证据文件与判据(已查非空);真实竞价两项必须标12-14待验
    real = [r["id"] for r in rows if r["result"] == "12-14待验"]
    print(f"real_auction_pending_1214: {real}")
    if real != ["B07","B08"]: problems.append(f"12-14待验应为B07/B08,实际{real}")
    ticks = md.count("- [ ]")
    print(f"checklist_md_tickboxes: {ticks}")
    if ticks != len(rows): problems.append(f"md tickboxes {ticks} != csv rows {len(rows)}")
    for i in ids:
        if f"**{i}**" not in md: problems.append(f"{i} missing in checklist.md")
    if problems:
        print("completeness_check: FAIL"); [print(f"  - {p}") for p in problems]; return 1
    print("completeness_check: PASS (structure only; 124 not executed, chains unverified)")
    return 0

if __name__ == "__main__":
    sys.exit(main())
