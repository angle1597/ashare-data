#!/usr/bin/env python3
"""2552 数据泄露自查: 逐脚本静态核查未来财报/复权/信号时点/入场价/全样本事后量/shift方向.
审计非回测: 不跑引擎、不改被查脚本、不产生策略结论; 正式过线=0.
对象: helper2517/run.py + helper-1307/2539-2550_topic/run.py (存在哪些查哪些, 清单打印).
方法: grep模式 + 人工判定写死在 JUDGE (证据行号由脚本自动定位, 模式不符即 flag 不静默).
检查项: A信号字段时点 B复权因子/RAW混用 C入场价T+1开盘 D全样本事后量标注 E shift/lag方向.
判定: 通过 / 标注(事后量已标注只作诊断) / 风险(标注缺失或口径不一致, 需补注或核实).
先例: P4字段层无前视(isST修订/复权分红未核实, 真前视在选择层); 409 isST可信; 62 above[t]同日close前视已修正lag版.
"""
import hashlib, json, os, re

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = f"{HOME}/workspace/goals/goal-4/hidden_files/helper-1307"
TARGETS = [("2517", f"{HOME}/workspace/helper2517/run.py")] + [
    (str(i), f"{BASE}/{i}_topic/run.py") for i in range(2539, 2551)]

LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

def find(lines, pat, limit=4):
    return [i + 1 for i, l in enumerate(lines) if re.search(pat, l, re.I)][:limit]

# 人工判定 (逐脚本逐项; D项专项理由, 其余共用引擎判定见 COMMON)
COMMON = {
 "A": ("通过", "信号s=t-1: mask[s]/above[s]/amt_raw[t-1]排序, amt_raw=20日尾随均(rsum窗口含s及以前), "
        "r20/off60/hi60尾随, pct_within逐日横截面, elig含ISST[s]/RAW[s]>=3; 无财报/亏损字段(公告日口径不适用, "
        "但纪律的亏损过滤亦未实现, 非泄露是缺口); isST逐日字段409可信, 修订口径未核实(P4遗留)"),
 "B": ("风险", "面板OCHLV复权口径脚本与report全无标注(qfq/hfq/分红字样0命中), 未核实; 冷门价门用RAW=close_bs, "
        "W4价门用面板Cf>=3, RAW/面板混用且两袖不一致; 收益/信号多为同面板比值(r20/off60/rp60/ent_adj=P[t-1]*O[t]/Cf[t-1]/"
        "C[x]/O[en]), 乘性复权因子大体抵消, 但现金分红前复权为减性调整不完全抵消, 未来分红对历史信号水平的扭曲量未核实"),
 "C": ("通过", "入场价=次日开盘O[t](冷门)/O[en](W4), 信号日收盘后决策; tradable_entry[t]开盘跳空<9.5%与W4低开带"
        "O[en]/Cf[t] in [0.96,0.97]均为入场日竞价已知量, 非未来信息, 但执行窗口窄(09:25决策)属可执行性非泄露"),
 "E": ("通过", "无shift(-)/roll/bfill/center=True; rolling(20/250)默认尾随含当日, above[s]在s收盘已知、t开盘入场"
        "(62号above[t]同日前视已修正口径); Cf缺失前向填充只用过去; rsum尾随窗口"),
}
D_JUDGE = {
 "2517": ("通过", "周相关/同跌诊断, 统计量事后计算但不立规则不选参"),
 "2539": ("标注", "参数+-20%网格为全样本事后邻域诊断, 头注写明不挑最优格/即使五线全过不报过线; 价格<3格标注违反纪律不作候选"),
 "2540": ("标注", "滑点档位压力测试, 平衡滑点插值只标注不选档; 选股/日历与档位无关"),
 "2541": ("标注", "当日amt=开盘未知事后量, 头注+log+results三处标注容量上界, 并列前日amt(开盘已知)对照, 标注齐全; 卖出未约束亦标注"),
 "2542": ("标注", "选参代码只用训练期scores argmax(检验年终值虽同批算出但不入选参), 头注标注参数族/候选集看过全期=选择层前视, 非纯样本外"),
 "2543": ("标注", "纸面跟踪对账本身为事后核对, 不产生信号; A例计划入场日=信号日且记录价为更早收盘, 属纸面日志时点问题脚本已如实呈现, 非脚本泄露"),
 "2544": ("标注", "退市代理last_trade用全面板最后成交日(未来消失信息)+持仓窗内变ST/长停牌+反事实置0, 头注/log标注事后诊断非可交易规则"),
 "2545": ("标注", "春节窗由年内日历缺口定位(假期日历事前已知, 前5日剔除非未来收益信息), 4月年报季为日历窗; 收益剔除为事后贡献诊断已标注, 窗宽不扫"),
 "2546": ("风险", "随机对照本身同池同槽无泄露, 但文件头docstring误抄2539参数邻域标题与口径(正文为2546随机对照), 标注错误需更正防误读; 种子写死"),
 "2547": ("标注", "现行业快照回填历史=非PIT, 头注/log/results标注幸存者偏差/未核实/UNMAPPED覆盖; 最大行业由全样本持仓选出再剔除重跑, 标注事后诊断非过滤规则, 标注齐全"),
 "2548": ("通过", "年线分类用t-1收盘lvl/MA250判t日收益, lag方向正确无前视; 沪深300缺失用等权代理已标注非原值未核实"),
 "2549": ("标注", "FM信号日收盘已知(PIT), 但五分位切点=全样本候选池分位且候选池含次日可交易条件, 头注/log标注事后分层非可交易过滤/不挑档, 标注齐全"),
 "2550": ("通过", "换手为持仓路径事后统计(昨收漂移权重), 成本档不影响选股/日历; 不立规则"),
}
# D项标注关键词证据 (脚本内应能找到)
D_EVIDENCE = {
 "2539": r"不挑最优|选择偏差", "2540": r"只标注不扫|只压力", "2541": r"当日amt.*事后|事后量.*容量上界",
 "2542": r"选择层前视|非纯样本外", "2544": r"事后诊断", "2545": r"只诊断|窗口.*不扫|width not scanned",
 "2547": r"非PIT|non-PIT", "2549": r"全样本切点|事后分层", "2546": r"2539 参数邻域",
}

