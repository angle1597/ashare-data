#!/usr/bin/env python3
# 1835 w落盘开关裁定表: 转录1830的12项, 逐项给采纳/改名/否决三选项与默认关影响
# 输入: research/helper/1830_任务/report.md 与 output.txt (2026-12-13 PAT get-file, status均200)
# 本项只制表, 全☐待裁定, 不改引擎、不实测、不替裁定。
import pathlib

# (序号, 字段, 类别, 落盘文件草案, 类型草案, 开关草案, 默认关影响, 改名约束)
ITEMS = [
 (1,"seed","内存11","w_base_teeth.csv.gz","int16（0–29）","--dump-w-base",
  "无seed列，逐seed齿不可区分，与attempt_idx组成的行键草案失效",
  "改名须同步行键定义"),
 (2,"attempt_idx/date","内存11","w_base_teeth.csv.gz","int32 / date(YYYY-MM-DD)","--dump-w-base",
  "无尝试齿记录，attempt与entry的对齐不可逐笔核",
  "改名须保持idx/date成对"),
 (3,"entry_idx/date","内存11","w_base_teeth.csv.gz","int32可空 / date可空","--dump-w-base",
  "无入场齿，hold起点与w构成不可逐笔核；nosub空值口径仍悬置",
  "改名须保留可空语义"),
 (4,"sched_exit_idx","内存11","w_base_teeth.csv.gz","int32可空","--dump-w-base",
  "无计划退出齿，entry+10不可逐笔核（仅剩1825定义层已核实）",
  "改名不得与actual_exit混淆"),
 (5,"actual_exit_idx/date","内存11","w_base_teeth.csv.gz","int32可空 / date可空","--dump-w-base",
  "无实际退出齿，顺延与期末未平仓不可逐笔核",
  "改名须保留可空语义"),
 (6,"code","内存11","w_base_teeth.csv.gz","string(6位保留前导零，禁转int)","--dump-w-base",
  "无股票代码，逐票复核与同票去重不可核",
  "改名后仍须6位string禁转int"),
 (7,"trade_idx/date","内存11","w_calendar.csv.gz","int32 / date(YYYY-MM-DD)","--dump-w-calendar",
  "无日历映射表，idx与date换算不可独立核（1431行草案不落盘）",
  "改名须保持idx/date成对"),
 (8,"is_candidate_day","内存11","w_calendar.csv.gz","bool","--dump-w-calendar",
  "候选日标记缺失，候选日总数736不可复现核对",
  "改名须注明含above[t-1]口径"),
 (9,"pool_size+gate_pass","内存11","w_calendar.csv.gz","int16 / bool","--dump-w-calendar",
  "池大小与gate结果缺失，空池顺延原因不可核；pool_size口径仍待定",
  "改名须先定pool_size口径"),
 (10,"shifted_idx","内存11","w_shift.csv.gz","int32","--dump-w-shift",
  "平移前落点缺失，roll_dist构成（含越界齿）不可逐齿核",
  "改名不得与snapped_idx混淆"),
 (11,"snapped_idx","内存11","w_shift.csv.gz","int32可空","--dump-w-shift",
  "顺延后落点缺失，平移后齿位置不可逐齿核",
  "改名须保留可空语义"),
 (12,"dedup/skipped_flag+reason","新增1","w_shift.csv.gz（备选独立w_skipped.csv.gz）",
  "bool / enum string（dedup_seen|busy|empty_pool|out_of_range|other）","--dump-w-shift",
  "跳过仍静默，dedup_seen/busy/empty_pool/out_of_range不可区分（现状延续）",
  "改名须同步枚举与二选一文件裁定"),
]

OPTIONS = "☐采纳（按1830草案） ☐改名（改名后落盘，口径不变） ☐否决（不落盘）"

def main():
    print("1835 w落盘开关裁定表（1830的12项逐项三选项，全☐待裁定，不改引擎）")
    print("开关为组级：--dump-w-base(1-6) / --dump-w-calendar(7-9) / --dump-w-shift(10-12)，全部默认关（1830草案）")
    print("默认关影响口径：组开关关=该组文件不生成；单项否决而组开关开=仅缺该项列。开关关不改变引擎原路径与随机数消耗为1830草案要求，未实测验证。")
    for n, field, cat, fname, typ, switch, impact, rename in ITEMS:
        print(f"{n:2d} {field:28s} {cat} {fname} | {typ} | {switch}（默认关）")
        print(f"   裁定选项: {OPTIONS}")
        print(f"   默认关影响: {impact}")
        print(f"   改名约束: {rename}")
    n_items = len(ITEMS)
    n_mem = sum(1 for i in ITEMS if i[2] == "内存11")
    n_new = sum(1 for i in ITEMS if i[2] == "新增1")
    switches = sorted({i[5] for i in ITEMS})
    report = pathlib.Path(__file__).with_name("report.md")
    rtext = report.read_text(encoding="utf-8") if report.exists() else ""
    checks = [
        ("裁定项数==12", n_items == 12),
        ("内存字段==11", n_mem == 11),
        ("新增记录==1", n_new == 1),
        ("组开关==3且全默认关草案", len(switches) == 3),
        ("每项三选项齐全(采纳/改名/否决)", all(k in OPTIONS for k in ("采纳","改名","否决"))),
        ("每项默认关影响非空", all(i[6] for i in ITEMS)),
        ("每项改名约束非空", all(i[7] for i in ITEMS)),
        ("选项全☐未勾选(每项3个☐)", OPTIONS.count("☐") == 3 and "☑" not in OPTIONS),
        ("report含36个☐(12项x3选项)", rtext.count("☐") == 36),
        ("report无已裁定标记", "✅" not in rtext and "☑" not in rtext),
        ("report明示不改引擎/待裁定", "不改引擎" in rtext and "待裁定" in rtext),
        ("report无实测数值宣称", "P(w=0)=" not in rtext),
    ]
    fails = 0
    for name, ok in checks:
        print(f"CHECK {'PASS' if ok else 'FAIL'}: {name}")
        fails += 0 if ok else 1
    print(f"checks {len(checks)} fails {fails}")
    print("结论: 12项逐项给采纳/改名/否决三选项与默认关影响，全☐待裁定，不改引擎、未实测。")

if __name__ == "__main__":
    main()
