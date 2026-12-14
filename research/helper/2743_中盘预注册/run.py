#!/usr/bin/env python3
"""2743 W4中盘冻结预注册纸面判据 (只预注册, 不看新收益, 不接cron, 不下单).

冻结对象: 2734「W4限中盘」事后分层候选 (经2736审计降级观察), 台账=2738双轨.
本脚本只编码事前判据 + 合成夹具自检 + 样本量规划算术; 不读行情、不算新收益.
用法: python3 run.py [ledger.jsonl]   # 无输入=自检+判据表; 有输入=按冻结判据判读2738台账
"""
import hashlib, json, math, sys
from collections import Counter

PREREG = {
 "version": "2743-v1", "frozen_at": "2026-12-14", "paper_only": True,
 "cron_connected": False, "orders": 0, "formal_pass": 0,
 "cohort": {"signal_date_min": "2026-12-14", "entry_date_min": "2026-12-15",
   "log_window_entry_day": "09:25-09:35 Asia/Shanghai (2738名义09:32); 迟记=BLOCKED_LATE, 不补填",
   "tracks": "W4_MID主判 + W4_ALL并行对照(2738双轨, 同信号各一行)"},
 "universe": "主板600/601/603/605/000/001/002/003; 信号日s价Cf[s]>=3; PIT非ST",
 "signal": {"lu_s": "R[s]>=0.095 且valid", "prior_day": "R[s-1]<0.095 (冻结nolu=1, 只查s-1, 非前2日)",
   "rp60": "(Cf[s]-minL60)/(maxH60-minL60)<=0.5, 窗[s-59,s]含s"},
 "cap": {"def": "CAP=C[s-1]*liqaShare(pubDate<s最新, 同日多条取statDate最新) (2734原口径, 前复权水平失真沿2736未修)",
   "eligible_universe": "信号日s: 主板&valid&非ST&Cf[s]>=3&CAP有限>0; 合格数<30当日不出信号(fail-closed)",
   "cuts": "当日合格宇宙CAP的1/3、2/3分位(numpy默认linear插值), PIT逐日算; 历史切点中位35.12/95.83亿仅参考, 不是固定阈值",
   "tier_mid": "q1<CAP<=q2", "stale": "liqaShare pubDate距s>400天=BLOCKED_CAP_STALE(历史83候选0笔>400, 保护性新增, 单独计数)"},
 "entry": {"when": "s次一交易日en开盘; 09:32记录", "band": "0.96<=open/Cf[s]<=0.97 (闭区间), 带外BLOCKED_BAND",
   "slot": "单槽10000元纸面, 100股整手 f=shares*open/10000, shares=0记BLOCKED_LOT",
   "occupancy": "槽位占用entry_date..exit_date(含两端); 占用期新候选记BLOCKED_SLOT(只进事件层诊断, 不进主判净值)",
   "same_day_pick": "同日多候选且槽空: 取sha256('2743|entry_date|code')字典序最小者(确定性伪随机, 冻结2738未定项); 其余BLOCKED_SLOT"},
 "exit": "en+1收盘卖; 跌停(R<=-0.095)/停牌/无收盘价顺延至可卖日收盘, exit_deferred_days记账; 顺延>60交易日记UNRESOLVED, 判读顺延至解决",
 "costs": {"roundtrip": [0.0025, 0.005, 0.01], "primary": 0.005,
   "net_factor": "1+f*(exit_close/entry_open-1-cost)", "note": "三档并列; 维持须1%档NAV亦>1(见判据)"},
 "fail_closed": ["isST null/缺失/非0非1/无isST_source -> BLOCKED_ISST_UNKNOWN, 不出正式信号",
   "isST=1 -> BLOCKED_ISST", "CAP缺失/非正/合格宇宙<30/档位非mid(W4_MID轨) -> BLOCKED_CAP/NOT_MID",
   "rp60缺失或>0.5、s-1涨停或未知、价<3、非主板 -> 不入候选(漏斗计数)",
   "迟记/补填/事后改判 -> BLOCKED_LATE; 原始行不可变, 更正另行追加, 判读用原始正式状态",
   "BLOCKED行永不进结算与净值, 只进漏斗; PENDING不计收益"],
 "sample_size": {"primary_N_settled_slot": 30, "extension_N": 50,
   "interim_looks": "已结算10/20笔只查退役安全线, 不许提前报成功(防可选停止)",
   "rate_basis": "2734中盘候选83/单槽中位62笔, 入场2021-01-04..2026-11-30约5.9年 -> 候选约14.1/年、单槽约10.5/年; 30笔约2.9年、50笔约4.8年(规划估算, 未核实未来频率)",
   "power_planning": "事件净均+0.0188(2734, 0.5%成本); 单笔sd未核实, 假设sd=0.04/0.05/0.06时单侧alpha0.05、80%功效需n=28/44/63 -> 30为最低判读、50为确认判读",
   "frequency_alarm": "连续12个月正式候选<5: 查数据/可执行性, 不判策略退役"},
 "verdict": {
   "early_retire": "已结算>=10且累计NAV@0.5%<=0.80, 或>=15且最近15笔NAV@0.5%<=0.85 -> 退役(降级关闭, 不改阈值救活)",
   "maintain_at_30": "NAV@0.5%>=1.10 且 单笔净均>0.003 且 胜率>=0.50 且 最大回撤>-0.35 且 NAV@1%>1.00 -> 维持纸面(非过线, 不动真钱)",
   "retire_at_30": "NAV@0.5%<=0.90 或 单笔净均<=-0.005 或 (NAV@0.5%<=1.00且胜率<0.45) -> 退役",
   "inconclusive": "30笔时既不维持也不退役 -> 延长至50笔, 中途不改判据",
   "maintain_at_50": "NAV@0.5%>=1.20 且 单笔净均>0.003 且 胜率>=0.50 且 最大回撤>-0.35 且 NAV@1%>1.05 -> 维持纸面",
   "retire_at_50": "50笔未达维持线 -> 退役降级观察(无第二次延长)",
   "data_pause": "候选行>=20且BLOCKED_ISST_UNKNOWN或CAP缺失占比>20% -> 数据故障暂停判读时钟, 不算策略失败, 修源后另行注记续记",
   "friction_retire": "实测中位总摩擦>1% -> 可执行性退役(测量法未核实, 缺失记null不填造)",
   "no_formal_pass": "本预注册维持!=过线候选; formal_pass恒0, 升级另须五线+奇偶分半每半五线全过(292门槛), 不换分半、不扫阈值"},
 "amendment": "任何改动=新版本新轨, 旧队列按原判据判完或关闭; 2742 CAP修正口径若成立另开轨, 不回溯重分本队列档位",
 "no_peek": "里程碑(10/20/30/50已结算)外只报漏斗计数, 不看/不报累计收益",
}
BASELINE_2734 = {"mid_cand": 83, "mid_slot_med_trades": 62, "mid_median_0.5pct": 2.7071,
 "mid_costs": [3.1146, 2.7071, 2.0432], "mid_ev_mean_net": 0.0188, "mid_ev_win": 0.5783,
 "mid_odd_even_cand": [33, 50], "all_median_0.5pct": 3.7996, "cut_median_yi": [35.12, 95.83],
 "note": "事后三档胜出+CAP前复权失真, 2736降级观察; 基线仅作样本量规划, 不作纸面预期承诺"}

