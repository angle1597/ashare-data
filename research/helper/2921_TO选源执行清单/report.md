# 2921 TO选源硬门执行清单（2916 G1–G6转逐源桌面核对表与证据留痕格式，只清单不抓取不启动纸面）

## 结论先行

**清单定稿、执行未启动：2916选源硬门G1–G6已转成S1–S7逐源桌面核对表共42格（7源×6门，每格含核对问题/所需证据/留痕字段/未核实默认判定），并给出证据留痕格式模板、梯队执行顺序与fail-closed规则；S1–S7全部未核实、已核实可用0项，不预设任一源可用，任一门无证据=未核实=该源不得进入影子，纸面维持BLOCKED，formal_pass=0、不报过线。本项不抓取任何外部数据、不接通任一源、不启动纸面。**

## 依据（只引2916，2916引2911/2906；本项未新增实测、未编新数）

- 候选池（2916）：S1 local_v2_cache原渠道续供、S2 Tushare daily_basic turnover_rate、S3 BaoStock turn、S4东财push2系换手字段、S5交易所/行情商日线接口换手字段、S6自算volume/流通股本×100、S7伴随isST/amount逐日源；S0新浪已证无字段排除、不在本表。S7不是TO替代源，是与任一TO源绑定的伴随必备项。
- 硬门（2916）：G1可得性、G2口径可对齐、G3重叠段可回补、G4时点可留痕、G5合规纪律、G6伴随同步；fail-closed：任一门无实测证据=未核实=该源不得进入影子，不以文档宣称、经验或推测代替证据。
- 引用数值（2916）：宇宙3446；重叠段2026-12-01..08、逐股相对差>1%占比通过线≤1%；历史百分数口径p50=1.6773、p99=20.5054；信号s=t-1、TO[s]须t日14:30（Asia/Shanghai）前到货且可读、内部目标s日21:00前；影子连续5交易日（2916方案，本项未执行）。其余数字一律标未核实。
- 使用方法（桌面核对）：按梯队逐源逐门填写下表对应格的留痕记录（格式见第三节模板）；每格判定只许pass/fail/unverified三选一，pass必须附证据路径，无证据只能填unverified；六门全pass的源才有资格进2916的5日影子（进影子前先过G3重叠段比对）。

## 一、S1–S7逐源桌面核对表（42格）

