#!/usr/bin/env python3
"""2688 amount/turnover/isST延段缺口影响清单: 只读2679/2683 results.json核缺口,
按各策略已冻结定义(出处见MATRIX source)判字段依赖与可用边界.
不回测、不调参、不看新收益选参. 写output.txt/results.json."""
import json, pathlib
H = pathlib.Path.home() / "workspace"
r2679 = json.loads((H/"helper2679/results.json").read_text())
r2683 = json.loads((H/"helper2683/results.json").read_text())

# --- 缺口核实(2679) ---
days = ["2026-12-09","2026-12-10","2026-12-11","2026-12-14"]
gap = {}
for d in days:
    s = r2679["splice_per_day"][d]
    assert s["blank"] == {"amount": s["rows"], "isST": s["rows"], "turnover": s["rows"]}, d
    gap[d] = {"rows": s["rows"], "blank_each_field": s["rows"],
              "finite_C": r2679["checks"][d]["finite"]["C"]}
total_rows = sum(g["rows"] for g in gap.values())
assert total_rows == r2679["splice_rows"] == 12766
assert r2679["new_panel"]["shape"] == [1504, 3446]

# --- 2683漏斗锚点 ---
cold_formal = sum(r2683["cold"][d]["pool_formal"] for d in days)
cold_excl = sum(r2683["cold"][d]["pool_exclKnownST"] for d in days)
w4_sig_excl = sum(r2683["w4"][d]["exclKnownST"]["S5w_W4"] for d in days)
w4_pre_excl = sum(r2683["w4"][d]["exclKnownST"]["S4w_W4"] for d in days)
b_sig_excl = sum(r2683["w4"][d]["exclKnownST"]["S5_B"] for d in days)
assert (cold_formal, cold_excl, w4_sig_excl) == (0, 5, 4), (cold_formal, cold_excl, w4_sig_excl)

# --- 策略依赖矩阵: dep取值 hard=定义直接用该字段 / proxy=用OHLCV代理(非该字段) /
#     none=定义不用 / unverified=本项未复核定义
# verdict: LOCK=正式结论/名单锁2026-12-08; OBS=OHLCV可算观察名单但正式锁12-08;
#          OHLCV_OK=延段可用OHLCV(不涉三字段); UNVERIFIED=未核实不判
MATRIX = [
 dict(name="冷门62/947引擎选池", source="2683定义来源;2673/2677/2682 fail-closed",
      amount="proxy(amt20=20日均Cf*V,非amount字段)", isST="hard(elig含~isST)",
      turnover="none", verdict="OBS",
      note="mask日12-08正式3只;elig[D]四日isST全缺→pool formal四日全0,exclKnownST观察5只次;amount/turnover缺口不阻塞本策略,阻塞者只有isST"),
 dict(name="W4首板低开带", source="2683/2674冻结参照格",
      amount="none", isST="hard(S2非ST)", turnover="none", verdict="OBS",
      note="信号t=12-08(en12-09)正式可计数2只;en12-10..14三日formal不生成,excl观察信号合计4只次;OHLCV漏斗本身可算"),
 dict(name="B首板无rp60(2674预注册/2676已执行0/5)", source="2674/2676/2683对照漏斗",
      amount="none", isST="hard", turnover="none", verdict="OBS",
      note="同W4:延段观察信号excl 7只次,正式锁t<=12-08;2676全期结论数据止12-08不受延段影响"),
 dict(name="R1 S9周五池(2654邻域/2656-2663诊断)", source="2654定义:前40日涨停>=6&20日收益>=0,非ST,价>=3",
      amount="none", isST="hard(非ST;涨停判定ST 4.8% vs非ST 9.5%)", turnover="none",
      verdict="OBS",
      note="延段新周五池只能观察;既有R1关闭结论(数据至12-08)不因延段缺口改变,也不得用延段观察池续判"),
 dict(name="R2公告窄口(2666前向复核)", source="2666:入场前收>=3,入场日非ST,point-in-time isST",
      amount="none(未核实其余字段)", isST="hard(入场日非ST)", turnover="none(未核实)",
      verdict="LOCK",
      note="延段事件入场日isST未知→正式样本锁12-08;公告源本身新鲜度未核实"),
 dict(name="每日强制pick/top20十日涨幅(09:32/top20流程)", source="用户规则:主板非ST价>=3未封涨停;2682 dry-run",
      amount="none", isST="hard(非ST资格)", turnover="none", verdict="OBS",
      note="十日涨幅排名OHLCV可算至12-14,但非ST资格未核实→正式名单锁12-08,延段仅观察排名,不得升级为正式pick"),
 dict(name="2651涨停封死比例+成交额分档", source="2651:板幅按isST 5%/10%,分档用信号日amount",
      amount="hard(分档)", isST="hard(板幅;延段曾用信号日兜底)", turnover="none",
      verdict="LOCK",
      note="amount分档结论锁12-08;封死判定OHLC近似可观察,但prev_close非官方preclose、除权日差异未核实"),
 dict(name="2653资金容量(信号日成交额1/2/5%上限)", source="2653:成交额=bs_aligned amt(元)",
      amount="hard", isST="hard(两策略选池)", turnover="none", verdict="LOCK",
      note="延段新信号容量不可算;C*V代理与amount等价性未核实,不得静默替代;既有容量结论止12-08"),
 dict(name="2655 ST/退市前置信号(LOWAMT/laterST组)", source="2655:LOWAMT=amt<0.5亿,laterST=窗内isST=1",
      amount="hard(LOWAMT组)", isST="hard(选股+结局)", turnover="none", verdict="LOCK",
      note="延段既不能分LOWAMT也不能判laterST结局,全锁12-08;BASE/S9组另见R1行"),
 dict(name="2659流通市值分档R1", source="2659:市值=C[t-1]*liqaShare(pubDate),非amount/turnover代理",
      amount="none", isST="hard(BASE非ST)", turnover="none", verdict="OBS",
      note="市值本身OHLC+财报股本可延,但BASE资格含isST→正式分档锁12-08;liqaShare延段更新未核实"),
 dict(name="2667候选G放量大涨(V/amt/turn异动+rp60)", source="2667候选盘点(未立规则)",
      amount="hard(amt异动)", isST="hard", turnover="hard(turn异动;单位未核实)",
      verdict="LOCK",
      note="三字段全缺→延段不可算;全期亦只是候选未预注册,不得借延段立规则"),
 dict(name="2667候选A/C/D/E/F/H/I(OHLC/isST/财务类)", source="2667:字段O,C(,H),isST(,fin)",
      amount="none", isST="hard", turnover="none", verdict="OBS",
      note="延段漏斗可观察计数,正式信号锁信号日<=12-08;H财务pubDate对齐实现未核实,D触板精确口径未核实"),
 dict(name="冷门纸面账本估值/对账(2650/2685)", source="2685:2679面板价估值至12-14",
      amount="none", isST="none(存量估值;新信号另锁)", turnover="none", verdict="OHLCV_OK",
      note="存量持仓/对账浮动估值OHLCV可用至12-14(finite C 3191);新正式信号仍受冷门行约束"),
 dict(name="纯OHLCV诊断(等权基准/涨跌幅/V量比/价格形态)", source="2679:价格/量能类规则可用到12-14",
      amount="none", isST="none(若不做ST过滤;做了即转OBS)", turnover="none",
      verdict="OHLCV_OK",
      note="可用至12-14;但宇宙含ST票未剔除须明示,不得冒充非ST宇宙结论"),
 dict(name="R3恐慌日/冷反弹等其余历史方向", source="本项未逐一复核其冻结定义",
      amount="unverified", isST="unverified", turnover="unverified", verdict="UNVERIFIED",
      note="未核实:不判可用/不可用;续跑前须先查其定义字段依赖,凡含isST/amount/turnover者默认锁12-08"),
]

