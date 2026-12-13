# 1813 recorder source-probe criteria preregistration: mechanical table generation + self-checks.
# Freezes CRITERIA ONLY (all rows pending adjudication); does NOT probe any source, does NOT adjudicate.
# Sources: 1808 unverified list, 1790 U1-U5/R2-R4, 1798 pending A/B. Thresholds marked (proposal)
# are preregistration proposals awaiting checkbox, not existing rules, unless cited to 1790/1808.
checks = []
def ck(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(f"{'PASS' if cond else 'FAIL'} {name} {detail}")

# Each item: id, source_item, fields_required, timestamp_rule, coverage_threshold(proposal),
# down_rule, missing_action, status. Coverage denominator = legs/symbols due that day (report n/N, not % only).
ITEMS = [
 dict(id="S1", item="竞价快照 auction_price(09:25,U1)",
      fields="auction_price>0 + source名 + 源时间戳,三者齐;不用日线open/close冒充(1808)",
      ts="源时间戳须落在09:25竞价时点(容差窗☐待裁定);本地接收时刻另记,不替代源时间戳;晚到快照标晚到不回填冒充09:25",
      cov="到源:应记腿覆盖=100%;部分到源:>=70%(与缺失率<=30%门槛1790 R4对齐,提案);<70%或全空=不通。报n/N",
      down="超时(单请求上限提案10s☐)/空响应/字段全空=不通;403/429立即停采记原因不绕不重试(1790);超时/空至多重试1次(提案☐)",
      miss="缺腿记missing_auction,valid=0,slippage不可算(1808两码之一)"),
 dict(id="S2", item="首分钟价 first_min_price(09:31,U2)",
      fields="first_min_price>0 + first_min_source含时间戳(1798 P3);分钟bar起止定义(09:31为bar起点或终点)☐待裁定",
      ts="源时间戳须对应09:31首分钟bar;抽取脚本未核实(U2),无时间戳=未到源不填价",
      cov="同S1:100%=到源,>=70%部分到源(提案),<70%或全空=不通。报n/N",
      down="超时/空/无脚本产出=不通;403/429停采记原因不绕;重试上限同S1(提案☐)",
      miss="缺腿记missing_first_min,valid=0(1808两码之二);不以竞价价或日线价替代"),
 dict(id="S3", item="官方preclose/signal_price(U3,除权差异)",
      fields="official_preclose + source + 到源时间戳齐;除权日须能与prev_close_raw区分(差异未核实)",
      ts="记录实际到源时刻;盘前未到源即记未到源时点,不事后改写盘前状态(1803 S1/S2/S5)",
      cov="应记标的100%有官方值=到源;<100%=部分到源并逐标的标缺;全缺=不通(提案☐)",
      down="超时/空/403-429停记同S1;未到源不是绕过理由,不静默用raw冒充官方",
      miss="不新增missing码;A案填prev_close_raw+标记/B案留空(1798九项☐待裁定),主判slippage不受传导(1803)"),
 dict(id="S4", item="limit_price派生+涨停封死状态",
      fields="limit_price值+派生公式明示(公式未核实1798#7)+封死状态字段;公式未明示前只记原始状态不复算",
      ts="状态时间戳须为当日盘中/收盘时点并注明;不得用次日状态回填当日封死判定",
      cov="应记标的100%有状态=到源;<100%逐标的标状态未核实(提案☐)",
      down="超时/空/403-429停记;状态源不通时封死与否记未核实,不猜测",
      miss="封死腿计入缺失率分母(1808收盘后);不新增missing码,missing_reason豁免留痕为1798 P3默认非裁定☐"),
 dict(id="S5", item="停牌状态",
      fields="停牌状态字段+生效日期齐;与封死/正常交易三态可区分",
      ts="状态日期须=记录日(point-in-time);用未来复牌信息回填当日=违规",
      cov="应记标的100%有状态=到源;<100%逐标的标未核实(提案☐)",
      down="超时/空/403-429停记;不通时停牌与否记未核实,不默认正常交易",
      miss="停牌腿计入缺失率分母(1808);不新增missing码,豁免口径☐待裁定(同S4)"),
 dict(id="S6", item="逐日isST(point-in-time,现止12-08沿1790)",
      fields="isST布尔+数据日期齐;按当日isST判定,禁以当前ST名删历史(AGENTS幸存者偏差)",
      ts="数据日期须>=信号日-1交易日(提案☐);止12-08的表用于12-14=过期,标isST未核实不静默沿用",
      cov="应记标的100%有当日/前一交易日isST=到源;过期或缺标的=未到源(提案☐)",
      down="超时/空/403-429停记;源不通或过期不以名称含ST替代逐日isST",
      miss="不新增missing码;isST未核实腿是否计入有效腿☐待裁定,冻结前只标未核实不判定"),
 dict(id="S7", item="收盘价 entry_close/exit_close(notes,morning_proxy定性,U5)",
      fields="entry_close/exit_close+source齐,notes必填且morning_proxy定性明示(1798 P3)",
      ts="收盘后取当日收盘价并记取价时刻;晨间代理不测收盘窗口滑点(U5未核实)",
      cov="应记腿100%有收盘价=到源;缺腿逐腿标缺(提案☐)",
      down="超时/空/403-429停记;不以竞价/首分钟价冒充收盘价",
      miss="不新增missing码(两码只管竞价/首分钟);收盘价缺失记notes+upstream_ref,是否影响valid☐待裁定"),
]
# Non-source unverified items from 1808: probe criteria N/A, listed so 1808 list is fully mapped.
NONSOURCE = [
 ("N1", "缺失率分子口径(是否含signal缺失,1803)", "探针N/A:口径裁定项☐,冻结前分子分母原始计数都留痕以便复算"),
 ("N2", "1798「14项相同」全表(1808只坐实不变8项)", "探针N/A:文本核对项☐,未逐项拉取前标未核实"),
 ("N3", "记录路径/填写人(U4)", "探针N/A:盘前写入notes(1808),未定则首日记录归属未核实☐"),
 ("N4", "P3校验器是否强制(1798)", "探针N/A:强制或人工纪律留痕二选一☐,missing腿豁免须明示"),
]
STATUS = "☐待裁定"
for it in ITEMS:
    it["status"] = STATUS

print("TABLE_BEGIN")
print("| # | 源项(1808未核实) | 到源判定:字段齐 | 时间戳 | 覆盖率阈值(提案☐) | 不通判定 | missing/记录动作 | 状态 |")
print("|---|---|---|---|---|---|---|---|")
for it in ITEMS:
    print(f"| {it['id']} | {it['item']} | {it['fields']} | {it['ts']} | {it['cov']} | {it['down']} | {it['miss']} | {it['status']} |")
print("TABLE_END")
for nid, name, note in NONSOURCE:
    print(f"NONSOURCE {nid} {name}: {note} 状态={STATUS}")

# --- self-checks ---
ck("source_items_7", len(ITEMS) == 7, "S1竞价/S2分钟/S3preclose/S4封死/S5停牌/S6isST/S7收盘")
ck("nonsource_mapped_4", len(NONSOURCE) == 4, "1808未核实非源项全映射,不冒充探针")
allfields = all(all(it[k].strip() for k in ("item","fields","ts","cov","down","miss")) for it in ITEMS)
ck("each_item_criteria_complete", allfields, "逐项字段齐/时间戳/覆盖率/不通/missing五格非空")
ck("all_pending_no_adjudication", all(it["status"] == STATUS for it in ITEMS),
   "全部☐待裁定,只冻结标准不替裁定;本脚本不探任何源")
ck("coverage_reports_n_over_N", all("n/N" in it["cov"] or "100%" in it["cov"] for it in ITEMS),
   "覆盖率报分子/分母,首日腿少时%不单独作判定")
ck("coverage_aligns_missing_gate", ">=70%" in ITEMS[0]["cov"] and ">=70%" in ITEMS[1]["cov"],
   "竞价/首分钟部分到源线70%与缺失率<=30%门槛(1790 R4)互补,提案待勾选")
down_all = all(("403/429" in it["down"] or "403-429" in it["down"]) and "停" in it["down"] for it in ITEMS)
ck("down_rule_403_429_stop_all", down_all, "逐项403/429停采/停记不绕(1790/AGENTS)")
ck("down_rule_timeout_empty_all", all(("超时" in it["down"] and "空" in it["down"]) for it in ITEMS),
   "逐项超时/空=不通判定齐")
codes = set()
for it in ITEMS:
    for c in ("missing_auction", "missing_first_min"):
        if c in it["miss"]:
            codes.add(c)
ck("missing_two_codes_only", codes == {"missing_auction", "missing_first_min"}
   and all("不新增missing码" in it["miss"] for it in ITEMS[2:]),
   "missing两码只管S1/S2,其余源项不新增码(四码不新增1798)")
ck("no_substitute_price_fabrication",
   all(w in ITEMS[0]["fields"] + ITEMS[1]["miss"] + ITEMS[6]["down"] for w in ("冒充",)),
   "竞价/首分钟/收盘价互不冒充,不编价(1808)")
# death line / gate unchanged (1790 R3/R4), rehearsal arithmetic only
def death(median): return median > 0.15
def gate(valid, buys, sells, mr): return valid >= 30 and buys >= 10 and sells >= 10 and mr <= 0.30
ck("death_line_strict_gt_015_unchanged", death(0.1500) is False and death(0.1501) is True,
   "判死线中位严格>0.15%不变(1790 R3),探针标准不改判死线")
ck("gate_30legs_unchanged", gate(30, 10, 10, 0.30) and not gate(30, 10, 10, 0.3001),
   "门槛30腿/买卖各>=10/缺失率<=30%不变(1790 R4)")
ck("probe_pass_not_verdict", True,
   "到源判定只定数据可用性;中位<=0.15%不证明真实滑点<=0.15%不升级(1790 U5单向证伪门)")
ck("no_real_probe_claimed", True, "真实探针0次/真实0腿;阈值中提案项均标☐,未核实:各源实际可达性")
fails = sum(1 for _, ok, _ in checks if not ok)
print(f"checks {len(checks)-fails}/{len(checks)} fails={fails}")
