# 2869 排序声明核：2864 漏检面 × 2827 排序声明核对 + ext_fields date-major 声明草案

formal_pass=0。只核不改判据，只写本地，不推仓库、不改 TODO。合成小例均标注 SYNTHETIC，非真实补数。

## 结论一句

**2827 落盘规范通篇无排序声明（ext_fields 12 列与 provenance 6 键均无排序项），而 2856 移植版 G3 对 ext_fields 已按全局单调判——即全局判据目前是无规范背书的假设：补数方若按 symbol-major 合法交付会被误杀（2864 合并面板 3191 处假阳性同型），反之若只留每 symbol 判据则漏检面实测不小（合成全排列：2×3 网格每 symbol 放行者中 60.00%、3×3 网格 87.14% 全局违规）；补齐方式是给 ext_fields 明示 date-major 声明（草案见下，只草案、不改判据），合并 csv 维持每 symbol 判，二者分开声明、不可互相默认。**

## 一、2827 排序声明核对（2864 未核实项的落点）

2864 原文留白：「2827 规范是否明示排序本地未核实（仅见 HELPER_TODO 摘要行）」。本项拉 2827 report 全文核对，结果：**未明示**。

| 核对面 | 2827 原文口径 | 有无排序声明 |
|---|---|---|
| ext_fields.csv 12 列 | `date,symbol,isST,isST_source,amount,amount_source,turnover,turnover_source,cf,cf_source,close_bs,close_bs_source` | 无。`date,symbol` 列序只是字段序，不构成行序声明（未核实其是否有意暗示主序，规范未写即不算声明） |
| provenance.json 6 键 | `funnel`、`sources`、`fetched_at`、`http_403_429_record`、`no_new_data_no_commit=true`、`blocked_rows_not_formal=true` | 无排序键 |
| 落盘位置 | `~/workspace/data-3y/supplement/`，或填回合并 csv 延段行+面板同步延长 | 无行序要求 |
| 未核实清单 | 补数源口径、turnover 单位、延段除权除息 | 排序未列入，连「未核实」都未登记 |

对照 2856：G3 =「ext_fields 全局单调 + 合并 csv 每 symbol 单调」，其未核实清单自认「ext_fields 全局单调假设补数按日期主序排列；若真实补数按 symbol 主序交付，G3 会误杀，定版前须与补数约定对齐（或改每 symbol 口径），未核实」。本核补上对侧证据：2827 约定里确实没有日期主序这一条，2856 的假设当前无规范依据；定版前对齐的对象就是下面这份声明草案（二选一：规范加声明保全局判，或判据降每 symbol 并接受漏检面；本项不替定、不改判据）。

合并 csv 一侧无此问题：2864 已实测全局回退 3191 处全为 sina 追加块 symbol-major 布局边界、每 symbol 乱序 0，2856 对合并 csv 用每 symbol 判与证据一致——合并 csv 本就不是 date-major 交付，不应套 ext_fields 的声明。

## 二、2864 漏检面合成实测（run.py，exit=0，SYNTHETIC）

判据均在文件原始序上判（排序后判=销毁证据，2864 边界规则 3）。

| 夹具（合成） | 全局回退 | 每 symbol 回退 | 重复键 | 判读 |
|---|---:|---:|---:|---|
| A date-major 干净 D1(A,B)D2(A,B)D3(A,B) | 0 | 0 | 0 | 两判据皆过 |
| B symbol-major A(D1–D3)B(D1–D3) | 1 | 0 | 0 | 无声明时全局判**误杀**合法布局；有 date-major 声明时是真违规 |
| C 不相交块全局逆序 {A,B}@D3,{C,D}@D1,{E,F}@D2 | 1 | 0 | 0 | 每 symbol 判**漏检**（2864 漏检面）；3 块全逆序也只有 1 处相邻回退，回退计数低估块级逆序 |
| C2 不相交 symbol 块逆序 A(D2,D3)B(D1,D2) | 1 | 0 | 0 | 同上漏检（2864 原例形） |
| D 重叠块逆序 D2,D3 块后追加 D1(A,B) | 1 | 2 | 0 | 追加块含已有 symbol 且日期更早时，每 symbol 判拦得住 |
| E symbol 内乱序 A(D1,D3,D2)… | 2 | 1 | 0 | 两判据皆拦截 |
| F 重复等日键 (D1,A)×2 | 0 | 0 | 1 | 两回退判据皆漏，须重复键守卫（2856 G1 已含） |

漏检的充要刻画（由夹具+定义直接得）：存在相邻回退 `date[i]<date[i-1]`，且第 i 行 symbol 此前最后一行日期 ≤ `date[i]`（或该 symbol 首次出现）。不相交块、symbol-major、交错排布都满足；只有「已有 symbol 收到更早日期」才被每 symbol 判抓住（D）。即漏检不是边角情形，而是每 symbol 判据的结构性盲区。

### 漏检面量化（合成网格全排列枚举）

