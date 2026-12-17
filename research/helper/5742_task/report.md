# 5742 本批汇总（5738-5741）

| 项 | 内容 |
|---|---|
| 结论一句 | 5738-5741全打勾无新过线,62/548/632纸面HOLD 0/30,DAILY已更新,formal_pass=0 |
| 5738 | 未核实16项分5类,09:32后真查时序T0-T8副本干跑23/23,仅武装+退出+合规一格符合预期fail-closed |
| 5739 | S-digit 22字段对5724十六字段同名15+新增7-删除1,机检35/35,自洽缺口8/8复现,只审计 |
| 5740 | 腾讯max_requests裁决物理HTTP计数为准(单只max_physical=2/批50=100令牌),mock23/23,探活/真抓仍NO-GO |
| 5741 | 632补后模板验收19/19负对照6/6,差异6/6可核回滚可逆,但A6未清零采纳/dispatch均NO-GO |
| 过线候选 | 无新过线;62/548/632纸面HOLD 0/30,formal_pass=0 |
| 未核实 | 当日09:32实际留痕/父级武装状态、巨潮字段值域、腾讯官方限流阈值、632 A6残项与采纳 |

## output
```
5738 report.md exists=True bytes=3895
5738 run.py exists=True bytes=8447
5738 output.txt exists=True bytes=7045
5738 formal_pass0=True checks=23/23
5739 report.md exists=True bytes=3930
5739 run.py exists=True bytes=13460
5739 output.txt exists=True bytes=5322
5739 formal_pass0=True checks=35/35
5740 report.md exists=True bytes=9543
5740 run.py exists=True bytes=8587
5740 output.txt exists=True bytes=1426
5740 formal_pass0=True checks=23/23
5741 report.md exists=True bytes=4134
5741 run.py exists=True bytes=8403
5741 output.txt exists=True bytes=3756
5741 formal_pass0=True checks=19/19+neg6/6
summary_checks=16/16
new_passing_candidate=none paper_62_548_632=HOLD_0/30 formal_pass=0
```
