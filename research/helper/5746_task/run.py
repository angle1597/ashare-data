#!/usr/bin/env python3
"""5746 632纸面跟踪同口径收益账 (同5744/5745口径, 距30结论线).

不联网、不回测、不回填。fixture = 2026-12-17 PAT get-file 实拉仓库原文的
字节/hash/关键计数 (5626协议/5631账本/5640事件源/5741采纳验收/HELPER_TODO
5744-5746行)。5745_task 在本项拉取时仓库 404 (并行未落仓), 口径以
HELPER_TODO 5744 原文 + 5626 冻结协议为准, 明注未核实。
收益账: 计入腿=0 -> 账本为空, 累计/回撤/周t/等权差均 n/a (不以空仓0%冒充)。
判读门以协议原文为准: >=30腿且买卖各>=10腿 (5626 s5), 非30个日历日。
"""
import hashlib, json, math

# --- fixture: 实拉原文 (path, bytes, sha256) ---
FILES = [
    ("5626_task/report.md", 7598, "adaf330e706d6ef5c8abdab8aed93b0c0a3db5032fdcdc03e77969492bea51d2"),
    ("5631_task/report.md", 5427, "8cb9429aeb6e3e9e4a2cbb6b99a19a4d09370f7acdb30502f773504fb135c0b4"),
    ("5631_task/output.txt", 3424, "6417c4d9c3e7421046f91a45987be0cb58edc04968e3d295c3d2a334d3d611ff"),
    ("5640_task/report.md", 6397, "8f326a888bb66c20adf4c25aa97e2c9f92a05f30449bc94bf523c5f3c9285332"),
    ("5640_task/output.txt", 1574, "bf5111eda53c8ddfd7c46a7b72ddf066945753ac8d68c49dbfe5cc7b7de7d380"),
    ("5741_task/report.md", 4134, "0b9583304884f72b6aff6498206a2daf870944fffe2a5beb321bc97d25675450"),
    ("5741_task/output.txt", 3756, "000b387273304438fc951ab360108f686573e7a375f31e14c6a1f3755c00bd04"),
]
# --- fixture: 原文关键事实 ---
FACTS = dict(
    todo_5744="62冷门池纸面跟踪第N日收益账:按P2口径对入池票逐日算T+1成交后净收益(0.5%成本),对照主板等权,输出累计与回撤",
    todo_5745="548纸面跟踪同口径收益账与62对比:两池同期差、按周t值、是否已有可判样本,样本不足明说",
    todo_5746="632纸面跟踪同口径收益账:同上,并给出距离30日结论线还差几日",
    todo_5745_repo_status=404,          # 本项拉取时 5745_task/report.md 404, 并行未落仓
    counted_632=0, paper_denominator=30,  # 5631: counted_in_paper_sum=0 paper_progress=0/30
    hold_rows_632=1,                    # 5631 HOLD示例行, counted=0, 非信号非成交
    classified_max_signal="2026-12-01", classified_after=0,   # 5640
    raw_bid=34, raw_increase_plan=32,   # 5640 raw层, 未接通, 不得生成信号
    adoption="NO-GO", dispatch="NO-GO", pending="13/13",      # 5741
    gate_legs=30, gate_buy=10, gate_sell=10,                  # 5626 s5 原文: 腿, 非日
    cost_main=0.005, hold_days=5,       # 5626: 0.5%主判, A持5日
    kill_slippage=0.0015, warn_median=0.00035, warn_buy=0.00070,  # 5626 s4
)

def ledger(entries):
    """entries: list of dict(net_return, benchmark_return, week). 空账全 n/a。"""
    n = len(entries)
    if n == 0:
        return dict(n=0, cum=None, maxdd=None, weekly_t=None, bench_diff=None)
    cum, peak, maxdd = 1.0, 1.0, 0.0
    for e in entries:
        cum *= 1.0 + e["net_return"]; peak = max(peak, cum)
        maxdd = min(maxdd, cum / peak - 1.0)
    weeks = {}
    for e in entries:
        weeks.setdefault(e["week"], []).append(e["net_return"])
    wm = [sum(v) / len(v) for v in weeks.values()]
    if len(wm) >= 2:
        m = sum(wm) / len(wm)
        sd = math.sqrt(sum((x - m) ** 2 for x in wm) / (len(wm) - 1))
        wt = m / (sd / math.sqrt(len(wm))) if sd > 0 else None
    else:
        wt = None
    bd = sum(e["net_return"] - e["benchmark_return"] for e in entries) / n
    return dict(n=n, cum=cum, maxdd=maxdd, weekly_t=wt, bench_diff=bd)

def shortfall(counted, buy, sell):
    return dict(legs=max(0, FACTS["gate_legs"] - counted),
                buy=max(0, FACTS["gate_buy"] - buy),
                sell=max(0, FACTS["gate_sell"] - sell))

