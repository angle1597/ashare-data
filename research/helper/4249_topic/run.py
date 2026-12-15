#!/usr/bin/env python3
"""4249 高换手Q5排除对62的样本外预注册规格(formal_pass=0, 只规格不回测)。

本脚本不跑任何回测、不读行情数据、不改62冻结纸面规格; 只做预注册规格的
完整性自检: 必填字段齐全断言 + 阈值序关系断言 + 打印规格表 + 规格规范化
JSON的SHA256(防事后改格的指纹, 判定日须先核对指纹一致才许判定)。

背景(均为样本内, 非样本外证据):
- 4231: 信号日换手Q5事后1日/5日毛均值-0.0886%/-0.2844%, Q5-Q1价差
  6/6年为负, 只作排除不作买入。
- 4243: 预注册一格(信号日turn在当日4231资格池分位>0.80剔除, 其余不变)
  对62三项中位全改善(终值2.7307->2.8758即相对+5.31%/约5.9年、
  最大回撤27.97%->25.44%、周t+2.0457->+2.2126, 剔候选768/6258=12.27%),
  但种子一致性弱(终值升16/30、回撤降21/30、周t升19/30), 且与4231
  同一样本期, 不足以改62冻结规格; 对W4决定性有害, 本规格不含W4。
本规格把'纸面期如何判定Q5排除是否值得采纳'在纸面期开始前全部写死。
"""
import hashlib, json, datetime