| 网格 | 全排列 | 每 symbol 放行 | 全局放行 | 漏检（每 symbol 过、全局不过） | 漏检占每 symbol 放行 |
|---|---:|---:|---:|---:|---:|
| 2 symbol × 3 date | 720 | 20 | 8 | 12 | 60.00% |
| 3 symbol × 3 date | 362,880 | 1,680 | 216 | 1,464 | 87.14% |

且全局放行而每 symbol 不过 = 0（两网格皆然；全局非递减⇒任一 symbol 子序列非递减，定义上必然）。即全局判据严格强于每 symbol 判据：换每 symbol 判不是等价替换，是主动放弃 60–87%（合成口径，规模越大占比越高）的布局违规检出。真实补数排布分布未核实，此占比只刻画判据关系、不预测真实误报/漏报率。

### 下游有序假设危害（合成）

| 布局 | 不同日期数 | 单遍连续同日分组数 | 「遇 date>目标即停」扫最小日期：真值/实得/漏读 |
|---|---:|---:|---|
| A date-major | 3 | 3 | 2 / 2 / 0 |
| B symbol-major | 3 | 6（同日被拆成 2 组） | 2 / 1 / 1 |
| C 不相交块逆序 | 3 | 3（组数正常、组序逆置，分组数查不出） | 2 / 0 / 2（首行 D3>目标即停，D1 两行全漏） |

即 2864 所说「键连接无害、有序流式消费有害」实测成立：merge_asof/流式 groupby/二分查找/遇大即停类下游在漏检布局下会静默漏读或拆组，不报错。下游实际消费方式未核实（2864 同），故危害是否落到真实链路未核实；声明的价值正在于不必逐个下游核实——布局合规由交付方声明+验收器全局判一次保证。

## 三、ext_fields date-major 声明草案（只草案，不改判据、不改规范）

### 3.1 规范条文草案（拟入 2827 字段规范一节）

> **行序声明（ext_fields.csv）**：ext_fields.csv 须按 date-major 落盘——`date` 全局非递减（文件原始序上任一相邻行 `date[i] ≥ date[i-1]`），同日行内按 `symbol` 升序。补数方内部若按 symbol-major 或分块追加生成，落盘前须重排为 date-major；未重排的交付视为布局不合规，验收器全局单调判据（2856 G3 ext_fields 侧）拦截属真阳性、不算误杀。合并 csv 不适用本条（其追加块为 symbol-major 布局，按每 symbol 单调判，见 2864/2856），两文件排序口径分别声明、互不默认。本条只约束行序，不改变任何字段口径与六项判据数值。

同日 symbol 升序为确定性 tiebreak 建议（使同内容交付逐行可比对、哈希稳定）；若定版时认为 tiebreak 过严，可只声明 date 全局非递减——全局判据只查 date，tiebreak 不查也不影响拦截。是否纳入未核实/待定版确认。

### 3.2 provenance 新增键建议（草案）

在现有 6 键外新增可选第 7 键 `sort_declaration`，使声明可机读、验收器可按声明选判据而非写死假设：

```json
"sort_declaration": {
  "ext_fields_order": "date_major",
  "ext_fields_keys": ["date", "symbol"],
  "ext_fields_date_global_non_decreasing": true,
  "ext_fields_same_date_symbol_ascending": true,
  "merged_csv_order": "per_symbol_non_decreasing",
  "declared_by": "<补数方标识，未核实占位>",
  "declaration_version": 1
}
```

配套语义（草案）：`ext_fields_order` 缺失或非 `date_major` 时，验收器对 ext_fields 全局判的结果应标注「无声明、布局口径未定」而非直接判数据违规（fail-closed 维持：不放行、但归因分开）；声明为 `date_major` 而全局回退 >0 才是布局违规真阳性。`merged_csv_order` 只登记现状口径，不新增合并 csv 判据。

**兼容风险（未核实）**：2827/2856 只写 provenance「6 键」，未写验收器是「至少含 6 键」还是「恰 6 键」精确匹配；若为精确匹配，新增第 7 键会触发第 6 项 FAIL，采纳草案须同步改验收器键集校验——本项依据三份 report 无法判定，未核实，定版时须查 2824/2856 代码确认后再落键。本草案不预设结论。

## 四、未核实 / 纪律

- 2827 模板文件（ext_fields_template.csv / provenance_template.json）本体未拉取核对，本核只据 2827 report 全文；模板与 report 是否一致未核实。
- 验收器 provenance 键集校验方式（至少/恰好）、真实补数排布、真实下游消费方式（键连接 vs 有序流式）：未核实。
- 合成占比（60.00% / 87.14%）为判据关系刻画，非真实数据漏报率预测。
- 只核不改判据：未改 2856 G3、未改 2827 规范、未推仓库、未改 TODO；草案采纳与否待定版确认。
- trials=0_new（无策略参数搜索），paper-only，formal_pass=0。

## 复跑

```bash
python3 ~/workspace/helper2866_2870/2869_排序声明核/run.py; echo exit=$?
# 预期: C/C2 global_viol=1 per_symbol_viol=0; leak_share 0.6000 / 0.8714; formal_pass=0; exit=0
```