def main():
    log("2552 数据泄露自查 (审计非回测, 不改被查脚本, 正式过线=0)")
    log(f"TARGETS {len(TARGETS)} scripts: " + ",".join(n for n, _ in TARGETS))
    results = {"task": "2552 data-leakage static audit of core engine + recent helper scripts, formal_pass=0",
               "audit_not_backtest": True, "scripts": {}, "tally": {}}
    tally = {}
    for name, path in TARGETS:
        if not os.path.exists(path):
            log(f"SCRIPT {name} MISSING {path}"); results["scripts"][name] = {"missing": True}; continue
        raw = open(path, "rb").read(); lines = raw.decode("utf-8", "ignore").splitlines()
        sha = hashlib.sha256(raw).hexdigest()
        ev = {
          "signal_lag": find(lines, r"s\s*=\s*t-1|t\s*=\s*en-1"),
          "mask_s": find(lines, r"mask_?\[s\]|above\[s\]|amt_raw\[t-1"),
          "amt_raw20": find(lines, r"amt_raw\s*=.*rsum.*20"),
          "pct_within": find(lines, r"def pct_within"),
          "isST_RAW": find(lines, r'ISST\s*=.*isST.*RAW\s*=.*close_bs'),
          "cold_RAW_gate": find(lines, r"RAW\s*>=\s*(3|price)"),
          "w4_Cf_gate": find(lines, r"Cf\[t\]\s*>=\s*3"),
          "entry_open": find(lines, r"ent_adj\[j\]\s*=.*O\[t|op\s*=\s*O\[en|buy_px\s*=\s*O\[en"),
          "fin_fields": find(lines, r"\beps\b|净利润|ann_date|公告日|财报.*过滤|亏损.*过滤"),
          "adj_annot": find(lines, r"qfq|hfq|前复权|后复权|复权因子|分红"),
          "neg_shift": find(lines, r"\.shift\(\s*-|np\.roll|bfill|center\s*=\s*True"),
          "rolling": find(lines, r"rolling\((20|250)\)"),
          "d_evidence": find(lines, D_EVIDENCE[name]) if name in D_EVIDENCE else [],
        }
        is_engine = name != "2543"  # 2543为对账脚本无引擎
        checks = {}
        if is_engine:
            for k in "ABCE":
                verdict, note = COMMON[k]
                checks[k] = {"verdict": verdict, "note": note}
            # 模式核对: 判定与代码证据不一致即flag
            flags = []
            if not ev["signal_lag"] or not ev["mask_s"]: flags.append("signal_lag_evidence_missing")
            if not ev["amt_raw20"] or not ev["pct_within"]: flags.append("amt/pct_evidence_missing")
            if not ev["cold_RAW_gate"]: flags.append("cold_RAW_gate_missing")
            if not ev["w4_Cf_gate"]: flags.append("w4_Cf_gate_missing")
            if ev["fin_fields"]: flags.append(f"fin_fields_found{ev['fin_fields']}")
            if ev["adj_annot"]: flags.append(f"adj_annot_found{ev['adj_annot']}")
            if ev["neg_shift"]: flags.append(f"neg_shift_found{ev['neg_shift']}")
        else:
            flags = []
            checks = {
              "A": {"verdict": "标注", "note": "无信号生成, 只读纸面日志与日线对账; 记录价/信号日/计划入场日时点如实呈现"},
              "B": {"verdict": "风险", "note": "data-3y日线open/close复权口径脚本内未标注, 未核实; 对账偏差含复权口径差的可能未排除"},
              "C": {"verdict": "标注", "note": "入场日开盘为对账对象本身(事后核对), 非入场决策"},
              "E": {"verdict": "通过", "note": "无shift/rolling; prev_close取日线字段"},
            }
            ev["entry_open"] = find(lines, r"classify\(|b\.open")
        dv, dn = D_JUDGE[name]
        checks["D"] = {"verdict": dv, "note": dn}
        if name in D_EVIDENCE and not ev["d_evidence"]:
            flags.append("D_annotation_evidence_missing")
        for k in "ABCDE":
            tally[checks[k]["verdict"]] = tally.get(checks[k]["verdict"], 0) + 1
        log(f"SCRIPT {name} lines={len(lines)} sha256={sha[:12]} "
            + " ".join(f"{k}={checks[k]['verdict']}" for k in "ABCDE")
            + f" ev_lag={ev['signal_lag']} ev_mask_s={ev['mask_s']} ev_entry={ev['entry_open']} "
              f"fin={ev['fin_fields']} adj_annot={ev['adj_annot']} neg_shift={ev['neg_shift']} "
              f"coldRAW={ev['cold_RAW_gate']} w4Cf={ev['w4_Cf_gate']} d_ev={ev['d_evidence']} flags={flags}")
        results["scripts"][name] = {"path": path.replace(HOME, "~"), "lines": len(lines),
                                    "sha256": sha, "evidence_lines": ev, "checks": checks, "flags": flags}
    log(f"TALLY cells={sum(tally.values())} " + " ".join(f"{k}={v}" for k, v in sorted(tally.items())))
    log("COMMON_A " + COMMON["A"][1]); log("COMMON_B " + COMMON["B"][1])
    log("COMMON_C " + COMMON["C"][1]); log("COMMON_E " + COMMON["E"][1])
    for n in D_JUDGE: log(f"D_{n} {D_JUDGE[n][0]} {D_JUDGE[n][1]}")
    log("SELECTION_LAYER 参数族/阈值由全期研究定型(P4先例: 真前视在选择层), 本审计只查字段/时点层, 不洗白选择偏差; 正式过线=0")
    log("VERDICT 字段层无未来财报/信号时点与T+1开盘入场正确, 事后量标注大体齐全; 风险集中在复权口径全无标注+RAW/Cf价门混用(13脚本)与2546头注误抄, 需补注/核实后才可谈可执行口径")
    results["tally"] = tally
    results["common"] = {k: {"verdict": v[0], "note": v[1]} for k, v in COMMON.items()}
    results["conclusion"] = ("13脚本字段层无未来财报泄露、信号s=t-1次日开盘入场与shift方向正确、已知事后量"
                             "(2541当日amt/2547现行业快照/2549全样本切点等)标注齐全; 风险=面板复权口径全无标注且"
                             "冷门RAW/W4面板Cf价门混用、2546头注误抄2539, 正式过线=0")
    with open(f"{HERE}/output.txt", "w") as f: f.write("\n".join(LINES) + "\n")
    with open(f"{HERE}/results.json", "w") as f: json.dump(results, f, ensure_ascii=False, indent=1)
    print("exit0")

if __name__ == "__main__":
    main()
