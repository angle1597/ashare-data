# 1171 SUMMARY补1162-1166 溯源核对：关键数字须逐字出现在对应原项 report.md 摘录（下方 EXCERPTS，逐字复制自 PAT get-file 原文）且出现在更新后 SUMMARY.md；另核行数59->64、五行在位、正式过线0。
import os
CHECKS={'1162_eps-exbest5-narrowpeak-loo.md': ['0.5682', '0.4572', '0.4805', '0.4952', '0.3904', '0.1423'], '1163_w4-deferred9-excess-pertrade.md': ['9/9', '-0.4603', '-0.7758', '-0.3155', '0.4067'], '1164_cold-eps-202404-fe-entryday-weights.md': ['-0.0700', '22.88%', '25.88%', '-0.0792..-0.0629'], '1165_paper-1214-precheck.md': ['checks=10', 'pass=6', 'fail=0', 'unverified=4'], '1166_summary-add-1157-1161.md': ['54行→59行', '36个', 'fails=0']}
EXCERPTS={'1162_eps-exbest5-narrowpeak-loo.md': '# 1162 eps两腿剔最好5%窄峰敏感性：1157恐慌2024三笔逐一留一（LOO-A恢复一笔、剔6→剔5，0.5%）后2024被剔份额由0.5682降至sz002016恢复后0.4572／sz002786恢复后0.4805／sz002888恢复后0.4952，三次仍以2024为最大年，恐慌腿终值由1.1976升至1.3540／1.2834／1.3060，eps两腿全剔终值中位由0.9828升至1.0487／1.0152／1.0251、两腿2024份额中位由0.2790降至0.2114／0.2354／0.2369；即单笔留一削峰约0.0730–0.1110但不翻峰，恢复2024-02-06同日两笔份额降至0.3904、恢复三笔降至0.1423且最大年转2022，窄峰是三笔/两入场日的合力而非单笔独占，只描述无过线（纸面研究，不下单）', '1163_w4-deferred9-excess-pertrade.md': '# 1163 W4顺延9笔选股放大逐笔：9/9超额为负、合计-0.4603，同期等权仅解释seg合计的0.4067——放大不是2024-02-27簇独有，2026年3笔超额均值-0.0621为逐年最差、最大单笔超额sh600367 -0.1084发生在等权为正（+0.0039）的窗口——只描述，不改规则、无过线（纸面研究，不下单）\n| 成本0.25%/0.5%/1%终值中位 | 4.8644/3.4146/1.6782 | 无新曲线；事件级 seg 合计 -0.7758（RECON1163 对账 1154 全过）、等权合计 -0.3155、超额合计 -0.4603、超额均值 -0.0511 | 等权 seg 逐笔均值合计 -0.3155（簇窗口按 4 笔计 4 次；6 窗口去重合计 -0.2457）；成本不适用（对数分解），未核实 |', '1164_cold-eps-202404-fe-entryday-weights.md': '仓库目录建议：`1164_cold-eps-202404-fe-entryday-weights`。纸面研究，不下单。trials=1（本描述项），只把 1159 的 2024-04 同日固定效应 -0.0700（W=95.0835、5 个双边日＋1 个单边日）按入场日展开权重与贡献，判单日独占还是整月，不立过滤、不扫阈值。锚点复现：2024-04 被剔 160 格含尾 61 格、保留 242 格含尾 7 格；全2024双边日 73 日、W=377.3109、dateFE -0.0185；4月双边日 5 日、W=95.0835、FE -0.0700、日差范围 -0.0792..-0.0629，与 1159 断言一致（ANCHOR1164）；逐日贡献和重构 4月 FE -0.0700、逐日对全2024贡献和 -0.0176 与 1159 的 4月贡献一致（DECOMP1164，断言通过）。组合腿数字原样复制 1159（源 1155/1149/1144，本项未重跑引擎，P2SRC1164），本项只重算 4月候选层逐入场日。\n# 1164 冷门 eps 被剔 2024-04 同日 FE 入场日权重：整月（实为 04-01..04-10 五个入场日）均匀贡献、非单日独占——最大日 04-03 权重 22.88%/贡献份额 25.88%，五日日差全负 -0.0792..-0.0629，逐日剔一 FE 仅 -0.0718..-0.0673，只描述不立过滤', '1165_paper-1214-precheck.md': '判定行（output.txt）：`summary checks=10 pass=6 fail=0 unverified=4`；`verdict precheck=NOT_READY_UNVERIFIED holdings=2_open free_slots=6 last_signal=2026-12-09_pool0 blockers=data_2026-12-11_signal+real_0925_auction+trigger real_0925=unverified no_rule_change=True repo_writes=none`。', '1166_summary-add-1157-1161.md': '# 1166 SUMMARY补1157–1161：五项结论补入总表（54行→59行），36个关键数字逐字溯源各report.md全过（fails=0），正式过线候选仍为0（无）（纸面研究，不下单）'}
ROWS=['| 1162 | 恐慌2024窄峰单笔留一不翻峰、三笔合力，只描述 | 2024份额0.5682→恢复一笔0.4572/0.4805/0.4952、恢复同日两笔0.3904、恢复三笔0.1423 | 记账剔除非重跑；伪样本外，真样本外未核实 |', '| 1163 | W4顺延9笔超额全负、选股放大非簇独有，只描述不改规则 | 9/9超额为负、超额合计-0.4603、seg合计-0.7758、等权合计-0.3155仅解释0.4067 | 事件级对数分解非可交易收益；竞价成交与真样本外未核实 |', '| 1164 | eps被剔2024-04 FE五入场日均匀贡献，只描述不立过滤 | 4月FE -0.0700、最大日权重22.88%/贡献份额25.88%、五日日差-0.0792..-0.0629 | 4月按被剔尾选出量级上偏；格间重叠非独立；不立过滤 |', '| 1165 | 12-14前置未就绪，不得编候选 | checks=10 pass=6 fail=0 unverified=4；持仓2只、空槽6 | 真实9:25竞价/2026-12-11信号数据未核实；不宣称系统就绪，无候选 |', '| 1166 | SUMMARY补1157–1161结论入总表，溯源全过 | 总表54行→59行；36个关键数字溯源fails=0 | 汇总核对无新回测；正式过线仍0 |']
here=os.path.dirname(os.path.abspath(__file__))
cand=[os.path.join(here,"SUMMARY.md"),os.path.join(here,"..","SUMMARY.md")]
path=next((p for p in cand if os.path.exists(p)),cand[0])
summary=open(path).read()
fails=0; n=0
for f,toks in CHECKS.items():
    for t in toks:
        n+=1
        ok_src=t in EXCERPTS[f]; ok_sum=t in summary
        print(f"CHECK {f} token={t} in_source={ok_src} in_summary={ok_sum}")
        if not (ok_src and ok_sum): fails+=1
for r in ROWS:
    n+=1; ok=r in summary; print(f"ROW in_summary={ok} {r.split('|')[1].strip()}")
    if not ok: fails+=1
data=[l for l in summary.splitlines() if l.startswith("| ") and not l.startswith("| 来源")]
print(f"rows={len(data)} expected=64")
if len(data)!=64: fails+=1
for phrase in ["正式过线候选：**0**","正式过线仍为0（无）","1171补1162–1166"]:
    n+=1; ok=phrase in summary; print(f"PHRASE {phrase} ok={ok}")
    if not ok: fails+=1
print(f"RESULT1171 checks={n} fails={fails} formal_pass=0 new_backtest=none rows=59->64")
