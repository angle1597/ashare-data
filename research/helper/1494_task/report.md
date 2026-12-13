# 1494 DAILY_2026-12-13增量十八:1485–1489并入预写版,22:00终版待填项更新

| 样本数 | 区间 | 宇宙与ST/退市 | 入场离场 | 成本三档 | 终值中位p10p90 | 最大回撤 | 两段 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 不适用-汇总:并入5项/待填4项 | 2026-12-13(1485–1493) | 不适用-汇总 | 不适用-汇总 | 不适用-汇总 | 不适用-汇总 | 不适用-汇总 | 不适用-汇总 | 不适用-汇总 | 不适用-汇总 | 不适用-汇总 | 不适用-汇总 | 1485–1489五结论逐字并入增量节、1490–1493列待填4项、正式过线0、校验14/14 |

可复跑命令:`cd ~/workspace/helper1490_1494/out/1494_task && python3 run.py`(自包含生成`DAILY_increment_1494.md`并校验;连跑不变,幂等PASS。只写本地,不推仓库、不改HELPER_TODO。)

## 说明

- DAILY预写版全文未推仓库(1489_task无DAILY文件,404已核),本地最新全文不在本机,全文字符数未核实,不编;交付物为增量节文件`DAILY_increment_1494.md`,22:00终版时并入全文。
- 试验计数:新参数0,新增试验0;无回测、无交易信号。
- 正式过线0明写于增量节与output;1485–1489均为登记/干跑/描述,无过线候选,不报用户。

## output.txt(原样复制)

```text
task=1494 DAILY_2026-12-13增量十八
merged_done=1485-1489 count=5
conclusion_1485=2022/2024逐基底完全对称OR替代,枢轴份额0.2000与Shapley份额0.0781差0.1219=等计数vs大小加权+0.0333与跨门槛记满分vs只记缺口+0.0886,B差0.0004被2|A|封顶截断故精确相等,只描述不设过滤无过线(1485_task)。
conclusion_1486=IQR间隙(-0.0754,-0.0621)内实际落5样本(快2慢3),跨簇最近对快seed28(-0.0598,age205)/慢seed7(-0.0592,age203)depth差0.0006,间隙是分位带边缘非样本空带,只登记不升级无过线(1486_task)。
conclusion_1487=合法场景14组误报0/14,4组替代语义边界探针全被标记如实登记(预留seq迟到/轮转seq101/哨兵seq0/重试落账,语义未核实未改规则),real_fetch=0真实日志未核实无过线(1487_task)。
conclusion_1488=分母零点35.78%/30.38%处有理比值未定义左-∞右+∞,±0.1pp比值约∓149/±151(k1)直线同点仅约-0.05,零点舍入区间宽8.93pp未核实,不可外推不可交易无过线(1488_task)。
conclusion_1489=1480-1484共5/5并入DAILY预写版正式过线仍0校验13/13,1485-1488列待填,22:00终版待填更新4条(1489_task)。
pending=1490-1493 count=4
pending_1490=1490. W4窄带lt020门槛游戏Shapley与offset-Shapley桥登记：0.1667中间尺的逐年构成与2026反向差-0.2597对照，只描述不设过滤。交付 research/helper/1490_task/（report.md+run.py+output.txt，按P2固定表）
pending_1491=1491. 冷门Q1老段双峰间隙内5样本构成登记：间隙内快2慢3的lag/age/depth逐样本与带外样本对照，只登记不升级。交付 research/helper/1491_task/（report.md+run.py+output.txt，按P2固定表）
pending_1492=1492. 12-14三账审计边界探针语义裁定干跑：预留seq/轮转段/哨兵seq0/重试落账四语义的合法性判定表与规则取舍，只干跑不实抓。交付 research/helper/1492_task/（report.md+run.py+output.txt，按P2固定表）
pending_1493=1493. 接受恐慌有理模型零点舍入区间登记：4位小数输入扰动下分子/分母零点区间宽度与比值符号稳健域，事后描述不可交易。交付 research/helper/1493_task/（report.md+run.py+output.txt，按P2固定表）
formal_pass=0
daily_fulltext=未核实(未推仓库,1489_task无DAILY文件404已核,本地最新全文不在本机,不编字符数)
final_2200_pending_items=4
increment_chars=2278 increment_sha256=86f5564fa1e557f3aa0a57b82460f087ec376418ef8cb1d11a83570b32905f8a
check conclusion_1485_verbatim=PASS
check conclusion_1486_verbatim=PASS
check conclusion_1487_verbatim=PASS
check conclusion_1488_verbatim=PASS
check conclusion_1489_verbatim=PASS
check pending_1490_verbatim=PASS
check pending_1491_verbatim=PASS
check pending_1492_verbatim=PASS
check pending_1493_verbatim=PASS
check pending_count_4=PASS
check formal_pass_0_explicit=PASS
check daily_fulltext_unverified=PASS
check final_2200_pending_4=PASS
check idempotent=PASS
checks=14/14
new_params=0 trials_new=0
```

