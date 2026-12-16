#!/usr/bin/env python3
"""4948: 62/548逐笔台账导出层落地(续4944)。不改冻结规则,不复跑原回测脚本
(62 run.py会覆写candidates/report且面板止于2026-12-09;548原脚本只出汇总JSON),
只把本地可得源映射为定版9字段CSV,缺字段留空,绝不造数,并与既有汇总对账。
映射口径(源代码核实):
 62 candidates.csv: code/signal_date/entry_date/entry_price直抄,exit_date=sell_date(计划卖出日),
   exit_price/net_ret源中无->留空,status_label=paper_open(卖出日2026-12-23未到,纸面未平)。
 548 548b_qturn_events.csv(A_hold5可买事件): date=入场日t(548脚本en=t,date=days[t]),
   open=入场价,code=sym末6位;signal_date(pubDate)/exit_date/exit_price源CSV无->留空
   (exit为t+4+defer_days交易日,无交易日历不推算;exit_price=open*(1+r)为推导值不填);
   r=C[ex]/open-1为毛收益(548/548b脚本),COST=0.005,net_ret=r-0.005;
   status_label=closed(defer_days>0则deferred_exit)。
"""
import csv, json, os, statistics as st

H = os.path.expanduser("~")
OUT = os.path.dirname(os.path.abspath(__file__))
FIELDS = ["candidate_id","code","signal_date","entry_date","entry_price",
          "exit_date","exit_price","net_ret","status_label"]
P62 = f"{H}/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/10-62/62_cold_final"
P548 = f"{H}/workspace/18w-work"

