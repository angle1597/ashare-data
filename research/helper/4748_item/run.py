#!/usr/bin/env python3
"""4748 每日09:32信号流程审计：扫描本地日志，统计记录完整性与未来函数迹象。

只读本地文件；不打印含邮箱的行，不涉及持仓/令牌。
审计时点冻结为 2026-12-16 03:47（本轮运行时刻，09:32 当日信号尚未到期），保证可复跑。
"""
import json
import re
from datetime import date, timedelta
from pathlib import Path

HOME = Path.home()
AUDIT_DATE = date(2026, 12, 16)  # 冻结审计日（03:47，今日09:32未到期）
PRIMARY_LOG = HOME / "workspace/goals/goal-4/hidden_files/daily-pick-log.md"
SUPP_FILES = [
    HOME / "workspace/daily-pick-2026-12-11-preliminary.md",
    HOME / "workspace/daily-pick-2026-12-11-forced.md",
    HOME / "workspace/goals/goal-4/hidden_files/daily-pick-2026-12-15.json",
]
TODO_COPY = HOME / "workspace/goals/goal-4/hidden_files/helper-20261216-0347/HELPER_TODO.md"
PANEL = HOME / "workspace/18w-work/data/cache_full5_v2.npz"
MEMORY_GLOB = sorted((HOME / "memory").glob("2026-12-*.md"))

DATE_RE = re.compile(r"(2026-\d{2}-\d{2})")
CODE_RE = re.compile(r"(?<!\d)(?:sz|sh)?(00\d{4}|30\d{4}|60\d{4}|68\d{4})(?!\d)")


def clean_lines(text):
    """去掉含邮箱地址的行，避免敏感信息进入输出。"""
    return "\n".join(l for l in text.splitlines() if "@" not in l)


def parse_sections(text):
    """按 '## YYYY-MM-DD（周X）09:32' 切分主日志。"""
    parts = re.split(r"^##\s+", text, flags=re.M)[1:]
    out = []
    for p in parts:
        m = re.match(r"(2026-\d{2}-\d{2})[^\n]*09:32", p)
        if m:
            out.append((m.group(1), p))
    return out


def field_checks(sec):
    return {
        "日期(标题)": True,
        "代码(6位)": bool(CODE_RE.search(sec)),
        "策略版本/规则": ("策略版本" in sec),
        "入场价或触发条件": bool(re.search(r"买入价带|开盘价在|护栏触发|纸面空仓", sec)),
        "入场价(具体价带)": ("买入价带" in sec),
        "退出规则": ("离场" in sec),
        "数据截止/最新日明示": bool(re.search(r"最新日|截止|数据缺口", sec)),
        "实际成交回填": bool(re.search(r"实际成交|成交价回填|已成交.*股", sec)),
        "离场执行回填": bool(re.search(r"已离场|离场价|卖出价", sec)),
        "策略版本标识(版本号/哈希)": bool(re.search(r"版本\s*v?\d|rules_version|version=", sec)),
    }


def data_asof(sec):
    """提取排名/数据所用最新收盘日（明示口径），返回候选列表。"""
    cands = []
    for pat in [r"最新日\s*(2026-\d{2}-\d{2})",
                r"→\s*(2026-\d{2}-\d{2})\s*收盘",
                r"→\s*(2026-\d{2}-\d{2})收盘",
                r"截止\s*(2026-\d{2}-\d{2})"]:
        cands += re.findall(pat, sec)
    return sorted(set(cands))


