#!/usr/bin/env python3
"""4016 纸面跟踪日报模板校验/示例干跑。

冻结口径(4015/3071/3079):
- 宇宙: 主板前缀600/601/603/605/000/001/002/003, 上市>=120日, 价>=3,
  PIT逐日isST剔除(isST缺失fail-closed: 不进槽), 近60日无|单日收益|>25%;
  候选=20日涨幅分位>0.6 + 20日均成交额分位<=0.2 + 相对60日高回撤分位<=0.2
- 爆发日门: 信号日候选数>20 则入场日全部信号不进槽
- 选股: 字典序确定性(3079), 8槽等权(4015引擎口径)
- 入场离场: T日信号, T+1收盘买(复核资格/有成交/非封涨停), 持10日收盘卖,
  封跌停/停牌顺延; 不加止损(4015结论)
- 成本: 往返0.5%离场时一次性扣除; 滑点实测另记
- 纸面0/30: 真实纸面成交0笔, 本脚本示例行全部为合成示例, 非真实成交
paper only, 不下单, formal_pass=0
"""

HEADER = ["日期", "信号日", "候选数", "爆发日门(>20不进槽)", "进槽名单(字典序)",
          "买入价(T+1收盘)", "次日结果", "持仓", "离场",
          "扣0.5%净收益", "累计净值", "滑点实测", "isST状态", "未核实标注"]
REQUIRED = ["日期", "信号日", "候选数", "爆发日门", "进槽名单", "买入价(T+1收盘)",
            "次日结果", "持仓", "离场", "扣0.5%净收益", "累计净值",
            "滑点实测", "isST状态", "未核实标注"]

COST = 0.005          # 往返成本
SLOTS = 8             # 等权槽数
BURST = 20            # 爆发日门阈值
SLIP_KILL = 0.0015    # 单边滑点中位>0.15%降级(预注册)


def net_ret(buy, sell):
    return sell / buy * (1 - COST) - 1


def decide(candidates, isst_known):
    """返回(爆发日门, 进槽名单)。isST缺失fail-closed; 候选>20不进槽。"""
    if not isst_known:
        return "isST缺失fail-closed不进槽", []
    if candidates > BURST:
        return f"爆发日({candidates}>20)不进槽", []
    return "未触发", ["示例A"]  # 示例占位, 非真实代码


def main():
    print("4016 纸面跟踪日报模板 校验/示例干跑 (paper only, 不下单)")
    print(f"HEADER_COLS={len(HEADER)}")
    print("HEADER=" + "|".join(HEADER))
    missing = [r for r in REQUIRED if not any(r in h for h in HEADER)]
    print(f"REQUIRED_FIELDS={len(REQUIRED)} MISSING={missing}")
    assert not missing

    # 示例1: 正常进槽(合成数字, 明确标示例/未核实)
    gate, slot = decide(candidates=4, isst_known=True)
    buy, nxt, sell = 10.00, 10.20, 11.00
    nxt_ret = nxt / buy - 1
    nr = net_ret(buy, sell)
    nav = 1 + (1 / SLOTS) * nr  # 1/8槽, 其余现金
    print(f"EXAMPLE1 gate={gate} slot={slot} buy={buy:.2f} next={nxt:.2f} "
          f"next_ret={nxt_ret:+.4f} sell_10d={sell:.2f} gross={sell/buy-1:+.4f} "
          f"net_after_0.5pct={nr:+.4f} nav_1of8slots={nav:.6f} label=示例/未核实")

    # 示例2: 爆发日不进槽
    gate2, slot2 = decide(candidates=25, isst_known=True)
    print(f"EXAMPLE2 candidates=25 gate={gate2} slot={slot2} nav_change=0.000000 label=示例/未核实")
    assert slot2 == []

    # 示例3: isST缺失 fail-closed
    gate3, slot3 = decide(candidates=4, isst_known=False)
    print(f"EXAMPLE3 isST=缺失 gate={gate3} slot={slot3} nav_change=0.000000 label=示例/未核实")
    assert slot3 == []

    # 滑点判据(预注册): >=30有效腿且买>=10卖>=10后判, 单边中位>0.15%降级
    print(f"SLIPPAGE_RULE legs>=30 buys>=10 sells>=10 median_one_side>{SLIP_KILL:.4f} -> 降级; "
          f"paper_legs=0/30 未达判据")
    print("PAPER_REAL_TRADES=0 PAPER_PROGRESS=0/30")
    print("EXAMPLE_ROWS_ALL_LABELED=1 REAL_FILLS_FABRICATED=0")
    print("formal_pass=0")


if __name__ == "__main__":
    main()