## DAILY_increment_1494.md(全文)

## DAILY_2026-12-13 增量十八(1494:1485–1489并入预写版)

说明:DAILY预写版全文未推仓库(1489_task无DAILY文件,404已核),本地最新全文不在本机,全文字符数未核实,不编;本节为增量节文件,待22:00终版时并入全文。

### 1485–1489 已打勾结论(逐字并入,5项)
- 1485. W4窄带lt020极小集OR替代枢轴登记：2022/2024互替的枢轴份额与Shapley差构成，只描述不设过滤。交付 research/helper/1485_task/（report.md+run.py+output.txt，按P2固定表） ✅ 2026-12-13 10:04 2022/2024逐基底完全对称OR替代,枢轴份额0.2000与Shapley份额0.0781差0.1219=等计数vs大小加权+0.0333与跨门槛记满分vs只记缺口+0.0886,B差0.0004被2|A|封顶截断故精确相等,只描述不设过滤无过线(1485_task)。
- 1486. 冷门Q1老段双峰depth间隙最近邻登记：IQR间隙0.0133两侧最近样本与age对照，只登记不升级。交付 research/helper/1486_task/（report.md+run.py+output.txt，按P2固定表） ✅ 2026-12-13 10:04 IQR间隙(-0.0754,-0.0621)内实际落5样本(快2慢3),跨簇最近对快seed28(-0.0598,age205)/慢seed7(-0.0592,age203)depth差0.0006,间隙是分位带边缘非样本空带,只登记不升级无过线(1486_task)。
- 1487. 12-14三账审计误报边界干跑：合法迟到/空账/重放场景下审计规则误报演练，只干跑不实抓。交付 research/helper/1487_task/（report.md+run.py+output.txt，按P2固定表） ✅ 2026-12-13 10:04 合法场景14组误报0/14,4组替代语义边界探针全被标记如实登记(预留seq迟到/轮转seq101/哨兵seq0/重试落账,语义未核实未改规则),real_fetch=0真实日志未核实无过线(1487_task)。
- 1488. 接受恐慌有理模型分母零点邻域登记：分母零点35.78%/30.38%邻域比值发散构成与不可外推声明，事后描述不可交易。交付 research/helper/1488_task/（report.md+run.py+output.txt，按P2固定表） ✅ 2026-12-13 10:04 分母零点35.78%/30.38%处有理比值未定义左-∞右+∞,±0.1pp比值约∓149/±151(k1)直线同点仅约-0.05,零点舍入区间宽8.93pp未核实,不可外推不可交易无过线(1488_task)。
- 1489. DAILY_2026-12-13增量十七：1480–1484并入预写版，22:00终版待填项更新。交付 research/helper/1489_task/（report.md+run.py+output.txt，按P2固定表） ✅ 2026-12-13 10:04 1480-1484共5/5并入DAILY预写版正式过线仍0校验13/13,1485-1488列待填,22:00终版待填更新4条(1489_task)。

### 1490–1493 待填(未打勾标题逐字,4项)
- [ ] 待填:1490. W4窄带lt020门槛游戏Shapley与offset-Shapley桥登记：0.1667中间尺的逐年构成与2026反向差-0.2597对照，只描述不设过滤。交付 research/helper/1490_task/（report.md+run.py+output.txt，按P2固定表）
- [ ] 待填:1491. 冷门Q1老段双峰间隙内5样本构成登记：间隙内快2慢3的lag/age/depth逐样本与带外样本对照，只登记不升级。交付 research/helper/1491_task/（report.md+run.py+output.txt，按P2固定表）
- [ ] 待填:1492. 12-14三账审计边界探针语义裁定干跑：预留seq/轮转段/哨兵seq0/重试落账四语义的合法性判定表与规则取舍，只干跑不实抓。交付 research/helper/1492_task/（report.md+run.py+output.txt，按P2固定表）
- [ ] 待填:1493. 接受恐慌有理模型零点舍入区间登记：4位小数输入扰动下分子/分母零点区间宽度与比值符号稳健域，事后描述不可交易。交付 research/helper/1493_task/（report.md+run.py+output.txt，按P2固定表）

### 22:00终版待填项更新
- 待填1:1490–1493四项打勾结论逐字并入(当前未打勾)。
- 待填2:DAILY预写版全文并入本增量节后通读去重(全文不在本机,未核实)。
- 待填3:22:00后新增打勾项(如有)逐字补入,无则明写无新增。
- 待填4:正式过线候选复核:当前正式过线0;终版如仍为0须明写正式过线0。

正式过线:0(1485–1489五项均为登记/干跑/描述,无一过线;不报候选)。

