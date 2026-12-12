#!/usr/bin/env python3
"""491 数据泄漏审计: 本地 helper run.py 静态扫描 (只读, 无网络, 不重跑回测).
样本: ~/workspace/goals/goal-4/hidden_files/**/run.py (排除本目录491自身).
模式: 未来shift/center/bfill/未来下标/财报pubDate vs statDate/复权Cf水平量/行业映射时点/
      全样本拟合/静态ST名/oracle标注/同日门above[t]·elig[t].
静态命中 != 泄漏: 未来下标多为标签/离场; 分类靠行内关键词, 疑点须人工核对 (见report)."""
import hashlib, re
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path.home() / "workspace/goals/goal-4/hidden_files"
SELF = Path(__file__).resolve().parent
files = sorted(p for p in ROOT.rglob("run.py") if SELF not in p.parents and p.parent != SELF)
texts, lines_of = {}, {}
for p in files:
    t = p.read_text(errors="ignore"); texts[p] = t; lines_of[p] = t.splitlines()
rel = lambda p: str(p.relative_to(ROOT))
hashes = Counter(hashlib.sha256(texts[p].encode()).hexdigest() for p in files)
print(f"MANIFEST root={ROOT} run_py_files={len(files)} unique_content={len(hashes)} "
      f"dup_copies={len(files)-len(hashes)} total_lines={sum(len(v) for v in lines_of.values())} self_excluded=491")

PATTERNS = {
 "shift_neg":        r"\.shift\(\s*-",
 "rolling_center":   r"center\s*=\s*True",
 "bfill_method":     r"\.bfill\s*\(|method\s*=\s*['\"]bfill|fillna\([^)]*bfill",
 "interpolate":      r"\.interpolate\s*\(",
 "merge_asof":       r"merge_asof",
 "scaler_fit":       r"fit_transform|StandardScaler|MinMaxScaler|\.fit\(",
 "shuffle_split":    r"shuffle\s*=\s*True|train_test_split",
 "pubDate":          r"pubDate",
 "statDate":         r"statDate",
 "fin_value":        r"netProfit|epsTTM|roeAvg|totalShare|liqaShare",
 "Cf_any":           r"\bCf\b|\bHf\b|\bOf\b|\bLf\b",
 "close_bs":         r"close_bs",
 "industry_any":     r"industry|sector_name|申万|VARYDATE|sina_industry|sw_|行业",
 "isST_pit":         r"isST|ISST",
 "oracle_label":     r"oracle|ORACLE|lookahead|LOOKAHEAD|前视|未来函数",
 "future_index":     r"\[\s*(?:t|s|i|e|en|idx|day|d)\s*\+\s*[1-9]",
 "same_day_gate":    r"above\[\s*t\s*\]|elig\[\s*t\s*\]|gate\[\s*t\s*\]",
}
hits = {}
for name, pat in PATTERNS.items():
    rx = re.compile(pat)
    per = {p: [i+1 for i, ln in enumerate(lines_of[p]) if rx.search(ln)] for p in files}
    per = {p: v for p, v in per.items() if v}
    hits[name] = per
    print(f"PATTERN {name} files={len(per)} lines={sum(len(v) for v in per.values())} "
          f"share_files={len(per)/len(files):.4f}")

# ---- 财报对齐分类 ----
pub, stat, finv = set(hits["pubDate"]), set(hits["statDate"]), set(hits["fin_value"])
print(f"FIN pub_only={len(pub-stat)} stat_only={len(stat-pub)} both={len(pub&stat)} "
      f"fin_value_files={len(finv)} fin_value_no_pub={len(finv-pub)}")
for p in sorted(finv - pub):
    print(f"FIN_VALUE_NO_PUBDATE {rel(p)}")
# statDate 作生效日 (比较/searchsorted/grid date_col), 排除排序键与审计脚本自身讨论
sus = []
for p in sorted(stat):
    for i, ln in enumerate(lines_of[p], 1):
        if re.search(r"statDate", ln) and re.search(r"<=|>=|searchsorted|date_col\s*=\s*['\"]statDate|grid\([^)]*['\"]statDate", ln) \
           and "sort" not in ln and "pubDate" not in ln:
            labelled = bool(re.search(r"lookahead|misalign|错位|前视|oracle|未披露|unpublished|审计|audit", texts[p], re.I))
            sus.append((p, i, ln.strip()[:160], labelled))
print(f"FIN_STATDATE_EFFECTIVE_LINES={len(sus)} labelled_files={len({s[0] for s in sus if s[3]})} "
      f"unlabelled_files={len({s[0] for s in sus if not s[3]})}")
for p, i, ln, lab in sus:
    print(f"  STAT_EFF {'LABELLED' if lab else 'UNLABELLED'} {rel(p)}:{i} {ln}")