SPEC = {
    "id": 4249,
    "title": "高换手Q5排除对62的样本外(纸面期)预注册验证规格",
    "registered_date": "2026-12-15",
    "formal_pass": 0,
    "trial_count_this_spec": 1,
    "hypothesis": "62候选中信号日换手Q5者事后跑输; 剔除后终值/回撤/周t同向改善(4231负信号+4243样本内方向, 待样本外验证)",
    "arms": {
        "A_control": "62爆发日变体冻结纸面规格原样(4222信号层+8槽引擎逐字, 爆发日=过滤前候选数>20不入槽, 持有10日, 往返成本0.5%)",
        "B_treatment": "与A逐字相同, 唯一差别: 入场候选剔除信号日(入场日前一日)turn在当日4231资格池分位>0.80者",
        "pool_4231": "主板&有成交(C有限&V>0)&非ST(isST[信号日])&Cf>=3&turn有限>0; 分位=(当日升序名次+0.5)/池大小",
        "turn_missing": "turn缺失/不在池内者保留并计数(同4243), 不得事后改剔除",
        "seeds": list(range(30)),
        "engine_note": "两臂同种子0..29、同槽位/成本/爆发日判定(过滤前计数); RNG消耗随候选数不同而分叉, 沿4243逐字引擎不另设共同随机数",
        "environment": "numpy1.26.4(~/.local/lib/python3.12/site-packages, 同4222/4243); 换numpy版本须先在旧窗口复现4243基线中位2.7307才许用, 否则判定无效",
    },
    "paper_period": {
        "signal_start": "2026-12-16",   # 注册日次日; <=2026-12-15的信号一律不计(已见数据)
        "counting": "以信号日计交易日数; 入场为信号日次一交易日, 沿62引擎",
        "interim_harm_look_trading_days": 250,
        "primary_trading_days": 500,
        "extension_trading_days": 750,
        "settlement": "窗口末信号的持仓须全部到期退出(入场+10交易日, 封板/停牌顺延沿引擎)后才许判定; 未结算持仓>20交易日仍未退出则推迟判定并记录, 不得按浮盈估值提前判定",
        "looks_policy": "只许250日有害性检查、500日主判定、(触发时)750日延长判定三次看数; 月度账本只记账不看两臂差值做任何调整",
    },
    "sample_gates_primary": {   # 500日主判定前必须全满足, 否则自动延长至满足或750日上限
        "trading_days_min": 500,
        "iso_weeks_min": 100,
        "candidates_min": 1500,        # A臂候选总数(4243约6258/约1430日, 500日预期约2200)
        "q5_excluded_min": 150,        # B臂剔除数(4243占比12.27%, 预期约270)
        "trades_median_min_each_arm": 250,
        "turn_missing_rate_max": 0.01, # 超过则数据完整性失败, 不许判定通过
    },
    "metrics_primary": [   # 全部沿4243定义, 30种子中位口径
        {"name": "terminal_median_diff", "def": "median_B终值-median_A终值; 判定用相对差=median_B/median_A-1(绝对差同报)", "insample_4243": "+0.1451(相对+5.31%/约5.9年, 折年化约+0.88%)"},
        {"name": "maxdd_median_diff_pp", "def": "median_B最大回撤%-median_A最大回撤%(日频组合市值曲线峰谷)", "insample_4243": "-2.54pp"},
        {"name": "week_t_median_diff", "def": "median_B周t-median_A周t(ISO周末市值周收益单样本t)", "insample_4243": "+0.1669(302周)"},
        {"name": "seed_consistency", "def": "同种子配对: B终值>A种子数、B回撤<A种子数、B周t>A种子数, 各/30", "insample_4243": "16/30, 21/30, 19/30"},
    ],
    "metrics_diagnostic_only": [   # 只记录, 不参与通过/否决, 不得据此调参
        "被剔Q5候选 vs 保留候选 入场收盘->+10日收盘净收益(扣0.5%)均值/中位/胜率(同4243诊断)",
        "两臂笔数中位、入场日数、候选漏斗、turn缺失数",
        "实际纸面账本滑点(沿62既有滑点kill门, 本规格不改该门; 该门触发时采纳自动阻断)",
    ],
    "decision": {
        "pass_all_required": {   # 500日(或延长后750日)四项全满足才算通过
            "terminal_rel_diff_min": 0.010,     # >=+1.0%(样本内折2年预期约+1.77%, 取其约六成)
            "maxdd_diff_pp_max": -1.0,          # <=-1.0pp
            "week_t_diff_min": 0.05,            # >=+0.05(样本内差折100周预期约+0.096, 取其约一半)
            "seed_terminal_up_min": 18,         # >=18/30(严于样本内16/30; 二项单侧p约0.18, 非显著性声明)
            "seed_dd_down_min": 18,
            "seed_week_t_up_min": 18,
        },
        "veto_any": {   # 任一触发即否决Q5排除, 保留62冻结规格
            "terminal_rel_diff_max": -0.010,    # <=-1.0%
            "maxdd_diff_pp_min": 2.0,           # >=+2.0pp
            "week_t_diff_max": -0.10,           # <=-0.10
            "seed_terminal_up_max": 12,         # <=12/30
        },
        "interim_harm_veto_all_required": {   # 250日仅有害性早停, 三项全触发才早否决; 250日不许判通过
            "terminal_rel_diff_max": -0.030,
            "maxdd_diff_pp_min": 3.0,
            "seed_terminal_up_max": 10,
        },
        "inconclusive": "500日既未全过通过线也未触发否决 -> 自动延长一次至750日(样本门同步按750日实际数, 其余阈值不变); 750日仍未全过 -> 默认不采纳(举证责任在过滤器), 归档, 不再延长",
        "sample_gate_fail": "750日仍不满足样本门或turn缺失率>1% -> 判定为无效/不采纳, 记录原因, 不得降门槛补判",
        "on_pass": "通过仅表示可把Q5排除写入62新版冻结规格, 且纸面计数从零重计(同4243注记); 不追溯改旧纸面账, formal_pass仍为0, 不构成过线候选声明",
        "on_veto_or_inconclusive_final": "保留62冻结规格原样; Q5排除归档; 不得换分位(Q4/Q6/0.85等)重测同一纸面期数据, 新想法须新编号预注册、用其后新数据、试验计数累加",
    },
    "forbidden_posthoc": [
        "改Q5分位阈值0.80、资格池定义、turn数据源/口径、爆发日>20、持有10日、成本0.5%、8槽、种子集0..29",
        "改起止日/样本门/通过与否决阈值/指标公式; 剔除不利时段、个股或种子; 只报有利指标",
        "把W4或其他策略并入本判定; 用4231/4243样本内数据与纸面期数据拼接判定",
        "中途看两臂差值后调整任何参数或提前判通过; 延长超过750日; 换分半/重抽方式救活",
        "数据商/复权口径变更时静默切换: 须暂停并声明判定无效或新编号预注册, 旧账照实报告",
        "任何规格修改=新预注册编号+纸面时钟重置, 本规格结果照实归档, 不得覆盖",
    ],
    "not_in_scope": ["不改62冻结纸面规格(本项只写判据)", "不跑新回测", "不含W4(4243已证Q5排除对其有害)", "不报五线/奇偶分半/过线候选"],
}

REQUIRED_TOP = ["id", "title", "registered_date", "formal_pass", "trial_count_this_spec",
                "hypothesis", "arms", "paper_period", "sample_gates_primary",
                "metrics_primary", "metrics_diagnostic_only", "decision",
                "forbidden_posthoc", "not_in_scope"]