def future_scan(sig_date, sec):
    """未来函数迹象扫描：逐条返回 (判定, 证据短语)。判定只基于记录文本。"""
    y, m, d = sig_date.split("-")
    md = f"{int(m)}-{int(d)}"
    findings = []
    # 1) 信号日当日涨幅/收盘被引用
    for pat, label in [
        (rf"{md}\s*当日\s*[+-]?[\d.]+%", "信号日当日涨幅引用"),
        (rf"{sig_date}\s*收盘", "信号日收盘引用"),
        (r"今日收盘", "今日收盘引用"),
        (r"T\s*日涨", "T日涨(命名歧义,须核T定义)"),
    ]:
        for hit in re.finditer(pat, sec):
            s = max(0, hit.start() - 25)
            snippet = sec[s:hit.end() + 25].replace("\n", " ")
            if "@" in snippet:
                continue
            findings.append((label, snippet.strip()))
    # 2) T-1 当日涨幅引用（合规迹象）
    prev = (date.fromisoformat(sig_date) - timedelta(days=1)).isoformat()
    # 交易日 T-1 可能隔周末：找文中 'X-X 当日' 且日期<信号日
    for hit in re.finditer(r"(\d{1,2}-\d{1,2})\s*当日\s*([+-]?[\d.]+%)", sec):
        if hit.group(1) != md:
            findings.append(("T-1及以前当日涨幅引用(合规方向)",
                             sec[max(0, hit.start()-25):hit.end()+25].replace("\n", " ").strip()))
    # 3) 明示不用今日收盘 / 开盘未核实
    for pat, label in [(r"须用今日收盘价算，数据未到", "明示今日收盘未到不用"),
                       (r"开盘价不在数据文件内[^。]*未核实", "W4开盘未核实未用"),
                       (r"今日开盘价数据不足", "开盘数据不足未用"),
                       (r"排名可能已过时", "排名过时已明示(数据滞后非前视)")]:
        for hit in re.finditer(pat, sec):
            findings.append((label, sec[max(0, hit.start()-15):hit.end()+15].replace("\n", " ").strip()))
    # 4) 信号日开盘作为执行门（09:32时开盘价已知，非选股依据须区分）
    for hit in re.finditer(r"(按开盘价重算|开盘价在[^。]{0,30}内|开盘买入条件)", sec):
        findings.append(("信号日开盘执行门(非选股排名依据)",
                         sec[max(0, hit.start()-20):hit.end()+20].replace("\n", " ").strip()))
    return findings


