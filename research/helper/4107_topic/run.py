#!/usr/bin/env python3
"""4107 连板/首板评分板排除规则回测: 评分<60排除对基线回撤的影响.
先核实本地真实评分板历史; 无历史则 fail-closed 标不可测, 不用421本地代理评分冒充, 不造数.
数据到位后按 report.md 预注册规格测 (本脚本只做数据核实漏斗, 不含代理评分)."""
import glob, os, json
WS = os.path.expanduser("~/workspace")
patterns = [f"{WS}/board_*.json", f"{WS}/*/board_*.json", f"{WS}/**/board_*.json",
            f"{WS}/*score*board*.csv", f"{WS}/*评分板*.csv", f"{WS}/*评分板*.json"]
found = sorted({p for pat in patterns for p in glob.glob(pat, recursive=True)
                if "18w-work" not in p and ".crawl-tmp" not in p})
print("4107 连板/首板评分板排除规则回测 评分<60排除对基线回撤的影响")
print("口径: 真实评分板历史才可测; 421本地字段代理五维评分禁用冒充; 评分只作排除禁用作买入信号; 阈值60冻结不扫")
print(f"漏斗: 本地真实评分板历史文件候选={len(found)}")
for p in found: print("  FOUND", p)
# 4088 今日实跑状态 (只读核实)
o4088 = f"{WS}/4088_task/output.txt"
s4088 = open(o4088).read() if os.path.exists(o4088) else ""
print(f"4088核实: output存在={os.path.exists(o4088)} 含'真实积累仍0日'={'真实积累仍0日' in s4088} 含'无可核实当日数据'={'无可核实当日数据' in s4088}")
print("421代理结论(仅背景,非本项数据): 首板58902, 持5日事件净均 A>=75:+1.34% B:+0.57% C:-0.22% D:-1.29% E<50:-2.38% 单调; >=65池hold-5篮子中位0.2499x 0/5禁用买入")
print("真实评分历史天数=0 样本数=0 基线回撤=未核实 排除后回撤=未核实 回撤差=未核实")
print("判定: 无历史评分数据 -> 不可测, 不报任何回撤/收益数字; 待逐日真实板积累达预注册门槛(>=60个交易日且首板事件>=500)后按report规格测")
print("TRIALS configs=0 (无数据未跑回测, 无参数扫描; 阈值60为复制结论给定)")
print("formal_pass=0")