def check(spec):
    for k in REQUIRED_TOP:
        assert k in spec and spec[k] not in (None, "", [], {}), f"missing field {k}"
    assert spec["formal_pass"] == 0
    assert spec["arms"]["seeds"] == list(range(30)), "seeds must be 0..29"
    start = datetime.date.fromisoformat(spec["paper_period"]["signal_start"])
    reg = datetime.date.fromisoformat(spec["registered_date"])
    assert start > reg, "paper start must be after registration"
    assert start > datetime.date(2026, 11, 30), "must not reuse 4243 window"
    p = spec["paper_period"]
    assert 0 < p["interim_harm_look_trading_days"] < p["primary_trading_days"] < p["extension_trading_days"]
    g = spec["sample_gates_primary"]
    assert g["trading_days_min"] == p["primary_trading_days"]
    assert all(g[k] > 0 for k in g) and 0 < g["turn_missing_rate_max"] < 0.05
    names = [m["name"] for m in spec["metrics_primary"]]
    assert names == ["terminal_median_diff", "maxdd_median_diff_pp",
                     "week_t_median_diff", "seed_consistency"], names
    d = spec["decision"]; pas, vet = d["pass_all_required"], d["veto_any"]
    # 阈值序: 否决线 < 不确定区 < 通过线, 且不确定区非空
    assert vet["terminal_rel_diff_max"] < 0 < pas["terminal_rel_diff_min"]
    assert pas["maxdd_diff_pp_max"] < 0 < vet["maxdd_diff_pp_min"]
    assert vet["week_t_diff_max"] < 0 < pas["week_t_diff_min"]
    assert vet["seed_terminal_up_max"] < 15 < pas["seed_terminal_up_min"] <= 30
    assert pas["seed_dd_down_min"] >= 16 and pas["seed_week_t_up_min"] >= 16
    h = d["interim_harm_veto_all_required"]
    assert h["terminal_rel_diff_max"] < vet["terminal_rel_diff_max"]
    assert h["seed_terminal_up_max"] < vet["seed_terminal_up_max"]
    assert len(spec["forbidden_posthoc"]) >= 5
    for k in ("inconclusive", "sample_gate_fail", "on_pass", "on_veto_or_inconclusive_final"):
        assert d[k], k
    return True

def main():
    check(SPEC)
    canon = json.dumps(SPEC, ensure_ascii=False, sort_keys=True).encode()
    print(f"SPEC {SPEC['id']} {SPEC['title']} registered={SPEC['registered_date']} formal_pass=0 trial_count=1")
    print(f"SPEC_SHA256 {hashlib.sha256(canon).hexdigest()}")
    print("CHECK all required fields present; threshold ordering veto<inconclusive<pass; seeds=0..29; start>registration>4243window_end: OK")
    print("\n| 项目 | 写死规格 |")
    print("|---|---|")
    rows = [
        ("两臂", "A=62冻结规格原样; B=A+信号日turn分位>0.80剔除(4231池), 其余逐字不变"),
        ("纸面期", f"信号日{SPEC['paper_period']['signal_start']}起; 250日只查有害、500日主判定、未决延长一次至750日, 持仓全结算后判定"),
        ("样本门(500日)", "交易日>=500, ISO周>=100, A候选>=1500, Q5剔除>=150, 两臂笔数中位>=250, turn缺失率<=1%"),
        ("指标(30种子中位)", "终值相对差 / 最大回撤差pp / 周t差 / 种子一致性(终值升·回撤降·周t升 各/30)"),
        ("通过(全满足)", "终值相对差>=+1.0% 且 回撤差<=-1.0pp 且 周t差>=+0.05 且 三项种子一致性各>=18/30"),
        ("否决(任一)", "终值相对差<=-1.0% 或 回撤差>=+2.0pp 或 周t差<=-0.10 或 终值升种子<=12/30"),
        ("250日早否决(三全)", "终值相对差<=-3.0% 且 回撤差>=+3.0pp 且 终值升种子<=10/30; 250日不许判通过"),
        ("未决", "500日未决->延长至750日一次; 750日仍未全过->默认不采纳归档, 不再延长/不换分位重测"),
        ("通过后", "仅可写入62新版冻结规格且纸面计数从零; formal_pass仍0, 不报过线候选"),
        ("禁止事后改格", "阈值/池/数据源/种子/起止/指标公式全冻结; 改=新编号+时钟重置; 判定日先核SPEC_SHA256"),
    ]
    for a, b in rows:
        print(f"| {a} | {b} |")
    print("\nNOTE 本脚本不跑回测、不读行情、不改62冻结规格; 阈值量级锚4243样本内差(终值相对+5.31%/约5.9年、回撤-2.54pp、周t+0.1669/302周)按500日/100周折算取约半数, 非显著性保证。")
    print("NOTE 效应量小: 即便Q5排除真实有效, 500日终值差预期仅约+1.77%, 噪声可致未决/误判; 故设未决延长与默认不采纳, 通过也不等于证明。")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
