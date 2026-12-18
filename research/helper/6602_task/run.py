#!/usr/bin/env python3
"""6602 评分榜12-21首采判定合并时序合成校验（副本只打印不采集）

规则引用（不编新数）：
- 6552冻结：09:00首采 / 10:30,13:30重试上限2次 / 15:00判定；403停不重试；过点回填REJECT
- 6597：在册/缺版两情形落积累账本行与silent-review复核行一致
- 评分榜<60主板只排除、不可跨日沿用，12-17缺版不补
本脚本只做合成时序一致性校验，不采集、不联网、不交易。
"""
from dataclasses import dataclass

# 冻结时点（分钟表示，便于比较）
T_FIRST = 9 * 60        # 09:00
T_RETRY1 = 10 * 60 + 30 # 10:30
T_RETRY2 = 13 * 60 + 30 # 13:30
T_DECIDE = 15 * 60      # 15:00
MAX_RETRIES = 2

def hm(m):
    return f"{m//60:02d}:{m%60:02d}"

@dataclass
class Event:
    t: int          # 时点（分钟）
    kind: str       # attempt / ledger / review
    outcome: str    # success / fail / 403 / present / missing

def validate(events):
    """返回 (verdict, ledger_row, review_row, reason)
    verdict: PASS(时序合法落账) / REJECT(时序/规则违规)
    ledger_row: 在册 / 缺版 / None
    """
    attempts = [e for e in events if e.kind == "attempt"]
    ledgers = [e for e in events if e.kind == "ledger"]
    reviews = [e for e in events if e.kind == "review"]

    # 0) 过点回填优先判定：15:00后成功一律REJECT（先于重试计数，避免掩盖原因）
    _succ = next((e for e in attempts if e.outcome == "success"), None)
    if _succ is not None and _succ.t >= T_DECIDE:
        return ("REJECT", None, None, f"过点回填{hm(_succ.t)}>=15:00")

    # 1) 重试次数：首采之外最多2次重试 => attempts 总数 <=3，且重试时点只能在10:30/13:30
    retries = attempts[1:] if attempts else []
    if len(retries) > MAX_RETRIES:
        return ("REJECT", None, None, f"重试超{MAX_RETRIES}次({len(retries)}次)")
    for e in retries:
        if e.t not in (T_RETRY1, T_RETRY2):
            return ("REJECT", None, None, f"重试时点非法{hm(e.t)}")
    if attempts and attempts[0].t != T_FIRST:
        return ("REJECT", None, None, f"首采时点非法{hm(attempts[0].t)}")

    # 2) 403停不重试：出现403后不得再有attempt
    for i, e in enumerate(attempts):
        if e.outcome == "403" and i != len(attempts) - 1:
            return ("REJECT", None, None, "403后仍重试")

    # 3) 成功时点：须在判定(15:00)前；15:00后成功=过点回填REJECT
    success = next((e for e in attempts if e.outcome == "success"), None)
    if success is not None and success.t >= T_DECIDE:
        return ("REJECT", None, None, f"过点回填{hm(success.t)}>=15:00")
    # 成功后不应再重试
    if success is not None:
        idx = attempts.index(success)
        if idx != len(attempts) - 1:
            return ("REJECT", None, None, "成功后仍重试")

    # 4) 账本行：恰一行；判定前(15:00前)落缺版行=时序倒置REJECT；
    #    在册行须有判定前成功支撑；缺版行须在15:00判定落且无成功
    if len(ledgers) != 1:
        return ("REJECT", None, None, f"账本行数={len(ledgers)}!=1")
    led = ledgers[0]
    if led.outcome == "missing" and led.t < T_DECIDE:
        return ("REJECT", None, None, f"判定前落缺版行{hm(led.t)}<15:00时序倒置")
    if led.outcome == "present":
        if success is None:
            return ("REJECT", None, None, "在册行无成功采集支撑")
        if led.t < success.t:
            return ("REJECT", None, None, "在册行早于成功时点")
    if led.outcome == "missing":
        if success is not None:
            return ("REJECT", None, None, "已有成功却落缺版行")
        if led.t != T_DECIDE:
            return ("REJECT", None, None, f"缺版判定须15:00落行,实际{hm(led.t)}")

    # 5) silent-review复核行与账本行一致（6597）
    if len(reviews) != 1:
        return ("REJECT", None, None, f"复核行数={len(reviews)}!=1")
    rev = reviews[0]
    if rev.outcome != led.outcome:
        return ("REJECT", None, None, f"复核行{rev.outcome}!=账本行{led.outcome}")
    if rev.t < led.t:
        return ("REJECT", None, None, "复核行早于账本行")

    return ("PASS", led.outcome, rev.outcome, "时序一致")

