#!/usr/bin/env python3
"""HELPER_TODO 4861: 62台账v2与28列对齐缺口修复清单（续4856，只列清单不入账）。

解析4856报告的G1-G8缺口清单（下嵌原文行），把27项字段级缺口
（62独有9 + 28列独有17 + candidate枚举冲突1）逐项归入G组，
逐项给出修复动作、负责脚本（拟建、本项不创建不运行）与验收条件。
只列清单：不入账、不创建台账文件、不改4851/4836/4856规格，纸面0/30。
"""
import os
import re
import sys
from collections import Counter

# ---- 4856 report.md 缺口清单原文行（research/helper/4856_item/report.md）----
GAP_4856_LINES = [
    "- **G1 点时isST**：28列无 `point_in_time_isST`，548/632首笔入账无法fail-closed留痕；62v2已补，28列须尾部追加或声明等价位，否则ST口径不可机检。",
    "- **G2 candidate枚举＋表头版本**：三候选共用前11列但枚举互斥、28列无 `ledger_header_version`，行数据脱离文件后无法区分20列/28列版本与候选归属；合并台账前必须先解。",
    "- **G3 fill代理/来源结构化**：28列靠note自由文本记p0932代理与来源，无 `fill_is_proxy/fill_source/fill_time`，事后不可机检区分真实成交与代理（4825旧缺陷在28列仍在）。",
    "- **G4 时点/来源标签**：28列无p0927/p0932的time/source位，09:27/09:32口径仅靠列名约定，源漂移不可审计。",
    "- **G5 往返配对键**：62v2无 `buy_date/exit_date_paper`，一行一腿无candidate+code+buy_date配对键，买卖腿配对与往返收益（亦无 `net_ret/shares_paper`）口径未核实。",
    "- **G6 bps双存**：28列bps列在62v2无对应，且旧bps语义未核实（4836原状）；跨台账搬运滑点只能用 `slippage_pct` 百分点重算，禁止bps/100直入62。",
    "- **G7 548专属审计列**：signal_pub_date/stat_date/eps_*/pos60_prev/ret20_prev共7列62不适用，属候选专属而非缺陷；但62自身信号/门审计字段未核实，不得借用548列名充数。",
    "- **G8 status/note**：62以sealed_deferred＋结构化source替代，open/closed状态与自由备注无位；如需跨候选统一状态机须另行冻结。",
]

# 4856 output.txt 计数（断言基准）
BASE_4856 = dict(shared=11, only62=9, only28=17, conflict=1, total_gap=27,
                 gap62_none=5, gap62_partial=4, gap28_none=12, gap28_partial=5,
                 coverage_62="11/20=0.5500", coverage_28="11/28=0.3929")

# 每组：优先级 / 负责脚本（拟建路径，本项不创建）/ 组级修复原则
GROUPS = {
    "G1": ("P0-入账前必解", "fix_g1_28col_append_isst.py",
           "28列尾部追加point_in_time_isST（不重排既有28列），新表头版本另项冻结；缺失/非0/1一律fail-closed拒入账"),
    "G2": ("P0-入账前必解", "fix_g2_candidate_enum_version.py",
           "candidate枚举统一冻结为62|548|632且各候选模板互斥校验；28列尾部追加ledger_header_version，行内可区分20/28列版本"),
    "G3": ("P1", "fix_g3_fill_structured.py",
           "28列尾部追加fill_time/fill_source/fill_is_proxy结构化列，note只作补充；代理成交fill_is_proxy=1且fill_source必填枚举"),
    "G4": ("P1", "fix_g4_quote_time_source.py",
           "28列尾部追加p0927_time/p0927_source/p0932_time/p0932_source，时点与来源枚举冻结，源漂移可审计"),
    "G5": ("P1", "fix_g5_roundtrip_key.py",
           "62v2尾部追加往返配对与收益列（或冻结等价配对键candidate+code+buy_date）；shares/net_ret口径先冻结再入账，未冻结前HOLD"),
    "G6": ("P2", "fix_g6_slippage_pct_recompute.py",
           "跨台账滑点只用slippage_pct百分点按冻结公式重算，禁止bps/100直入；旧bps分母/符号未核实前bps列只读保留、不参与判定"),
    "G7": ("P3-声明不适用", "fix_g7_candidate_specific_na.py",
           "548专属审计列对62/632声明N/A不借名充数；62自身信号/门审计字段另项核实后尾部追加，未核实前写未核实/HOLD"),
    "G8": ("P2", "fix_g8_status_state_machine.py",
           "跨候选统一status状态机另项冻结（open/closed/deferred等枚举），62尾部追加status/note或声明sealed_deferred等价映射"),
}

