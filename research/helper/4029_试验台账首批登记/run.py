#!/usr/bin/env python3
"""4029 试验台账首批登记: 按4024的19字段模板登记4021-4028八项, 只登记不重算.

来源: 4021-4025本地report.md/output.txt(已完成); 4026-4028尚在并行,
仅按HELPER_TODO题面预登记, 数字字段标未核实待其report回填核对, 不编数字.
八项均为非收益试验(记账/字段可行性/规范/汇总/验收/记录表), 源报告明示
试验计数=0者(4021/4023)按0登记; 其余已完成项无新规则/无选优, 展开数记0
不计入多重检验N(4024公式cells x 种子 x 成本档适用于收益试验族;
本批以selection_rule标注非收益试验作为展开数=0的显式例外, 脚本校验该标注).
4026-4028展开数未核实, 待回填确认后才可记0, 本脚本不预先计入.
输出: 打印校验结果并写同目录 ledger.csv(19字段台账表).
用法: python3 run.py
"""
import csv, json
from pathlib import Path

FIELDS = ["trial_id", "registered_at", "mechanism", "target_window",
          "parent_trial_id", "in_sample_flag", "universe_pit", "data_snapshot",
          "entry_exit", "cost_slippage", "param_grid", "param_cells", "seeds",
          "trial_count_expanded", "selection_rule", "split_half_plan",
          "status", "result_pointer", "unverified_notes"]
FLOOR_4019 = 15000
NON_RETURN = "非收益试验,不计入N"