| 源 | 门 | 核对问题 | 所需证据 | 留痕字段 | 未核实默认判定 |
|---|---|---|---|---|---|
| S1 | G1 | **S1 local_v2_cache原渠道续供 × G1 可得性**：S1（local_v2_cache原渠道续供）是否已接通？权限/积分/限速边界是否清楚？能否按日拉全主板（宇宙3446，引2916）？源特异点：原渠道是否可查明、是否与历史同渠道均未核实；口径风险最低仅为梯队理由，非可用断言。 | 接通记录、单日请求数、限速/报错记录、覆盖漏斗（宇宙3446→有行→volume>0→turnover（历史字段）有限）；403/429停并记录。文档宣称不算证据。 | `source_id, gate_id, check_time_asia_shanghai, access_status, permission_scope, rate_limit, request_count, http_status_or_error_code, coverage_funnel, evidence_path, verdict` | 未核实=fail-closed：该源不得进入影子 |
| S1 | G2 | **S1 local_v2_cache原渠道续供 × G2 口径可对齐**：S1字段「turnover（历史字段）」的分母（流通股本定义，S7为isST/amount定义）、百分数单位、除权/股本变动日处理是否可查明并与历史口径一致？源特异点：原渠道是否可查明、是否与历史同渠道均未核实；口径风险最低仅为梯队理由，非可用断言。 | 字段定义原文存档（出处+存档时刻）+与历史口径逐项对照表（单位/分母/停牌语义/除权股本变动日）；历史基准引2916：百分数口径p50=1.6773、p99=20.5054。定义不明=未核实，不得事后乘100修正后直接过线。 | `source_id, gate_id, field_name, definition_source, definition_snapshot_time, unit, denominator_definition, suspension_semantics, ex_rights_handling, alignment_table_path, verdict` | 未核实=fail-closed：口径未查明不得进入影子 |
| S1 | G3 | **S1 local_v2_cache原渠道续供 × G3 重叠段可回补**：S1能否回补2026-12-01..08（与local_v2_cache重叠，引2916）逐股比对「turnover（历史字段）」？不能回补的降级理由是否已书面留痕？ | 重叠段原始文件（只增不改）+逐股比对结果（相对差>1%占比，2916通过线≤1%；相对差中位与>5%占比只作诊断不设线）。不能回补者证据降级：分布分位仅为弱证据代理，默认不启动、是否启动由主控另行裁决（2916）。 | `source_id, gate_id, overlap_range, raw_file_path, raw_file_hash, compared_rows, rel_diff_gt1pct_ratio, rel_diff_median, rel_diff_gt5pct_ratio, downgrade_reason, verdict` | 未核实=fail-closed：无重叠段证据默认不进影子/不启动 |
| S1 | G4 | **S1 local_v2_cache原渠道续供 × G4 时点可留痕**：S1每日到货时刻能否记录到分钟、能否判定TO[s]在t日14:30（Asia/Shanghai）前到货且可读（内部目标s日21:00前，引2916）？S7同时点同判。 | 拉取起止时刻、原始文件落盘时刻（Asia/Shanghai，到分钟）、到货判定（≤t日14:30过/迟到不过）；无时刻证据=未核实=该日不过，不以「信号还没用」豁免。 | `source_id, gate_id, signal_date_s, trade_date_t, fetch_start_time, fetch_end_time, file_landing_time, arrival_deadline, arrival_verdict, evidence_path, verdict` | 未核实=fail-closed：无时刻证据该日不过、整轮重新计数 |
| S1 | G5 | **S1 local_v2_cache原渠道续供 × G5 合规纪律**：S1核对/拉取过程是否守纪律：不绕过阻断、不重试风暴、不自动注册、不碰密钥进仓？源特异点：原渠道是否可查明、是否与历史同渠道均未核实；口径风险最低仅为梯队理由，非可用断言。 | 403/429记录（时刻、请求数、停止动作）；无阻断时亦留「无403/429」记录。出现阻断立即停并记录，不换路绕过。 | `source_id, gate_id, check_time_asia_shanghai, http_status_or_error_code, request_count, stop_action, bypass_attempted, credential_in_repo, evidence_path, verdict` | 未核实/违规=fail-closed：立即停，该源本轮不得继续 |
| S1 | G6 | **S1 local_v2_cache原渠道续供 × G6 伴随同步**：与S1绑定的S7（isST/amount）是否同源或异源同步接通、并与TO同过影子？（S7本行即核对自身与所选TO源同表同步。）新浪段amount/isST同为空、TO单独接通不够（2916引2906 F4）。 | S7覆盖漏斗与时点记录，与TO同表呈现（同信号日、同到货判定）；S7未通则TO全过也不启动。 | `source_id, gate_id, paired_source_id, signal_date_s, s7_coverage_funnel, s7_arrival_time, same_table_path, verdict` | 未核实=fail-closed：S7未通不启动纸面 |
| S2 | G1 | **S2 Tushare daily_basic turnover_rate × G1 可得性**：S2（Tushare daily_basic turnover_rate）是否已接通？权限/积分/限速边界是否清楚？能否按日拉全主板（宇宙3446，引2916）？源特异点：权限/积分与限速边界未核实。 | 接通记录、单日请求数、限速/报错记录、覆盖漏斗（宇宙3446→有行→volume>0→turnover_rate有限）；403/429停并记录。文档宣称不算证据。 | `source_id, gate_id, check_time_asia_shanghai, access_status, permission_scope, rate_limit, request_count, http_status_or_error_code, coverage_funnel, evidence_path, verdict` | 未核实=fail-closed：该源不得进入影子 |
| S2 | G2 | **S2 Tushare daily_basic turnover_rate × G2 口径可对齐**：S2字段「turnover_rate」的分母（流通股本定义，S7为isST/amount定义）、百分数单位、除权/股本变动日处理是否可查明并与历史口径一致？源特异点：权限/积分与限速边界未核实。 | 字段定义原文存档（出处+存档时刻）+与历史口径逐项对照表（单位/分母/停牌语义/除权股本变动日）；历史基准引2916：百分数口径p50=1.6773、p99=20.5054。定义不明=未核实，不得事后乘100修正后直接过线。 | `source_id, gate_id, field_name, definition_source, definition_snapshot_time, unit, denominator_definition, suspension_semantics, ex_rights_handling, alignment_table_path, verdict` | 未核实=fail-closed：口径未查明不得进入影子 |
| S2 | G3 | **S2 Tushare daily_basic turnover_rate × G3 重叠段可回补**：S2能否回补2026-12-01..08（与local_v2_cache重叠，引2916）逐股比对「turnover_rate」？不能回补的降级理由是否已书面留痕？ | 重叠段原始文件（只增不改）+逐股比对结果（相对差>1%占比，2916通过线≤1%；相对差中位与>5%占比只作诊断不设线）。不能回补者证据降级：分布分位仅为弱证据代理，默认不启动、是否启动由主控另行裁决（2916）。 | `source_id, gate_id, overlap_range, raw_file_path, raw_file_hash, compared_rows, rel_diff_gt1pct_ratio, rel_diff_median, rel_diff_gt5pct_ratio, downgrade_reason, verdict` | 未核实=fail-closed：无重叠段证据默认不进影子/不启动 |
| S2 | G4 | **S2 Tushare daily_basic turnover_rate × G4 时点可留痕**：S2每日到货时刻能否记录到分钟、能否判定TO[s]在t日14:30（Asia/Shanghai）前到货且可读（内部目标s日21:00前，引2916）？S7同时点同判。 | 拉取起止时刻、原始文件落盘时刻（Asia/Shanghai，到分钟）、到货判定（≤t日14:30过/迟到不过）；无时刻证据=未核实=该日不过，不以「信号还没用」豁免。 | `source_id, gate_id, signal_date_s, trade_date_t, fetch_start_time, fetch_end_time, file_landing_time, arrival_deadline, arrival_verdict, evidence_path, verdict` | 未核实=fail-closed：无时刻证据该日不过、整轮重新计数 |
| S2 | G5 | **S2 Tushare daily_basic turnover_rate × G5 合规纪律**：S2核对/拉取过程是否守纪律：不绕过阻断、不重试风暴、不自动注册、不碰密钥进仓？源特异点：权限/积分与限速边界未核实。 | 403/429记录（时刻、请求数、停止动作）；无阻断时亦留「无403/429」记录。出现阻断立即停并记录，不换路绕过。 | `source_id, gate_id, check_time_asia_shanghai, http_status_or_error_code, request_count, stop_action, bypass_attempted, credential_in_repo, evidence_path, verdict` | 未核实/违规=fail-closed：立即停，该源本轮不得继续 |
| S2 | G6 | **S2 Tushare daily_basic turnover_rate × G6 伴随同步**：与S2绑定的S7（isST/amount）是否同源或异源同步接通、并与TO同过影子？（S7本行即核对自身与所选TO源同表同步。）新浪段amount/isST同为空、TO单独接通不够（2916引2906 F4）。 | S7覆盖漏斗与时点记录，与TO同表呈现（同信号日、同到货判定）；S7未通则TO全过也不启动。 | `source_id, gate_id, paired_source_id, signal_date_s, s7_coverage_funnel, s7_arrival_time, same_table_path, verdict` | 未核实=fail-closed：S7未通不启动纸面 |
| S3 | G1 | **S3 BaoStock turn × G1 可得性**：S3（BaoStock turn）是否已接通？权限/积分/限速边界是否清楚？能否按日拉全主板（宇宙3446，引2916）？源特异点：接通状态与限速边界未核实。 | 接通记录、单日请求数、限速/报错记录、覆盖漏斗（宇宙3446→有行→volume>0→turn有限）；403/429停并记录。文档宣称不算证据。 | `source_id, gate_id, check_time_asia_shanghai, access_status, permission_scope, rate_limit, request_count, http_status_or_error_code, coverage_funnel, evidence_path, verdict` | 未核实=fail-closed：该源不得进入影子 |
| S3 | G2 | **S3 BaoStock turn × G2 口径可对齐**：S3字段「turn」的分母（流通股本定义，S7为isST/amount定义）、百分数单位、除权/股本变动日处理是否可查明并与历史口径一致？源特异点：接通状态与限速边界未核实。 | 字段定义原文存档（出处+存档时刻）+与历史口径逐项对照表（单位/分母/停牌语义/除权股本变动日）；历史基准引2916：百分数口径p50=1.6773、p99=20.5054。定义不明=未核实，不得事后乘100修正后直接过线。 | `source_id, gate_id, field_name, definition_source, definition_snapshot_time, unit, denominator_definition, suspension_semantics, ex_rights_handling, alignment_table_path, verdict` | 未核实=fail-closed：口径未查明不得进入影子 |
| S3 | G3 | **S3 BaoStock turn × G3 重叠段可回补**：S3能否回补2026-12-01..08（与local_v2_cache重叠，引2916）逐股比对「turn」？不能回补的降级理由是否已书面留痕？ | 重叠段原始文件（只增不改）+逐股比对结果（相对差>1%占比，2916通过线≤1%；相对差中位与>5%占比只作诊断不设线）。不能回补者证据降级：分布分位仅为弱证据代理，默认不启动、是否启动由主控另行裁决（2916）。 | `source_id, gate_id, overlap_range, raw_file_path, raw_file_hash, compared_rows, rel_diff_gt1pct_ratio, rel_diff_median, rel_diff_gt5pct_ratio, downgrade_reason, verdict` | 未核实=fail-closed：无重叠段证据默认不进影子/不启动 |
| S3 | G4 | **S3 BaoStock turn × G4 时点可留痕**：S3每日到货时刻能否记录到分钟、能否判定TO[s]在t日14:30（Asia/Shanghai）前到货且可读（内部目标s日21:00前，引2916）？S7同时点同判。 | 拉取起止时刻、原始文件落盘时刻（Asia/Shanghai，到分钟）、到货判定（≤t日14:30过/迟到不过）；无时刻证据=未核实=该日不过，不以「信号还没用」豁免。 | `source_id, gate_id, signal_date_s, trade_date_t, fetch_start_time, fetch_end_time, file_landing_time, arrival_deadline, arrival_verdict, evidence_path, verdict` | 未核实=fail-closed：无时刻证据该日不过、整轮重新计数 |
| S3 | G5 | **S3 BaoStock turn × G5 合规纪律**：S3核对/拉取过程是否守纪律：不绕过阻断、不重试风暴、不自动注册、不碰密钥进仓？源特异点：接通状态与限速边界未核实。 | 403/429记录（时刻、请求数、停止动作）；无阻断时亦留「无403/429」记录。出现阻断立即停并记录，不换路绕过。 | `source_id, gate_id, check_time_asia_shanghai, http_status_or_error_code, request_count, stop_action, bypass_attempted, credential_in_repo, evidence_path, verdict` | 未核实/违规=fail-closed：立即停，该源本轮不得继续 |
| S3 | G6 | **S3 BaoStock turn × G6 伴随同步**：与S3绑定的S7（isST/amount）是否同源或异源同步接通、并与TO同过影子？（S7本行即核对自身与所选TO源同表同步。）新浪段amount/isST同为空、TO单独接通不够（2916引2906 F4）。 | S7覆盖漏斗与时点记录，与TO同表呈现（同信号日、同到货判定）；S7未通则TO全过也不启动。 | `source_id, gate_id, paired_source_id, signal_date_s, s7_coverage_funnel, s7_arrival_time, same_table_path, verdict` | 未核实=fail-closed：S7未通不启动纸面 |
| S4 | G1 | **S4 东财push2系换手字段 × G1 可得性**：S4（东财push2系换手字段）是否已接通？权限/积分/限速边界是否清楚？能否按日拉全主板（宇宙3446，引2916）？源特异点：有沙箱阻断前科（2916引2911）；重试须先守G5，阻断不绕过。 | 接通记录、单日请求数、限速/报错记录、覆盖漏斗（宇宙3446→有行→volume>0→换手字段（具体字段名未核实）有限）；403/429停并记录。文档宣称不算证据。 | `source_id, gate_id, check_time_asia_shanghai, access_status, permission_scope, rate_limit, request_count, http_status_or_error_code, coverage_funnel, evidence_path, verdict` | 未核实=fail-closed：该源不得进入影子 |
| S4 | G2 | **S4 东财push2系换手字段 × G2 口径可对齐**：S4字段「换手字段（具体字段名未核实）」的分母（流通股本定义，S7为isST/amount定义）、百分数单位、除权/股本变动日处理是否可查明并与历史口径一致？源特异点：有沙箱阻断前科（2916引2911）；重试须先守G5，阻断不绕过。 | 字段定义原文存档（出处+存档时刻）+与历史口径逐项对照表（单位/分母/停牌语义/除权股本变动日）；历史基准引2916：百分数口径p50=1.6773、p99=20.5054。定义不明=未核实，不得事后乘100修正后直接过线。 | `source_id, gate_id, field_name, definition_source, definition_snapshot_time, unit, denominator_definition, suspension_semantics, ex_rights_handling, alignment_table_path, verdict` | 未核实=fail-closed：口径未查明不得进入影子 |
| S4 | G3 | **S4 东财push2系换手字段 × G3 重叠段可回补**：S4能否回补2026-12-01..08（与local_v2_cache重叠，引2916）逐股比对「换手字段（具体字段名未核实）」？不能回补的降级理由是否已书面留痕？ | 重叠段原始文件（只增不改）+逐股比对结果（相对差>1%占比，2916通过线≤1%；相对差中位与>5%占比只作诊断不设线）。不能回补者证据降级：分布分位仅为弱证据代理，默认不启动、是否启动由主控另行裁决（2916）。 | `source_id, gate_id, overlap_range, raw_file_path, raw_file_hash, compared_rows, rel_diff_gt1pct_ratio, rel_diff_median, rel_diff_gt5pct_ratio, downgrade_reason, verdict` | 未核实=fail-closed：无重叠段证据默认不进影子/不启动 |
| S4 | G4 | **S4 东财push2系换手字段 × G4 时点可留痕**：S4每日到货时刻能否记录到分钟、能否判定TO[s]在t日14:30（Asia/Shanghai）前到货且可读（内部目标s日21:00前，引2916）？S7同时点同判。 | 拉取起止时刻、原始文件落盘时刻（Asia/Shanghai，到分钟）、到货判定（≤t日14:30过/迟到不过）；无时刻证据=未核实=该日不过，不以「信号还没用」豁免。 | `source_id, gate_id, signal_date_s, trade_date_t, fetch_start_time, fetch_end_time, file_landing_time, arrival_deadline, arrival_verdict, evidence_path, verdict` | 未核实=fail-closed：无时刻证据该日不过、整轮重新计数 |
| S4 | G5 | **S4 东财push2系换手字段 × G5 合规纪律**：S4核对/拉取过程是否守纪律：不绕过阻断、不重试风暴、不自动注册、不碰密钥进仓？源特异点：有沙箱阻断前科（2916引2911）；重试须先守G5，阻断不绕过。 | 403/429记录（时刻、请求数、停止动作）；无阻断时亦留「无403/429」记录。出现阻断立即停并记录，不换路绕过。 | `source_id, gate_id, check_time_asia_shanghai, http_status_or_error_code, request_count, stop_action, bypass_attempted, credential_in_repo, evidence_path, verdict` | 未核实/违规=fail-closed：立即停，该源本轮不得继续 |
| S4 | G6 | **S4 东财push2系换手字段 × G6 伴随同步**：与S4绑定的S7（isST/amount）是否同源或异源同步接通、并与TO同过影子？（S7本行即核对自身与所选TO源同表同步。）新浪段amount/isST同为空、TO单独接通不够（2916引2906 F4）。 | S7覆盖漏斗与时点记录，与TO同表呈现（同信号日、同到货判定）；S7未通则TO全过也不启动。 | `source_id, gate_id, paired_source_id, signal_date_s, s7_coverage_funnel, s7_arrival_time, same_table_path, verdict` | 未核实=fail-closed：S7未通不启动纸面 |
| S5 | G1 | **S5 交易所/行情商日线接口换手字段 × G1 可得性**：S5（交易所/行情商日线接口换手字段）是否已接通？权限/积分/限速边界是否清楚？能否按日拉全主板（宇宙3446，引2916）？源特异点：具体接口未定，先定接口再逐门核对；未定接口前各门均为未核实。 | 接通记录、单日请求数、限速/报错记录、覆盖漏斗（宇宙3446→有行→volume>0→换手字段（具体接口未定）有限）；403/429停并记录。文档宣称不算证据。 | `source_id, gate_id, check_time_asia_shanghai, access_status, permission_scope, rate_limit, request_count, http_status_or_error_code, coverage_funnel, evidence_path, verdict` | 未核实=fail-closed：该源不得进入影子 |
| S5 | G2 | **S5 交易所/行情商日线接口换手字段 × G2 口径可对齐**：S5字段「换手字段（具体接口未定）」的分母（流通股本定义，S7为isST/amount定义）、百分数单位、除权/股本变动日处理是否可查明并与历史口径一致？源特异点：具体接口未定，先定接口再逐门核对；未定接口前各门均为未核实。 | 字段定义原文存档（出处+存档时刻）+与历史口径逐项对照表（单位/分母/停牌语义/除权股本变动日）；历史基准引2916：百分数口径p50=1.6773、p99=20.5054。定义不明=未核实，不得事后乘100修正后直接过线。 | `source_id, gate_id, field_name, definition_source, definition_snapshot_time, unit, denominator_definition, suspension_semantics, ex_rights_handling, alignment_table_path, verdict` | 未核实=fail-closed：口径未查明不得进入影子 |
| S5 | G3 | **S5 交易所/行情商日线接口换手字段 × G3 重叠段可回补**：S5能否回补2026-12-01..08（与local_v2_cache重叠，引2916）逐股比对「换手字段（具体接口未定）」？不能回补的降级理由是否已书面留痕？ | 重叠段原始文件（只增不改）+逐股比对结果（相对差>1%占比，2916通过线≤1%；相对差中位与>5%占比只作诊断不设线）。不能回补者证据降级：分布分位仅为弱证据代理，默认不启动、是否启动由主控另行裁决（2916）。 | `source_id, gate_id, overlap_range, raw_file_path, raw_file_hash, compared_rows, rel_diff_gt1pct_ratio, rel_diff_median, rel_diff_gt5pct_ratio, downgrade_reason, verdict` | 未核实=fail-closed：无重叠段证据默认不进影子/不启动 |
| S5 | G4 | **S5 交易所/行情商日线接口换手字段 × G4 时点可留痕**：S5每日到货时刻能否记录到分钟、能否判定TO[s]在t日14:30（Asia/Shanghai）前到货且可读（内部目标s日21:00前，引2916）？S7同时点同判。 | 拉取起止时刻、原始文件落盘时刻（Asia/Shanghai，到分钟）、到货判定（≤t日14:30过/迟到不过）；无时刻证据=未核实=该日不过，不以「信号还没用」豁免。 | `source_id, gate_id, signal_date_s, trade_date_t, fetch_start_time, fetch_end_time, file_landing_time, arrival_deadline, arrival_verdict, evidence_path, verdict` | 未核实=fail-closed：无时刻证据该日不过、整轮重新计数 |
| S5 | G5 | **S5 交易所/行情商日线接口换手字段 × G5 合规纪律**：S5核对/拉取过程是否守纪律：不绕过阻断、不重试风暴、不自动注册、不碰密钥进仓？源特异点：具体接口未定，先定接口再逐门核对；未定接口前各门均为未核实。 | 403/429记录（时刻、请求数、停止动作）；无阻断时亦留「无403/429」记录。出现阻断立即停并记录，不换路绕过。 | `source_id, gate_id, check_time_asia_shanghai, http_status_or_error_code, request_count, stop_action, bypass_attempted, credential_in_repo, evidence_path, verdict` | 未核实/违规=fail-closed：立即停，该源本轮不得继续 |
| S5 | G6 | **S5 交易所/行情商日线接口换手字段 × G6 伴随同步**：与S5绑定的S7（isST/amount）是否同源或异源同步接通、并与TO同过影子？（S7本行即核对自身与所选TO源同表同步。）新浪段amount/isST同为空、TO单独接通不够（2916引2906 F4）。 | S7覆盖漏斗与时点记录，与TO同表呈现（同信号日、同到货判定）；S7未通则TO全过也不启动。 | `source_id, gate_id, paired_source_id, signal_date_s, s7_coverage_funnel, s7_arrival_time, same_table_path, verdict` | 未核实=fail-closed：S7未通不启动纸面 |
| S6 | G1 | **S6 自算volume/流通股本×100 × G1 可得性**：S6（自算volume/流通股本×100）是否已接通？权限/积分/限速边界是否清楚？能否按日拉全主板（宇宙3446，引2916）？源特异点：问题转移到逐日流通股本源，该源同样未接通；分母时点须单独核对。 | 接通记录、单日请求数、限速/报错记录、覆盖漏斗（宇宙3446→有行→volume>0→自算TO（volume/流通股本×100）有限）；403/429停并记录。文档宣称不算证据。 | `source_id, gate_id, check_time_asia_shanghai, access_status, permission_scope, rate_limit, request_count, http_status_or_error_code, coverage_funnel, evidence_path, verdict` | 未核实=fail-closed：该源不得进入影子 |
| S6 | G2 | **S6 自算volume/流通股本×100 × G2 口径可对齐**：S6字段「自算TO（volume/流通股本×100）」的分母（流通股本定义，S7为isST/amount定义）、百分数单位、除权/股本变动日处理是否可查明并与历史口径一致？源特异点：问题转移到逐日流通股本源，该源同样未接通；分母时点须单独核对。 | 字段定义原文存档（出处+存档时刻）+与历史口径逐项对照表（单位/分母/停牌语义/除权股本变动日）；历史基准引2916：百分数口径p50=1.6773、p99=20.5054。定义不明=未核实，不得事后乘100修正后直接过线。 | `source_id, gate_id, field_name, definition_source, definition_snapshot_time, unit, denominator_definition, suspension_semantics, ex_rights_handling, alignment_table_path, verdict` | 未核实=fail-closed：口径未查明不得进入影子 |
| S6 | G3 | **S6 自算volume/流通股本×100 × G3 重叠段可回补**：S6能否回补2026-12-01..08（与local_v2_cache重叠，引2916）逐股比对「自算TO（volume/流通股本×100）」？不能回补的降级理由是否已书面留痕？ | 重叠段原始文件（只增不改）+逐股比对结果（相对差>1%占比，2916通过线≤1%；相对差中位与>5%占比只作诊断不设线）。不能回补者证据降级：分布分位仅为弱证据代理，默认不启动、是否启动由主控另行裁决（2916）。 | `source_id, gate_id, overlap_range, raw_file_path, raw_file_hash, compared_rows, rel_diff_gt1pct_ratio, rel_diff_median, rel_diff_gt5pct_ratio, downgrade_reason, verdict` | 未核实=fail-closed：无重叠段证据默认不进影子/不启动 |
| S6 | G4 | **S6 自算volume/流通股本×100 × G4 时点可留痕**：S6每日到货时刻能否记录到分钟、能否判定TO[s]在t日14:30（Asia/Shanghai）前到货且可读（内部目标s日21:00前，引2916）？S7同时点同判。 | 拉取起止时刻、原始文件落盘时刻（Asia/Shanghai，到分钟）、到货判定（≤t日14:30过/迟到不过）；无时刻证据=未核实=该日不过，不以「信号还没用」豁免。 | `source_id, gate_id, signal_date_s, trade_date_t, fetch_start_time, fetch_end_time, file_landing_time, arrival_deadline, arrival_verdict, evidence_path, verdict` | 未核实=fail-closed：无时刻证据该日不过、整轮重新计数 |
| S6 | G5 | **S6 自算volume/流通股本×100 × G5 合规纪律**：S6核对/拉取过程是否守纪律：不绕过阻断、不重试风暴、不自动注册、不碰密钥进仓？源特异点：问题转移到逐日流通股本源，该源同样未接通；分母时点须单独核对。 | 403/429记录（时刻、请求数、停止动作）；无阻断时亦留「无403/429」记录。出现阻断立即停并记录，不换路绕过。 | `source_id, gate_id, check_time_asia_shanghai, http_status_or_error_code, request_count, stop_action, bypass_attempted, credential_in_repo, evidence_path, verdict` | 未核实/违规=fail-closed：立即停，该源本轮不得继续 |
| S6 | G6 | **S6 自算volume/流通股本×100 × G6 伴随同步**：与S6绑定的S7（isST/amount）是否同源或异源同步接通、并与TO同过影子？（S7本行即核对自身与所选TO源同表同步。）新浪段amount/isST同为空、TO单独接通不够（2916引2906 F4）。 | S7覆盖漏斗与时点记录，与TO同表呈现（同信号日、同到货判定）；S7未通则TO全过也不启动。 | `source_id, gate_id, paired_source_id, signal_date_s, s7_coverage_funnel, s7_arrival_time, same_table_path, verdict` | 未核实=fail-closed：S7未通不启动纸面 |
| S7 | G1 | **S7 伴随isST/amount逐日源 × G1 可得性**：S7（伴随isST/amount逐日源）是否已接通？权限/积分/限速边界是否清楚？能否按日拉全主板（宇宙3446，引2916）？源特异点：不是TO替代源，是与任一TO源绑定的伴随必备项；未通则TO全过也不启动。 | 接通记录、单日请求数、限速/报错记录、覆盖漏斗（宇宙3446→有行→volume>0→isST/amount（非TO字段）有限）；403/429停并记录。文档宣称不算证据。 | `source_id, gate_id, check_time_asia_shanghai, access_status, permission_scope, rate_limit, request_count, http_status_or_error_code, coverage_funnel, evidence_path, verdict` | 未核实=fail-closed：该源不得进入影子 |
| S7 | G2 | **S7 伴随isST/amount逐日源 × G2 口径可对齐**：S7字段「isST/amount（非TO字段）」的分母（流通股本定义，S7为isST/amount定义）、百分数单位、除权/股本变动日处理是否可查明并与历史口径一致？源特异点：不是TO替代源，是与任一TO源绑定的伴随必备项；未通则TO全过也不启动。 | 字段定义原文存档（出处+存档时刻）+与历史口径逐项对照表（单位/分母/停牌语义/除权股本变动日）；历史基准引2916：百分数口径p50=1.6773、p99=20.5054。定义不明=未核实，不得事后乘100修正后直接过线。 | `source_id, gate_id, field_name, definition_source, definition_snapshot_time, unit, denominator_definition, suspension_semantics, ex_rights_handling, alignment_table_path, verdict` | 未核实=fail-closed：口径未查明不得进入影子 |
| S7 | G3 | **S7 伴随isST/amount逐日源 × G3 重叠段可回补**：S7能否回补2026-12-01..08（与local_v2_cache重叠，引2916）逐股比对「isST/amount（非TO字段）」？不能回补的降级理由是否已书面留痕？ | 重叠段原始文件（只增不改）+逐股比对结果（相对差>1%占比，2916通过线≤1%；相对差中位与>5%占比只作诊断不设线）。不能回补者证据降级：分布分位仅为弱证据代理，默认不启动、是否启动由主控另行裁决（2916）。 | `source_id, gate_id, overlap_range, raw_file_path, raw_file_hash, compared_rows, rel_diff_gt1pct_ratio, rel_diff_median, rel_diff_gt5pct_ratio, downgrade_reason, verdict` | 未核实=fail-closed：无重叠段证据默认不进影子/不启动 |
| S7 | G4 | **S7 伴随isST/amount逐日源 × G4 时点可留痕**：S7每日到货时刻能否记录到分钟、能否判定TO[s]在t日14:30（Asia/Shanghai）前到货且可读（内部目标s日21:00前，引2916）？S7同时点同判。 | 拉取起止时刻、原始文件落盘时刻（Asia/Shanghai，到分钟）、到货判定（≤t日14:30过/迟到不过）；无时刻证据=未核实=该日不过，不以「信号还没用」豁免。 | `source_id, gate_id, signal_date_s, trade_date_t, fetch_start_time, fetch_end_time, file_landing_time, arrival_deadline, arrival_verdict, evidence_path, verdict` | 未核实=fail-closed：无时刻证据该日不过、整轮重新计数 |
| S7 | G5 | **S7 伴随isST/amount逐日源 × G5 合规纪律**：S7核对/拉取过程是否守纪律：不绕过阻断、不重试风暴、不自动注册、不碰密钥进仓？源特异点：不是TO替代源，是与任一TO源绑定的伴随必备项；未通则TO全过也不启动。 | 403/429记录（时刻、请求数、停止动作）；无阻断时亦留「无403/429」记录。出现阻断立即停并记录，不换路绕过。 | `source_id, gate_id, check_time_asia_shanghai, http_status_or_error_code, request_count, stop_action, bypass_attempted, credential_in_repo, evidence_path, verdict` | 未核实/违规=fail-closed：立即停，该源本轮不得继续 |
| S7 | G6 | **S7 伴随isST/amount逐日源 × G6 伴随同步**：与S7绑定的S7（isST/amount）是否同源或异源同步接通、并与TO同过影子？（S7本行即核对自身与所选TO源同表同步。）新浪段amount/isST同为空、TO单独接通不够（2916引2906 F4）。 | S7覆盖漏斗与时点记录，与TO同表呈现（同信号日、同到货判定）；S7未通则TO全过也不启动。 | `source_id, gate_id, paired_source_id, signal_date_s, s7_coverage_funnel, s7_arrival_time, same_table_path, verdict` | 未核实=fail-closed：S7未通不启动纸面 |

