#!/usr/bin/env python3
"""4077 62纸面单票金额口径冻结建议（只规格不下单，干跑校验）。

输入数字全部来自 4073 报告/output.txt（PAT get-file 拉取核对，2026-12-15）：
  小档单票上限 2.17 万元（保守取 2 万元），8 槽总资金 17.36 万元；
  k=0.10 往返冲击中位：1万 0.3394%、2万 0.4800%、5万 0.7590%（k 未核实）。
本脚本只做金额规格的算术合并与干跑断言，不下单、不改选股、不调参。
"""
import math
import statistics

# --- 4073 已核数字（万元 / %）---
CAP_WAN = 2.17            # 小档单票上限（k=0.10 冲击判据绑定）
CAP_CONSERVATIVE_WAN = 2.00
SLOTS8_TOTAL_WAN = 17.36
RT_IMPACT_MED_PCT = {0.5: 0.2400, 1.0: 0.3394, 2.0: 0.4800, 5.0: 0.7590, 20.0: 1.5180}

# --- 现行纸面口径 ---
ACCOUNT_YUAN = 10_000     # 1 万纸面账户
SLOTS = 8                 # 8 槽（62 爆发日变体冻结规格）
LOT = 100                 # A 股一手 100 股

CAP_YUAN = CAP_CONSERVATIVE_WAN * 10_000          # 保守单票硬上限 20000 元
PER_SLOT_YUAN = ACCOUNT_YUAN / SLOTS              # 1250 元/槽


def per_slot(account_yuan: float) -> float:
    """冻结公式：每槽 = min(账户/8, 保守上限2万)；槽数恒为 8，超额资金闲置。"""
    return min(account_yuan / SLOTS, CAP_YUAN)


def modeled_rt_impact_pct(amount_yuan: float) -> float:
    """4073 冲击模型 sqrt 缩放：以 1 万档 0.3394% 为锚（k=0.10，未核实）。"""
    return RT_IMPACT_MED_PCT[1.0] * math.sqrt(amount_yuan / 10_000)


