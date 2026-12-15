# 4238 所有已交付结论的复跑一致性抽检

| 编号 | 题目 | 日期 | formal_pass | 结论一句 | 可复跑命令 |
|---|---|---|---|---|---|
| 4238 | 所有已交付结论的复跑一致性抽检：随机抽5项用run.py复跑，核对output.txt数字 | 2026-12-15 | 0 | 固定种子4238从eligible=49项（避开4222长跑与本项4238）抽中4202/4203/4218/4229/4230，5/5复跑rc=0且与原output.txt字节级一致（identical=True、diff_changed_lines=0、SHA256逐项相同），diff=0、fail_or_timeout=0，formal_pass=0 | `cd ~/workspace/helper-work/4238_topic && python3 run.py > output.txt` |

## 口径

- 池：`~/workspace/helper-work/` 下同时有 `run.py`+`output.txt` 的已交付项，pool_all=51、pool_range=4186..4238；排除4222（约138秒长跑，未核实其本次耗时）与本项4238后 eligible=49。
- 抽样：`random.Random(4238).sample(eligible,5)` 后排序，sample=[4202, 4203, 4218, 4229, 4230]，种子与算法写死在 run.py，可复现抽样本身。
- 复跑：逐项在原目录以 `python3 run.py` 子进程运行（timeout_s=180），stdout 只进内存比对、不覆盖原 output.txt；比对字节数/行数/SHA256/unified diff 变更行数。数字全部复制自 output.txt。
- 一致性仅指当前本地数据下字节级复现，不证明原结论正确性；未抽中项一致性未核实。

## 漏斗

pool_all=51 → exclude=[4222, 4238] → eligible=49 → seed=4238 sample=5 → identical=5、diff=0、fail_or_timeout=0。

## 结果表（数字复制自 output.txt）

| 编号 | rc | elapsed_s | orig_bytes=new_bytes | orig_lines=new_lines | identical | diff_changed_lines | stderr_bytes |
|---|---|---|---|---|---|---|---|
| 4202 | 0 | 13.04 | 2931 | 26 | True | 0 | 0 |
| 4203 | 0 | 27.40 | 6317 | 41 | True | 0 | 0 |
| 4218 | 0 | 8.15 | 5272 | 43 | True | 0 | 125 |
| 4229 | 0 | 4.40 | 3370 | 32 | True | 0 | 0 |
| 4230 | 0 | 3.17 | 4920 | 52 | True | 0 | 0 |

SHA256（orig=new，逐项复制自 output.txt）：

- 4202 `24c9efc45409fdef25b0ccf700d42b28bc63f5a710752f4a2118df4ad7a02014`
- 4203 `bf698f5fe03cc0547d6aa06dba47d6f48383ca9c1e4ffd5d556fdb2a8f279251`
- 4218 `3c1cb436b924f065f85e9cdadd638c7084539332f2e171bd3bd896ccee04d4c0`（stderr 125字节为 RuntimeWarning: Mean of empty slice，不影响 stdout 一致性）
- 4229 `d373e747a424ef846b64816162253ce47ac12d10f5e23687aea1a47c97ce83dc`
- 4230 `0ff82db1e7ce4333457f25c0bac750b1d137c3a1f7f0686a295a7a82ba7e4d1c`

## 判定

SUMMARY sampled=5 identical=5 diff=0 fail_or_timeout=0 formal_pass=0。抽检通过仅说明这5项在当前本地数据下可字节级复现；不涉及策略过线判定，不报过线候选。