def slot_pick(codes, entry_date):
    return min(codes, key=lambda c: hashlib.sha256(f"2743|{entry_date}|{c}".encode()).hexdigest())

def verdict(nav05, nav10, mean_net, win, maxdd, n):
    """冻结判据纯函数; 输入为里程碑时已结算单槽统计. 返回 verdict 字符串."""
    if n < 30: return "NOT_DUE"
    if n < 50:
        if nav05 >= 1.10 and mean_net > 0.003 and win >= 0.50 and maxdd > -0.35 and nav10 > 1.00:
            return "MAINTAIN_PAPER"
        if nav05 <= 0.90 or mean_net <= -0.005 or (nav05 <= 1.00 and win < 0.45):
            return "RETIRE"
        return "EXTEND_TO_50"
    if nav05 >= 1.20 and mean_net > 0.003 and win >= 0.50 and maxdd > -0.35 and nav10 > 1.05:
        return "MAINTAIN_PAPER"
    return "RETIRE"

def early_retire(factors):
    """factors=已结算单笔净因子(0.5%成本)按结算序."""
    if len(factors) >= 10 and math.prod(factors) <= 0.80: return True
    if len(factors) >= 15 and math.prod(factors[-15:]) <= 0.85: return True
    return False

def main():
    # 合成夹具自检 (非信号非收益): 0.99^15=0.860>0.85不退役, 0.989^15=0.847退役
    tests = []
    def chk(name, cond): tests.append((name, bool(cond))); assert cond, name
    chk("maintain30_boundary", verdict(1.10, 1.01, 0.004, 0.50, -0.34, 30) == "MAINTAIN_PAPER")
    chk("nav10_strict", verdict(1.10, 1.00, 0.004, 0.50, -0.34, 30) == "EXTEND_TO_50")
    chk("retire30_nav", verdict(0.90, 0.88, 0.0, 0.50, -0.20, 30) == "RETIRE")
    chk("extend_zone", verdict(1.05, 1.02, 0.002, 0.50, -0.20, 30) == "EXTEND_TO_50")
    chk("retire50_no_extend", verdict(1.19, 1.10, 0.004, 0.55, -0.20, 50) == "RETIRE")
    chk("maintain50", verdict(1.20, 1.06, 0.004, 0.55, -0.20, 50) == "MAINTAIN_PAPER")
    chk("not_due_29", verdict(2.0, 1.9, 0.02, 0.6, -0.1, 29) == "NOT_DUE")
    chk("early_retire10", early_retire([0.98] * 10) is False and early_retire([0.97] * 10) is True)
    chk("early_retire15", early_retire([1.05] * 5 + [0.989] * 15) is True
        and early_retire([1.05] * 5 + [0.99] * 15) is False)
    chk("slot_pick_deterministic", slot_pick(["000002", "000001", "600000"], "2026-12-15")
        == slot_pick(["600000", "000001", "000002"], "2026-12-15"))
    # 样本量规划算术复核
    power = {}
    for sd in (0.04, 0.05, 0.06):
        d = BASELINE_2734["mid_ev_mean_net"] / sd
        power[str(sd)] = math.ceil(((1.645 + 0.842) / d) ** 2)
    chk("power_n", power == {"0.04": 28, "0.05": 44, "0.06": 63})
    rows = []
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            rows = [json.loads(x) for x in f if x.strip()]
    funnel = Counter(r.get("status", "UNCLASSIFIED") for r in rows)
    settled_mid = sum(1 for r in rows if r.get("track") == "W4_MID" and r.get("status") == "SETTLED")
    out = {"task": "2743 W4中盘冻结预注册纸面判据", "prereg": PREREG,
           "baseline_2734": BASELINE_2734, "power_planning_n_by_assumed_sd": power,
           "selftest_passed": len(tests), "ledger_rows_in": len(rows),
           "ledger_funnel": dict(funnel), "settled_mid_rows": settled_mid,
           "verdict_now": "NOT_DUE" if settled_mid < 30 else "MILESTONE_REACHED_SEE_PREREG",
           "note": "无台账输入时 settled=0, 判据未到期; 本项不看新收益、不接cron、不下单, formal_pass=0"}
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"2743 中盘预注册 {PREREG['version']} frozen={PREREG['frozen_at']} paper_only=1 cron=0 orders=0 formal_pass=0 selftest={len(tests)}/{len(tests)}")
    print(f"队列 signal>={PREREG['cohort']['signal_date_min']} entry>={PREREG['cohort']['entry_date_min']} 台账=2738双轨 fail-closed=isST未知不出正式信号")
    print(f"样本量 主判30笔已结算单槽(约2.9年规划) 延长50笔(约4.8年) 功效规划n(sd假设0.04/0.05/0.06)={power['0.04']}/{power['0.05']}/{power['0.06']}")
    print("维持@30 NAV0.5>=1.10 & 净均>0.003 & 胜率>=0.50 & 回撤>-0.35 & NAV1>1.00; 退役@30 NAV0.5<=0.90|净均<=-0.005|(NAV<=1&胜率<0.45); 中间延长至50")
    print("维持@50 NAV0.5>=1.20 & 净均>0.003 & 胜率>=0.50 & 回撤>-0.35 & NAV1>1.05; 未达=退役无二次延长; 早退役 10笔NAV<=0.80或最近15笔<=0.85")
    print(f"台账输入 rows={len(rows)} funnel={dict(funnel)} settled_mid={settled_mid} verdict_now={out['verdict_now']}")
    print("只预注册不看新收益; 维持!=过线, formal_pass=0; 改判据=新版本新轨不回溯")

if __name__ == "__main__":
    main()
