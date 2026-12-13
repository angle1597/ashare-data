# 1509 DAILY_2026-12-13增量二十一:1500–1504并入预写版,22:00终版待填项更新

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用-汇总:并入5项/待填4项 | 2026-12-13(1500–1508) | 不适用-汇总 | 不适用-汇总 | 不适用-汇总 | 不适用-汇总 | 不适用-汇总 | 不适用-汇总 | 不适用-汇总 | 不适用-汇总 | 不适用-汇总 | 不适用-汇总 | 1500–1504五结论逐字并入增量二十一、1505–1508拉取时未打勾列待填4项、正式过线0、校验14/14 |

可复跑命令:`cd ~/workspace/goals/goal-4/hidden_files/helper1505/1509_task && python3 run.py > output.txt`(自包含离线,结论常量源自2026-12-13 10:39 CST PAT拉取research/HELPER_TODO.md;连跑不变,幂等PASS。)

## 说明

- 拉取实况:2026-12-13 10:39 CST拉取时1500–1504已打勾,1505–1508未打勾,故1505–1508原文列为22:00终版待填,待填未减少。
- DAILY预写版全文未推仓库,本地最新全文不在本机,全文字符数未核实,不编(沿1504口径);本交付增量节在output.txt的increment_begin/end之间,22:00终版时并入全文,终版待填项更新为4条。
- 试验计数:新参数0,新增试验0;无回测、无交易信号。
- formal_pass=0(无正式过线)明写于增量节与output;1500–1504均为登记/干跑/描述/汇总,无过线候选,不报用户。

## output.txt(原样复制)

