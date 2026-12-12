# 1176 SUMMARY补1167-1171 溯源核对：关键数字须逐字出现在对应原项 report.md 摘录（下方 EXCERPTS，逐字复制自本地 report.md 原文行）且出现在更新后 SUMMARY.md；另核行数64->69、五行在位、正式过线0。
import os
CHECKS={'1167_w4-deferred-excess-entry-features.md': ['0.9657', '0.3688', '0.3537', '+0.5919', '-0.8290', '-0.7299'], '1168_cold-eps-202404-window-dedup-fe.md': ['397', '123', '69.02%', '-0.0739', '-0.0700', '57.69%'], '1169_1211-signal-data-landed-check.md': ['3191', 'amount/isST/turnover全空', 'cold_2026-12-11.json', '404'], '1170_eps-exbest5-restore3-yearly.md': ['0.9828', '1.1350', '1.1976', '1.5921', '0.1423'], '1171_summary-add-1162-1166.md': ['59行→64行', '22个', 'fails=0']}
EXCERPTS={'1167_w4-deferred-excess-entry-features.md': '# 1167 W4顺延放大与入场特征：9笔超额与开盘比/rp60相关仅-0.3668/-0.4418（Pearson，n=9）、顺延9笔开盘比均值0.9657与全部255信号相同、rp60均值0.3688对0.3537无极端化，持有段上入场日内9/9为正（合计+0.5919）、隔夜9/9为负（合计-0.8290）、离场日内合计+0.4217反弹仍补不回——只描述不立过滤、无过线（纸面研究，不下单）\n- 分段超额（对同段等权，TRADE1167 行）：入场日内超额合计 +0.4902（8/9 为正，仅 sh600243 -0.0162）、隔夜超额合计 -0.7299（9/9 为负）、中间日日内超额合计 -0.3138（7/9 为负；即 1163 收盘顺延 8 笔日内超额 -0.3138，开盘顺延笔本项中间日记 0、其 1163 日内超额 +0.0447 在本项归离场日内超额）、离场日内超额合计 +0.3418（9/9 为正）。', '1168_cold-eps-202404-window-dedup-fe.md': '# 1168 冷门 eps 被剔 2024-04 五入场日窗口去重：397 格仅 123 只股票、重复格占 69.02%，预先声明「同股只留首次」去重后同日 FE -0.0739（原 -0.0700），量级未被重复计数撑大——但去重权重 57.69% 压在 04-01、后两日仅剩 4/8 格，只描述不立过滤', '1169_1211-signal-data-landed-check.md': '| 宇宙与 ST/退市口径 | 文件为3446主板v2宇宙（manifest口径，未改）；但12-11行isST全空（3191/3191），点时ST口径在12-11未落地 |\n| 结论一句 | 12-11日线本地已落地（3191行，OHLCV齐）但amount/isST/turnover全空且未入仓库，cold_2026-12-11.json本地与仓库均无（404证据）——1165的4项未核实只解除「日线有无」一半，信号生成仍阻塞。 |', '1170_eps-exbest5-restore3-yearly.md': '# 1170 eps两腿剔最好5%恢复恐慌2024三笔后逐年/两段：0.5%下仅恢复sz002016/sz002786/sz002888（其余剔除不变）后eps两腿终值中位全剔0.9828→1.1350（配对比全剔1.1549、比基线2.1780为0.5269、30/30种子>1、0/30≥2、回撤-0.2769），恐慌腿1.1976→1.5921（基线2.2082），恐慌剩余被剔2024份额复核0.1423（总0.3271、2024 0.0465，最大年转2022份额0.4245），两腿剩余被剔份额中位2021–2026为0.2253/0.2500/0.0425/0.1059/0.2251/0.1244、两段0.5297/0.4703，只描述无过线（纸面研究，不下单）', '1171_summary-add-1162-1166.md': '# 1171 SUMMARY补1162–1166：五项结论补入总表（59行→64行），22个关键数字逐字溯源各report.md全过（fails=0），正式过线候选仍为0（无）（纸面研究，不下单）'}
ROWS=['| 1167 | W4顺延入场特征不极端、放大在隔夜段，只描述不立过滤 | 顺延9笔开盘比均值0.9657与全部255信号相同、rp60均值0.3688对0.3537；入场日内合计+0.5919、隔夜合计-0.8290、隔夜超额-0.7299 | n=9含单日簇4笔高度相关；相关弱不可分辨；不立过滤 |', '| 1168 | eps被剔2024-04五日去重后FE量级未被重复计数撑大，只描述不立过滤 | 397格仅123只股票、重复格69.02%；去重FE -0.0739 vs原-0.0700；去重权重57.69%压在04-01 | 同一深跌段一次读数；去重权重前置；不立过滤 |', '| 1169 | 12-11日线本地落地但字段全空、cold未落地，信号生成仍阻塞 | 12-11行3191行OHLCV齐，amount/isST/turnover全空；cold_2026-12-11.json本地与仓库均无（404） | 日线未入仓库；amt/isST口径未核实；不得编候选 |', '| 1170 | 恢复恐慌2024三笔后2024窄峰基本消解，只描述无过线 | eps两腿终值中位0.9828→1.1350、恐慌腿1.1976→1.5921；恐慌剩余被剔2024份额0.1423 | 恢复为事后记账非重跑；伪样本外，真样本外未核实 |', '| 1171 | SUMMARY补1162–1166结论入总表，溯源全过 | 总表59行→64行；22个关键数字溯源fails=0 | 汇总核对无新回测；正式过线仍0 |']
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
print(f"rows={len(data)} expected=69")
if len(data)!=69: fails+=1
for phrase in ["正式过线候选：**0**","正式过线仍为0（无）","1176补1167–1171"]:
    n+=1; ok=phrase in summary; print(f"PHRASE {phrase} ok={ok}")
    if not ok: fails+=1
print(f"RESULT1176 checks={n} fails={fails} formal_pass=0 new_backtest=none rows=64->69")
