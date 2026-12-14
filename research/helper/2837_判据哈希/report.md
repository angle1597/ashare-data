# 2837 判据版本哈希冻结（2026-12-14，只存档不改判据）

## 结论先行
**2821-v1 / 2743-v1 / 2743-v1.1（2773补遗）/ 2834裁定 / 2826台账共16个本地原文文件 sha256 已冻结存档（清单写死在 run.py、缺失报 MISSING，本轮 MISSING=0）；台账 criteria_version 对照一致：COLD62=2821-v1、W4_MID=2743-v1.1、W4_ALL=2743-v1.1对照（2826 run.py TRACKS 与 2834 run.py VERSION 逐字相同）；自检 checks=30/30，formal_pass=0、纸面冷门0笔/W4 0/30。**

## 哈希表（原始字节 sha256，output.txt 同表）
| 判据版本 | 文件 | 字节 | sha256 |
|---|---|---:|---|
| 2821-v1 | 2821 report | 9165 | `b2486fcd2e1c32bd41a1f8e7eacbc48ed5f9f701aaa89dd34bebd03a8b71a9e9` |
| 2821-v1 | 2821 run.py | 10243 | `e22695ea0a29dc5fd4f4fdb8650adab107797cc3279e5c9996613e3a018e18dc` |
| 2821-v1 | 2821 output | 3136 | `bc54a9da72eb6b54e3a0a907099f42fec63cd3633bdbfa717711b36381f65371` |
| 2743-v1 | 2743 report | 8938 | `04b55f7ee9dc87165f98c94edc076c00213b50f72dbf7631d2a647b24c8c9904` |
| 2743-v1 | 2743 run.py | 10187 | `7fba188c77128f2208cd599abf77256eb05da957b54f43062e254f9b816da1a9` |
| 2743-v1 | 2743 output | 806 | `cf62c8159977546a0ea90c5ce4c666e404c08ab925ab9b15939cee18d643cc0a` |
| 2743-v1.1 | 2773补遗 report | 10840 | `800b9bf6e8f6e57b0cf48199e448475849da7c55182c186a9f9c36b9349f7417` |
| 2743-v1.1 | 2773补遗 run.py | 5790 | `0bb95b970aa7e2736896b76ca4404793c07c1bc590bbcc8c3ddd2fe6342ed88a` |
| 2743-v1.1 | 2773补遗 output | 1476 | `d1f66bba84e62af1333a44b331e5e8908da1d367b7d6cffbb4a2382c19be5019` |
| 2834裁定 | 2834 report | 7115 | `00beffddef1a94ef3bac2a0f47a39f7de959d41c9247cfbe7c79c673f36ed9fc` |
| 2834裁定 | 2834 run.py | 12118 | `142f69b67e2de3ae854dd3a5b99f9f46310fa91e2668f19028b0b1a70732370f` |
| 2834裁定 | 2834 output | 3321 | `c4dcf8d99cb911044c7f91556a581d504d36a1d73636633ac70587876ba7ebdc` |
| 2826台账 | 2826 ledger_template.csv | 185 | `2f4eb3458c9e8084185a596cdcced92a27e6d06b9ded104892a808e064e03073` |
| 2826台账 | 2826 report | 1564 | `df555f5236f9c744db258e24df6177483cf294928e560123cf0c964110979316` |
| 2826台账 | 2826 run.py | 2073 | `857a166ee016d58012df1dfa6b317507c7eeb6cbe52dffd9b23ebdf54ee5ad5a` |
| 2826台账 | 2826 output | 571 | `392710d66e221c032da3c31578c3d7d8f8c8f7fd5447b26aa72e67d7a4ad95bd` |

原文位置：2821=`~/workspace/helper2821_2825/2821_冷门预注册补遗/`；2743=`~/workspace/goals/goal-4/hidden_files/helper-1927-1214/2743_中盘预注册/`；2773（2743-v1.1）=`~/workspace/helper2771_2775/2773_预注册补遗/`；2834=`~/workspace/goals/goal-4/hidden_files/helper-2207-1214/work/out/2834_判据冲突裁定/`；2826=`~/workspace/goals/goal-4/hidden_files/helper-2157-1214/work/out/2826_纸面台账接线/`。完整绝对路径见 output.txt 每行末列。

## 对照结论
- 版本自称核对5/5：2821 report 含「2821-v1」、2743 report 含「2743-v1」、2773 report 含「2743-v1.1」、2834 report 同时含「2821-v1」与「2743-v1.1」——判据文件自称版本与台账 criteria_version 取值对得上，无串版。
- 台账模板19字段、含 criteria_version、0数据行（空表未填造）；三轨取值在 2826 与 2834 两处代码中逐字一致（6/6）。
- **一处口径差（串版风险点，事前标注）**：2826 report 正文写「W4_MID/W4_ALL=2743-v1.1」，把 W4_ALL 简写了；代码原值是「2743-v1.1对照」。冻结口径：台账 criteria_version 必须填代码原值「2743-v1.1对照」，正文简写不得作为填账依据；2834 裁定亦按「对照不触发」处理，与代码一致。
- 用法：此后任一判据文件字节变动 → sha256 与本表不符即视为改判，须另开新版本（新版本号+新哈希行），不得在原版本号下静默替换；台账行 criteria_version 与本表版本集不符按 2834 裁定 fail-closed（不出 verdict、不计笔）。

## 未核实/纪律
- 哈希只冻结上述本地原文字节；仓库 `research/helper/` 对应文件是否与本地同字节**未核实**（本项只写本地、不推送、不改 TODO）。TODO 原文行（2821/2773/2834/2837）仅作索引引用，未纳入哈希（TODO 持续追加、非判据原文）。
- 纸面 only、不动真钱不下单；本项不看收益、不改任何阈值；维持≠过线，formal_pass=0。累计试验精确数未核实。

可复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-2217-1214/work/out/2837_判据哈希 && python3 run.py > output.txt 2>&1`（exit 0 = checks 全过；任一文件被改/缺失 → 对应行哈希变化或报 MISSING、checks 掉数）。

## 流程链
找原文（2821/2743/2773/2834/2826 五处本地目录）→ 清单写死16文件 → sha256 冻结 → 版本自称5/5 + 台账对照6/6 → 标注 W4_ALL 正文简写风险 → formal_pass=0。
