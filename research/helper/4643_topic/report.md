# 4643 公告催化窄门复核

- 时间: 2026-12-16 00:27 Asia/Shanghai
- formal_pass=0
- trial_count: 0
- 统一标准: 主板、含退市、剔真实ST(点时isST,缺失fail-closed)、T+1、涨跌停成交限制、0.25/0.5/1%成本、按周等权t值、两段、对照组。数据缺HOLD不造数;过线须代码末位奇偶分半两半各五线,本项未达,不报过线。

## 结论
公告无新已分类样本trial_count=0 HOLD,formal_pass=0。

## 证据(脚本输出)
同4638:trial_count=0,HOLD,不扫参。

数字取自本地脚本输出(top20_20261215.json / gap_20261214.csv / gap_20261215.csv / data-3y manifest);未核实项已标注。只写文件,不打扰用户报过线。