注：上表42格当前状态全部为unverified（本项未接通、未抓取、未核对任一源）；表中「所需证据」是执行时要留的证据清单，不是已取得的证据。S5具体接口未定、S6逐日流通股本源未接通、S4有沙箱阻断前科，均引2916，未核实细节不补写。

## 二、梯队执行顺序（2916：仅流程优先级、非可用性断言）

| 顺序 | 源 | 理由（引2916） |
|---|---|---|
| 第一梯队 | S1 local_v2_cache原渠道续供 | 若渠道可查明，口径风险最低——即历史口径本身，但是否同渠道未核实 |
| 第二梯队 | S2 Tushare daily_basic turnover_rate、S3 BaoStock turn | 结构化日线字段、验收路径清晰 |
| 第三梯队 | S5 交易所/行情商日线接口换手字段 | 具体接口未定，先定接口 |
| 第四梯队 | S6 自算volume/流通股本×100 | 把问题转移到逐日流通股本源，该源同样未接通 |
| 第五梯队 | S4 东财push2系换手字段 | 阻断前科、重试成本最高 |
| 绑定伴随（不入梯队） | S7 伴随isST/amount逐日源 | 与任一TO源绑定同步核对（G6）；未通则TO全过也不启动 |

执行规则（2916）：按梯队逐个过G1–G6，首个全过硬门者进影子；影子不过则修源或顺梯队换源、5日重新计数；不并行多源影子抢跑、不预设任一源可用；最终选源由主控定。本清单只排桌面核对顺序，不授权抓取——抓取启动与通过线冻结确认待主控（2916未核实项）。