# 27项字段级缺口: (字段, 方向, 类别, G组, 逐项修复动作, 验收条件)
# 方向: 62only=62v2有28列无 / 28only=28列有62v2无 / conflict=同名枚举冲突
ITEMS = [
    ("point_in_time_isST", "62only", "NONE", "G1",
     "28列尾部追加该列(第29列起)，点时取值、入账时必填",
     "表头含该列且既有28列序不变；样例行缺失或=1时校验器拒入账(fail-closed)"),
    ("candidate", "conflict", "CONFLICT", "G2",
     "枚举统一冻结62|548|632，模板按候选校验、不得互套",
     "三候选样例行各过校验；62行填548(或反之)被拒"),
    ("ledger_header_version", "62only", "NONE", "G2",
     "28列尾部追加版本列，值与冻结表头sha256绑定",
     "任一行可机检区分20列/28列版本；版本值与表头sha256不一致被拒"),
    ("fill_time", "62only", "NONE", "G3",
     "28列尾部追加fill_time(时分秒粒度)",
     "样例行fill_time非空且格式校验通过；仅日期粒度被拒"),
    ("fill_source", "62only", "PARTIAL", "G3",
     "28列尾部追加fill_source枚举列，替代note自由文本",
     "fill_source只接受冻结枚举；note-only样例被拒"),
    ("fill_is_proxy", "62only", "PARTIAL", "G3",
     "28列尾部追加fill_is_proxy显式0/1位",
     "代理成交样例=1、真实成交=0可机检区分；缺失被拒"),
    ("p0927_time", "62only", "NONE", "G4",
     "28列尾部追加p0927_time时点标签",
     "时点落在冻结09:27窗口内才过校验，窗外被标记"),
    ("p0927_source", "62only", "PARTIAL", "G4",
     "28列尾部追加p0927_source来源枚举列",
     "来源只接受冻结枚举；自由文本样例被拒"),
    ("p0932_time", "62only", "NONE", "G4",
     "28列尾部追加p0932_time时点标签",
     "时点落在冻结09:32窗口内才过校验，窗外被标记"),
    ("p0932_source", "62only", "PARTIAL", "G4",
     "28列尾部追加p0932_source来源枚举列",
     "来源只接受冻结枚举；自由文本样例被拒"),
    ("buy_date", "28only", "NONE", "G5",
     "62v2尾部追加buy_date作往返配对键一环",
     "candidate+code+buy_date可唯一配对买卖腿；重复键被拒"),
    ("exit_date_paper", "28only", "NONE", "G5",
     "62v2尾部追加exit_date_paper与buy_date配对",
     "已平仓往返buy/exit日期齐全且exit>=buy；未平仓为空且status=open"),
    ("shares_paper", "28only", "NONE", "G5",
     "先冻结62股数/仓位口径(未核实)，再尾部追加shares_paper",
     "口径冻结文件存在且样例股数按口径复算一致；未冻结前HOLD不入账"),
    ("net_ret", "28only", "NONE", "G5",
     "先冻结62往返收益口径(成本档/T+1/涨跌停,未核实)，再尾部追加net_ret",
     "样例往返net_ret按冻结公式复算误差为0；未冻结前HOLD不入账"),
    ("prev_close", "28only", "PARTIAL", "G5",
     "声明62 signal_price与prev_close映射关系或尾部追加prev_close",
     "映射声明入冻结规格；买腿signal_price=prev_close样例可机检"),
    ("open_paper", "28only", "PARTIAL", "G5",
     "声明62 fill_price+fill_source与open_paper等价映射或尾部追加",
     "映射声明入冻结规格；代理/真实来源下取值规则可机检"),
    ("exit_close_paper", "28only", "PARTIAL", "G5",
     "声明62卖腿fill_price与exit_close_paper等价映射或尾部追加",
     "映射声明入冻结规格；卖腿样例复算一致"),
    ("slippage_buy_bps", "28only", "NONE", "G6",
     "不向62搬运bps；买腿滑点用slippage_pct百分点重算",
     "重算值与冻结公式一致；bps/100直入样例被校验器拒"),
    ("slippage_sell_bps", "28only", "NONE", "G6",
     "不向62搬运bps；卖腿滑点用slippage_pct百分点重算",
     "重算值与冻结公式一致；bps/100直入样例被校验器拒"),
    ("signal_pub_date", "28only", "NONE", "G7",
     "62声明N/A不借用548披露口径；62信号日语义另项核实",
     "62模板该列不存在或恒N/A；借名填值被拒"),
    ("stat_date", "28only", "NONE", "G7",
     "62声明N/A(548季报专属)",
     "62模板该列不存在或恒N/A"),
    ("eps_prev", "28only", "NONE", "G7",
     "62声明N/A(548专属审计)",
     "62模板该列不存在或恒N/A"),
    ("eps_ttm", "28only", "NONE", "G7",
     "62声明N/A(548专属审计)",
     "62模板该列不存在或恒N/A"),
    ("pos60_prev", "28only", "NONE", "G7",
     "62声明N/A；62自身门字段另项核实后尾部追加",
     "62门字段未核实前写未核实/HOLD，不借pos60_prev充数"),
    ("ret20_prev", "28only", "NONE", "G7",
     "62声明N/A；62自身门字段另项核实后尾部追加",
     "62门字段未核实前写未核实/HOLD，不借ret20_prev充数"),
    ("status", "28only", "PARTIAL", "G8",
     "冻结跨候选status枚举，62尾部追加或声明sealed_deferred等价映射",
     "open/closed/deferred样例各可机检；非法状态值被拒"),
    ("note", "28only", "PARTIAL", "G8",
     "62尾部追加note自由文本列(结构化列仍为必填，note不替代)",
     "note可空；以note替代结构化source/proxy的样例被拒"),
]


