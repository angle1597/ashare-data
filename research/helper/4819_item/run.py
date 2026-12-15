#!/usr/bin/env python3
"""
HELPER_TODO 4819: 62纸面滑点台账演练（纯合成）
- 三例：正常入场滑点计算 / 封板顺延不入账 / 退出滑点
- 判定：单边滑点 > 0.15% 触发降级标记（仅演练）
- 真实纸面台账计数保持 0/30，合成例不入真实账
- 不测策略收益，formal_pass=0
"""
from dataclasses import dataclass

SLIPPAGE_DOWNGRADE_THRESHOLD = 0.0015  # 0.15% 单边
REAL_LEDGER_DONE = 0
REAL_LEDGER_TARGET = 30


@dataclass
class SyntheticCase:
    name: str
    side: str  # buy / sell / deferred
    reference_price: float | None
    paper_fill_price: float | None
    sealed_limit_up: bool = False


def slippage(case: SyntheticCase) -> float | None:
    """单边滑点（不利方向为正）。
    buy:  (fill - ref) / ref
    sell: (ref - fill) / ref
    封板顺延：无成交，返回 None，不入账。
    """
    if case.sealed_limit_up or case.paper_fill_price is None or case.reference_price is None:
        return None
    if case.side == "buy":
        return (case.paper_fill_price - case.reference_price) / case.reference_price
    if case.side == "sell":
        return (case.reference_price - case.paper_fill_price) / case.reference_price
    return None


def main() -> None:
    cases = [
        # 例1 正常入场：ref 10.00, fill 10.01 -> +0.10%，未超门
        SyntheticCase("case1_normal_entry", "buy", 10.00, 10.01, False),
        # 例2 封板顺延：入场日封板，无成交价，不入账、不计滑点、不计入0/30
        SyntheticCase("case2_sealed_deferred", "buy", 10.00, None, True),
        # 例3 退出：ref 10.00, fill 9.98 -> +0.20%，超0.15%门，触发降级标记（演练）
        SyntheticCase("case3_exit", "sell", 10.00, 9.98, False),
    ]

    print("HELPER 4819 synthetic slippage ledger drill")
    print(f"threshold_one_side={SLIPPAGE_DOWNGRADE_THRESHOLD:.4%} rule=>threshold triggers downgrade_mark (drill only)")
    print(f"real_ledger={REAL_LEDGER_DONE}/{REAL_LEDGER_TARGET} synthetic_cases_not_booked=1")

    booked_synthetic = 0
    downgrade_marks = 0
    for c in cases:
        s = slippage(c)
        if s is None:
            print(
                f"{c.name}: side={c.side} sealed={c.sealed_limit_up} "
                f"ref={c.reference_price} fill=None slippage=NA booked=0 deferred=1 downgrade_mark=0"
            )
            continue
        booked_synthetic += 1
        mark = 1 if s > SLIPPAGE_DOWNGRADE_THRESHOLD else 0
        downgrade_marks += mark
        print(
            f"{c.name}: side={c.side} sealed={c.sealed_limit_up} "
            f"ref={c.reference_price:.2f} fill={c.paper_fill_price:.2f} "
            f"slippage={s:.4%} booked_synthetic=1 downgrade_mark={mark}"
        )

    # 冻结口径自检
    assert booked_synthetic == 2, booked_synthetic
    assert downgrade_marks == 1, downgrade_marks
    assert REAL_LEDGER_DONE == 0 and REAL_LEDGER_TARGET == 30
    # 例1 0.10% 不触发，例3 0.20% 触发，例2 不入账
    assert abs(slippage(cases[0]) - 0.0010) < 1e-12
    assert slippage(cases[1]) is None
    assert abs(slippage(cases[2]) - 0.0020) < 1e-12

    print(f"summary: synthetic_cases=3 booked_synthetic={booked_synthetic} deferred=1 downgrade_marks={downgrade_marks}")
    print(f"real_ledger_after_drill={REAL_LEDGER_DONE}/{REAL_LEDGER_TARGET}")
    print("formal_pass=0 strategy_return_tested=0")


if __name__ == "__main__":
    main()
