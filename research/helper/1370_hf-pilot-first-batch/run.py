#!/usr/bin/env python3
"""1370 HF试点首批分片计划：首批10只下载量/留存/耗时估算（纯本地算术，不下载HF数据）。
输入数字来源（PAT get-file核对，2026-12-13）：
- research/helper/1360_hf-batch-cost-decision/report.md
- research/helper/1349_hf-minute-manifest/report.md
无逐票清单数据（1349清单csv未推仓库），故真实10只名单未核实，只给选取规则+占位槽位。
单位：GB/MB均为十进制（1GB=1e9B, 1MB=1e6B），与1360/1349口径一致；带宽MBps=MB/s。
"""
# --- 承1360/1349的已核数字 ---
N_STOCKS = 929            # 信号票并集（SH502 + SZ427，found 929/929）
N_SH, N_SZ = 502, 427
STOCKDAYS = 11077         # 实用口径股日
TOTAL_BYTES = 7092854380  # 929票hf_file_bytes合计
FILE_MEDIAN_MB = 7.4061   # 单文件median（1360）
FILE_P90_MB = 11.1306     # 单文件p90（1360）
FILE_MAX_MB = 14.8801     # 单文件max（1360）
FILE_MIN_MB = 0.1267      # 单文件min（1360）
SH_GB, SZ_GB = 3.607574, 3.485280
W4_EVENTS, W4_STOCKS = 214, 200        # W4事件/只（1349）
COLD_CAND_SD, COLD_STOCKS = 5589, 790  # 冷门门开候选股日/只（1349）
SD_W4_ONLY, SD_COLD_ONLY, SD_BOTH = 633, 10435, 9  # 股日级来源拆分（1349 manifest）
MAX_SD_PER_STOCK = 137
ROWS_PER_SD = 240          # 每股日根数假设（未核实，1360/1349）
BYTES_PER_ROW_LO, BYTES_PER_ROW_HI = 24.75, 34.10  # 留存两锚（1346，经1360）
RETAIN_LO_MB, RETAIN_HI_MB = 65.8, 90.7  # 全量留存（1360/1349，约数）
SHARD_CAP_MB = 40
BANDWIDTHS_MBPS = [1, 5, 20]  # 带宽假设（承1360情景；实际吞吐未核实）
PILOT_N = 10

def mb(b): return b / 1e6
def gb(b): return b / 1e9

mean_bytes = TOTAL_BYTES / N_STOCKS
mean_mb = mb(mean_bytes)
mean_sd = STOCKDAYS / N_STOCKS
both_stocks = W4_STOCKS + COLD_STOCKS - N_STOCKS
w4_only_stocks = W4_STOCKS - both_stocks
cold_only_stocks = COLD_STOCKS - both_stocks
rows_total = STOCKDAYS * ROWS_PER_SD
retain_lo_exact = rows_total * BYTES_PER_ROW_LO / 1e6
retain_hi_exact = rows_total * BYTES_PER_ROW_HI / 1e6
per_sd_lo_kb = ROWS_PER_SD * BYTES_PER_ROW_LO / 1e3
per_sd_hi_kb = BYTES_PER_ROW_HI * ROWS_PER_SD / 1e3