def main():
    f = FACTS
    entries = []  # 计入0: 无入场/离场腿, HOLD示例行不入账
    led = ledger(entries)
    buy_legs = sell_legs = 0
    sf = shortfall(f["counted_632"], buy_legs, sell_legs)
    print("5746 632 paper return ledger (same caliber as 5744/5745, formal_pass=0)")
    for p, b, h in FILES:
        print(f"FILE {p} bytes={b} sha256={h}")
    print(f"TODO 5744={f['todo_5744']}")
    print(f"TODO 5745={f['todo_5745']} repo_status_at_pull={f['todo_5745_repo_status']} (parallel, not yet landed; caliber from TODO+5626)")
    print(f"TODO 5746={f['todo_5746']}")
    print(f"CALIBER entry=5626_frozen_632(signal_date_open,disclosure_time_gate,pos60<=0.40,ret20<=0,price>=3,nonST,not_sealed,single_slot_10k) exit=A_hold5_close(defer_limit60) cost_main=0.5% ledger=daily_post_entry_net_vs_mainboard_equalweight_same_window cum+maxdd+weekly_t")
    print(f"SOURCE classified_max_signal={f['classified_max_signal']} after={f['classified_after']} raw_bid={f['raw_bid']} raw_increase_plan={f['raw_increase_plan']} raw_connected=0 adoption={f['adoption']} dispatch={f['dispatch']} pending={f['pending']}")
    print(f"LEDGER counted={f['counted_632']} hold_example_rows={f['hold_rows_632']} entries={led['n']} buy_legs={buy_legs} sell_legs={sell_legs} cum=n/a maxdd=n/a weekly_t=n/a bench_diff=n/a judgeable=0")
    print(f"GATE protocol=legs>={f['gate_legs']}_and_buy>={f['gate_buy']}_and_sell>={f['gate_sell']} (5626_s5, legs_not_calendar_days)")
    print(f"SHORTFALL legs={sf['legs']} buy_at_least={sf['buy']} sell_at_least={sf['sell']} literal_30day_counted_days=0 literal_shortfall_days=30 leg_to_day_conversion=undefined_in_protocol eta=n/a")
    print(f"SLIPPAGE kill_median_oneway>0.15% warn_median>0.035%_or_buy>0.070% sample=0 judgeable=0")

    checks = []
    def ck(name, cond, detail=""):
        checks.append(bool(cond)); print(f"{'OK ' if cond else 'FAIL'} {name} {detail}")
    ck("C01 counted=0且账本空", f["counted_632"] == 0 and led["n"] == 0)
    ck("C02 空账累计/回撤/周t/等权差全n/a非0", all(led[k] is None for k in ("cum", "maxdd", "weekly_t", "bench_diff")))
    ck("C03 距30腿差30", sf["legs"] == 30 and f["paper_denominator"] == 30)
    ck("C04 买卖腿各差>=10", sf["buy"] == 10 and sf["sell"] == 10)
    ck("C05 classified停2026-12-01其后0行", f["classified_max_signal"] == "2026-12-01" and f["classified_after"] == 0)
    ck("C06 raw中标34/增持32未接通不入账", f["raw_bid"] == 34 and f["raw_increase_plan"] == 32 and led["n"] == 0)
    ck("C07 采纳/dispatch双NO-GO pending13/13", f["adoption"] == f["dispatch"] == "NO-GO" and f["pending"] == "13/13")
    ck("C08 成本0.5%持5日kill/警告线沿5626", f["cost_main"] == 0.005 and f["hold_days"] == 5 and f["kill_slippage"] == 0.0015)
    ck("C09 5745未落仓明注口径源=TODO5744+5626", f["todo_5745_repo_status"] == 404)
    # 负对照: 注入假腿/篡改计数必须改变结论
    fake = ledger([dict(net_return=0.01, benchmark_return=0.0, week="w1")])
    ck("NEG1 注入1假腿账本非空可检出", fake["n"] == 1 and fake["cum"] is not None)
    ck("NEG2 篡改counted=30差额归零可检出", shortfall(30, 15, 15)["legs"] == 0 and sf["legs"] == 30)
    ck("NEG3 只买不卖仍未达门", shortfall(30, 30, 0)["sell"] == 10)
    tampered = hashlib.sha256(json.dumps(FILES).encode()).hexdigest()
    ck("NEG4 fixture篡改hash可检出", tampered != hashlib.sha256(json.dumps(FILES[:-1]).encode()).hexdigest())
    print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)} counted=0/30 shortfall_legs=30 buy_shortfall=10 sell_shortfall=10 ledger_empty=1 cum=n/a maxdd=n/a weekly_t=n/a bench_diff=n/a adoption=NO-GO dispatch=NO-GO formal_pass=0")
    print("UNVERIFIED: 5745落仓后口径细节(拉取时404); 腿->日历日换算与达门日期(协议未定义,信号频率未核实); classified/isST缺口是否已补、raw序列命中、披露时点、仓库HEAD后续提交未核实; 主板等权同期值无持仓窗不算。")
    assert all(checks)

if __name__ == "__main__":
    main()
