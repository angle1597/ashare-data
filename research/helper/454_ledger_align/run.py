#!/usr/bin/env python3
"""454 EXACT+A95 recorder (449) vs 418/437 originals: field-by-field alignment audit.
Reads the actual CSV headers/rows and report/run.py texts of 418, 437, 442, 449
from sibling hidden_files dirs; judge criteria governed by 442.
Paper only, no orders, no repo push. Synthetic/actual-row merge test only."""
import csv, re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
HF = HERE.parents[1]                      # hidden_files/
D418 = HF / "helper-loop/stage/418_w4_paper_log"
D437 = HF / "helper-loop/stage/437_oos_paper"
D442 = HF / "helper-0647/442_exact_prereg"
D449 = HF / "helper-20261212-0657/449_exact_ledger"

def header(p):
    with open(p, encoding="utf-8") as f: return next(csv.reader(f))
def rows(p):
    with open(p, encoding="utf-8") as f: return list(csv.DictReader(f))
def text(p): return p.read_text(encoding="utf-8")

H418 = header(D418 / "w4_paper_log.csv")          # 14 zh fields
H437 = header(D437 / "oos_cumulative.csv")        # 14 en fields
T449 = header(D449 / "trades_template.csv")
W449 = header(D449 / "weekly_template.csv")
J449 = header(D449 / "judge_snapshot_template.csv")
R418, R437 = rows(D418 / "w4_paper_log.csv"), rows(D437 / "oos_cumulative.csv")
rep442, rep449 = text(D442 / "report.md"), text(D449 / "report.md")
src418, src437, src449 = text(D418 / "run.py"), text(D437 / "run.py"), text(D449 / "run.py")

# ---- semantic mapping: (source field, 449 field or '-', class) ----
# class: AGREE same meaning/formula | RENAME name/format only | GAP missing one side
#        HARD semantic conflict, merge rule required (see CONFLICTS)
MAP418 = [
 ("信号日","entry_date","HARD"), ("涨停日","-","GAP"), ("代码","code","RENAME"),
 ("名称","-","GAP"), ("前收","prev_close","AGREE"), ("开盘","entry_price","AGREE"),
 ("开盘/前收","open_ratio","AGREE"), ("rp60","rp60","AGREE"), ("是否入带","-","HARD"),
 ("退出日","exit_date","AGREE"), ("次日收盘","exit_price","RENAME"),
 ("扣0.5%净收益","net_ret_05","AGREE"), ("成交可行性","status","HARD"), ("备注","skip_reason","RENAME"),
]
MAP437 = [
 ("strategy","arm","HARD"), ("signal_date","entry_date","HARD"), ("sym","code","RENAME"),
 ("name","-","GAP"), ("signal_ref_price","prev_close","HARD"), ("entry_date","entry_date","AGREE"),
 ("entry_price","entry_price","AGREE"), ("exit_date_planned","-","GAP"),
 ("exit_date_actual","exit_date","AGREE"), ("exit_price","exit_price","AGREE"),
 ("gross_ret","gross_ret","AGREE"), ("net05_ret","net_ret_05","RENAME"),
 ("status","status","HARD"), ("detail","skip_reason","HARD"),
]
# 449 fields with no 418/437 counterpart (must be newly recorded, cannot backfill)
ONLY449 = ["trade_id","signal_id","is_st_tminus1","lu_def","seed","n_candidates",
           "selected","shared_signal","a95_only","exact_only","shares","notional",
           "exit_deferred_days","net_ret_025","net_ret_1"]

