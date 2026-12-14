#!/usr/bin/env python3
"""4024 多重检验试验台账规范: 登记模板校验 + 存量 report 回填可行性抽样.
只规范不重算, 不跑新回测. 4019 下限口径: 已勾项数仅下限代理, 真实试验 >=15000.
抽样部分经 PAT helper 拉 report.md (403/429 立停); helper 不可用时该节标未核实,
模板校验部分纯本地可复跑.
用法: python3 run.py [--todo HELPER_TODO.md] [--sample-n 30] [--seed 4024]
"""
import argparse, json, os, random, re, subprocess, sys, tempfile
from pathlib import Path

# ---------- 1. 登记模板 schema ----------
# (字段, 必填级别, 说明)  级别: 必填 / 条件必填 / 选填
SCHEMA = [
    ("trial_id", "必填", "HELPER编号-序号, 全局唯一, 如 4026-01"),
    ("registered_at", "必填", "预注册时间(跑前); 存量回填写 retrospective+回填日期"),
    ("mechanism", "必填", "一句话机制: 谁买/催化/强制流; 写不出不开跑"),
    ("target_window", "必填", "预期方向与窗口, 如 10日+50% 的可达路径"),
    ("parent_trial_id", "必填", "变体血缘: 父试验id; 首创写 none(防换名重测)"),
    ("in_sample_flag", "必填", "是否样本内启发: 0/1"),
    ("universe_pit", "必填", "宇宙+ST/退市 point-in-time 口径"),
    ("data_snapshot", "必填", "数据文件+区间+hash或等价不可变标识"),
    ("entry_exit", "必填", "入场/离场时点, T+1 可执行口径"),
    ("cost_slippage", "必填", "成本/滑点档列表, 如 [0.25,0.5,1.0]%"),
    ("param_grid", "必填", "参数轴与取值: {轴名:[取值...]}; 无参数写 {}"),
    ("param_cells", "必填", "参数格数=各轴取值数之积(脚本验算); 无参数=1"),
    ("seeds", "条件必填", "随机试验种子列表; 确定性写 deterministic"),
    ("trial_count_expanded", "必填", "计入多重检验展开数=cells x 种子数 x 成本档数"),
    ("selection_rule", "必填", "事前选优规则/主指标(防事后挑最优格)"),
    ("split_half_plan", "必填", "代码末位奇偶分半预注册; 不适用写原因"),
    ("status", "必填", "预注册/已跑/已杀/观察/纸面"),
    ("result_pointer", "条件必填", "已跑必填: report路径+主结果+formal_pass"),
    ("unverified_notes", "选填", "未核实项清单"),
]
FIELDS = [f for f, _, _ in SCHEMA]
FLOOR_4019 = 15000  # 4019: 真实试验下限, 已勾3124仅下限代理

def validate(row):
    errs = []
    for f, level, _ in SCHEMA:
        v = row.get(f)
        if level == "必填" and (v is None or v == "" or v == []):
            errs.append(f"缺必填:{f}")
    if row.get("status") in ("已跑", "已杀", "观察", "纸面") and not row.get("result_pointer"):
        errs.append("已跑缺result_pointer")
    grid = row.get("param_grid")
    if isinstance(grid, dict):
        cells = 1
        for axis, vals in grid.items():
            if not isinstance(vals, list) or not vals:
                errs.append(f"param_grid轴{axis}取值为空")
            else:
                cells *= len(vals)
        if row.get("param_cells") != cells:
            errs.append(f"param_cells={row.get('param_cells')} != 网格积{cells}")
    seeds = row.get("seeds")
    if seeds is None or seeds == "" or seeds == []:
        errs.append("缺seeds(确定性须写deterministic)")
        n_seed = 0
    elif seeds == "deterministic":
        n_seed = 1
    elif isinstance(seeds, list):
        n_seed = len(seeds)
    else:
        errs.append("seeds类型非法"); n_seed = 0
    cost = row.get("cost_slippage")
    n_cost = len(cost) if isinstance(cost, list) and cost else 0
    if isinstance(row.get("param_cells"), int) and n_seed and n_cost:
        expect = row["param_cells"] * n_seed * n_cost
        if row.get("trial_count_expanded") != expect:
            errs.append(f"trial_count_expanded={row.get('trial_count_expanded')} != {expect}")
    if row.get("in_sample_flag") not in (0, 1):
        errs.append("in_sample_flag须0/1")
    return errs