print("== 输入核对（承1360/1349）==")
print(f"stocks={N_STOCKS} (SH{N_SH}+SZ{N_SZ}={N_SH+N_SZ}) stockdays={STOCKDAYS} mean_sd/stock={mean_sd:.4f} max_sd={MAX_SD_PER_STOCK}")
print(f"total_bytes={TOTAL_BYTES} = {gb(TOTAL_BYTES):.6f}GB  SH={SH_GB}GB SZ={SZ_GB}GB sum={SH_GB+SZ_GB:.6f}GB")
print(f"file MB: mean={mean_mb:.4f} median={FILE_MEDIAN_MB} p90={FILE_P90_MB} max={FILE_MAX_MB} min={FILE_MIN_MB}")
print(f"W4: {W4_EVENTS}events/{W4_STOCKS}stocks  COLD: {COLD_CAND_SD}cand_sd/{COLD_STOCKS}stocks")
print(f"stock-level overlap: both={both_stocks} w4_only={w4_only_stocks} cold_only={cold_only_stocks} sum={both_stocks+w4_only_stocks+cold_only_stocks}")
print(f"  shares: both={both_stocks/N_STOCKS:.4f} w4_only={w4_only_stocks/N_STOCKS:.4f} cold_only={cold_only_stocks/N_STOCKS:.4f} SH={N_SH/N_STOCKS:.4f}")
print(f"stockday sources: w4_only={SD_W4_ONLY} cold_only={SD_COLD_ONLY} both={SD_BOTH} sum={SD_W4_ONLY+SD_COLD_ONLY+SD_BOTH}")
print(f"retain: rows={rows_total} ({STOCKDAYS}x{ROWS_PER_SD}, 240假设未核实) "
      f"exact={retain_lo_exact:.4f}-{retain_hi_exact:.4f}MB vs reported {RETAIN_LO_MB}-{RETAIN_HI_MB}MB")
print(f"retain per stockday: {per_sd_lo_kb:.2f}-{per_sd_hi_kb:.2f}KB; per stock(mean_sd): {mean_sd*per_sd_lo_kb/1e3:.4f}-{mean_sd*per_sd_hi_kb/1e3:.4f}MB")

print("\n== 首批10只下载量（整文件口径，逐票流式）==")
scen = [("mean-based期望", PILOT_N * mean_mb),
        ("median-based", PILOT_N * FILE_MEDIAN_MB),
        ("p90情景(10只皆p90,偏上)", PILOT_N * FILE_P90_MB),
        ("max上界(10只皆max)", PILOT_N * FILE_MAX_MB),
        ("min下界(10只皆min)", PILOT_N * FILE_MIN_MB)]
for name, v in scen:
    print(f"{name}: {v:.4f}MB = {v/1e3:.6f}GB  share_of_total={v/1e3/gb(TOTAL_BYTES):.4%}")
print(f"pilot share of stocks: {PILOT_N}/{N_STOCKS}={PILOT_N/N_STOCKS:.4%}; expected stockdays={PILOT_N*mean_sd:.2f} "
      f"(share {PILOT_N*mean_sd/STOCKDAYS:.4%})")
print("注: 分层抽样若按层比例/对称取位,期望下载量仍为mean-based; 实际10只文件大小未核实(无逐票清单),"
      "方差不可算,故并列median/p90/max情景,不报置信区间。")

print("\n== 首批10只留存估算 ==")
exp_sd = PILOT_N * mean_sd
print(f"期望股日{exp_sd:.2f} -> 留存 {exp_sd*per_sd_lo_kb/1e3:.4f}-{exp_sd*per_sd_hi_kb/1e3:.4f}MB "
      f"(按全量留存{PILOT_N}/{N_STOCKS}比例同值: {RETAIN_LO_MB*PILOT_N/N_STOCKS:.4f}-{RETAIN_HI_MB*PILOT_N/N_STOCKS:.4f}MB)")
print("股日数敏感性(情景非数据; 分层故意含高股日票时总量高于期望):")
for s in [50, 119, 200, 300, 500]:
    print(f"  stockdays={s}: retain {s*per_sd_lo_kb/1e3:.4f}-{s*per_sd_hi_kb/1e3:.4f}MB rows={s*ROWS_PER_SD}")
print(f"单票极端: max{MAX_SD_PER_STOCK}股日 -> 留存 {MAX_SD_PER_STOCK*per_sd_lo_kb/1e3:.4f}-{MAX_SD_PER_STOCK*per_sd_hi_kb/1e3:.4f}MB")
print(f"留存分片({SHARD_CAP_MB}MB上限): 首批期望留存<1MB -> 1个分片文件; 全量{RETAIN_LO_MB}-{RETAIN_HI_MB}MB -> 2-3个(承1360)")