## 三、证据留痕格式模板

每源每门至少一条留痕记录；影子期逐日记录沿用同一模板。字段清单：

| 字段 | 含义 | 必填条件 |
|---|---|---|
| `record_id` | 留痕记录唯一编号（源-门-日期-序号） | 每条必填 |
| `source_id` | S1-S7之一 | 每条必填 |
| `gate_id` | G1-G6之一 | 每条必填 |
| `check_date` | 桌面核对日期 | 每条必填 |
| `check_time_asia_shanghai` | 核对时刻（Asia/Shanghai，到分钟） | 每条必填 |
| `checker` | 核对执行者 | 每条必填 |
| `question_version` | 核对问题版本（本清单2921/2916门定义版本） | 每条必填 |
| `evidence_type` | 证据类型：接通记录/定义原文/原始文件/比对结果/时刻记录/报错记录 | 每条必填 |
| `evidence_path_or_url` | 证据文件路径或出处链接 | 有证据时必填；无证据写「无」 |
| `evidence_snapshot_time` | 证据存档/快照时刻 | 有证据时必填 |
| `raw_file_path` | 原始数据文件路径（只增不改） | 涉及拉取时必填 |
| `raw_file_hash` | 原始文件哈希（防事后改动） | 涉及拉取时必填 |
| `request_count` | 单次/单日请求数 | 涉及拉取时必填 |
| `http_status_or_error_code` | HTTP状态或报错码；403/429单列 | 涉及拉取时必填；无报错写「无」 |
| `fetch_start_time` | 拉取开始时刻（Asia/Shanghai） | 涉及拉取时必填 |
| `fetch_end_time` | 拉取结束时刻（Asia/Shanghai） | 涉及拉取时必填 |
| `file_landing_time` | 原始文件落盘时刻（到货判定依据） | 涉及拉取时必填 |
| `signal_date_s` | 信号日s（s=t-1，2916冻结口径） | 影子/时点记录必填 |
| `trade_date_t` | 交易日t（14:30线所在日） | 影子/时点记录必填 |
| `coverage_funnel` | 覆盖漏斗：宇宙3446→有行→volume>0→TO有限（S7同漏斗） | 覆盖类证据必填 |
| `field_name` | 核对字段名（如turnover_rate/turn/isST/amount） | 口径类证据必填 |
| `definition_source` | 字段定义原文出处 | G2必填 |
| `unit` | 单位（百分数/小数，未查明写未核实） | G2必填 |
| `denominator_definition` | 分母/流通股本定义（未查明写未核实） | G2必填 |
| `overlap_range` | 重叠段区间（2026-12-01..08，引2916） | G3必填 |
| `rel_diff_gt1pct_ratio` | 重叠段逐股相对差>1%占比 | G3必填 |
| `verdict` | 判定：pass/fail/unverified（三选一） | 每条必填 |
| `unverified_reason` | 未核实原因（verdict=unverified时） | 未核实时必填 |
| `next_action` | 下一步：补证据/换源/停/进影子（须六门全pass） | 每条必填 |
| `reviewer` | 复核者（与checker分开时填） | 复核时必填 |
| `freeze_version` | 通过线/判据冻结版本（2916建议值，抓取前冻结） | 每条必填 |