def read_csv(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def write_ledger(name, rows):
    with open(f"{OUT}/{name}", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)

def completeness(rows):
    return {k: sum(1 for r in rows if str(r[k]).strip() != "") for k in FIELDS}

# ---------- 62 ----------
cand = read_csv(f"{P62}/candidates.csv")
pool = read_csv(f"{P62}/candidates_pool.csv")
cand_json = json.load(open(f"{P62}/candidates.json", encoding="utf-8"))
sel = json.load(open(f"{P62}/selected_version.json", encoding="utf-8"))
led62 = [dict(candidate_id="62", code=r["code"], signal_date=r["signal_date"],
              entry_date=r["entry_date"], entry_price=r["entry_price"],
              exit_date=r["sell_date"], exit_price="", net_ret="",
              status_label="paper_open") for r in cand]
write_ledger("ledger_62.csv", led62)
print("[62] 源 candidates.csv 数据行 =", len(cand), "| candidates.json 条数 =", len(cand_json),
      "| candidates_pool.csv 数据行 =", len(pool), "(池,非入选,不入台账)")
print("[62] 导出 ledger_62.csv 行数 =", len(led62), "| 字段非空计数 =", completeness(led62))
print("[62] 明细:", [(r["code"], r["signal_date"], r["entry_date"], r["entry_price"], r["exit_date"]) for r in led62])
print("[62] 对账: 导出行数==candidates.csv行数 ==", len(led62) == len(cand),
      "| ==candidates.json条数 ==", len(led62) == len(cand_json))
print("[62] 缺口: selected_version.json 历史回测 ntr(0.5%成本) =", sel["cost0.005"]["ntr"],
      ",本地无历史逐笔文件,2行仅纸面首批,历史全期台账 HOLD(须给原脚本加导出层重跑,本项不复跑防覆写)")

# ---------- 548 ----------
ev = read_csv(f"{P548}/548b_qturn_events.csv")
summ = json.load(open(f"{P548}/548_qturn_lowcold.json", encoding="utf-8"))
audit = json.load(open(f"{P548}/548b_qturn_exec_audit.json", encoding="utf-8"))
COST = 0.005
led548 = []
for r in ev:
    led548.append(dict(candidate_id="548", code=r["sym"][-6:], signal_date="",
                       entry_date=r["date"], entry_price=r["open"],
                       exit_date="", exit_price="",
                       net_ret=repr(float(r["r"]) - COST),
                       status_label="deferred_exit" if int(r["defer_days"]) > 0 else "closed"))
write_ledger("ledger_548.csv", led548)
nets = [float(r["net_ret"]) for r in led548]
gross = [float(r["r"]) for r in ev]
a = summ["grids"]["A_hold5"]; fun = summ["funnel"]; sk = a["skips"]
odd = sum(1 for r in led548 if int(r["code"][-1]) % 2 == 1)
print("[548] 源 548b_qturn_events.csv 数据行 =", len(ev), "| 导出 ledger_548.csv 行数 =", len(led548),
      "| 字段非空计数 =", completeness(led548))
print("[548] 入场日区间:", min(r["entry_date"] for r in led548), "..", max(r["entry_date"] for r in led548),
      "| defer_days分布:", {d: sum(1 for r in ev if r["defer_days"] == d) for d in sorted({r["defer_days"] for r in ev})},
      "| status_label分布:", {s: sum(1 for r in led548 if r["status_label"] == s) for s in sorted({r["status_label"] for r in led548})})
print("[548] 重复(code,entry_date) =", len(led548) - len({(r["code"], r["entry_date"]) for r in led548}))
print("[548] 对账1 funnel: signal =", fun["signal"], "skips合计 =", sum(sk.values()), sk,
      "signal-skips =", fun["signal"] - sum(sk.values()), "==导出行数 ==", fun["signal"] - sum(sk.values()) == len(led548))
print("[548] 对账2 grids.A_hold5.event: n =", a["event"]["n"], "==导出行数 ==", a["event"]["n"] == len(led548),
      "| B_hold10_diag.event.n =", summ["grids"]["B_hold10_diag"]["event"]["n"], "(同事件集不同持有期,本台账只导A_hold5)")
print("[548] 对账3 audit.events =", audit["events"], "==导出行数 ==", audit["events"] == len(led548),
      "| audit.signal =", audit["signal"], "audit.skips合计 =", sum(audit["skips"].values()))
mean_net, med_net = round(st.mean(nets), 4), round(st.median(nets), 4)
hit = round(sum(1 for x in nets if x > 0) / len(nets), 3)
print("[548] 对账4 net_ret=r-0.005: mean_net =", mean_net, "json =", a["event"]["mean_net"], "相等 ==", mean_net == a["event"]["mean_net"],
      "| med_net =", med_net, "json =", a["event"]["med_net"], "相等 ==", med_net == a["event"]["med_net"],
      "| hit =", hit, "json =", a["event"]["hit"], "相等 ==", hit == a["event"]["hit"])
print("[548] 对账5 代码末位奇偶: 奇 =", odd, "偶 =", len(led548) - odd,
      "| json split_half odd.n =", summ["split_half"]["odd"]["event"]["n"],
      "even.n =", summ["split_half"]["even"]["event"]["n"],
      "相等 ==", odd == summ["split_half"]["odd"]["event"]["n"] and len(led548) - odd == summ["split_half"]["even"]["event"]["n"])
for c in (0.0025, 0.005, 0.01):
    print(f"[548] 成本档{c}: 事件mean_net =", round(st.mean([g - c for g in gross]), 4),
          "med_net =", round(st.median([g - c for g in gross]), 4), "(由毛r重算,非篮子终值)")
print("[548] 缺口: signal_date/exit_date/exit_price 源CSV无列留空;exit_price=open*(1+r)可推导但非源值不填;",
      "signal pubDate与exit交易日须原脚本导出层补齐")

# ---------- 合并 ----------
write_ledger("ledger_all.csv", led62 + led548)
print("[合并] ledger_all.csv 行数 =", len(led62) + len(led548), "= 62:", len(led62), "+ 548:", len(led548))
print("结论: 62导出2行(纸面首批,历史675笔HOLD)/548导出153行且与funnel/grids/audit/奇偶分半全对上;formal_pass=0")