ROWS = [
 dict(trial_id="4021-01", registered_at="retrospective 2026-12-15",
   mechanism="纸面首行记账: 候选数/爆发日门/isST状态/净值按4016表头当日钉死留痕, 空仓原因显形防事后改口径",
   target_window="不适用(真样本外纸面跟踪首日记账, 非新测10日+50%)",
   parent_trial_id="3071/3079冻结规格+4016模板", in_sample_flag=1,
   universe_pit="主板前缀600/601/603/605/000/001/002/003, 上市>=120日, 价>=3, PIT逐日isST剔除, 近61日无|单日收益|>25%",
   data_snapshot="ashare_mainboard_daily_20231212_20261211.csv.gz+gap_20261214.csv, rows=2316429 days=728 2023-12-12..2026-12-14, hash未核实",
   entry_exit="T日信号 T+1收盘买(复核不过作废不递补) 持10日收盘卖 封跌停/停牌顺延; 本日无进槽",
   cost_slippage=[0.25, 0.5, 1.0], param_grid={}, param_cells=1,
   seeds="deterministic", trial_count_expanded=0,
   selection_rule="无选优: 3079冻结规格字典序选股; "+NON_RETURN+"(源报告试验计数=0)",
   split_half_plan="不适用: 只记账不测新规则, 3071五线/分半已在3071判定不复判",
   status="已跑",
   result_pointer="research/helper/4021_纸面日报首日实跑/report.md 正式候选0净值1.000000纸面0/30 formal_pass=0",
   unverified_notes="信号日isST 0/3282缺失fail-closed; 财报不亏未核实; nhist口径差异未核实; 父候选3071样本内启发"),
 dict(trial_id="4022-01", registered_at="retrospective 2026-12-15",
   mechanism="回购公告正文金额上限/价上限字段可解析性验证, 为金额占市值与价上限溢价分档补字段前提",
   target_window="不适用(只验字段不测收益)",
   parent_trial_id="4017/39号回购字段缺口", in_sample_flag=0,
   universe_pit="本地04公告分类表category=buyback且stage=plan沪深主板公告; ST/退市口径不适用(不构造信号)",
   data_snapshot="04公告表plan_rows=2646剔意见类114余2532, 2021-2026每年等距抽10共60篇+东方财富公告正文接口, hash未核实",
   entry_exit="不适用(无入场/离场)", cost_slippage="不适用(不测收益)",
   param_grid={}, param_cells=1, seeds="deterministic", trial_count_expanded=0,
   selection_rule="无选优: 确定性等距抽样只报可解析率; "+NON_RETURN,
   split_half_plan="不适用: 无策略收益不触发分半门槛",
   status="已跑",
   result_pointer="research/helper/4022_回购正文解析可行性/report.md 双字段54/60=0.9000方案类52/52 formal_pass=0",
   unverified_notes="逐篇人工核对准确率未核实; 全量2532篇可解析率未核实"),
 dict(trial_id="4023-01", registered_at="retrospective 2026-12-15",
   mechanism="3071纸面冻结判据台账: 滑点/评估/fail-closed/冻结参数18条带出处钉死并对照0/30进度",
   target_window="不适用(只记账不调参, 非新测收益窗口)",
   parent_trial_id="3071/3079纸面规格+4016模板", in_sample_flag=1,
   universe_pit="不适用(判据台账不跑回测; 对象为3071主板候选纸面跟踪)",
   data_snapshot="3071/3079/4016三份report.md 2026-12-15经PAT API拉取核读, hash未核实",
   entry_exit="不适用(无交易; 冻结口径T+1收盘买持10日仅登记)",
   cost_slippage=[0.5], param_grid={}, param_cells=1,
   seeds="deterministic", trial_count_expanded=0,
   selection_rule="无选优: PARAM_CHANGES=0 NEW_TRIALS=0; "+NON_RETURN,
   split_half_plan="不适用: 只记账, 3071五线/分半不复判",
   status="已跑",
   result_pointer="research/helper/4023_3071纸面判据台账/report.md 18条判据纸面0/30缺口9项 formal_pass=0",
   unverified_notes="成本公式4016与3079差0.000500只登记不裁定; 滑点判据上溯出处未核实; 父候选3071样本内启发"),
 dict(trial_id="4024-01", registered_at="retrospective 2026-12-15",
   mechanism="多重检验试验台账规范: 19字段登记模板校验+存量report核心字段回填可行性抽样",
   target_window="不适用(只规范不重算)",
   parent_trial_id="4019多重检验下限", in_sample_flag=0,
   universe_pit="不适用(不跑回测; 模板要求新试验登记PIT口径)",
   data_snapshot="HELPER_TODO已勾带目录名3009项中种子4024抽30份report.md全部拉取成功, hash未核实",
   entry_exit="不适用(不跑回测; 模板要求登记T+1可执行时点)",
   cost_slippage="不适用(不重算)", param_grid={}, param_cells=1,
   seeds=[4024], trial_count_expanded=0,
   selection_rule="无选优: 示例A/B/C仅验模板拦截逻辑, 示例展开136非真实试验不计N; "+NON_RETURN,
   split_half_plan="不适用: 规范项无策略收益; 模板要求新试验预注册分半计划",
   status="已跑",
   result_pointer="research/helper/4024_试验台账规范/report.md 模板PASS核心三字段命中26.7%-53.3% formal_pass=0",
   unverified_notes="存量回填可核展开数未核实; 命中不等于值可机读未核实"),
 dict(trial_id="4025-01", registered_at="retrospective 2026-12-15",
   mechanism="DAILY_2026-12-15汇总更新: 4016-4024打勾/过线候选状态/当日第一优先",
   target_window="不适用(汇总项)", parent_trial_id="4016-4024批次汇总",
   in_sample_flag=0, universe_pit="不适用(汇总项)",
   data_snapshot="本地HELPER_TODO副本计数 today_checked_before_4021=235, hash未核实",
   entry_exit="不适用(汇总项)", cost_slippage="不适用(汇总项)",
   param_grid={}, param_cells=1, seeds="deterministic", trial_count_expanded=0,
   selection_rule="无选优: 只汇总已完成项状态; "+NON_RETURN,
   split_half_plan="不适用: 无新策略试验",
   status="已跑",
   result_pointer="research/helper/4025_topic/report.md 今日打勾240过线候选1(3071带保留)正式主线0 formal_pass=0",
   unverified_notes="无(计数口径见源output.txt)"),
 # ---- 4026-4028: 并行中, 按TODO题面预登记, 数字待report回填 ----
 dict(trial_id="4026-01", registered_at="2026-12-15 预登记(并行中,待report回填核对)",
   mechanism="按4022解析器对标准方案/报告书子集限速批量解析回购金额上限/价上限, 只落字段与覆盖率不测收益(题面)",
   target_window="不适用(题面: 只落字段不测收益)",
   parent_trial_id="4022-01", in_sample_flag=0,
   universe_pit="标准方案/报告书子集(题面); 具体宇宙/ST口径未核实待4026 report回填",
   data_snapshot="未核实待4026 report回填(题面: 4022解析器批量解析, 403/429停)",
   entry_exit="不适用(不测收益, 题面)",
   cost_slippage="未核实待回填", param_grid="未核实待回填",
   param_cells="未核实待回填", seeds="未核实待回填",
   trial_count_expanded="未核实待回填",
   selection_rule="题面无选优只报覆盖率; 是否"+NON_RETURN+"待report回填确认",
   split_half_plan="不适用预期(不测收益); 待report回填确认",
   status="预注册", result_pointer="",
   unverified_notes="4026尚在并行: param_grid/param_cells/seeds/cost_slippage/trial_count_expanded/data_snapshot/结果均未核实, 待其report回填核对, 不编数字"),
 dict(trial_id="4027-01", registered_at="2026-12-15 预登记(并行中,待report回填核对)",
   mechanism="isST补数验收: 核2026-12-09..15 isST可得源与字段完整性, 补齐则按4021口径重跑首行记账, 未补齐写明卡点不造数(题面)",
   target_window="不适用(验收/记账项, 题面)",
   parent_trial_id="4021-01", in_sample_flag=1,
   universe_pit="未核实待4027 report回填(题面: isST字段完整性验收)",
   data_snapshot="未核实待4027 report回填(题面区间2026-12-09..15)",
   entry_exit="补齐则同4021口径(题面); 实际时点未核实待回填",
   cost_slippage="未核实待回填", param_grid="未核实待回填",
   param_cells="未核实待回填", seeds="未核实待回填",
   trial_count_expanded="未核实待回填",
   selection_rule="题面无选优: 验收+必要时重跑记账; 是否"+NON_RETURN+"待report回填确认",
   split_half_plan="不适用预期(验收/记账); 待report回填确认",
   status="预注册", result_pointer="",
   unverified_notes="4027尚在并行: isST是否补齐/参数/种子/展开数/结果均未核实, 待其report回填核对, 不编数字; 父项4021父候选样本内启发"),
 dict(trial_id="4028-01", registered_at="2026-12-15 预登记(并行中,待report回填核对)",
   mechanism="3071纸面滑点逐腿记录表首跑: 按4023台账S3判据建表并干跑校验, 无真实腿如实记0(题面)",
   target_window="不适用(记录表干跑, 题面)",
   parent_trial_id="4023-01", in_sample_flag=1,
   universe_pit="不适用预期(滑点记录表); 待4028 report回填确认",
   data_snapshot="未核实待4028 report回填(题面: 4023台账S3判据, 中位>0.15%降级, >=30腿判)",
   entry_exit="不适用预期(无真实腿记0, 题面); 待回填确认",
   cost_slippage="未核实待回填", param_grid="未核实待回填",
   param_cells="未核实待回填", seeds="未核实待回填",
   trial_count_expanded="未核实待回填",
   selection_rule="题面无选优: 干跑校验记录表; 是否"+NON_RETURN+"待report回填确认",
   split_half_plan="不适用预期(记录表); 待report回填确认",
   status="预注册", result_pointer="",
   unverified_notes="4028尚在并行: 真实腿数/参数/种子/展开数/结果均未核实, 待其report回填核对, 不编数字; 父候选3071样本内启发"),
]

