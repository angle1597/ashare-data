#!/usr/bin/env python3
"""1352 北向方向关闭入账: 合并17/51/1347(+5/22/97/1337)证据, 写关闭判据与重开条件。
只读本地文件, 不联网、不回测、不选参、不推仓库、不改TODO。"""
import re, statistics
from datetime import date
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
TODO = BASE / "HELPER_TODO_new.md"
R1347 = BASE / "1347_north-quarterly-feasibility" / "report.md"
TODAY = date(2026, 12, 13)
DEADLINE_97 = date(2026, 12, 31)   # 97项裁定: 北向季度快照截止日

todo = TODO.read_text(encoding="utf-8")
lines = {}
for n in (5, 17, 22, 51, 97, 1337, 1347, 1352):
    m = re.search(rf"^{n}\..*$", todo, re.M)
    lines[n] = m.group(0) if m else "NOT_FOUND"
    print(f"TODO_{n} found={bool(m)} len={len(lines[n])}")

# 证据要点核对 (关键词须在原文出现, 防凭记忆转述)
checks = {
    "17_北向0行": "北向0行" in lines[17],
    "17_code9701": "code9701" in lines[17],
    "17_2024-08-19后无日频": "2024-08-19后无日频" in lines[17],
    "17_信号不可构造": "信号不可构造" in lines[17],
    "51_仍0行code9701": "仍0行code9701" in lines[51],
    "51_每季中位仅3只": "中位仅3只" in lines[51],
    "22_17北向7格未核实": "17北向7格未核实" in lines[22],
    "97_截止2026-12-31": "截止2026-12-31" in lines[97],
    "97_到期关闭进DEAD_ENDS": "到期关闭进DEAD_ENDS" in lines[97],
    "97_到位只测预注册首版1格": "到位只测预注册首版1格" in lines[97],
    "1337_北向日频结构性终止": "北向日频结构性终止" in lines[1337],
    "1347_不可行": "不可行" in lines[1347],
}
for k, v in checks.items():
    print(f"CHECK {k}={v}")
assert all(checks.values()), "证据关键词缺失, 停止入账"

# 1347 逐季分母表解析 (季末冷门/披露日冷门/交集)
r = R1347.read_text(encoding="utf-8")
rows = re.findall(r"\| (20\d\dQ[1-4]) \| [\d-]+ \| (\d+) \| [\d-]+ \| (\d+) \| (\d+) \| (\d+) \|", r)
print(f"SNAP rows={len(rows)}")
qend = [int(x[1]) for x in rows]; disc = [int(x[2]) for x in rows]
inter = [int(x[3]) for x in rows]; lag = [int(x[4]) for x in rows]
print(f"季末冷门 {qend} 合计={sum(qend)} 中位={statistics.median(qend)}")
print(f"披露日冷门 {disc} 合计={sum(disc)} 中位={statistics.median(disc)}")
print(f"季末∩披露日 {inter} 合计={sum(inter)} 中位={statistics.median(inter)}")
print(f"日历滞后 {lag} 中位={statistics.median(lag)}")
indep_q = len(rows) - 1          # 首季无上一季快照, 环比增减独立季
print(f"完整季快照={len(rows)} 独立季(可算环比)={indep_q}")
print(f"披露日口径填满8槽季数={sum(1 for d in disc[1:] if d>=8)}/{indep_q} (上界, 乘子=1)")
# 1347 正文关键数核对
for token in ("代码×季546", "信息年龄中位35交易日", "本地 `north*.parquet/csv` n=0",
              "覆盖率未核实", "到20季还需12季=3.0年"):
    print(f"R1347 contains {token!r}={token in r}")
    assert token in r

# 关闭判据核算
need_q, have_q = 20, indep_q     # 1347: 滚动OOS至少20季量级
short_q = need_q - have_q
# 末完整季2026Q3, 再攒short_q个独立季 -> 目标季
y, q = 2026, 3
for _ in range(short_q):
    q += 1
    if q > 4: q, y = 1, y + 1
print(f"独立季 现有={have_q} 需={need_q} 差={short_q}季={short_q/4:.1f}年 达标季={y}Q{q}(披露约{y}年{q*3+1 if q<4 else 1}月, 近似)")
print(f"97截止日={DEADLINE_97} 距今={(DEADLINE_97-TODAY).days}天 (today={TODAY})")
print("判据A 日频版(17): 2024-08-19后日频结构性终止+本地0行+源站code9701 -> 信号不可构造, 关闭(非证伪: 从未测过)")
print("判据B 季度快照交叉版(51/1347): 独立季8<20, 披露日中位1只/季(上界), 0/8季填满8槽, 交集合计4 -> 结构性不可行, 与数据是否恢复无关, 关闭")
print("判据C 整季沿用标记版(1347): 代码×季546分母够描述, 但独立簇仍8季+信息年龄中位35日 vs 持有10日错配+覆盖率未核实 -> 不作策略验证关闭; 仅97截止日前数据到位才许预注册描述1格")
print("重开1 日频恢复: 官方恢复日频披露 且 本地实测落盘>=1个完整季日频面板(行数>0, 覆盖率实测) -> 按17原定义预注册首版1格重测, 不扩格")
print(f"重开2 独立季达标: 独立季>={need_q}(约{y}Q{q}披露后) 且 季度快照数据实测到位+冷门覆盖率实测 -> 只许整季沿用标记事件层描述/验证, 快照交叉版仍因每季中位1-3只不重开")
print("重开3 披露制度变更: 披露频率升至月频或更快(官方公告核实) -> 重新做1347式可行性核算后再议, 不直接回测")
print("不重开: 源站探活成功但仍季度披露/单季数据到位/覆盖率未实测 -> 均不构成重开")
print("结论: 北向方向关闭入账(策略验证层面); 17/51未打勾状态由本项以'关闭'收口, 97截止2026-12-31后进DEAD_ENDS注记; 无候选、未回测。")
