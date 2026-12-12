#!/usr/bin/env python3
"""1223 crawl-auction 绿灯退出最小修复：本地模拟验证（不改 workflow、不 dispatch、不联网）。

旧逻辑（证据：1219 报告 + 本轮 PAT 只读拉取，sha 见 report.md）：
  crawl-auction.yml 双档 cron 北京 09:30/16:30 周一至周五，DATE 空；
  auction.py:79  d=target_date()(空 DATE=执行日); exit_if_not_trading(d); days=[d]
  common.py:45-50 非交易日 raise SystemExit(0)（绿灯、无发布、无告警），FORCE=1 才绕过。
新逻辑（本项设计，未落地）：
  DATE 空（schedule 路径）: 不再绿灯退出；days = (资产已有 max_date 之后、<=执行日 的交易日)
    并集 {执行日本身若为交易日}（16:30 档补正式撮合仍重跑当日，upsert 去重）；
    缺口上限 MAX_GAP=15 个交易日，超限响亮失败 exit1（防资产读不到时误判全量缺口）；
    无缺口且执行日非交易日 -> exit0 但打印 SKIP_NO_GAP（合法绿灯，与丢日绿灯可区分）；
    任一请求日源站返回 0 行 -> exit1 响亮失败（旧逻辑当日 a/s 全空本就 exit 非0，auction.py:82）。
  DATE 非空（手动路径）: 严格单日；非交易日且 FORCE!=1 -> exit1（治 1219 的填错参数假成功）。
模拟：合成交易日历（工作日为交易日，另设一段 8 日长假），逐场景跑旧/新两套状态机，
计数 捕获日/静默丢日/绿灯退出/响亮失败/请求 stock-days 倍数。源站默认有数，场景 S8 例外。
"""
import datetime as dt
from collections import Counter

MAX_GAP = 15
HOLIDAY = {dt.date(2026, 12, 24) + dt.timedelta(days=i) for i in range(8)}  # 12-24..12-31 合成长假


def is_trading(d):
    return d.weekday() < 5 and d not in HOLIDAY


def trading_days(a, b):
    out, d = [], a
    while d <= b:
        if is_trading(d):
            out.append(d)
        d += dt.timedelta(days=1)
    return out


class Sim:
    """captured=资产已有日期集；source_ok(day)->bool 源站该日是否有数。"""

    def __init__(self, captured, source_ok=lambda d: True):
        self.captured = set(captured)
        self.source_ok = source_ok
        self.c = Counter()

    def _fetch(self, days):
        """请求 days，返回 (exit_code, 说明)。0 行日不落盘。"""
        self.c["runs"] += 1
        self.c["requested_days"] += len(days)
        empty = [d for d in days if not self.source_ok(d)]
        for d in days:
            if self.source_ok(d):
                self.captured.add(d)
        if empty:
            self.c["loud_fail"] += 1
            return 1, f"LOUD_FAIL empty={[str(d) for d in empty]}"
        return 0, f"OK fetched={[str(d) for d in days]}"

    def run_old(self, exec_day, explicit=None, force=False):
        d = explicit or exec_day                      # target_date(): 空 DATE=执行日
        if not force and not is_trading(d):           # exit_if_not_trading -> SystemExit(0)
            self.c["runs"] += 1
            self.c["green_exit"] += 1
            return 0, f"GREEN_EXIT {d} 不是交易日，退出（无发布无告警）"
        return self._fetch([d])                       # days=[d] 单日

    def run_new(self, exec_day, explicit=None, force=False):
        if explicit is not None:                      # 手动路径严格化
            if not force and not is_trading(explicit):
                self.c["runs"] += 1
                self.c["loud_fail"] += 1
                return 1, f"LOUD_FAIL explicit DATE={explicit} 非交易日且 FORCE!=1（填错参数不再假成功）"
            return self._fetch([explicit])
        # schedule 路径：缺口回补。资产 max_date 之后、<=执行日的交易日为缺口。
        if not self.captured:
            self.c["runs"] += 1
            self.c["loud_fail"] += 1
            return 1, "LOUD_FAIL 资产为空/读不到 max_date，拒绝猜缺口（走手动 backfill）"
        gap = [d for d in trading_days(max(self.captured) + dt.timedelta(days=1), exec_day)]
        if len(gap) > MAX_GAP:
            self.c["runs"] += 1
            self.c["loud_fail"] += 1
            return 1, f"LOUD_FAIL 缺口 {len(gap)} 交易日 > MAX_GAP={MAX_GAP}，需手动 backfill 核对"
        days = sorted(set(gap) | ({exec_day} if is_trading(exec_day) else set()))
        if not days:
            self.c["runs"] += 1
            self.c["green_exit_legit"] += 1
            return 0, f"SKIP_NO_GAP exec={exec_day} 非交易日且无缺口（合法绿灯）"
        return self._fetch(days)