留痕纪律：①判定pass必须填evidence_path_or_url，无证据只能unverified并填unverified_reason；②原始文件只增不改并记raw_file_hash；③时刻一律Asia/Shanghai、到分钟；④403/429如实记http_status_or_error_code并立即停，不删记录、不换路绕过；⑤不推令牌/密码/邮件/持仓进留痕，密钥不进仓；⑥判据/通过线版本记freeze_version，冻结后不降线、不扫阈值、不换判定方式重跑救活（2916）。

单条记录示例（占位示意，非实测；数值未核实）：`record_id=S2-G1-YYYYMMDD-01, source_id=S2, gate_id=G1, check_time_asia_shanghai=未核实, evidence_type=无, evidence_path_or_url=无, verdict=unverified, unverified_reason=未接通未核对, next_action=待主控授权后补证据, freeze_version=2916建议值待冻结`。

## 四、fail-closed规则

- 缺证据=未核实=不过：任一门unverified或fail，该源不得进入影子；不以文档宣称、经验、推测代替实测证据（2916）。
- S7未通则TO全过也不启动；无重叠段（G3）证据默认不启动，分布分位弱证据代理是否可启动由主控另行裁决（2916）。
- 403/429立即停并记录：不绕过阻断、不重试风暴、不自动注册、不碰密钥进仓（G5）。
- 时点无证据=该日不过：TO[s]与S7均须t日14:30前到货且可读并留痕，迟到整轮5日重新计数（2916）。
- 影子不过不启动纸面：每日纸面记「数据缺失未启动」；不生成候选名单、不记纸面成交、不回填断供期成交（2916影子禁区）。
- 报告门槛：本项是数据选源清单、不是策略过线判定；即使将来影子全过也只恢复纸面启动资格，不构成策略过线候选；formal_pass=0，只报过线候选、没过线只写文件不打扰。
- 纸面only，不动真钱、不下单；不推令牌/密码/邮件/持仓。