# ---- 未来下标分类: 标签/离场/入场执行 vs 待核 ----
LABEL = re.compile(r"ret|fwd|future|label|exit|sell|离场|卖|hold|en\s*\+|entry|buy|买|顺延|defer|pending|backfill|resolve|mature|到期|next|次日|t\+1|realiz", re.I)
fut_total = fut_label = 0; fut_unclassified = []
for p, lns in hits["future_index"].items():
    for i in lns:
        fut_total += 1
        ctx = "\n".join(lines_of[p][max(0,i-3):i+2])
        if LABEL.search(ctx): fut_label += 1
        else: fut_unclassified.append((p, i, lines_of[p][i-1].strip()[:140]))
print(f"FUTURE_INDEX lines={fut_total} label_exit_entry_ctx={fut_label} unclassified={len(fut_unclassified)} "
      f"unclassified_files={len({u[0] for u in fut_unclassified})}")
for p, i, ln in fut_unclassified[:25]:
    print(f"  FUT_UNCLASS {rel(p)}:{i} {ln}")

# ---- 复权 Cf 水平量 vs 比值量 ----
lvl_price, lvl_amt, ratio = set(), set(), set()
for p in files:
    t = texts[p]
    if re.search(r"\bCf\b[^\n]{0,30}(>=|<=|>|<)\s*3\b|price[^\n]{0,20}Cf", t): lvl_price.add(p)
    if re.search(r"\bCf\b\s*\*\s*(?:np\.nan_to_num\(V\)|V\b|vol)", t): lvl_amt.add(p)
    if re.search(r"\bCf\b[^\n]{0,40}/\s*(Cf|Hf|np\.maximum|roll|max)", t): ratio.add(p)
print(f"ADJ Cf_files={len(hits['Cf_any'])} price_gate_level={len(lvl_price)} amt_Cf_x_V={len(lvl_amt)} "
      f"ratio_use={len(ratio)} close_bs_read={len(hits['close_bs'])} "
      f"Cf_without_close_bs={len(set(hits['Cf_any'])-set(hits['close_bs']))}")

# ---- 行业映射时点 ----
ind = set(hits["industry_any"])
snap = {p for p in ind if re.search(r"current[ _]snapshot|non[-_ ]?PIT|NON-PIT|非PIT|静态映射|sina_industry", texts[p], re.I)}
pit  = {p for p in ind if re.search(r"VARYDATE|pit_menlei", texts[p])}
print(f"INDUSTRY files={len(ind)} snapshot_or_sina={len(snap)} pit_marked={len(pit)} neither={len(ind-snap-pit)}")
for p in sorted(snap): print(f"  IND_SNAPSHOT {rel(p)}")
for p in sorted(pit):  print(f"  IND_PIT {rel(p)}")

# ---- ST: PIT isST vs 当前名称静态过滤 ----
st_name = {p for p in files if re.search(r"\*ST|['\"]ST['\"]", texts[p])}
print(f"ST isST_files={len(hits['isST_pit'])} st_name_pattern_files={len(st_name)} "
      f"st_name_without_isST={len(st_name-set(hits['isST_pit']))}")
for p in sorted(st_name - set(hits["isST_pit"])): print(f"  ST_NAME_ONLY {rel(p)}")

# ---- 同日门 / oracle ----
print(f"SAME_DAY_GATE files={len(hits['same_day_gate'])} lines={sum(len(v) for v in hits['same_day_gate'].values())}")
above_t={p for p in files if re.search(r"above\[\s*t\s*\]",texts[p])}
elig_t={p for p in files if re.search(r"elig\[\s*t\s*\]",texts[p])}
print(f"SAME_DAY_SPLIT above_t_files={len(above_t)} elig_t_files={len(elig_t)} NOTE t_semantics_varies_signal_or_entry_manual_check_required")
for p in sorted(hits["same_day_gate"])[:15]: print(f"  SAME_DAY_EX {rel(p)} lines={hits['same_day_gate'][p][:6]}")
print(f"ORACLE_LABEL files={len(hits['oracle_label'])}")

# ---- 人工核对样本: 关键文件逐项存在性 ----
for key in ["478_cold_full_replay", "384_lookahead_audit", "385_fin_announce_align",
            "416_lookahead_check", "436_lookahead", "380_w4_ind_mktcap_filter",
            "444_industry_map", "458_industry_pit_bounds", "479_cold_rule_sens"]:
    m = [p for p in files if key in str(p)]
    print(f"SPOT {key} found={len(m)} {[rel(p) for p in m]}")
print("NOTE static scan only; hit!=leak, no-hit!=clean (vendor timestamps/adj-factor/industry history not in code).")
print("NOTE no backtest rerun in 491; terminal/cost/drawdown cells are n/a, not inherited as own evidence.")
