#!/usr/bin/env python3
"""
2280: 2275冻结名单身份核验判据（合成判据用例）
真实名单身份未核实；本脚本不含真实名单、不含真实姓名/标识，只判据不下单。
判据:
  - 身份须以唯一标识核验，非仅姓名（name_only 核验无效）。
  - 同名异人（同名出现、无法仅凭名单区分）/ 未核实 / 标识缺失 = 维持 NO_GO+STOP。
  - 三方均核验（唯一标识核验通过）且互异（唯一标识互异、姓名无同名冲突）才生效。
  - 任一条件不满足，一律 NO_GO+STOP，不降级、不放行、不下单。
正式过线: 0（本项为身份判据，非策略回测，无过线概念）。
"""
from dataclasses import dataclass


@dataclass
class Party:
    label: str          # 合成角色标签，非真实姓名
    name: str           # 合成姓名占位
    unique_id: str      # 合成唯一标识占位，可为空表示缺失
    id_verified: bool   # 是否已以唯一标识核验
    method: str         # "unique_id" / "name_only" / "none"


def evaluate(parties):
    """返回 (verdict, reasons)。verdict 仅 EFFECTIVE 或 NO_GO+STOP。"""
    reasons = []
    if len(parties) != 3:
        reasons.append(f"party_count={len(parties)}!=3")
    names = [p.name for p in parties]
    if len(set(names)) != len(names):
        reasons.append("same_name_conflict(同名异人未消歧)")
    ids = [p.unique_id for p in parties]
    if any(not i for i in ids):
        reasons.append("unique_id_missing(标识缺失)")
    present_ids = [i for i in ids if i]
    if len(set(present_ids)) != len(present_ids):
        reasons.append("unique_id_duplicate(三方非互异)")
    for p in parties:
        if not p.id_verified:
            reasons.append(f"{p.label}:unverified(未核实)")
        if p.method != "unique_id":
            reasons.append(f"{p.label}:method={p.method}(非唯一标识核验,仅姓名不足)")
    if reasons:
        return "NO_GO+STOP", reasons
    return "EFFECTIVE", ["三方均唯一标识核验且互异"]


def P(label, name, uid, verified=True, method="unique_id"):
    return Party(label, name, uid, verified, method)


# 合成用例（全部合成占位，真实名单身份未核实）
CASES = [
    ("case1_三方均核验互异",
     [P("A", "合成甲", "SYN-ID-001"), P("B", "合成乙", "SYN-ID-002"), P("C", "合成丙", "SYN-ID-003")],
     "EFFECTIVE"),
    ("case2_一方未核实",
     [P("A", "合成甲", "SYN-ID-001"), P("B", "合成乙", "SYN-ID-002", verified=False), P("C", "合成丙", "SYN-ID-003")],
     "NO_GO+STOP"),
    ("case3_同名异人",
     [P("A", "合成同名", "SYN-ID-001"), P("B", "合成同名", "SYN-ID-002"), P("C", "合成丙", "SYN-ID-003")],
     "NO_GO+STOP"),
    ("case4_标识缺失",
     [P("A", "合成甲", "SYN-ID-001"), P("B", "合成乙", ""), P("C", "合成丙", "SYN-ID-003")],
     "NO_GO+STOP"),
    ("case5_仅姓名核验",
     [P("A", "合成甲", "SYN-ID-001", method="name_only"), P("B", "合成乙", "SYN-ID-002"), P("C", "合成丙", "SYN-ID-003")],
     "NO_GO+STOP"),
    ("case6_唯一标识重复非互异",
     [P("A", "合成甲", "SYN-ID-001"), P("B", "合成乙", "SYN-ID-001"), P("C", "合成丙", "SYN-ID-003")],
     "NO_GO+STOP"),
    ("case7_缺一方",
     [P("A", "合成甲", "SYN-ID-001"), P("B", "合成乙", "SYN-ID-002")],
     "NO_GO+STOP"),
    ("case8_真实名单身份未核实(合成占位表示未核实状态)",
     [P("A", "未核实占位A", "", verified=False, method="none"),
      P("B", "未核实占位B", "", verified=False, method="none"),
      P("C", "未核实占位C", "", verified=False, method="none")],
     "NO_GO+STOP"),
]


def main():
    print("2280 2275冻结名单身份核验判据")
    print("数据性质: 合成判据用例; 真实名单身份未核实; 只判据不下单")
    passed = 0
    for name, parties, expected in CASES:
        verdict, reasons = evaluate(parties)
        ok = verdict == expected
        passed += ok
        print(f"{name}: verdict={verdict} expected={expected} check={'PASS' if ok else 'FAIL'} reasons={';'.join(reasons)}")
    print(f"checks: {passed}/{len(CASES)} PASS")
    print("真实名单当前处置: 身份未核实 -> 维持 NO_GO+STOP")
    print("正式过线: 0")
    assert passed == len(CASES), "判据用例未全过"


if __name__ == "__main__":
    main()
