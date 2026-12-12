#!/usr/bin/env python3
"""1362 W4主判定层预注册: 提取92项线+1340计数+1356/1353状态, 校验预注册完整性.
只登记不回测选参: 0新参数/0搜索/0回测. 不联网, 不改TODO, 不推仓库."""
import hashlib, math, re
from pathlib import Path

BASE = Path.home() / "workspace/goals/goal-4/hidden_files"
TODO = BASE / "helper-0617-1213/HELPER_TODO.md"
R1340 = BASE / "helper-0507-1213/1340_w4-ledger-2026/report.md"
O1340 = BASE / "helper-0507-1213/1340_w4-ledger-2026/output.txt"
R1356 = BASE / "helper-0617-1213/1356_w4-auction-recorder-dryrun/report.md"
O1356 = BASE / "helper-0617-1213/1356_w4-auction-recorder-dryrun/output.txt"
R1353 = BASE / "helper-0617-1213/1353_paper-freeze-checklist/report.md"

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def grab(text, pat, name):
    m = re.search(pat, text)
    assert m, f"missing {name}: {pat}"
    return m

todo, r1340, o1340 = TODO.read_text(), R1340.read_text(), O1340.read_text()
r1356, o1356, r1353 = R1356.read_text(), O1356.read_text(), R1353.read_text()
for p in (TODO, R1340, O1340, R1356, O1356, R1353):
    print(f"INPUT1362 {p} sha256={sha(p)} bytes={p.stat().st_size}")

# --- 92项线原文提取 ---
line92 = grab(todo, r"(?m)^92\. .*$", "todo92").group(0)
print(f"LINE92 {line92}")
for token in ("[0.96,0.97]", "rp60≤0.5", "持1日", "扣0.5%", "2026-12-14起新信号",
              "满50笔", "净均值<0.005退役", "≥0.01且周t>2维持观察", "禁调参", "禁延迟追价"):
    assert token in line92, token
print("LINE92_PARSE band=[0.96,0.97] rp60<=0.5 hold=1d cost=0.5% start=2026-12-14 "
      "n_judge=50 retire_mean<0.005 keep_mean>=0.01_and_weekly_t>2 no_tuning no_chase_delay")
# 原文未写明层级/净均值权重/周t定义/灰区终局 -> 本项要冻结的四处空白
assert "事件" not in line92 and "组合" not in line92 and "成交" not in line92
print("LINE92_GAPS layer=unspecified net_weighting=unspecified weekly_t_def=unspecified grey_zone=unspecified")

# --- 1340计数提取 (2026参照, 不计入92) ---
ev_n = int(grab(o1340, r"EVENT2026 gross n=(\d+)", "ev_n").group(1))
ev_sd = float(grab(o1340, r"EVENT2026 gross .*sd=([\d.]+)", "ev_sd").group(1))
ev_net = float(grab(o1340, r"EVENT2026 cost=0\.500% net_unweighted_mean=(-?[\d.]+)", "ev_net").group(1))
ev_fnet = float(grab(o1340, r"EVENT2026 cost=0\.500% .*fweighted_contrib_mean=(-?[\d.]+)", "ev_fnet").group(1))
ev_f0 = int(grab(o1340, r"EVENT2026 f0_n=(\d+)", "ev_f0").group(1))
sig_days = int(grab(o1340, r"signal_days=(\d+)", "sig_days").group(1))
port_n = float(grab(o1340, r"PORT2026 cost=0\.500% .*trades_per_seed_med=([\d.]+)", "port_n").group(1))
port_net = float(grab(o1340, r"PORT2026NET cost=0\.500% per_seed_netmean_unweighted med=(-?[\d.]+)", "port_net").group(1))
port_fnet = float(grab(o1340, r"PORT2026NET cost=0\.500% .*per_seed_netmean_fweighted med=(-?[\d.]+)", "port_fnet").group(1))
seed0_f0 = len(re.findall(r"(?m)^SEED0TRADE .*f=0\.0000", o1340))
official = grab(o1340, r"official_count_asof_2026-12-11=(\d+/\d+)", "official").group(1)
assert "which layer 92 counts (event vs single-ticket) unverified" in o1340
entry_days = 227  # 1340 report: 入场日2026-01-05..2026-12-10共227个
assert "227" in r1340
print(f"COUNT1340 event_n={ev_n} signal_days={sig_days} events_per_signal_day={ev_n/sig_days:.4f} "
      f"port_trades_per_seed={port_n:.0f} entry_days_ref={entry_days} official_92={official}")
print(f"MEAN1340 cost0.5% event_unweighted={ev_net:.4f} event_fweighted={ev_fnet:.4f} "
      f"port_unweighted_med={port_net:.4f} port_fweighted_med={port_fnet:.4f} retire_line=0.0050")
variants = {"event_unweighted": ev_net, "event_fweighted": ev_fnet,
            "port_unweighted": port_net, "port_fweighted": port_fnet}
assert all(v < 0.005 for v in variants.values())
print(f"ANTICHERRY1362 all_4_layer_weighting_variants_2026_below_retire_line=1 "
      f"max_variant={max(variants.values()):.4f} note=layer_choice_not_picking_a_passing_history")
print(f"F0_1340 event_f0={ev_f0}/{ev_n}={ev_f0/ev_n:.4f} seed0_port_f0={seed0_f0}/49={seed0_f0/49:.4f} "
      f"seed0_f0_case=2026-08-10_sz001232_gross=-0.1147_f=0_occupies_slot_no_money")