def A(t, o): return Event(t, "attempt", o)
def L(t, o): return Event(t, "ledger", o)
def R(t, o): return Event(t, "review", o)

# 至少7场景（本脚本8场景）：(名称, 事件, 期望verdict, 期望账本行)
SCENARIOS = [
    ("首采成功->在册行",
     [A(T_FIRST, "success"), L(T_FIRST, "present"), R(T_DECIDE, "present")],
     "PASS", "present"),
    ("10:30重试成功->在册行",
     [A(T_FIRST, "fail"), A(T_RETRY1, "success"), L(T_RETRY1, "present"), R(T_DECIDE, "present")],
     "PASS", "present"),
    ("13:30重试成功->在册行",
     [A(T_FIRST, "fail"), A(T_RETRY1, "fail"), A(T_RETRY2, "success"), L(T_RETRY2, "present"), R(T_DECIDE, "present")],
     "PASS", "present"),
    ("全失败->15:00缺版行",
     [A(T_FIRST, "fail"), A(T_RETRY1, "fail"), A(T_RETRY2, "fail"), L(T_DECIDE, "missing"), R(T_DECIDE, "missing")],
     "PASS", "missing"),
    ("403->停且缺版判定",
     [A(T_FIRST, "403"), L(T_DECIDE, "missing"), R(T_DECIDE, "missing")],
     "PASS", "missing"),
    ("15:00后成功回填拒绝",
     [A(T_FIRST, "fail"), A(T_RETRY1, "fail"), A(T_RETRY2, "fail"),
      A(15 * 60 + 30, "success"), L(15 * 60 + 30, "present"), R(15 * 60 + 30, "present")],
     "REJECT", None),
    ("判定前落缺版行拒绝(时序倒置)",
     [A(T_FIRST, "fail"), L(T_RETRY1, "missing"), R(T_DECIDE, "missing")],
     "REJECT", None),
    ("重试超2次拒绝",
     [A(T_FIRST, "fail"), A(T_RETRY1, "fail"), A(T_RETRY2, "fail"),
      A(T_RETRY2, "fail"), L(T_DECIDE, "missing"), R(T_DECIDE, "missing")],
     "REJECT", None),
]

def main():
    print("6602 评分榜12-21首采判定合并时序合成校验")
    print("冻结: 09:00首采/10:30,13:30重试上限2次/15:00判定; 403停不重试; 过点回填REJECT")
    print("账本: 在册/缺版行须与silent-review复核行一致; <60主板只排除不可跨日沿用; 12-17缺版不补")
    print("副本只打印不采集")
    print("-" * 72)
    passed = 0
    for i, (name, events, exp_verdict, exp_row) in enumerate(SCENARIOS, 1):
        verdict, row, rev, reason = validate(events)
        ok = (verdict == exp_verdict) and (row == exp_row)
        # PASS场景额外断言账本行==复核行
        if verdict == "PASS":
            assert row == rev, f"场景{i} 账本/复核不一致"
        assert ok, f"场景{i} {name}: 期望{exp_verdict}/{exp_row} 实际{verdict}/{row} ({reason})"
        passed += 1
        print(f"[{i}] {name}: {verdict} ledger={row} review={rev} ({reason}) 期望={exp_verdict} OK")
    print("-" * 72)
    print(f"汇总: {passed}/{len(SCENARIOS)} 场景断言全过")
    assert passed == len(SCENARIOS)
    print("PASS")

if __name__ == "__main__":
    main()
