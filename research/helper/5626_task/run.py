#!/usr/bin/env python3
"""5626 预注册纸面协议: 从本地既有报告/JSON提取并核对548/632既有数字, 打印协议要素清单.
不新扫阈值, 不跑新回测, 不编数字; 源文件缺字段一律打印未核实.
"""
import json, pathlib, sys

HOME = pathlib.Path.home()
SRC = {
    "548_report": HOME / "workspace/topic-qturn-lowcold.md",
    "632_report": HOME / "workspace/topic-bidincseq-lowcold.md",
    "548_json": HOME / "workspace/18w-work/548_qturn_lowcold.json",
    "632_json": HOME / "workspace/18w-work/632_bidincseq_lowcold.json",
    "548_prereg": HOME / "workspace/18w-work/548_qturn_lowcold_prereg.md",
    "632_prereg": HOME / "workspace/18w-work/632_bidincseq_lowcold_prereg.md",
}

def main():
    texts, data = {}, {}
    for k, p in SRC.items():
        if not p.exists():
            print(f"MISSING {k} {p}"); return 1
        if k.endswith("_json"):
            data[k] = json.loads(p.read_text(encoding="utf-8"))
        else:
            texts[k] = p.read_text(encoding="utf-8")
    print("== 源文件核对 ==")
    for k, p in SRC.items():
        print(f"{k}: {p} exists=1")

    # 报告原文关键串核对(防抄错)
    checks = [
        ("548_report", "1.9259"), ("548_report", "2026-11-02"), ("548_report", "0.65%"),
        ("632_report", "1.5274"), ("632_report", "35"), ("632_report", "0%"),
        ("548_prereg", "pos60"), ("632_prereg", "t-365"), ("632_prereg", "t-31"),
    ]
    for k, s in checks:
        ok = s in texts[k]
        print(f"check {k} contains {s!r}: {int(ok)}")
        if not ok:
            return 1

    for tag in ("548", "632"):
        d = data[f"{tag}_json"]
        print(f"\n== {tag} 既有数字(JSON原样提取, A持5日主判) ==")
        print("funnel:", d["funnel"])
        for grid in ("A_hold5", "B_hold10_diag"):
            g = d["grids"][grid]; e, b = g["event"], g["basket"]
            print(f"{grid}: n={e['n']} mean_net={e['mean_net']} med_net={e['med_net']} "
                  f"hit={e['hit']} hit10_50pct={e['hit10_50pct']} "
                  f"basket_median={b['median']} p10={b['p10']} segments={b['segments']} "
                  f"random_increment={b['random_increment']} bootstrap_p10={b['bootstrap']['p10']} "
                  f"n_trades_median={b['n_trades_median']} cost1pct_median_diag={b['cost1pct_median_diag']} "
                  f"pass_count={g['pass_count']}")
        for half in ("odd", "even"):
            g = d["split_half"][half]; e, b = g["event"], g["basket"]
            print(f"split_{half}: n={e['n']} basket_median={b['median']} p10={b['p10']} "
                  f"segments={b['segments']} pass_count={g['pass_count']}")
        # P2表所需但源JSON/报告未给的字段
        print(f"{tag} p90=未核实(源未报告) max_drawdown=未核实(源未报告) "
              f"weekly_t=未核实(源未报告) control_diff_t=未核实(源未报告) "
              f"rolling_oos=未核实(无真样本外)")

    print("""
== 5626 预注册纸面协议要素清单(冻结, 不新扫阈值) ==
formal_pass=0 (5626为预注册项本身, 不过线; 548/632为既有纸面候选, 不重新宣称)
548信号: fin_bs同code按statDate排序 epsTTM上一报告期<0且本期>0, statDate月份 in {3,6,9},
  同code+statDate取最早pubDate, 180日去重; 买入日=pubDate后第一个交易日开盘(严格大于);
  pos60[买入日-1]<=0.40 且 前20日涨幅<=0; 前收>=3, 点时非ST, 开盘未封死(<1.095x前收)
632信号: 前置ANN category=contract且标题含中标(排除终止/取消/候选人/预中标/拟中标);
  触发category=increase且stage=plan(排除终止/取消), 同股同日去重;
  前置公告日 in [t-365日, t-31日], 同股180日去重; signal_date开盘买;
  pos60[t-1]<=0.40 且 前20日涨幅<=0; 价>=3, 点时非ST, 封板涨停不可买
入场: 开盘价纸面成交, 单只1万100股整手; 封死/低价/ST/无开盘价逐项计数跳过, 不追次日
离场: A持5日主判=入场日为第1日, 第5个交易日收盘卖; B持10日仅诊断不升格;
  离场日跌停/停牌/无价顺延至下一可卖日收盘并记顺延天数, 上限60交易日后记exit_void未核实
仓位/槽位: 每候选独立单槽, 持仓期不重叠新开; 同日多信号按代码升序取第一只入槽,
  其余记信号台账(槽位占用/同日落选)不补位; 此为5626纸面执行冻结, 与回测随机种子篮子不同
成本/滑点: 主判成本0.5%; 单边滑点=|纸面成交价-参照价|/参照价(买参照入场开盘, 卖参照离场收盘);
  kill线(548/632): 中位单边滑点>0.15%降级; 632警告线: 中位单边>0.035%或仅买入中位>0.070%只标记不kill
样本量判读门: 纸面0/30起步; >=30腿且买卖各>=10腿才判滑点, 此前只记录不下结论;
  548 fin_bs最新pubDate=2026-11-02, 下一合格窗2027Q1(任务背景), 接通新鲜披露源前台账冻结
HOLD/缺口: isST/价格/公告/财报源缺口或时点不可核实时fail-closed HOLD, 不入纸面仓,
  记HOLD原因与日期; 缺口修复后只向前恢复, 不回填历史纸面成交
停止条件: 滑点kill触发/数据源永久失效/源字段口径变更/改任一阈值或窗口 => 停旧协议,
  变更须新预注册编号且旧台账不合并; >=30腿后纸面净中位<=0(扣0.5%成本)降级观察不再升格
台账字段: 候选编号/代码/信号日/披露时点/入场日价/离场日价/顺延天数/买卖滑点/跳过或HOLD原因
""")
    return 0

if __name__ == "__main__":
    sys.exit(main())