PENDING_MARK = "未核实待回填"

def is_pending(v):
    return isinstance(v, str) and PENDING_MARK in v

def validate(row):
    """返回 (errors, pending_fields). 预登记行数字字段以未核实待回填标注,
    不判错但列入pending; 已跑行必须完整且展开数口径自洽."""
    errs, pending = [], []
    for f in FIELDS:
        if f not in row:
            errs.append(f"缺字段键:{f}")
    for f in FIELDS:
        v = row.get(f)
        if is_pending(v):
            pending.append(f)
        elif f != "result_pointer" and (v is None or v == "" or v == []):
            errs.append(f"缺必填:{f}")
    if row.get("status") in ("已跑", "已杀", "观察", "纸面") and not row.get("result_pointer"):
        errs.append("已跑缺result_pointer")
    if row.get("in_sample_flag") not in (0, 1):
        errs.append("in_sample_flag须0/1")
    grid, cells = row.get("param_grid"), row.get("param_cells")
    if isinstance(grid, dict):
        prod = 1
        for axis, vals in grid.items():
            if not isinstance(vals, list) or not vals:
                errs.append(f"param_grid轴{axis}取值为空")
            else:
                prod *= len(vals)
        if cells != prod:
            errs.append(f"param_cells={cells} != 网格积{prod}")
    seeds = row.get("seeds")
    if not is_pending(seeds):
        if seeds is None or seeds == "" or seeds == []:
            errs.append("缺seeds(确定性须写deterministic)")
        elif seeds != "deterministic" and not isinstance(seeds, list):
            errs.append("seeds类型非法")
    exp = row.get("trial_count_expanded")
    if not is_pending(exp):
        if exp == 0:
            # 展开数=0的唯一合法情形: 显式标注非收益试验不计入N
            if NON_RETURN not in str(row.get("selection_rule", "")):
                errs.append("trial_count_expanded=0但未标注非收益试验不计入N")
        elif isinstance(exp, int) and isinstance(cells, int):
            n_seed = 1 if seeds == "deterministic" else (len(seeds) if isinstance(seeds, list) else 0)
            cost = row.get("cost_slippage")
            n_cost = len(cost) if isinstance(cost, list) and cost else 0
            if n_seed and n_cost and exp != cells * n_seed * n_cost:
                errs.append(f"trial_count_expanded={exp} != {cells*n_seed*n_cost}")
        else:
            errs.append(f"trial_count_expanded非法:{exp!r}")
    return errs, pending

