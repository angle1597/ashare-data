# 5739 巨潮S-digit队列22字段与5724十六字段差异机检

| 项 | 内容 |
|---|---|
| 结论一句 | 5734二十二字段相对5724十六字段为同名15+新增7-删除1（净增6），判定枚举删漏字确认/句式变体为真子集、处置白名单不变，但必填仅键存在非非空、route_reason/三类补检标记/priority无枚举、派生字段不复算、5734丢manual_date ISO校验等自洽缺口8/8复现，只审计不改模式不回填，formal_pass=0 |
| 来源 | PAT拉取5734/5724各report.md+run.py+output.txt逐字提取，两集字段在三处一致（5724十六字段、5734二十二字段均完整列明，无缺口）；巨潮请求0次，无403/429 |
| diff结果-字段 | 同名15：queue_key, code, ann_date, title, body_excerpt, anchor_hit, extracted_date_raw, suspect_flags, priority, queued_at, manual_verdict, manual_date, reviewer, reviewed_at, disposition（相对顺序一致无重排）；新增7：route_reason, extracted_day, day_digit_count, lag_days, weekday_flag, second_mention_flag, r6_flag；删除1：near_miss_labels（5734原文理由：命中句入队、近失不适用） |
| diff结果-枚举 | 判定5724六值（漏字确认/句式变体/真无起始日/误入池/静默错日确认/日期无误，空=待复核）→5734四值，删漏字确认/句式变体、无新增、真子集；处置白名单两集逐字相同（HOLD_不入账/仅记录待模式审批/拒绝入账，均无直接入账回填）；priority实际生成值5724三值（P1近失漏字/P1静默错日嫌疑/P2未命中无近失标签）与5734一值（P2_S_digit抽查）不相交，两原文均未声明priority枚举 |
| 同名异义 | anchor_hit：5724可False（未命中）/True（静默嫌疑），5734命中队列恒True但校验不强制；extracted_date_raw：5724未命中可为空，5734恒为抽得日期；manual_verdict值域缩小（漏字确认5734越枚举）；manual_date：5734新增错日确认必填/日期无误一致性，但丢5724的ISO格式校验（garbage放行）；queue_key同公式sha256(code\|ann_date\|title)[:16]，同公告进两队列同键；queued_at示例格式漂移（5724无秒/5734带秒） |
| 必填/自洽机检 | 跨队列不兼容实证：5724行送5734校验缺新增7字段全报，5734行送5724校验缺near_miss_labels；自洽缺口8/8复现：必备=键存在非非空（code/title等全空两集仍过）、route_reason无枚举（BOGUS+双数字日过）、extracted_day/lag_days派生不复算（矛盾值过）、anchor_hit=False过、weekday/second/r6任意值过、priority/suspect_flags类型/queued_at格式不校验（5724同类near_miss_labels类型不校验） |
| 机检计数 | checks=35/35 PASS（diff/枚举10+必填跨队列8+缺口探针9+负对照8）；负对照8/8检出（字段改名/删disposition/加回near_miss_labels/5724删字段/重复code/枚举篡改/删route_reason/处置越白名单）；复跑`python3 run.py > output.txt` exit 0 |
| 未核实 | priority/route_reason/三类补检标记完整值域（原文仅实际生成值/默认值，穷尽性未核实）；queue_key跨队列合并口径、字段是否够用、真实队列量/复核耗时（承5724/5734，未上线干跑定义）；本项不改模式不回填，缺口是否修复由后续项决定 |
| 过线候选 | 无，审计项不涉及策略过线，不跑五线/分半；62/548/632纸面HOLD 0/30维持 |
| formal_pass | formal_pass=0 |

## output摘要
```
字段 16 -> 同名15 + 新增7 - 删除1 = 22; 判定枚举 6 -> 4(删2); 处置 3->3不变
5724行送5734校验错误7: 缺route_reason/extracted_day/day_digit_count/lag_days/weekday_flag/second_mention_flag/r6_flag
5734行送5724校验错误1: 缺near_miss_labels
manual_date=garbage: 5724拒(非ISO) 5734放行
自洽缺口复现 8/8; 负对照 8/8
纸面 62/548/632 各 0/30 HOLD 维持; 入账 0 笔; 巨潮请求 0 次 (无403/429)
formal_pass=0
checks=35/35 PASS
```
