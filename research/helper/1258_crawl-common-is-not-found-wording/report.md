# 第1258项：crawl common _is_not_found 措辞校准只读核对（不改代码、不 dispatch）

| P2 固定表 | 值 |
|---|---|
| 类型 | 代码核对项（1253 未核实项校准；只读，不改 crawl 代码、不 dispatch、不下单） |
| 样本数（笔数／独立周数） | 不适用（代码核对项）；checks=11（措辞样本 10＋退出码 1，源于 output.txt） |
| 区间 | 2026-12-13 CST；1253 report/run/output 经 PAT 拉取；本机 gh 2.102.0 |
| 宇宙与 ST/退市口径 | 不适用（代码核对项） |
| 入场与离场时点 | 不适用（代码核对项） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（代码核对项） |
| 终值中位 p10 p90 | 不适用（代码核对项） |
| 最大回撤 | 不适用（代码核对项） |
| 两段（2021–23／2024–26） | 不适用（代码核对项） |
| 逐年 | 不适用（代码核对项） |
| 按周等权 t 值 | 不适用（代码核对项） |
| 对照组（主板等权＋同期随机）及差值的 t 值 | 不适用（代码核对项） |
| 滚动样本外（前3年定参测下一年） | 不适用（代码核对项） |
| 试了多少组参数 | trials=0 |
| 结论一句 | 草案正则命中 release 缺失与资产 pattern 无匹配两条真实措辞，但漏判 `no assets to download`（checks=11/fails=1，漏判方向为响亮停不静默覆盖），落地前应补该措辞；无过线候选。 |

可复跑命令：`python3 run.py > output.txt`（本目录，离线，样本与来源内嵌）

## 1. 草案判定（1253 PATCHED 原文）

`_is_not_found`：`(stderr+stdout).lower()` 上 `re.search(r"\b404\b|not found|no assets? (match|found)|could not find")`，仅 `fetch_asset` 下载失败时用，且 `_is_rate`（`\b(403|429)\b` 或 `rate limit`）先判。`publish` 的 view 不用它（非限流失败一律走 create）。

## 2. 实际措辞样本与逐项核对（output.txt，checks=11/fails=1）

本机 gh 2.102.0 未登录：实跑 `gh release view helper1258-nonexistent-tag-xyz --repo angle1597/ashare-data` 单次，exit=4，stderr 为要求 `gh auth login` 的原文（未登录、未用令牌值）；故真实 not-found 措辞改用本机 gh 二进制字符串＋PAT API 实测核对，来源逐项标注在 output.txt。

- 命中：`release not found`（二进制唯一 1 处）、`no assets match the file pattern`（唯一 1 处，fetch 恒带 `-p name` 时资产缺失的预期措辞）、`asset %s not found in release %s`（verify-asset 语境，download 是否用未核实）、API 实测不存在 tag 返回 status=404、`message=Not Found`（gh 格式串 `HTTP %d: %s (%s)` 拼出后亦命中）。
- 漏判 1：`no assets to download`（二进制唯一 1 处）不被 `no assets? (match|found)` 命中 → `LOUD_FAIL_FETCH`。方向安全（响亮停、不覆盖），但空 Release 首次建仓会响亮失败需人工。建议（本项不落地）：正则补 `no assets to download`。
- 正确响亮停：认证失败 exit=4 原文、HTTP 500、`4040` 词界、`failed to download asset %s: %w`（%w 底层内容未核实）；403＋not found 混合样本先判限流停。
- 退出码：`gh help exit-codes` 原文 0 成功／1 失败／2 取消／4 需认证——not-found 与其他失败同为 1，退出码不可区分，草案靠措辞不靠退出码与此一致。

## 3. 未核实／边界

- fetch 恒带 `-p name` 时空 Release 究竟走 `no assets match the file pattern` 还是 `no assets to download`：未核实（二进制字符串定不了分支顺序；本机 gh 未登录跑不了真实 download，未尝试登录）。补上后者后此未核实项不再影响判定。
- `could not find` 在 download 语境无来源样本（二进制 24 处均为其他语境）：保留的误判风险未核实；删除则漏判方向为响亮停。父级落地时定。
- GitHub Actions 环境 gh 版本与本机 2.102.0 是否一致、措辞是否跨版本稳定：未核实。
- 未改 crawl 代码、未 dispatch、未改 HELPER_TODO.md；无过线候选（代码核对项不产生候选）。
