#!/usr/bin/env python3
"""4163 失败方向清单汇总：只汇总既有证伪证据，不新测、不编数。
来源：/tmp/TODO2.md（HELPER_TODO本地副本）+ 本地既有报告文件存在性核查。
"""
import os, re

TODO = "/tmp/TODO2.md"
WS = os.path.expanduser("~/workspace")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.txt")

# 策展方向族：(方向, 证伪结论一句, 证据路径[相对~/workspace], TODO检索词)
FAMILIES = [
 ("追强/打板接力/首板/龙头次日", "六年基本全负，已证伪不再试", "lessons-2026-12-11.md", "首板"),
 ("竞价高开追入", "反向信号，高开5-9.5%买持5日平均-2.07%", "lessons-2026-12-11.md", "竞价高开"),
 ("大盘择时规则(7类)", "滚动样本外都没胜过一直持股", "lessons-2026-12-11.md", "择时"),
 ("启动前形态预测爆发股", "约70%爆发前无可识别形态，大头来自事后消息跳空", "lessons-2026-12-11.md", "启动前"),
 ("板块轮动换股", "无正期望", "lessons-2026-12-11.md", "板块轮动"),
 ("单只满仓滚动", "年化中位约5%、回撤中位-78%，运气主导", "lessons-2026-12-11.md", "满仓滚动"),
 ("爆发周后继续持有", "+1周中位-2.6%、+4周-6.8%，涨完就走", "lessons-2026-12-11.md", "爆发周"),
 ("R3旧结果2.363x/2.469x", "幸存者偏差VOID，重建后全部变体失败", "rebuild-r3-fixed.md", "R3"),
 ("R1/R2/R5", "已淘汰（R4 P4仅备份）", "rebuild-r3-fixed.md", "R1"),
 ("涨停次日收盘买持5日", "五线全灭，终值中位0.0147x、10日+50%命中0.489%，关闭", "topic-limitup-nextclose5d.md", "涨停次日收盘"),
 ("10日+50%追买/放量买入", "已放弃为方向", "lessons-2026-12-11.md", "追买"),
 ("上周10日涨幅top30本周追", "上周top30本周-2.08%/周，强制选股仅纸面标注", "lessons-2026-12-11.md", "top30"),
 ("W4涨停次日低开反弹(作主线)", "2026衰减+奇偶分半两半均不过，降级观察/纸面", "topic-w4-executability.md", "W4"),
 ("292号五线全过候选", "分半偶半0.8665x不过，降级观察（报告门槛由此立）", "lessons-2026-12-11.md", "292"),
 ("评分板作买入信号", ">=65池持5日中位0.25x、0/5，只作排除过滤不作买入", "topic-scoreboard-replication.md", "评分板"),
 ("冷门指标动物园/first-mid-yang变体(熵/Hurst等)", "2026-12-14方向纠正：停测，无翻倍机制", "lessons-2026-12-11.md", "Hurst"),
 ("主线题材接力(创作者规则)", "本地回测已证伪，不作买入信号", "bilibili-distill/laofan-zhuxian/summary.md", "主线"),
 ("62冷门旧版2.535x", "同日收盘未来函数已作废；爆发日变体多重检验校正后无显著性(Bonferroni p=1.0000)、2026<1、0.2%滑点即败，仅纸面", "lessons-2026-12-11.md", "62"),
]

STRONG = ["证伪", "淘汰", "放弃", "不成立", "全灭", "关闭这条", "已关闭"]
WEAK = ["无过线", "不过", "未过", "降级", "失败", "0/5"]

def main():
    lines = open(TODO, encoding="utf-8", errors="ignore").read().splitlines() if os.path.exists(TODO) else []
    numbered = [l for l in lines if re.match(r"^\d+\.", l.strip())]
    checked = [l for l in numbered if "✅" in l]
    strong = [l for l in checked if any(k in l.split("✅",1)[1] for k in STRONG)]
    weak = [l for l in checked if l not in strong and any(k in l.split("✅",1)[1] for k in WEAK)]
    out = []
    out.append(f"TODO副本={TODO} 总行={len(lines)} 编号项={len(numbered)} 已打勾={len(checked)}")
    out.append(f"强证伪词命中(证伪/淘汰/放弃/不成立/全灭/关闭)={len(strong)}")
    out.append(f"未过线/降级词命中(无过线/不过/未过/降级/失败/0/5, 不含强证伪)={len(weak)}")
    out.append(f"两者合计={len(strong)+len(weak)} / 已打勾{len(checked)}")
    out.append("")
    out.append("== 策展方向族（证据路径存在性核查）==")
    ok = 0
    for name, concl, path, kw in FAMILIES:
        exists = os.path.exists(os.path.join(WS, path))
        ok += exists
        hits = sum(kw in l for l in lines)
        out.append(f"- {name} | {concl} | 证据:{'~/workspace/'+path if exists else path+'(缺失,未核实)'} | TODO含「{kw}」行数={hits}")
    out.append(f"方向族={len(FAMILIES)} 证据文件存在={ok}/{len(FAMILIES)}")
    out.append("")
    out.append("== 强证伪样本（前15条打勾结论截断）==")
    for l in strong[:15]:
        out.append(l.strip()[:220])
    out.append("")
    out.append("注：词命中为粗筛（含审计/诊断项），方向族清单为策展口径；本项只汇总不新测。")
    out.append("formal_pass=0")
    text = "\n".join(out) + "\n"
    open(OUT, "w", encoding="utf-8").write(text)
    print(text)

if __name__ == "__main__":
    main()