def lots_for(price: float, budget: float = PER_SLOT_YUAN) -> int:
    """整手影子账：可买手数 = floor(预算/(100*价))，不足一手为 0。"""
    return int(budget // (LOT * price))


def slippage_verdict(one_sided_pct: list, n_buy: int, n_sell: int) -> str:
    """预注册滑点判据：有效腿>=30 且买卖各>=10 才判定；中位单边>0.15% 降级。"""
    if len(one_sided_pct) < 30 or n_buy < 10 or n_sell < 10:
        return "RECORD_ONLY"
    return "DOWNGRADE" if statistics.median(one_sided_pct) > 0.15 else "PASS_SCALE_1WAN"


def main() -> None:
    print("SRC 4073 cap_wan=2.17 cap_conservative_wan=2.00 slots8_total_wan=17.36 "
          "rt_impact_med_pct 1wan=0.3394 2wan=0.4800 5wan=0.7590 (k=0.10 unverified)")
    print(f"SPEC account_yuan={ACCOUNT_YUAN} slots={SLOTS} per_slot_yuan={PER_SLOT_YUAN:.0f} "
          f"cap_yuan={CAP_YUAN:.0f} slots8_cap_conservative_yuan={SLOTS*CAP_YUAN:.0f}")

    # 关系裁定：1250 是上限的 6.25%，容量不绑定，账户规模绑定
    ratio = PER_SLOT_YUAN / CAP_YUAN
    print(f"REL per_slot/cap={ratio:.4f} headroom_x={CAP_YUAN/PER_SLOT_YUAN:.1f} "
          f"account/slots8_cap={ACCOUNT_YUAN/(SLOTS*CAP_YUAN):.4f} "
          f"account/slots8_total_17.36wan={ACCOUNT_YUAN/(SLOTS8_TOTAL_WAN*10000):.4f}")
    assert PER_SLOT_YUAN == 1250 and ratio == 0.0625

    # 冲击模型缩放校验（与 4073 CURVE 行对照，容差为四舍五入）
    for wan, given in RT_IMPACT_MED_PCT.items():
        model = modeled_rt_impact_pct(wan * 10_000)
        print(f"IMPACT_MODEL amt_wan={wan} model_rt_med_pct={model:.4f} given4073={given:.4f}")
        assert abs(model - given) < 0.001, (wan, model, given)
    rt1250 = modeled_rt_impact_pct(PER_SLOT_YUAN)
    print(f"IMPACT_MODEL per_slot_1250 rt_med_pct={rt1250:.4f} one_sided_approx_pct={rt1250/2:.4f} "
          f"scale_to_cap_x={math.sqrt(CAP_YUAN/PER_SLOT_YUAN):.1f}")
    assert abs(rt1250 - 0.1200) < 0.001

    # 整手可行性干跑（价格为示意，非真实标的）
    max_price_one_lot = PER_SLOT_YUAN / LOT
    print(f"LOT max_price_one_lot_yuan={max_price_one_lot:.2f}")
    for price in (3.00, 10.00, 12.50, 12.51, 20.00, 100.00):
        n = lots_for(price)
        spent = n * LOT * price
        flag = "OK" if n >= 1 else "LOT_INFEASIBLE"
        print(f"LOT_DRYRUN price={price:.2f} lots={n} spent_yuan={spent:.0f} "
              f"residual_yuan={PER_SLOT_YUAN-spent:.0f} idle_pct={(PER_SLOT_YUAN-spent)/PER_SLOT_YUAN*100:.1f} flag={flag}")
        assert spent <= PER_SLOT_YUAN <= CAP_YUAN
    assert lots_for(12.50) == 1 and lots_for(12.51) == 0 and lots_for(3.00) == 4

    # 扩容公式干跑：账户放大时每槽封顶 2 万、槽数不变、超额闲置
    for acct in (5_000, 10_000, 160_000, 1_000_000):
        ps = per_slot(acct)
        print(f"SCALE_DRYRUN account_yuan={acct} per_slot_yuan={ps:.0f} "
              f"deployed_max_yuan={ps*SLOTS:.0f} idle_yuan={acct-ps*SLOTS:.0f}")
        assert ps <= CAP_YUAN and ps * SLOTS <= acct
    assert per_slot(10_000) == 1250 and per_slot(1_000_000) == 20_000

    # 最低佣金情景（5 元/笔为常见口径，用户券商费率未核实，只作情景披露）
    print(f"FEE_SCENARIO min_commission_5yuan_on_1250 one_side_pct={5/PER_SLOT_YUAN*100:.4f} "
          f"round_trip_pct={10/PER_SLOT_YUAN*100:.4f} broker_rate_unverified=1")

    # 滑点判据干跑（合成腿，仅验逻辑，非真实滑点）
    print(f"SLIP_DRYRUN legs=29 verdict={slippage_verdict([0.20]*29, 15, 14)}")
    print(f"SLIP_DRYRUN legs=30 med=0.20 verdict={slippage_verdict([0.20]*30, 15, 15)}")
    print(f"SLIP_DRYRUN legs=30 med=0.10 verdict={slippage_verdict([0.10]*30, 15, 15)}")
    print(f"SLIP_DRYRUN legs=30 buy9 verdict={slippage_verdict([0.10]*30, 9, 21)}")
    assert slippage_verdict([0.20] * 29, 15, 14) == "RECORD_ONLY"
    assert slippage_verdict([0.20] * 30, 15, 15) == "DOWNGRADE"
    assert slippage_verdict([0.10] * 30, 15, 15) == "PASS_SCALE_1WAN"
    assert slippage_verdict([0.10] * 30, 9, 21) == "RECORD_ONLY"

    print("NOTE modeled impact is not added to measured slippage (k unverified, avoid double count); "
          "1250-scale pass does not certify 20000-scale slippage")
    print("TRIALS configs=1 frozen spec arithmetic + dry-run asserts, no orders, no parameter search")
    print("formal_pass=0")


if __name__ == "__main__":
    main()