def scenario(name, intended, seed_captured, events, source_ok=lambda d: True):
    """events=[(exec_day, kwargs)]；intended=本场景应捕获的交易日集。"""
    print(f"\n== {name} intended={[str(d) for d in intended]}")
    res = {}
    for label, meth in (("OLD", "run_old"), ("NEW", "run_new")):
        sim = Sim(seed_captured, source_ok)
        for exec_day, kw in events:
            code, msg = getattr(sim, meth)(exec_day, **kw)
            print(f"  {label} exec={exec_day}({exec_day:%a}) exit={code} {msg}")
        lost = [d for d in intended if d not in sim.captured]
        # 静默丢日 = 丢了且全程无响亮失败报警
        silent = lost if sim.c["loud_fail"] == 0 else []
        res[label] = (sim, lost, silent)
        print(f"  {label} captured={sorted(str(d) for d in sim.captured)} lost={[str(d) for d in lost]} "
              f"silent_lost={len(silent)} green={sim.c['green_exit']} legit_skip={sim.c['green_exit_legit']} "
              f"loud={sim.c['loud_fail']} requested_days={sim.c['requested_days']} runs={sim.c['runs']}")
    return res


def main():
    D = dt.date
    print("1223 crawl-auction green-exit fix simulation (local only, no dispatch, no workflow change)")
    print(f"calendar: weekday=trading, synthetic holiday 2026-12-24..2026-12-31 ({len(HOLIDAY)}d), MAX_GAP={MAX_GAP}")
    # 2026-12-07 周一 .. 12-11 周五；12-12/13 周末；12-14 周一
    mon, tue, wed, thu, fri = (D(2026, 12, 7) + dt.timedelta(days=i) for i in range(5))
    sat, sun, mon2 = D(2026, 12, 12), D(2026, 12, 13), D(2026, 12, 14)
    seed = [D(2026, 12, 4)]  # 上周五已捕获（资产 max_date）
    agg = {"OLD": Counter(), "NEW": Counter()}

    def add(res):
        for label, (sim, lost, silent) in res.items():
            agg[label]["lost"] += len(lost)
            agg[label]["silent_lost"] += len(silent)
            agg[label]["green"] += sim.c["green_exit"]
            agg[label]["legit_skip"] += sim.c["green_exit_legit"]
            agg[label]["loud"] += sim.c["loud_fail"]
            agg[label]["requested_days"] += sim.c["requested_days"]
            agg[label]["runs"] += sim.c["runs"]

    # S1 正常交易日双档准时（周一 09:30+16:30）
    add(scenario("S1 normal Mon both slots on time", [mon], seed, [(mon, {}), (mon, {})]))
    # S2 非交易日运行且无缺口（周六误触发/手动空 DATE）：旧绿灯，新合法 SKIP
    add(scenario("S2 Sat run, no gap (Fri captured)", [], seed + [fri], [(sat, {})]))
    # S3 周一 09:30 档迟到周二、16:30 档准时：同日补跑兜底，两逻辑都不丢
    add(scenario("S3 Mon 09:30 late to Tue, 16:30 on time", [mon, tue], seed,
                 [(mon, {}), (tue, {}), (tue, {})]))
    # S4 周一双档同迟跨午夜到周二（周二双档正常）：旧静默丢周一，新周二首跑回补
    add(scenario("S4 Mon both slots late to Tue", [mon, tue], seed,
                 [(tue, {}), (tue, {}), (tue, {}), (tue, {})]))
    # S5 周五双档迟到周六，周一正常：旧周六绿灯+周一只抓周一丢周五；新周六回补周五
    add(scenario("S5 Fri both late to Sat, Mon normal", [fri, mon2], seed + [thu],
                 [(sat, {}), (sat, {}), (mon2, {}), (mon2, {})]))
    # S6 周五双档迟到下周一：旧丢周五，新周一回补周五+周一
    add(scenario("S6 Fri both late to Mon", [fri, mon2], seed + [thu],
                 [(mon2, {}), (mon2, {}), (mon2, {}), (mon2, {})]))
    # S7 长假前最后交易日(12-23 周三)双档迟到假期中(12-28)，假后首日 2027-01-01 周五正常
    last_pre, in_hol, first_post = D(2026, 12, 23), D(2026, 12, 28), D(2027, 1, 1)
    add(scenario("S7 pre-holiday Wed late into holiday, post-holiday Fri normal",
                 [last_pre, first_post], [D(2026, 12, 22)],
                 [(in_hol, {}), (in_hol, {}), (first_post, {}), (first_post, {})]))
    # S8 缺口日源站无数（TDX 历史竞价不可回补的情形）：旧根本不请求、静默丢；新响亮失败
    add(scenario("S8 Mon lost + source empty for Mon on Tue backfill", [mon, tue], seed,
                 [(tue, {}), (tue, {})], source_ok=lambda d: d != mon))
    # S9 手动填错 DATE=周六：旧绿灯假成功，新响亮失败
    add(scenario("S9 explicit DATE=Sat (mis-param)", [], seed + [fri],
                 [(sat, {"explicit": sat})]))
    # S10 连续 3 个交易日双档全迟到周四：旧丢 3 日，新一次回补 3 日+当日
    add(scenario("S10 Mon-Wed all late to Thu", [mon, tue, wed, thu], seed,
                 [(thu, {}), (thu, {})]))

    print("\n== AGGREGATE S1-S10")
    for label in ("OLD", "NEW"):
        a = agg[label]
        print(f"{label} runs={a['runs']} requested_days={a['requested_days']} "
              f"lost={a['lost']} silent_lost={a['silent_lost']} green_exit={a['green']} "
              f"legit_skip={a['legit_skip']} loud_fail={a['loud']}")

    # 延迟扫描：单个交易日双档同迟 k 个自然日（其余档准时，含次一交易日双档），
    # 对 2026-12-07 起 40 个交易日逐日孤立注入，数静默丢日。
    print("\n== DELAY SWEEP isolated double-slot delay, 40 trading days from 2026-12-07")
    days40 = trading_days(D(2026, 12, 7), D(2027, 2, 28))[:40]
    for k in (0, 1, 2, 3, 4):
        counts = {}
        for label, meth in (("OLD", "run_old"), ("NEW", "run_new")):
            lost = silent = loud = req = 0
            for i, d in enumerate(days40):
                prev = days40[i - 1] if i else D(2026, 12, 4)
                nxt = days40[i + 1] if i + 1 < len(days40) else d + dt.timedelta(days=1)
                sim = Sim([prev])
                getattr(sim, meth)(d + dt.timedelta(days=k))   # 迟到档 1
                getattr(sim, meth)(d + dt.timedelta(days=k))   # 迟到档 2
                getattr(sim, meth)(nxt)                        # 次一交易日正常档
                if d not in sim.captured:
                    lost += 1
                    silent += 1 if sim.c["loud_fail"] == 0 else 0
                loud += sim.c["loud_fail"]
                req += sim.c["requested_days"]
            counts[label] = (lost, silent, loud, req)
        print(f"delay=+{k}d OLD lost={counts['OLD'][0]}/40 silent={counts['OLD'][1]} loud={counts['OLD'][2]} req_days={counts['OLD'][3]} | "
              f"NEW lost={counts['NEW'][0]}/40 silent={counts['NEW'][1]} loud={counts['NEW'][2]} req_days={counts['NEW'][3]}")

    # 正常日成本：无缺口时新逻辑请求日数与旧相同（只多读一次已有 parquet 的 date 列）
    print("\n== NORMAL-DAY COST")
    for label, meth in (("OLD", "run_old"), ("NEW", "run_new")):
        sim = Sim(seed)
        getattr(sim, meth)(mon); getattr(sim, meth)(mon)
        print(f"{label} normal Mon 2 slots requested_days={sim.c['requested_days']} (extra vs OLD = "
              f"{sim.c['requested_days'] - 2 if label == 'NEW' else 0})")
    print("\nDONE no dispatch, no workflow modified, no network in simulation")


if __name__ == "__main__":
    main()
