# 4636 62纸面信号isST缺口关闭后五门正式复核

- 时间: 2026-12-16 00:27 Asia/Shanghai
- formal_pass=0
- trial_count: 未新增(复核/HOLD)
- 统一标准: 主板、含退市、剔真实ST(点时isST,缺失fail-closed)、T+1、涨跌停成交限制、0.25/0.5/1%成本、按周等权t值、两段、对照组。数据缺HOLD不造数;过线须代码末位奇偶分半两半各五线,本项未达,不报过线。

## 结论
isST缺口未关闭HOLD纸面0/30,formal_pass=0。

## 证据(脚本输出)
漏斗: gap_20261214.csv 3191行 isST字段缺失3191; gap_20261215.csv 3191行 isST字段缺失3191; manifest载明12-09~11新浪段isST空9575。点时isST缺失fail-closed,五门不重跑,不入账,纸面0/30。

数字取自本地脚本输出(top20_20261215.json / gap_20261214.csv / gap_20261215.csv / data-3y manifest);未核实项已标注。只写文件,不打扰用户报过线。