# ---- conflict register: (id, class, topic, merge rule) ----
CONFLICTS = [
 ("C01","HARD","449自称逐笔29字段,模板实测28字段","以模板实测28为准,29作废;新增字段须升版号"),
 ("C02","HARD","strategy/arm:W4=A95口径(R>=9.5%),非EXACT;COLD62不在442两臂内",
  "418/437的W4行只能映射arm=A95且仅作历史对照;COLD62独立账,永不进442判别"),
 ("C03","HARD","日期语义:418信号日=入场日t;437 signal_date W4=t、冷门=t而入场t+1;449 entry_date",
  "合并键一律entry_date;signal_date/lu_date另存扩展列,禁直接等同"),
 ("C04","HARD","计数/选股:418/437事件层全入带计数(同日多笔);449单仓顺序free=exit+1+种子抽1+忙跳过",
  "判别n只数449 selected且closed的EXACT;418/437行数禁当成交笔数"),
 ("C05","HARD","起点:418回填2026-11-11起、437 OOS自2026-12-01;442/449自预注册后首个交易日、双臂净值=1.0000、种子未登记不起跑",
  "418/437历史行不计入满50、不带入净值;437的12-01起点只管其自身OOS表"),
 ("C06","HARD","status枚举三方不一致(见STATUS行)","按STATUS_MAP映射,原状态保留raw_status;映射后状态决定是否进判别"),
 ("C07","HARD","449 validate_trade对每行查开盘带/rp60/整手/股数>0,418的not_in_band预候选(707/720)无法入449账",
  "预候选漏斗单独成表;449校验只对selected/open/closed强制,候选行豁免带宽与股数"),
 ("C08","HARD","signal_ref_price一词两义:W4=前收,冷门=信号日收盘",
  "W4映射prev_close;冷门映射signal_close扩展列,禁混入prev_close"),
 ("C09","HARD","detail键值串埋rp60/open/prev/lu_day(437)与冷门特征;449为结构化列",
  "W4行解析detail入结构化列;冷门特征留detail;解析失败标未核实不猜"),
 ("C10","HARD","是否入带(418)无449对应:入带!=selected(忙/未抽中仍入带)",
  "扩展列in_band保留;selected/skip_reason另判,两者禁互相推导"),
 ("C11","HARD","退出顺延:418/437无交易/封跌停顺延,442无价/R<=-9.5%顺延;449只有exit_deferred_days",
  "以442为准;planned_exit扩展列保留,顺延天数=实际-计划交易日差"),
 ("C12","HARD","判别字段:418/437无周账/净值/判据,449判别16字段",
  "判别只用442:满50净均值>=+0.40%且周t>=1.00维持、任一<=0退役、其余延100;418/437数字禁作判据"),
 ("G01","GAP","449缺:涨停日lu_date、名称name、计划退出日、in_band、raw_status/detail",
  "合并视图加扩展列(不改449判别列);名称418未核实/437取meta,永不作键"),
 ("G02","GAP","418/437缺:arm/lu_def、signal_id、is_st_tminus1、seed/n_candidates/selected、shared/only、shares/notional、0.25%/1%净收益、周账与判别表",
  "历史行这些列记未核实/空,禁事后补造种子与抽选;新记录起按449全字段记"),
 ("G03","GAP","整手可行性:418/437只在状态/备注记lot不足,未记shares/notional",
  "新记录必填shares/notional;历史unfilled原因进skip_reason"),
 ("R01","RENAME","代码格式:418/437带sh/sz前缀,449示例无前缀(000001)",
  "canonical=带前缀代码,signal_id=entry_date_带前缀代码;去前缀仅展示"),
 ("R02","RENAME","空值占位:418混用—/未核实,437未核实/—/next_trading_day_未核实写进日期列",
  "合并后数值/日期列空=NULL+status说明;未核实只留备注列"),
 ("R03","RENAME","精度:418/437收益与比值4位小数,449公式全精度",
  "判别均值由entry/exit价重算,禁对4位小数净收益再平均"),
 ("R04","RENAME","中英表头与次日收盘(顺延时非次日)等命名",
  "合并视图用449英文名;原表头保留在raw层不改"),
 ("A01","AGREE","净收益公式三方一致 net05=gross-0.005,gross=exit/entry-1;开盘带[0.96,0.97]、rp60<=0.5、前收>=3、PIT非ST(t-1)、en+1收盘卖T+1",
  "直接沿用;0.25%/1%子账为449新增附报,主判仍0.5%(442)"),
]
STATUS_MAP = {  # raw -> (449 status, 进判别?)
 "closed": ("closed", "仅449 selected的EXACT closed计n"),
 "pending_exit": ("open", "否,平仓后才计"),
 "pending_entry": ("candidate", "否"),
 "not_in_band": ("candidate(漏斗表)", "否"),
 "unfilled": ("candidate+skip_reason=unfilled原因", "否"),
 "skipped_busy/not_selected(449)": ("418/437无此状态(事件层不占仓)", "否"),
}