def main():
    print("=== 4029 试验台账首批登记 (4024模板19字段, 只登记不重算) ===")
    print(f"台账计数规则(4024): N = max({FLOOR_4019}, 存量回填可核展开数未核实) + 启用后新试验展开数之和")
    ids = [r["trial_id"] for r in ROWS]
    print(f"登记行数={len(ROWS)} trial_id唯一={len(set(ids))==len(ids)} ids={ids}")
    n_done = n_pre = 0
    expanded_verified = 0
    all_ok = True
    for r in ROWS:
        errs, pending = validate(r)
        cov = f"{sum(1 for f in FIELDS if f in r)}/{len(FIELDS)}"
        if r["status"] == "预注册":
            n_pre += 1
            state = "PRE_REGISTERED_PENDING" if not errs else "FAIL"
            print(f"{r['trial_id']} status=预注册 字段键覆盖{cov} pending_fields={pending} "
                  f"param_cells={r['param_cells']} seeds={r['seeds']} expanded={r['trial_count_expanded']} -> {state}"
                  + (f" errs={errs}" if errs else ""))
            if errs: all_ok = False
        else:
            n_done += 1
            expanded_verified += r["trial_count_expanded"]
            state = "PASS" if not errs and not pending else "FAIL"
            print(f"{r['trial_id']} status={r['status']} 字段键覆盖{cov} mechanism已填={bool(r['mechanism'])} "
                  f"param_cells={r['param_cells']} seeds={r['seeds']} expanded={r['trial_count_expanded']} "
                  f"pending={pending} -> {state}" + (f" errs={errs}" if errs else ""))
            if errs or pending: all_ok = False
    print(f"已完成登记(4021-4025)={n_done} 预登记待回填(4026-4028)={n_pre}")
    print(f"已核展开数之和={expanded_verified} (五项均为非收益试验: 记账/字段/台账/规范/汇总)")
    print(f"N下限维持: max({FLOOR_4019},未核实)+{expanded_verified}={FLOOR_4019+expanded_verified}"
          f" (4026-4028展开数未核实未计入, 待回填确认)")
    # 写台账CSV: 复合值JSON编码, 其余原样
    out = Path(__file__).resolve().parent / "ledger.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        for r in ROWS:
            w.writerow({f: (json.dumps(r[f], ensure_ascii=False)
                            if isinstance(r[f], (dict, list)) else r[f]) for f in FIELDS})
    print(f"ledger_csv={out.name} rows={len(ROWS)} cols={len(FIELDS)}")
    print(f"ledger_validation={'PASS' if all_ok else 'FAIL'} "
          f"(已完成5行完整校验通过; 预登记3行pending字段如上, 待report回填后复验)")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