print("\n== 耗时量级（带宽假设明示；纯下载，不含节流/解码/过滤，实际吞吐未核实）==")
for name, v in scen[:4]:
    ts = "  ".join(f"{bw}MBps:{v/bw:.1f}s({v/bw/60:.2f}min)" for bw in BANDWIDTHS_MBPS)
    print(f"{name} {v:.2f}MB -> {ts}")
print(f"请求开销: {PILOT_N}个逻辑请求(每票1 GET); 1请求/秒节流=+{PILOT_N}s, 0.2秒/请求=+{PILOT_N*0.2:.1f}s (节流口径承1360, HF限速未核实)")
print(f"全量对照: {gb(TOTAL_BYTES):.6f}GB -> " +
      "  ".join(f"{bw}MBps:{gb(TOTAL_BYTES)*1e3/bw/60:.1f}min" for bw in BANDWIDTHS_MBPS))
print("解码/过滤/删本体耗时: 未核实, 首批实测逐票记录(下载秒/解码秒/留存行数), 再外推全量。")

print("\n== 峰值盘 ==")
print(f"逐票流式(承1365脚本稿): 峰值=单文件max{FILE_MAX_MB}MB + 累计留存(期望{exp_sd*per_sd_hi_kb/1e3:.4f}MB上界) "
      f"= {FILE_MAX_MB + exp_sd*per_sd_hi_kb/1e3:.4f}MB量级")
print(f"若10只全下完再过滤(不推荐): mean-based {PILOT_N*mean_mb:.4f}MB + 留存; 无必要, 流式逐票删本体。")

print("\n== 分片/批次计划（首批之后）==")
for batch in [50, 100, 200]:
    nb = -(-(N_STOCKS - PILOT_N) // batch)
    print(f"余{N_STOCKS-PILOT_N}只按每批{batch}只: {nb}批; 每批mean-based下载{batch*mean_mb:.2f}MB, "
          f"期望股日{batch*mean_sd:.1f}, 留存{batch*mean_sd*per_sd_lo_kb/1e3:.2f}-{batch*mean_sd*per_sd_hi_kb/1e3:.2f}MB, "
          f"5MBps纯下载{batch*mean_mb/5/60:.2f}min/批")
print(f"全量929只: 下载{gb(TOTAL_BYTES):.6f}GB, 929个逻辑请求, 留存{RETAIN_LO_MB}-{RETAIN_HI_MB}MB(2-3个40MB分片), "
      f"峰值盘{FILE_MAX_MB}MB+留存上界{RETAIN_HI_MB}MB(承1360)")

print("\n== 首批10只选取规则（占位槽位；真实名单未核实：1349清单csv未推仓库，本轮无逐票数据）==")
print(f"层配额(过采样小层以验两条roles路径): 双源{both_stocks}只中取2, W4独占{w4_only_stocks}只中取3, 冷门独占{cold_only_stocks}只中取5, 合计10")
print(f"交易所配额: SH约{N_SH/N_STOCKS:.1%} -> 5只SH + 5只SZ(层内尽量均衡, 不足时以层配额优先)")
print("股日分层: 每层内按n_stockdays排序分高/中/低三档对称取位(高档至少2只、低档至少2只), 验留存行数随股日缩放")
print("文件大小覆盖: 含1只小文件(<=3.5MB档,1360计85只)与1只大文件(>=p90 11.1306MB档), 验峰值盘与小文件行组形态")
print("时间覆盖: 含信号日在2021-23与2024-26两段的票各至少3只, 含跨年信号票至少1只(验日期过滤边界)")
print("取位防挑拣: 层x档内按code升序, 取中位序位者; 禁按收益/涨幅挑票; 槽位P01-P10待清单到位后机械填充并记录code")
print("验收(逐票记录): 文件字节与hf_file_bytes一致/每股日根数(240假设)/留存行数=股日x根数/下载与解码秒/删本体确认; 403/429停并记录不重试")
print("扩批判据: 实测吞吐与节流触发1360判据(吞吐<5.0229MBps且1请求/秒)才议Range; 否则逐票流式整文件扩到929只")
