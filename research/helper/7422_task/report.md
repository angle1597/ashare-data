# 7422 门核验（2026-12-24 09:17）

机制：7421 后 09:10 632 preopen 首跑已完成，核其入账结果；只核门状态，不重拉 EM、不改账、不入账。

- 09:10 preopen confirm 已落日志（paper-append-log.md）：mode=preopen apply=True exit=0，candidates rows=0，append skipped，无正式新腿，无 403/429。4 个 pending trigger 因序列未命中被 drop（日志原文，未核实其后续）。
- 正式账本仍 50 行全 pending_entry（62 线 50，信号日 2026-12-21/22/23 共 3 日），入场价/出场/净收益全空白，账本 sha256 与 7421 时一致，闭合 0/30，无收益不判过线。
- 548=0/30（下一窗口 2027-04）、632 正式 0/30；影子 87 行与正式分离，不转正。
- 09:07 后 paper-formal/disclosure-wiring 无新文件（Asia/Shanghai 时区口径）；下一门今日 17:40 结算首跑验收。
- formal_pass=0，无过线候选。

可复跑命令：python research/helper/7422_task/run.py（本地账本路径见脚本，输出 output.txt 原样）