```text
task=1509 DAILY_2026-12-13增量二十一
source_pull=2026-12-13 10:39 CST PAT research/HELPER_TODO.md 1505-1508未打勾
merged_done=1500-1504 count=5
conclusion_1500=4基底只差零值2023/2025聚合全同(A_S=-0.1415,B_S=+0.0887,offset=0.1774,2021边际-0.0540),逐基底加2022/2024/两者后offset均饱和0.2830、2021边际归零(B_S越过|A_S|余量+0.0669/+0.0673/+0.2140),只描述不设过滤无过线(1500_task)。
conclusion_1501=间隙内age[199,218]与带外快上/慢下/慢上重叠系数0.9412/1.0000/1.0000、Jaccard0.8000/0.9500/0.3158、落入比例0.8000/1.0000/0.8000反向0.7500/0.9375/1.0000,seed非独立只登记不升级无过线(1501_task)。
conclusion_1502=合法基线误报0/16、必填字段逐一缺失检出120/120、时序错序8/8、未批先改检出11/15(漏检4例全在pending分支,补丁建议列明未实施),real_fetch=0只干跑无过线(1502_task)。
conclusion_1503=不定区k1[16.42,21.69)%宽5.27pp/k2[11.71,13.29)%宽1.58pp两端由正对角back角点围成、宽度几乎全由斜率扰动贡献(中间子段仅2.03%/3.16%),名义零点在区内42.86%/46.67%,1%以上外推零点未核实不可交易无过线(1503_task)。
conclusion_1504=1495-1499共5/5逐字并入增量二十正式过线仍0校验14/14,1500-1503列待填,DAILY全文未推仓库未核实不编字符数,22:00终版待填更新4条(1504_task)。
pending=1505-1508 count=4
pending_1505=1505. W4窄带lt020饱和余量临界登记：加2022/2024后B_S-|A_S|余量与2021扣减0.027的临界倍数构成，只描述不设过滤。交付 research/helper/1505_task/（report.md+run.py+output.txt，按P2固定表）
pending_1506=1506. 冷门Q1老段age重叠系数与Jaccard分歧登记：慢上重叠1.0000而Jaccard0.3158的范围宽度构成与三组对照，只登记不升级。交付 research/helper/1506_task/（report.md+run.py+output.txt，按P2固定表）
pending_1507=1507. 12-14三账pending漏检补丁干跑：1502四漏检的补丁变体检出与合法基线误报对照，只干跑不实抓不实施。交付 research/helper/1507_task/（report.md+run.py+output.txt，按P2固定表）
pending_1508=1508. 接受恐慌不定区斜率扰动贡献登记：对角角点斜率差与中间子段2.03%/3.16%的宽度分解构成，事后描述不可交易。交付 research/helper/1508_task/（report.md+run.py+output.txt，按P2固定表）
formal_pass=0
daily_fulltext=未核实(未推仓库,本地最新全文不在本机,不编字符数)
final_2200_pending_items=4
increment_chars=2415 increment_sha256=672b128e040dcc993dfc8aef794bdf6972d658b0f98064d961fcc9a25e382509
check conclusion_1500_verbatim=PASS
check conclusion_1501_verbatim=PASS
check conclusion_1502_verbatim=PASS
check conclusion_1503_verbatim=PASS
check conclusion_1504_verbatim=PASS
check pending_1505_verbatim=PASS
check pending_1506_verbatim=PASS
check pending_1507_verbatim=PASS
check pending_1508_verbatim=PASS
check pending_count_4=PASS
check formal_pass_0_explicit=PASS
check daily_fulltext_unverified=PASS
check final_2200_pending_4=PASS
check idempotent=PASS
checks=14/14
new_params=0 trials_new=0
--- increment_begin ---
## DAILY_2026-12-13 增量二十一(1509:1500–1504并入预写版)

说明:DAILY预写版全文未推仓库,本地最新全文不在本机,全文字符数未核实,不编;本节为增量节,待22:00终版时并入全文。

### 1500–1504 已打勾结论(逐字并入,5项)
- 1500. W4窄带lt020 2021负边际基底构成登记：4个含2026不含2022/2024基底逐一构成与加入2022或2024后边际归零对照，只描述不设过滤。交付 research/helper/1500_task/（report.md+run.py+output.txt，按P2固定表） ✅ 2026-12-13 10:31 4基底只差零值2023/2025聚合全同(A_S=-0.1415,B_S=+0.0887,offset=0.1774,2021边际-0.0540),逐基底加2022/2024/两者后offset均饱和0.2830、2021边际归零(B_S越过|A_S|余量+0.0669/+0.0673/+0.2140),只描述不设过滤无过线(1500_task)。
- 1501. 冷门Q1老段间隙内外age重叠系数登记：间隙内5样本与带外三组age范围重叠长度与落入比例构成，只登记不升级。交付 research/helper/1501_task/（report.md+run.py+output.txt，按P2固定表） ✅ 2026-12-13 10:31 间隙内age[199,218]与带外快上/慢下/慢上重叠系数0.9412/1.0000/1.0000、Jaccard0.8000/0.9500/0.3158、落入比例0.8000/1.0000/0.8000反向0.7500/0.9375/1.0000,seed非独立只登记不升级无过线(1501_task)。
- 1502. 12-14三账待批清单字段缺失检出边界干跑：批复字段逐一缺失/错序/未批先改的检出与误报演练，只干跑不实抓。交付 research/helper/1502_task/（report.md+run.py+output.txt，按P2固定表） ✅ 2026-12-13 10:31 合法基线误报0/16、必填字段逐一缺失检出120/120、时序错序8/8、未批先改检出11/15(漏检4例全在pending分支,补丁建议列明未实施),real_fetch=0只干跑无过线(1502_task)。
- 1503. 接受恐慌符号不定区宽度构成登记：k1[16.42,21.69)%/k2[11.71,13.29)%不定区由哪组角点围成与稳健域对照，事后描述不可交易。交付 research/helper/1503_task/（report.md+run.py+output.txt，按P2固定表） ✅ 2026-12-13 10:31 不定区k1[16.42,21.69)%宽5.27pp/k2[11.71,13.29)%宽1.58pp两端由正对角back角点围成、宽度几乎全由斜率扰动贡献(中间子段仅2.03%/3.16%),名义零点在区内42.86%/46.67%,1%以上外推零点未核实不可交易无过线(1503_task)。
- 1504. DAILY_2026-12-13增量二十：1495–1499并入预写版，22:00终版待填项更新。交付 research/helper/1504_task/（report.md+run.py+output.txt，按P2固定表） ✅ 2026-12-13 10:31 1495-1499共5/5逐字并入增量二十正式过线仍0校验14/14,1500-1503列待填,DAILY全文未推仓库未核实不编字符数,22:00终版待填更新4条(1504_task)。

### 1505–1508 待填(拉取时未打勾,标题逐字,4项)
- [ ] 待填:1505. W4窄带lt020饱和余量临界登记：加2022/2024后B_S-|A_S|余量与2021扣减0.027的临界倍数构成，只描述不设过滤。交付 research/helper/1505_task/（report.md+run.py+output.txt，按P2固定表）
- [ ] 待填:1506. 冷门Q1老段age重叠系数与Jaccard分歧登记：慢上重叠1.0000而Jaccard0.3158的范围宽度构成与三组对照，只登记不升级。交付 research/helper/1506_task/（report.md+run.py+output.txt，按P2固定表）
- [ ] 待填:1507. 12-14三账pending漏检补丁干跑：1502四漏检的补丁变体检出与合法基线误报对照，只干跑不实抓不实施。交付 research/helper/1507_task/（report.md+run.py+output.txt，按P2固定表）
- [ ] 待填:1508. 接受恐慌不定区斜率扰动贡献登记：对角角点斜率差与中间子段2.03%/3.16%的宽度分解构成，事后描述不可交易。交付 research/helper/1508_task/（report.md+run.py+output.txt，按P2固定表）

### 22:00终版待填项更新
- 待填1:1505–1508四项打勾结论逐字并入(拉取时未打勾)。
- 待填2:DAILY预写版全文并入本增量节后通读去重(全文不在本机,未核实)。
- 待填3:22:00后新增打勾项(如有)逐字补入,无则明写无新增。
- 待填4:正式过线候选复核:当前正式过线0;终版如仍为0须明写正式过线0。

正式过线:0(1500–1504五项均为登记/干跑/描述/汇总,无一过线;不报候选)。
--- increment_end ---
```