from collections import Counter
vc = Counter(m["verdict"] for m in MATRIX)
hard = {f: sum(1 for m in MATRIX if m[f].startswith("hard")) for f in ("amount","isST","turnover")}
assert sum(vc.values()) == len(MATRIX) == 15

lines = []
lines.append(f"GAP2688 days={','.join(days)} rows_total={total_rows} "
             + " ".join(f"{d}:rows={gap[d]['rows']},blank_amount/isST/turnover={gap[d]['blank_each_field']},finiteC={gap[d]['finite_C']}" for d in days))
lines.append(f"ANCHOR2688 cold_pool_formal_4d={cold_formal} cold_pool_exclKnownST_4d={cold_excl} "
             f"w4_pre_excl_4d={w4_pre_excl} w4_signal_excl_4d={w4_sig_excl} b_signal_excl_4d={b_sig_excl} "
             f"isST_known_through=2026-12-08 isST_true_last={r2683['panel']['isST_true_last']}")
for m in MATRIX:
    lines.append(f"STRAT2688 {m['name']} | amount={m['amount']} | isST={m['isST']} | "
                 f"turnover={m['turnover']} | verdict={m['verdict']} | {m['note']} | src={m['source']}")
lines.append(f"SUM2688 strategies={len(MATRIX)} LOCK={vc['LOCK']} OBS={vc['OBS']} "
             f"OHLCV_OK={vc['OHLCV_OK']} UNVERIFIED={vc['UNVERIFIED']} "
             f"hard_dep amount={hard['amount']} isST={hard['isST']} turnover={hard['turnover']} "
             f"backtests=0 param_search=0 formal_pass=0")
out = "\n".join(lines) + "\n"
pathlib.Path(__file__).with_name("output.txt").write_text(out)
res = {"task": "2688 amount/turnover/isST appended-segment gap impact list",
       "formal_pass": 0, "backtests": 0, "param_search": 0,
       "gap": gap, "rows_total": total_rows,
       "anchors_2683": {"cold_pool_formal_4d": cold_formal, "cold_pool_exclKnownST_4d": cold_excl,
                        "w4_pre_excl_4d": w4_pre_excl, "w4_signal_excl_4d": w4_sig_excl,
                        "b_signal_excl_4d": b_sig_excl, "isST_known_through": "2026-12-08",
                        "isST_true_last": r2683["panel"]["isST_true_last"]},
       "matrix": MATRIX, "verdict_counts": dict(vc), "hard_dep_counts": hard}
pathlib.Path(__file__).with_name("results.json").write_text(json.dumps(res, ensure_ascii=False, indent=2))
print(out, end="")
