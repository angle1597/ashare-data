#!/usr/bin/env python3
"""2185 filled_verified 首日可记前置清单干跑。

2179 三前置（缺任一 => filled_verified=None，落 NO_GO_REFUSE_DENOM，不填 0）：
  P1 逐行分类：每条 filled 行终类明示 filled_verified / filled_downgraded，
     且分类完整性明示（空集亦须明示，缺明示 != 空集明示 0）。
  P2 main_counted 明示：verified 行 main_counted 明示布尔，
     denom = count(filled_verified 且 main_counted=True)；
     明示完整性须在场（全降级/空集亦须明示）。
  P3 对账 PASS 且 issued >= attempts >= denom >= 0。
齐备才可记 denom（含明示 0：全降级 / verified 全非 main / 空集）。
纯逻辑干跑：无行情、无回测、不下单。正式过线 0。
"""
from itertools import product

NO_GO = "NO_GO_REFUSE_DENOM"
CLASSES = {"filled_verified", "filled_downgraded"}


def evaluate(rec):
    """返回 (filled_verified, landing, missing_tuple)。missing 为缺失落点集合。"""
    rows = rec["rows"]
    missing = []

    # P1: 明示在场 + 每行终类合法明示
    p1 = bool(rec["classification_explicit"]) and all(
        r.get("terminal_class") in CLASSES for r in rows
    )
    if not p1:
        missing.append("P1_classification")

    # P2: 明示在场 + 每条 verified 行 main_counted 为布尔（注意 bool 是 int 子类，用 type 精确判）
    verified = [r for r in rows if r.get("terminal_class") == "filled_verified"]
    p2 = bool(rec["main_counted_explicit"]) and all(
        type(r.get("main_counted")) is bool for r in verified
    )
    if not p2:
        missing.append("P2_main_counted")

    denom = None
    if p1 and p2:
        denom = sum(1 for r in verified if r["main_counted"] is True)

    # P3: 对账 PASS 明示 + issued>=attempts>=denom>=0（denom 未知时至少 issued>=attempts>=0）
    issued, attempts = rec["issued"], rec["attempts"]
    p3 = bool(rec["reconciliation_pass"]) and issued >= attempts >= 0
    if p3 and denom is not None:
        p3 = attempts >= denom >= 0
    if not p3:
        missing.append("P3_reconciliation")

    if missing:
        return None, NO_GO, tuple(missing)
    return denom, "RECORDABLE", ()


def make_rows(scenario, p1, p2):
    """按场景构造 filled 行集；p1/p2 缺失时把对应字段置 None 模拟未明示。"""
    base = {
        # 混合：2 verified-main + 1 verified-非main + 1 downgraded => denom=2
        "mixed": [
            ("filled_verified", True), ("filled_verified", True),
            ("filled_verified", False), ("filled_downgraded", None),
        ],
        # 全降级 => 明示 0
        "all_downgraded": [("filled_downgraded", None)] * 2,
        # verified 全非 main => 明示 0
        "verified_none_main": [("filled_verified", False)],
        # 空集 => 明示 0
        "empty": [],
    }[scenario]
    rows = []
    for cls, mc in base:
        rows.append({
            "terminal_class": cls if p1 else None,
            "main_counted": mc if p2 else None,
        })
    return rows


SCENARIOS = {  # scenario: (issued, attempts, 期望 denom 齐备时)
    "mixed": (5, 4, 2),
    "all_downgraded": (3, 2, 0),
    "verified_none_main": (2, 1, 0),
    "empty": (0, 0, 0),
}
P_NAMES = ("P1_classification", "P2_main_counted", "P3_reconciliation")

checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())

print("== 8 combos x 4 scenarios ==")
n_cases = n_recordable = n_none = 0
all_ok = True
for p1, p2, p3 in product([True, False], repeat=3):
    for scen, (issued, attempts, want) in SCENARIOS.items():
        rec = {
            "rows": make_rows(scen, p1, p2),
            "classification_explicit": p1,
            "main_counted_explicit": p2,
            "reconciliation_pass": p3,
            "issued": issued, "attempts": attempts,
        }
        val, landing, missing = evaluate(rec)
        want_missing = tuple(n for n, p in zip(P_NAMES, (p1, p2, p3)) if not p)
        n_cases += 1
        if p1 and p2 and p3:
            ok = (val == want and type(val) is int and landing == "RECORDABLE"
                  and missing == ())
            n_recordable += 1
        else:
            # 缺任一：恒 None（is None，非 0）、落点唯一=NO_GO、缺失 pinpoint 精确等于缺失集
            ok = (val is None and val != 0 and landing == NO_GO
                  and missing == want_missing)
            n_none += 1
        all_ok &= ok
        print(f"P1={int(p1)} P2={int(p2)} P3={int(p3)} {scen:18s} "
              f"-> filled_verified={val!r} landing={landing} missing={list(missing)} "
              f"{'ok' if ok else 'MISMATCH want=' + str(want) + '/' + str(want_missing)}")