def main():
    print("=== 4748 每日09:32信号流程审计 ===")
    print(f"审计时点(冻结): {AUDIT_DATE} 03:47 CST（当日09:32信号未到期，不计缺失）")
    print(f"主日志: {PRIMARY_LOG} exists={PRIMARY_LOG.exists()}")

    text = clean_lines(PRIMARY_LOG.read_text(errors="ignore"))
    sections = parse_sections(text)
    print(f"\n[1] 主日志09:32记录数: {len(sections)}")
    trading, weekend = [], []
    for dstr, sec in sections:
        dt = date.fromisoformat(dstr)
        is_wknd = dt.weekday() >= 5 or "非交易日" in sec
        (weekend if is_wknd else trading).append((dstr, sec))
        print(f"  {dstr} weekday={dt.weekday()} {'非交易日' if is_wknd else '交易信号日'} chars={len(sec)}")
    print(f"  交易信号日={len(trading)} 非交易日记录={len(weekend)}")
    if sections:
        print(f"  日期范围: {sections[0][0]} .. {sections[-1][0]}")
    print(f"  近30个信号日目标: 30; 实际交易信号日={len(trading)}; 缺口={30-len(trading)}")
    # 已到期应有交易日（首条至审计日前一日的工作日）
    if trading:
        start = date.fromisoformat(trading[0][0])
        due, cur = [], start
        while cur < AUDIT_DATE:
            if cur.weekday() < 5:
                due.append(cur.isoformat())
            cur += timedelta(days=1)
        have = {d for d, _ in trading}
        print(f"  首条至审计日前工作日应到={len(due)} {due}; 已记录={len(have & set(due))}; 缺记={sorted(set(due)-have)}")
        print("  注: 工作日≠交易日(节假日未核实),此处仅按周历;记录内自称交易/非交易与周历一致性见上")

    print("\n[2] 字段完整性（逐条）")
    fields = None
    agg_all, agg_tr = {}, {}
    for dstr, sec in sections:
        chk = field_checks(sec)
        fields = list(chk)
        is_tr = date.fromisoformat(dstr).weekday() < 5
        for k, v in chk.items():
            agg_all[k] = agg_all.get(k, 0) + v
            if is_tr:
                agg_tr[k] = agg_tr.get(k, 0) + v
        miss = [k for k, v in chk.items() if not v]
        codes = sorted(set(CODE_RE.findall(sec)))
        print(f"  {dstr}: 缺失={miss if miss else '无'} 代码样本={codes[:4]}(共{len(codes)}个不同代码)")
    print(f"  完整率(全部{len(sections)}条): " +
          ", ".join(f"{k}={agg_all[k]}/{len(sections)}" for k in fields))
    print(f"  完整率(交易信号日{len(trading)}条): " +
          ", ".join(f"{k}={agg_tr.get(k,0)}/{len(trading)}" for k in fields))

    print("\n[3] 数据时点与未来函数扫描（逐条，基于记录文本）")
    for dstr, sec in trading:
        asof = data_asof(sec)
        isst = re.findall(r"isST\s*最近已知点时\s*(2026-\d{2}-\d{2})", sec)
        outcome = "纸面空仓(护栏跳过)" if "纸面空仓" in sec else ("有强制票" if "强制票" in sec else "未分类")
        pool = sorted(set(re.findall(r"(2026-\d{2}-\d{2})[^。]{0,20}(?:跌停池|涨停池)", sec)))
        print(f"  {dstr}: 结果={outcome} 数据最新收盘日候选={asof} 涨跌停池日期={pool} isST时点={isst if isst else '未明示'}")
        for label, snip in future_scan(dstr, sec):
            print(f"    - [{label}] …{snip}…")
    for dstr, sec in weekend:
        print(f"  {dstr}: 非交易日,无信号,未来函数检查不适用; 数据时点候选={data_asof(sec)}")

    print("\n[4] 补充证据文件")
    for p in SUPP_FILES:
        if not p.exists():
            print(f"  {p.name}: 不存在")
            continue
        if p.suffix == ".json":
            d = json.loads(p.read_text())
            print(f"  {p.name}: keys={sorted(d)} latest={d.get('latest')} "
                  f"t10_base={d.get('t10_base')} top30_n={len(d.get('top30', []))} "
                  f"w4_pre_n={len(d.get('w4_pre', []))} isST_latest={d.get('isST_latest_date')}")
        else:
            t = clean_lines(p.read_text(errors="ignore"))
            tdef = re.findall(r"T=?(2026-\d{2}-\d{2})", t)
            print(f"  {p.name}: chars={len(t)} T定义日期候选={sorted(set(tdef))} "
                  f"含'数据未到/无本地数据'={len(re.findall(r'数据未到|无本地数据', t))}处")

    print("\n[5] HELPER_TODO副本中09:32相关打勾记录（佐证,非信号记录,不重复计数）")
    if TODO_COPY.exists():
        n_title = n_time_only = 0
        items = []
        for line in TODO_COPY.read_text(errors="ignore").splitlines():
            if "09:32" not in line or "✅" not in line:
                continue
            head = line.split("✅")[0]
            m = re.match(r"(\d+)\.", line.strip())
            if "09:32" in head:
                n_title += 1
                if m:
                    items.append(m.group(1))
            else:
                n_time_only += 1
        print(f"  标题含09:32且已打勾={n_title} 项号={items}")
        print(f"  仅完成时刻为09:32(与信号流程无关)={n_time_only}")
    else:
        print("  TODO副本不存在")

    print("\n[6] memory日记09:32/daily-pick提及（佐证计数,不打印原文）")
    for p in MEMORY_GLOB:
        lines = [l for l in p.read_text(errors="ignore").splitlines()
                 if re.search(r"09:32|daily-pick", l) and "@" not in l]
        print(f"  {p.name}: {len(lines)}行")

    print("\n[7] 面板交易日核对 cache_full5_v2.npz days")
    try:
        import numpy as np
        days = [str(x) for x in np.load(PANEL)["days"]]
        print(f"  days n={len(days)} 范围={days[0]}..{days[-1]}")
        for dstr, _ in sections:
            print(f"  {dstr} 在面板days中={dstr in set(days)}")
        print("  注: 面板止于信号期之前,无法用面板核对12-11后交易日属性(未核实,靠周历+日志自述)")
    except Exception as e:  # noqa: BLE001
        print(f"  面板读取失败: {e}（未核实）")

    print("\n[8] 汇总计数")
    print(f"  交易信号日记录={len(trading)}/30 缺口={30-len(trading)}; "
          f"非交易日记录={len(weekend)}; 主日志总记录={len(sections)}")
    print("  formal_pass=0（流程审计非策略）")


if __name__ == "__main__":
    main()