def main():
    print("SRC 418 helper-loop/stage/418_w4_paper_log report.md+run.py+w4_paper_log.csv(720行)")
    print("SRC 437 helper-loop/stage/437_oos_paper report.md+run.py+oos_cumulative.csv(7行)")
    print("SRC 442 helper-0647/442_exact_prereg report.md+output.txt (判别以此为准)")
    print("SRC 449 helper-20261212-0657/449_exact_ledger report.md+run.py+3csv模板")
    # P2 background copied from 449/442 (no new backtest in this item)
    print("HIST_EXACT signals=220 signal_days=169 ntr_med=140 weeks=303 window=2021-01-04..2026-11-27 panel=2020-09-28..2026-12-08 N=3446 (449/442)")
    print("HIST_EXACT cost=0.25% FIN med=3.8403 p10=2.9044 p90=5.1266 MDDmed=-0.2839")
    print("HIST_EXACT cost=0.5% FIN med=2.7787 p10=2.1006 p90=3.7106 MDDmed=-0.3045")
    print("HIST_EXACT cost=1% FIN med=1.4513 p10=1.0965 p90=1.9423 MDDmed=-0.3821")
    print("HIST_EXACT event n=220 mean=+0.0135 net05=+0.0085 med=+0.007 win=0.555 sd=0.0651")
    print("HIST_EXACT segment2021-23 signals=86 ntr_med=57 fin0.5%med=2.1554 net05=+0.0197")
    print("HIST_EXACT segment2024-26 signals=134 ntr_med=83 fin0.5%med=1.2944 net05=+0.0013")
    print("HIST weekly_t_EXACT med=0.99 A95 med=1.31 EW terminal=1.338 mdd=-0.3055 yearly=未核实 random_control=未核实")
    print("RULE442 maintain net_mean05>=+0.40% AND weekly_t>=1.00 | retire net<=0 OR t<=0 | else extend100,100未达维持退役 | A95终值3.6591不沿用")

    print(f"FIELDS 418={len(H418)} 437={len(H437)} 449_trades={len(T449)} 449_weekly={len(W449)} 449_judge={len(J449)}")
    claimed = re.search(r"逐笔账 `trades_template\.csv`（(\d+)字段）", rep449)
    print(f"CHECK449 claimed_trade_fields={claimed.group(1) if claimed else '未核实'} actual={len(T449)} "
          f"match={claimed and int(claimed.group(1))==len(T449)}")
    assert [m[0] for m in MAP418] == H418 and [m[0] for m in MAP437] == H437
    for tag, mp in (("418->449", MAP418), ("437->449", MAP437)):
        c = Counter(m[2] for m in mp)
        print(f"MAP {tag} " + " ".join(f"{k}={c.get(k,0)}" for k in ("AGREE","RENAME","GAP","HARD")))
        for src_f, dst_f, cls in mp: print(f"  {cls:6s} {src_f} -> {dst_f}")
    print(f"ONLY449 n={len(ONLY449)} fields={','.join(ONLY449)}")
    assert set(ONLY449) <= set(T449)

    # status enums parsed from source texts
    def enums(src, pats): return sorted({p for p in pats if f'"{p}"' in src})
    s418 = enums(src418, ["pending_entry","unfilled","not_in_band","pending_exit","closed"])
    s437 = enums(src437, ["pending_entry","unfilled","pending_exit","closed"])
    s449 = sorted(set(re.search(r"status∈([\w/]+)", rep449).group(1).split("/")))
    print(f"STATUS 418={s418} 437={s437} 449={s449}")
    for k, (v, judge) in STATUS_MAP.items(): print(f"  STATUS_MAP {k} -> {v} | 进判别:{judge}")

    # criteria alignment 442 vs 449 (keyword/threshold presence)
    for kw in ("+0.40%", "1.00", "3.6591"):
        print(f"CRITERIA kw={kw} in442={kw in rep442} in449={kw in rep449}")
        assert kw in rep442 and kw in rep449

    cc = Counter(c[1] for c in CONFLICTS)
    print(f"CONFLICTS total={len(CONFLICTS)} " + " ".join(f"{k}={cc.get(k,0)}" for k in ("HARD","GAP","RENAME","AGREE")))
    for cid, cls, topic, rule in CONFLICTS:
        print(f"  {cid} [{cls}] {topic} || 合并规则:{rule}")

    # ---- merge test on actual rows: 418 in-band vs 437 W4 overlap, cold excluded ----
    ib418 = [r for r in R418 if r["是否入带"] == "是"]
    w4_437 = [r for r in R437 if r["strategy"] == "W4"]
    cold437 = [r for r in R437 if r["strategy"] == "COLD62"]
    key418 = {(r["信号日"], r["代码"]): r for r in ib418}
    key437 = {(r["entry_date"], r["sym"]): r for r in w4_437}
    overlap = sorted(set(key418) & set(key437))
    net_match = all(abs(float(key418[k]["扣0.5%净收益"]) - float(key437[k]["net05_ret"])) < 5e-5
                    for k in overlap)
    merged = set(key418) | set(key437)   # canonical key (entry_date, prefixed code)
    print(f"MERGE_TEST 418_rows={len(R418)} in_band={len(ib418)} "
          f"status418={dict(Counter(r['成交可行性'] for r in R418))}")
    print(f"MERGE_TEST 437_rows={len(R437)} W4={len(w4_437)} COLD62={len(cold437)} "
          f"status437={dict(Counter(r['status'] for r in R437))}")
    print(f"MERGE_TEST overlap_418_437={len(overlap)} keys={overlap} net05_match={net_match} "
          f"merged_unique_inband={len(merged)} (naive_sum={len(ib418)+len(w4_437)}, dedup_saved={len(ib418)+len(w4_437)-len(merged)})")
    assert len(overlap) == 3 and net_match and len(merged) == 13
    # judge eligibility of historical rows under 442/449: none (pre-start, event-layer, A95-def)
    print("MERGE_TEST judge_eligible_hist_rows=0 reason=442起点前+事件层计数+W4为A95定义+无种子抽选记录")
    print(f"MERGE_TEST funnel_only_not_in_band={sum(r['成交可行性']=='not_in_band' for r in R418)} "
          f"cold62_excluded_from_judge={len(cold437)}")
    print("ALL_CHECKS PASS paper_only=1 no_orders=1 no_repo_push=1")

if __name__ == "__main__":
    main()