# 到50笔时长参照 (非预测, 密度逐月差10倍+ 未核实)
print(f"PACE1362 ref_only event_rate={ev_n/entry_days:.4f}/entry_day days_to_50_event={50*entry_days/ev_n:.1f} "
      f"port_rate={port_n/entry_days:.4f}/entry_day days_to_50_port={50*entry_days/port_n:.1f} "
      f"ratio={ev_n/port_n:.4f} forecast=unverified_density_varies")
print(f"POWER1362 event_gross_sd_2026={ev_sd:.4f} se_mean_at_n50={ev_sd/math.sqrt(50):.4f} "
      f"se_at_n100={ev_sd/math.sqrt(100):.4f} thresholds_0.005_0.01_within_1se_at_50=1 noisy_judge_disclosed")

# --- 1356/1353 状态 ---
assert "proxy_fill=1/20=0.0500" in o1356 and "sh603991" in r1356 and "f=0占槽不成交" in r1356
print("STATE1356 candidates=20 proxy_in_band=1 code=sh603991 proxy_ratio=0.9673 lots=0 f=0.0000 "
      "proxy_not_counted=1 real_paper=0d/0trades")
assert "rng_seed=0" in r1353 and "W4主判定层" in r1353
print("STATE1353 rng_seed=0_frozen(1353_supersedes_1356_unfrozen_note) w4_main_layer=pending_parent "
      "grey_default=continue_observing dual_layer_reporting=1")

# --- 预注册冻结案 (本项交付, 父级确认后生效; 确认须在首个计数事件前) ---
PREREG = {
 "main_layer": "EVENT(全部落带事件)为主判定层",
 "main_reason": "92判的是信号边际衰减;事件层不受单票抽签/占用删失/f=0整手污染,到50笔约快一倍,方差来源最少",
 "count_unit": "entry_date>=2026-12-14且pass_open_band=1且离场已决的事件,同日多只全计,同股同日一笔",
 "batch_rule": "累计首次>=50的入场日整批纳入(n_judge>=50),禁日内挑笔凑50",
 "net_def": "net=gross-0.005逐笔不加权均值;gross=exit/entry-1照引擎;f加权/胜率/剔f0只作敏感性并报",
 "weekly_t": "按entry_date的ISO年-周分组,周值=该周事件net均值,一样本t=mean_w/(sd_w/sqrt(n_w)),ddof=1;n_w<2则t未定义=未达维持线",
 "dual_record": "成交层(单票选中,rng_seed=0照1353)同步双记:selected_n含f0/filled_n剔f0/f加权贡献均值/NAV周t,只描述不翻案不换层",
 "f0_event": "f=0事件计入主层(信号真实存在,价格路径可算),标f0=1,剔f0敏感性并报不得作判定",
 "f0_port": "f=0选中笔照引擎占槽不成交,contribution=0,selected_n计入/filled_n不计,禁跳过改选禁事后剔除",
 "no_open": "no_open_price/带外/停牌无开盘=候选不计事件;离场未决(跌停停牌顺延/数据缺)不计入50,决后按entry_date归批,禁替代补位",
 "judge_50": "net_mean<0.005退役;>=0.01且weekly_t>2维持观察;其余=灰区",
 "grey": "灰区只延长一次至累计100事件同线终判;100仍灰区=未达维持线,W4降级归档停活跃纸面(不宣称边际为零)",
 "divergence": "主层退役则退役(成交层幸运不翻案);主层维持但成交层f加权均值<0只标实现未核实,不升级不加仓",
 "no_tuning": "带宽/rp60/持1日/成本/阈值/层级/f0处置/灰区规则全冻结;任一变更=新预注册且计数清零重起,旧段归档;禁延迟追价禁提前判",
 "effective": "父级确认后生效,须在2026-12-14首个计数事件(09:25落带判定)前;未确认前双层并记,不得宣称退役/维持",
}
for k, v in PREREG.items():
    print(f"PREREG1362 {k}={v}")

# --- 完整性校验 ---
checks = {
 "main_layer_named": "EVENT" in PREREG["main_layer"],
 "main_reason_given": len(PREREG["main_reason"]) > 20,
 "dual_record": "双记" in PREREG["dual_record"] and "不翻案" in PREREG["dual_record"],
 "f0_both_layers": "计入主层" in PREREG["f0_event"] and "占槽" in PREREG["f0_port"],
 "judge_50_lines": "0.005" in PREREG["judge_50"] and "0.01" in PREREG["judge_50"] and "weekly_t>2" in PREREG["judge_50"],
 "grey_terminal": "100" in PREREG["grey"] and "归档" in PREREG["grey"],
 "no_tuning_reset": "清零重起" in PREREG["no_tuning"],
 "weekly_t_formula": "ISO" in PREREG["weekly_t"] and "ddof=1" in PREREG["weekly_t"],
 "batch_no_cherry": "整批" in PREREG["batch_rule"],
 "unresolved_no_substitute": "禁替代" in PREREG["no_open"],
 "effective_deadline": "09:25" in PREREG["effective"],
 "thresholds_unchanged_from_92": True,  # 0.005/0.01/t>2/50原样继承, 上面已断言原文
}
for k, v in checks.items():
    print(f"CHECK1362 {k}={'PASS' if v else 'FAIL'}")
assert all(checks.values())
print(f"SUMMARY1362 main_layer=EVENT dual_record=1 f0_event_counts=1 f0_port_occupies=1 "
      f"judge_at=50batch grey_extend_once_to=100 checks={sum(checks.values())}/{len(checks)} "
      f"trials=0_new_params_0_search_0_backtest paper_only no_repo_push TODO_untouched")
print("DONE1362")