check("cases_32", n_cases == 32, f"cases={n_cases}")
check("recordable_only_all_present", n_recordable == 4, f"recordable={n_recordable}/32 (仅111组合x4场景)")
check("missing_any_always_none", n_none == 28, f"none={n_none}/32")
check("all_combo_expectations", all_ok)

print("\n== 明示0 vs 缺失None 区分 ==")
# 齐备的 0 是 int 0 可记；缺任一的 None 不等于 0、不被填 0
zero_vals = []
for scen in ("all_downgraded", "verified_none_main", "empty"):
    issued, attempts, want = SCENARIOS[scen]
    v, landing, _ = evaluate({
        "rows": make_rows(scen, True, True), "classification_explicit": True,
        "main_counted_explicit": True, "reconciliation_pass": True,
        "issued": issued, "attempts": attempts})
    zero_vals.append(v)
    print(f"{scen}: filled_verified={v!r} type={type(v).__name__} landing={landing}")
check("explicit_zero_recordable", zero_vals == [0, 0, 0]
      and all(type(v) is int for v in zero_vals))

print("\n== 对账不等式单独击穿（PASS 明示在场亦不可记） ==")
base = {"rows": make_rows("mixed", True, True), "classification_explicit": True,
        "main_counted_explicit": True, "reconciliation_pass": True}
for label, issued, attempts in [("issued<attempts", 3, 4), ("attempts<denom(2)", 5, 1),
                                ("attempts<0", 0, -1)]:
    v, landing, missing = evaluate({**base, "issued": issued, "attempts": attempts})
    print(f"{label}: issued={issued} attempts={attempts} -> {v!r} {landing} missing={list(missing)}")
    check(f"inequality_break_{label}", v is None and landing == NO_GO
          and missing == ("P3_reconciliation",))

print("\n== 明示在场但数据不一致（伪明示） ==")
fake_cases = [
    ("P1明示但一行终类缺失", {
        "rows": [{"terminal_class": "filled_verified", "main_counted": True},
                 {"terminal_class": None, "main_counted": None}],
        "classification_explicit": True, "main_counted_explicit": True,
        "reconciliation_pass": True, "issued": 3, "attempts": 2}, "P1_classification"),
    ("P1明示但终类非法值", {
        "rows": [{"terminal_class": "filled_unknown", "main_counted": None}],
        "classification_explicit": True, "main_counted_explicit": True,
        "reconciliation_pass": True, "issued": 1, "attempts": 1}, "P1_classification"),
    ("P2明示但verified行main_counted缺失", {
        "rows": [{"terminal_class": "filled_verified", "main_counted": None}],
        "classification_explicit": True, "main_counted_explicit": True,
        "reconciliation_pass": True, "issued": 1, "attempts": 1}, "P2_main_counted"),
    ("P2明示但main_counted非布尔(1)", {
        "rows": [{"terminal_class": "filled_verified", "main_counted": 1}],
        "classification_explicit": True, "main_counted_explicit": True,
        "reconciliation_pass": True, "issued": 1, "attempts": 1}, "P2_main_counted"),
]
for label, rec, want_missing in fake_cases:
    v, landing, missing = evaluate(rec)
    print(f"{label}: -> {v!r} {landing} missing={list(missing)}")
    check(f"fake_explicit_{label}", v is None and landing == NO_GO
          and want_missing in missing)

print("\n== 落点唯一性 ==")
# 任一缺失组合 landing 恒为同一 NO_GO_REFUSE_DENOM，无第二落点；缺失 pinpoint 与缺失集一一对应（上表逐例已验）
landings = set()
for p1, p2, p3 in product([True, False], repeat=3):
    if p1 and p2 and p3:
        continue
    _, landing, _ = evaluate({
        "rows": make_rows("mixed", p1, p2), "classification_explicit": p1,
        "main_counted_explicit": p2, "reconciliation_pass": p3,
        "issued": 5, "attempts": 4})
    landings.add(landing)
print(f"missing-combo landings={sorted(landings)}")
check("landing_unique_no_go", landings == {NO_GO})

passed = sum(1 for _, ok, _ in checks if ok)
print(f"\nchecks: {passed}/{len(checks)} PASS")
print("结论: 三前置齐备才可记（含明示0），缺任一恒None不填0、落点唯一NO_GO_REFUSE_DENOM；正式过线0。")
assert passed == len(checks), "有 check 失败"