## P2固定表

| 项目 | 2921（本项：TO选源执行清单） |
|---|---|
| 样本数 | 本项无回测/无抓取：核对表42格（7源×6门）、留痕字段31个；候选源7项未核实+1排除（S0，引2916）、已核实可用0；纸面0笔 |
| 区间 | 引2916：重叠段2026-12-01..08；影子为未来连续5交易日（未执行，日期未核实）；本项核对执行日期未核实 |
| 宇宙与ST/退市口径 | 主板3446、PIT isST（2916转述2899冻结）；S7 isST/amount未核实；退市覆盖未核实 |
| 入场与离场时点 | 信号s=t-1、TO[s]须t日14:30前可得（2916冻结口径，本项未改、未启动）；离场口径本项不适用/未核实 |
| 事件层（0.5%） | 不适用：本项只做清单不算收益 |
| 成本0.25%/0.5%/1%三列（中位） | 不适用：无回测，三列均未核实 |
| 终值中位p10 p90（0.5%） | 不适用/未核实：无回测 |
| 最大回撤（0.5%） | 不适用/未核实：无回测 |
| 两段（0.5%） | 不适用/未核实：无回测 |
| 逐年（0.5%） | 不适用/未核实：无回测 |
| 按周等权t | 不适用/未核实：无回测 |
| 对照组及差值 | 不适用：对照为历史口径基准（p50=1.6773等，引2916），非收益对照组 |
| 滚动样本外 | 真OOS=纸面队列0笔且启动BLOCKED；本清单为桌面核对准备，非收益样本外 |
| 五线/分半 | 本项不判策略、不报过线；formal_pass=0 |
| 结论一句 | G1–G6已转S1–S7逐源42格核对表+留痕模板+梯队顺序+fail-closed，执行未启动、纸面维持BLOCKED，formal_pass=0 |

可复跑命令：`python research/helper/2921_TO选源执行清单/run.py`（自包含校验7源×6门=42格齐、留痕字段齐并打印key=value含formal_pass=0，秒级；不抓取、不算收益）

## 未核实与下一步

- 未核实：S1–S7全部可得性/口径/时点/限速（本项未接通、未抓取、未桌面核对任一源）、S5具体接口、S6逐日流通股本源、通过线冻结确认（待主控）、退市覆盖。
- 下一步：主控确认通过线冻结并授权抓取后，按梯队逐源逐门填本表留痕→首个六门全pass者做重叠段比对→5日影子→全过才按2916所引2906 F1–F7启动纸面；此前每日记「数据缺失未启动」。
- 只新增research/helper/2921_TO选源执行清单/（本地交付，父级统一推送），不改已有文件、不改HELPER_TODO。
