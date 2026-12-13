#!/usr/bin/env python3
"""1830 w取证落盘补丁清单：1825的11项内存字段+1项新增记录，逐项落盘位置/类型/开关草案。
只编制清单，不改1800引擎、不复跑、不实测；全项☐待裁定。
输入：1825/1820 report.md（2026-12-13经PAT get-file拉取）转录于下。
"""
import pathlib, re, sys

# (编号, 字段, 来源类别, 内存定位(1825), 落盘位置草案, 类型草案, 开关草案, 裁定)
ITEMS = [
 (1,"seed","内存11","1800引擎逐seed循环内存（具体行未核实）",
  "未来实测项 dump/w_base_teeth.csv.gz 同名列（与attempt_idx组成行键草案）","int16（0–29）",
  "--dump-w-base（默认关）","☐待裁定"),
 (2,"attempt_idx/date","内存11","att_days（attempt绝对序号，L131/L526）；date由trade日历映射派生",
  "dump/w_base_teeth.csv.gz 两列 attempt_idx,attempt_date","int32 / date(YYYY-MM-DD)",
  "--dump-w-base（默认关）","☐待裁定"),
 (3,"entry_idx/date","内存11","closed_detail=(ent,t,hold,r) L120（仅已平仓；nosub无entry、期末未平仓对齐未核实）",
  "dump/w_base_teeth.csv.gz 两列 entry_idx,entry_date（无entry时空值，口径待裁定）","int32可空 / date可空",
  "--dump-w-base（默认关）","☐待裁定"),
 (4,"sched_exit_idx","内存11","exd=ent+10=entry+10（L103，已核实非attempt+10）",
  "dump/w_base_teeth.csv.gz 同名列（不另存date，待裁定）","int32可空（无entry时空值）",
  "--dump-w-base（默认关）","☐待裁定"),
 (5,"actual_exit_idx/date","内存11","closed_detail L120 的 t（仅已平仓；期末未平仓未入表）",
  "dump/w_base_teeth.csv.gz 两列 actual_exit_idx,actual_exit_date（未平仓空值+标记口径待裁定）","int32可空 / date可空",
  "--dump-w-base（默认关）","☐待裁定"),
 (6,"code","内存11","1800引擎内存可定位（具体变量/行未核实，1825未给行号）",
  "dump/w_base_teeth.csv.gz 同名列","string(6位，保留前导零，禁转int)",
  "--dump-w-base（默认关）","☐待裁定"),
 (7,"trade_idx/date","内存11","全1431日日历映射（1800引擎内存，具体行未核实）",
  "dump/w_calendar.csv.gz 两列 trade_idx,trade_date（1431行草案）","int32 / date(YYYY-MM-DD)",
  "--dump-w-calendar（默认关）","☐待裁定"),
 (8,"is_candidate_day","内存11","cands_fresh L73/L234；含gate条件above[t-1]（L67/L73）；总数736未在1800 output打印",
  "dump/w_calendar.csv.gz 同名列","bool",
  "--dump-w-calendar（默认关）","☐待裁定"),
 (9,"pool_size+gate_pass","内存11","cands_fresh L73/L234；pool_size口径（len(cands_fresh[t]) vs mask日计数）待定（1825）",
  "dump/w_calendar.csv.gz 两列 pool_size,gate_pass","int16 / bool",
  "--dump-w-calendar（默认关）","☐待裁定"),
 (10,"shifted_idx","内存11","平移段 rt/seen/roll_dist L614-616（rt=e0越界齿含入roll_dist，过滤前追加）",
  "dump/w_shift.csv.gz 同名列（行键seed+delta+src_tooth_idx为派生项、键口径待裁定）","int32",
  "--dump-w-shift（默认关）","☐待裁定"),
 (11,"snapped_idx","内存11","平移段 rt/seen/roll_dist L614-616（落空池顺延后落点）",
  "dump/w_shift.csv.gz 同名列（去重/越界齿是否留行待裁定，见第12项）","int32可空",
  "--dump-w-shift（默认关）","☐待裁定"),
 (12,"dedup/skipped_flag+reason","新增1","缺失须新增记录：seen去重静默、forced_one的busy跳过计数在平移段被丢弃、空池continue未计数（1825）",
  "dump/w_shift.csv.gz 两列 skipped_flag,skip_reason（被跳过齿也留行，草案）；或独立dump/w_skipped.csv.gz（二选一待裁定）",
  "bool / enum string（dedup_seen|busy|empty_pool|out_of_range|other，枚举待裁定）",
  "--dump-w-shift（默认关；新增记录逻辑随开关启用，草案）","☐待裁定"),
]

def main():
    here = pathlib.Path(__file__).parent
    report = (here / "report.md").read_text(encoding="utf-8") if (here/"report.md").exists() else ""
    print("1830 w取证落盘补丁清单（草案，全☐待裁定，不实测）")
    print(f"{'#':>2} {'字段':<26} {'类别':<6} 落盘位置草案 | 类型草案 | 开关草案 | 裁定")
    for n,f,cat,loc,dest,typ,sw,dec in ITEMS:
        print(f"{n:>2} {f:<26} {cat:<6} {dest} | {typ} | {sw} | {dec}")
        print(f"   内存定位(1825): {loc}")
    checks = []
    def chk(name, ok): checks.append((name, bool(ok)))
    chk("清单条数==12", len(ITEMS) == 12)
    chk("内存字段==11", sum(1 for i in ITEMS if i[2]=="内存11") == 11)
    chk("新增记录==1", sum(1 for i in ITEMS if i[2]=="新增1") == 1)
    chk("全☐待裁定", all(i[7]=="☐待裁定" for i in ITEMS))
    chk("每项落盘位置/类型/开关非空", all(i[4] and i[5] and i[6] for i in ITEMS))
    chk("开关全默认关", all("默认关" in i[6] for i in ITEMS))
    chk("落盘文件仅3个草案(w_base_teeth/w_calendar/w_shift或w_skipped备选)",
        {"w_base_teeth","w_calendar","w_shift"} <= set(re.findall(r"w_\w+", " ".join(i[4] for i in ITEMS))))
    if report:
        chk("report含12个☐", report.count("☐") >= 12)
        chk("report无✅", "✅" not in report)
        chk("report无实测数值宣称(P(w=0)=数字)", not re.search(r"P\(w=0\)\s*=\s*[0-9]", report))
        chk("report明示不实测/待裁定", "不实测" in report and "待裁定" in report)
        chk("report无过线宣称", "过线候选" not in report.replace("不报过线","").replace("不得称过线候选",""))
    fails = 0
    for name, ok in checks:
        print(f"CHECK {'PASS' if ok else 'FAIL'}: {name}")
        fails += (not ok)
    print(f"checks {len(checks)} fails {fails}")
    print("结论: 12项逐项给落盘位置/类型/开关草案，全☐待裁定，未改引擎、未实测、不报过线。")
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