def main():
    # 解析4856 G编号
    gids = []
    for line in GAP_4856_LINES:
        m = re.search(r"\*\*(G\d+)\s", line)
        assert m, f"unparsable 4856 gap line: {line}"
        gids.append(m.group(1))
    assert gids == [f"G{i}" for i in range(1, 9)], gids
    assert set(gids) == set(GROUPS), "G组与修复清单组不一致"

    # 计数断言：与4856一致
    assert len(ITEMS) == BASE_4856["total_gap"] == 27
    by_dir = Counter(d for _, d, _, _, _, _ in ITEMS)
    assert by_dir["62only"] == BASE_4856["only62"] == 9, by_dir
    assert by_dir["28only"] == BASE_4856["only28"] == 17, by_dir
    assert by_dir["conflict"] == BASE_4856["conflict"] == 1, by_dir
    cat62 = Counter(c for _, d, c, _, _, _ in ITEMS if d == "62only")
    cat28 = Counter(c for _, d, c, _, _, _ in ITEMS if d == "28only")
    assert cat62["NONE"] == BASE_4856["gap62_none"] == 5
    assert cat62["PARTIAL"] == BASE_4856["gap62_partial"] == 4
    assert cat28["NONE"] == BASE_4856["gap28_none"] == 12
    assert cat28["PARTIAL"] == BASE_4856["gap28_partial"] == 5
    fields = [f for f, *_ in ITEMS]
    assert len(set(fields)) == 27, "字段级缺口不得重复"
    by_g = Counter(g for _, _, _, g, _, _ in ITEMS)
    assert set(by_g) == set(gids) and all(by_g[g] >= 1 for g in gids), by_g
    # 每项修复动作/验收非空，负责脚本按组唯一
    for f, d, c, g, fix, acc in ITEMS:
        assert fix.strip() and acc.strip(), f
        assert GROUPS[g][1].endswith(".py"), g
    scripts = [GROUPS[g][1] for g in gids]
    assert len(set(scripts)) == 8, scripts
    # 只列清单不入账：本目录不得出现台账文件冒充入账
    here = os.path.dirname(os.path.abspath(__file__))
    ledger_like = [n for n in os.listdir(here)
                   if re.search(r"ledger|台账", n, re.I) and n != "run.py"]
    assert not ledger_like, f"不得创建台账文件: {ledger_like}"

    print("base_4856 shared=11 coverage_62=%s coverage_28=%s only62=9 only28=17 conflict=1 total_gap=27"
          % (BASE_4856["coverage_62"], BASE_4856["coverage_28"]))
    print("gap_groups_parsed=%d (%s)" % (len(gids), ",".join(gids)))
    print("items=27 by_dir 62only=9 28only=17 conflict=1")
    print("items_by_category NONE=%d PARTIAL=%d CONFLICT=1"
          % (cat62["NONE"] + cat28["NONE"], cat62["PARTIAL"] + cat28["PARTIAL"]))
    print("items_by_group " + " ".join(f"{g}={by_g[g]}" for g in gids))
    print("note_G7: 4856原文称7列，逐项枚举signal_pub_date/stat_date/eps_prev/eps_ttm/pos60_prev/ret20_prev实为6项，本清单按6项计入27总数(9+17+1)，不凑数")
    print()
    print("== 逐缺口修复清单 (G组/优先级/负责脚本拟建未创建) ==")
    for g in gids:
        prio, script, principle = GROUPS[g]
        print(f"[{g}] priority={prio} owner_script={script} (拟建,本项不创建不运行) items={by_g[g]}")
        print(f"    组原则: {principle}")
        for f, d, c, gg, fix, acc in ITEMS:
            if gg != g:
                continue
            print(f"    - {f} [{d}/{c}] 修复: {fix} | 负责: {script} | 验收: {acc}")
    print()
    p0 = sum(by_g[g] for g in gids if GROUPS[g][0].startswith("P0"))
    print(f"p0_items={p0} (G1+G2, 入账前必解) owner_scripts=8 all_status=NOT_CREATED_NOT_RUN")
    print("booked_real=0 paper_62=0/30 paper_548=0/30 paper_632=0/30 formal_pass=0 list_only=1")
    print("ALL_ASSERTIONS=PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
