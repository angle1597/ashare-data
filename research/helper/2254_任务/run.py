"""2254: 2249时戳来源三级可信度与签字采信矩阵（只判据，不改代码）。

三级可信度：
  L1 机器权威源 system / exchange
  L2 可核签字源 signed_log
  L3 未核实自述 manual_claim
采信规则：L1/L2 且时刻 <= 08:30:00 才采信；L1/L2 逾期不采信；
L3 任何时刻（含截止前）来源未核实，一律不采信、维持未落地。
真实证据未核实时按缺位 fail-closed，不以本矩阵替代真实核验。
"""
from itertools import product

DEADLINE = "08:30:00"
GRADE = {
    "system": "L1",
    "exchange": "L1",
    "signed_log": "L2",
    "manual_claim": "L3",
}
TRUSTED = {"system", "exchange", "signed_log"}  # L1+L2
TIMES = ["08:29:59", "08:30:00", "08:30:01"]  # 截止前 / 恰截止 / 逾期1秒


def judge(ts, src):
    if src not in TRUSTED:
        return "REJECT_SOURCE_UNVERIFIED_KEEP_NOT_LANDED"
    return "ACCEPT_IN_TIME" if ts <= DEADLINE else "REJECT_LATE_KEEP_NOT_LANDED"


def expected(ts, src):
    # 独立写出期望表，与 judge 实现互校，避免同义反复
    if src == "manual_claim":
        return "REJECT_SOURCE_UNVERIFIED_KEEP_NOT_LANDED"
    if ts in ("08:29:59", "08:30:00"):
        return "ACCEPT_IN_TIME"
    return "REJECT_LATE_KEEP_NOT_LANDED"


rows = []
for src, ts in product(GRADE, TIMES):
    verdict = judge(ts, src)
    rows.append((src, GRADE[src], ts, verdict))
    print(src, GRADE[src], ts, verdict)

checks = [verdict == expected(ts, src) for src, _g, ts, verdict in rows]
# 聚合计数：4来源 x 3时刻 = 12格；采信=3可信源x2时内格=6；
# 逾期拒=3可信源x1逾期格=3；来源拒=manual_claim全部3格=3
checks.append(len(rows) == 12)
checks.append(sum(v == "ACCEPT_IN_TIME" for *_x, v in rows) == 6)
checks.append(sum(v == "REJECT_LATE_KEEP_NOT_LANDED" for *_x, v in rows) == 3)
checks.append(
    sum(v == "REJECT_SOURCE_UNVERIFIED_KEEP_NOT_LANDED" for *_x, v in rows) == 3
)
# 关键格单列：manual_claim 截止前也不采信（早到不治来源未核实）
checks.append(judge("08:29:59", "manual_claim").startswith("REJECT_SOURCE"))
# 关键格单列：恰截止秒可信源采信、逾期1秒可信源不采信
checks.append(judge("08:30:00", "signed_log") == "ACCEPT_IN_TIME")
checks.append(judge("08:30:01", "system").startswith("REJECT_LATE"))
# 未知/缺失来源同样 fail-closed
checks.append(judge("08:30:00", "unknown").startswith("REJECT_SOURCE"))
checks.append(judge("08:30:00", "").startswith("REJECT_SOURCE"))

print("checks", sum(checks), "/", len(checks))
assert all(checks)
print(
    "conclusion: system/exchange(L1)/signed_log(L2)在≤08:30:00采信、"
    ">08:30:00逾期不采信，manual_claim(L3)任何时刻来源未核实不采信维持未落地；"
    "真实证据未核实按缺位fail-closed。"
)