EXAMPLES = [
    ("示例A_确定性单格(应通过)", dict(
        trial_id="4026-01", registered_at="2026-12-16T09:00+08:00",
        mechanism="示例: 强制平仓盘出清后承接盘回补(仅示例,非真实试验)",
        target_window="示例: 10日方向向上", parent_trial_id="none", in_sample_flag=0,
        universe_pit="主板, point-in-time isST, 含退市", data_snapshot="示例文件+区间+hash",
        entry_exit="信号次日开盘买, T+1后离场", cost_slippage=[0.5],
        param_grid={}, param_cells=1, seeds="deterministic", trial_count_expanded=1,
        selection_rule="唯一格, 无选优", split_half_plan="代码末位奇偶, 每半五线",
        status="预注册", result_pointer="", unverified_notes="")),
    ("示例B_网格多种子(应通过)", dict(
        trial_id="4026-02", registered_at="2026-12-16T09:00+08:00",
        mechanism="示例: 公告催化后跟随买盘(仅示例)", target_window="示例: 10日+50%路径",
        parent_trial_id="4026-01", in_sample_flag=1,
        universe_pit="主板, point-in-time isST, 含退市", data_snapshot="示例文件+区间+hash",
        entry_exit="公告次日开盘买", cost_slippage=[0.25, 0.5, 1.0],
        param_grid={"阈值": [0.03, 0.04, 0.05], "持有日": [3, 5, 10]}, param_cells=9,
        seeds=[1, 2, 3, 4, 5], trial_count_expanded=135,
        selection_rule="事前定主指标=终值中位, 全格上报", split_half_plan="代码末位奇偶",
        status="已跑", result_pointer="research/helper/示例/report.md formal_pass=0",
        unverified_notes="")),
    ("示例C_缺机制且格数错(应拦截)", dict(
        trial_id="4026-03", registered_at="2026-12-16T09:00+08:00", mechanism="",
        target_window="示例", parent_trial_id="none", in_sample_flag=0,
        universe_pit="主板", data_snapshot="示例", entry_exit="次日开盘",
        cost_slippage=[0.5], param_grid={"阈值": [0.03, 0.04]}, param_cells=5,
        seeds="", trial_count_expanded=5, selection_rule="挑最好",
        split_half_plan="奇偶", status="预注册", result_pointer="", unverified_notes="")),
]

# ---------- 2. 存量回填抽样 ----------
# 字段 -> report.md 中显式命中的正则(命中=有显式文字, 不等于值可信/可机读)
EXTRACT = {
    "mechanism(机制/假设)": r"机制|假设|催化|买方|强制",
    "param_cells(参数格数)": r"参数格|格数|网格|grid|组合数|变体数|试验数|trials",
    "seeds(种子)": r"种子|seed",
    "universe_pit(宇宙/ST)": r"主板|isST|退市|ST",
    "entry_exit(入场离场)": r"入场|买入|离场|卖出|T\+1",
    "cost_slippage(成本滑点)": r"成本|滑点|0\.5%",
    "data_interval(数据区间)": r"20\d\d[-–—/]\d",
    "split_half(奇偶分半)": r"分半|奇偶",
    "formal_pass": r"formal_pass\s*=",
    "terminal(终值)": r"终值",
}

