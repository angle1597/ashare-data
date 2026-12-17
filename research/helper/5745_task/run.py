# 5745 548纸面同口径收益账与62对比:只读仓库账本快照(2026-12-17 PAT get-file status=200)
# 548: research/helper/5631_task/paper_ledger_548.csv bytes=802 sha256=d6b98f2530f2c57100064a0eb4a68c4f8eab997586cae647e586b3e94175903a
# 62 : research/helper/paper_ledger.csv (=5611_task/paper_ledger.csv) bytes=1201 sha256=119bcbc0d4b71a360325c88ff08421ca109b4a303b6a7d61b0d0ca1771082e4c
# 前置只读:5631/5636/5626/5611 report.md;548 fin_bs最新pubDate=2026-11-02冻结至2027Q1(5636/5626§5)
import csv, io, hashlib, math
CSV548='candidate_id,code,signal_date,disclosure_time,entry_date,entry_price,exit_rule,exit_date,exit_price,exit_defer_days,buy_slippage_pct,sell_slippage_pct,slippage_kill_line_pct,slippage_warning_line,skip_or_hold_reason,status,counted_in_paper,gross_return_pct,net_return_pct_cost0p5,note\r\n548,,,,,,"A持5日:入场日为第1日,第5个交易日收盘卖;跌停/停牌/无价顺延至下一可卖日收盘记顺延天数,上限60交易日超限exit_void未核实",,,,,,0.15,"无(548无既有警告线,5626不新设)","HOLD:fin_bs最新pubDate=2026-11-02,新鲜披露源未接通,账本冻结至下一合格窗2027Q1(5626§5);不以旧披露补信号",HOLD,0,,,"示例行(5631模板):纸面0/30,不回填历史信号,不计入计数;真实信号出现后另行append新行,本示例行保留作HOLD留痕"\r\n'
CSV62='日期,信号日,代码,名称,入场价,是否涨停买不进,状态,计入纸面计数,备注\n2026-12-08,2026-12-07,sz001234,泰慕士,19.96,否,HOLD_未计入纸面计数,0,"62当前候选(信号次日收盘价);2026-12-09起isST/amount缺口未解,离场不可核实,纸面HOLD 0/30,不计入计数;名称为meta.csv现名快照非PIT名"\n2026-12-09,,,,,未核实,HOLD_isST_amount缺口,0,"缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"\n2026-12-10,,,,,未核实,HOLD_isST_amount缺口,0,"缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"\n2026-12-11,,,,,未核实,HOLD_isST_amount缺口,0,"缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"\n2026-12-14,,,,,未核实,HOLD_isST_amount缺口,0,"缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"\n2026-12-15,,,,,未核实,HOLD_isST_amount缺口,0,"缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"\n2026-12-16,,,,,未核实,HOLD_isST_amount缺口,0,"缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"\n'
checks=[]
def chk(name,ok):
    checks.append(ok); print(f"check {name}={ok}"); assert ok,name
def rows(s): return list(csv.DictReader(io.StringIO(s)))
r548,r62=rows(CSV548),rows(CSV62)
print(f"ledger548_bytes={len(CSV548.encode())} sha256={hashlib.sha256(CSV548.encode()).hexdigest()}")
print(f"ledger62_bytes={len(CSV62.encode())} sha256={hashlib.sha256(CSV62.encode()).hexdigest()}")
print(f"rows548={len(r548)} rows62={len(r62)}")
c548=sum(int(r["counted_in_paper"]) for r in r548)
c62=sum(int(r["计入纸面计数"]) for r in r62)
hold548=sum(1 for r in r548 if r["status"]=="HOLD")
hold62=sum(1 for r in r62 if r["状态"].startswith("HOLD"))
net548=[r["net_return_pct_cost0p5"] for r in r548 if r["net_return_pct_cost0p5"].strip()]
# 62账本schema无离场价/净收益列
has_net62=any(k in r62[0] for k in ("净收益","net_return_pct_cost0p5","离场价"))
print(f"counted548={c548}/30 counted62={c62}/30 hold548={hold548} hold62={hold62}")
print(f"net_return_rows548={len(net548)} ledger62_has_net_col={has_net62}")
print("entry_exit_548=pubDate后首个交易日开盘/A持5日第5交易日收盘(5626) entry_exit_62=信号次日收盘/持10日(5611) same_holding=False")
print("comparable_def=两池均counted且已离场腿按离场周配对,净收益扣0.5%成本;未配对周不进同期差")
# 同期配对周:两边可计净收益均空 -> 0
paired_weeks=0
diff=None; weekly_t=None  # n=0:均值/标准误均无定义,不编0
print(f"paired_weeks={paired_weeks}同期差={diff}按周t={weekly_t} (样本0不可算,非0收益)")
print(f"judgeable_548={c548>=30} judgeable_62={c62>=30} gate=>=30腿且买卖各>=10(5626§5) shortfall548={30-c548} shortfall62={30-c62}")
print("hist_backtest_not_paper=548篮子中位1.9259x(5626既有)/62终值中位2.7307x(5611复现) 区间与口径不同,不作同期差")
chk("548_rows1_hold1",len(r548)==1 and hold548==1)
chk("62_rows7_hold7",len(r62)==7 and hold62==7)
chk("counted_both_0",c548==0 and c62==0)
chk("548_net_empty",len(net548)==0)
chk("62_no_net_col",not has_net62)
chk("548_frozen_text","2026-11-02" in CSV548 and "2027Q1" in CSV548)
chk("62_gap_text","isST/amount缺口" in CSV62)
chk("paired0_diff_t_none",paired_weeks==0 and diff is None and weekly_t is None)
chk("gate_unmet",c548<30 and c62<30)
print(f"checks={sum(checks)}/{len(checks)}")
print("conclusion=548与62纸面均0/30无可判样本,同期差与按周t不可算(非0),formal_pass=0")