def fetch_via_helper(repo_path, out):
    helper = os.environ.get("GH_PAT_HELPER",
        str(Path.home() / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"))
    if not Path(helper).exists():
        return None, "helper不存在"
    r = subprocess.run([sys.executable, helper, "get-file", "angle1597", "ashare-data",
                        repo_path, "--out", str(out)], capture_output=True, text=True)
    try:
        status = json.loads(r.stdout).get("status")
    except Exception:
        status = None
    if status in (403, 429):
        print(f"STOP status={status} path={repo_path} (403/429停, 不重试)")
        sys.exit(2)
    if status != 200:
        return None, f"status={status}"
    return Path(out).read_text(encoding="utf-8", errors="replace"), "ok"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--todo", default="")
    ap.add_argument("--sample-n", type=int, default=30)
    ap.add_argument("--seed", type=int, default=4024)
    args = ap.parse_args()

    print("=== 4024 多重检验试验台账规范 ===")
    print(f"4019下限口径: 已勾3124(4019时点)仅下限代理, 真实试验>={FLOOR_4019}")
    print(f"台账计数规则: N = max({FLOOR_4019}, 存量回填可核展开数) + 启用后新试验展开数之和")
    print("  存量回填只做结构化, 不得把N降到下限以下; 回填与下限重叠部分不重复加。")
    print(f"\n--- 登记模板 schema: {len(SCHEMA)}字段 ---")
    for f, level, desc in SCHEMA:
        print(f"{f} [{level}] {desc}")
    n_req = sum(1 for _, l, _ in SCHEMA if l == "必填")
    n_cond = sum(1 for _, l, _ in SCHEMA if l == "条件必填")
    print(f"必填={n_req} 条件必填={n_cond} 选填={len(SCHEMA)-n_req-n_cond}")

    print("\n--- 示例行校验 ---")
    ok = True
    for name, row in EXAMPLES:
        errs = validate(row)
        print(f"{name}: {'PASS' if not errs else 'FAIL ' + '; '.join(errs)}")
        if name.endswith("(应通过)") and errs: ok = False
        if name.endswith("(应拦截)") and not errs: ok = False
    # 字段完整性: 示例A/B 覆盖全部字段键
    for name, row in EXAMPLES[:2]:
        missing = [f for f in FIELDS if f not in row]
        print(f"{name} 字段键覆盖 {len(FIELDS)-len(missing)}/{len(FIELDS)} 缺={missing}")
        if missing: ok = False
    # 累计下限单调性演示(示例数字, 非真实试验)
    demo_new = EXAMPLES[0][1]["trial_count_expanded"] + EXAMPLES[1][1]["trial_count_expanded"]
    print(f"示例累计: N=max({FLOOR_4019},回填可核未核实)+{demo_new}={FLOOR_4019+demo_new} (示例行非真实试验, 仅验公式)")
    print(f"template_validation={'PASS' if ok else 'FAIL'}")

    print(f"\n--- 存量回填可行性抽样 (seed={args.seed}, n={args.sample_n}) ---")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        if args.todo and Path(args.todo).exists():
            todo_text = Path(args.todo).read_text(encoding="utf-8")
            print(f"todo_source={args.todo}")
        elif (Path(__file__).resolve().parent.parent / "HELPER_TODO.md").exists():
            p = Path(__file__).resolve().parent.parent / "HELPER_TODO.md"
            todo_text = p.read_text(encoding="utf-8"); print(f"todo_source={p}")
        else:
            todo_text, why = fetch_via_helper("research/HELPER_TODO.md", td / "TODO.md")
            print(f"todo_source=PAT helper ({why})")
            if todo_text is None:
                print("抽样未核实: HELPER_TODO 不可得"); print("formal_pass=0"); return
        items = []
        for ln in todo_text.splitlines():
            m = re.match(r"^(\d+)\.\s", ln)
            if m:
                fm = re.search(r"[（(](\d+_[^）)]+)[）)]\s*。?\s*$", ln)
                items.append((int(m.group(1)), "✅" in ln, fm.group(1) if fm else None))
        checked = [i for i in items if i[1]]
        with_folder = [i for i in checked if i[2]]
        print(f"numbered={len(items)} checked={len(checked)} checked_with_folder={len(with_folder)}")
        sample = random.Random(args.seed).sample(with_folder, min(args.sample_n, len(with_folder)))
        hits = {k: 0 for k in EXTRACT}
        fetched, failed = 0, []
        for num, _, folder in sorted(sample):
            text, why = fetch_via_helper(f"research/helper/{folder}/report.md", td / "r.md")
            if text is None:
                failed.append((num, folder, why)); continue
            fetched += 1
            got = [k for k, pat in EXTRACT.items() if re.search(pat, text, re.I)]
            for k in got: hits[k] += 1
            print(f"item {num} {folder}: chars={len(text)} hits={len(got)}/{len(EXTRACT)} {got}")
        print(f"sampled={len(sample)} fetched={fetched} failed={failed}")
        if fetched:
            for k, v in hits.items():
                print(f"extractable {k}: {v}/{fetched} = {v/fetched:.1%}")
            core = ["mechanism(机制/假设)", "param_cells(参数格数)", "seeds(种子)"]
            print("核心三字段(机制/格数/种子)显式命中率见上; 命中=有显式文字, 值是否可机读未核实")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
