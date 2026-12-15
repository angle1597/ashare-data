#!/usr/bin/env python3
"""4419 被证伪方向清单 DEAD_LIST 更新: 只抄已有数字注明来源, 不新编/不新跑回测.
源: 父目录 HELPER_TODO.md + helper-102/DEAD_ENDS.md(48条,102项) + lessons-2026-12-11.md
生成同目录 DEAD_LIST.md (旧48条逐字表行 + 102后TODO中含'证伪'的✅行原文) 并打印累计试验数.
formal_pass=0 (清单任务, 非策略候选).
"""
import re, pathlib
HERE = pathlib.Path(__file__).parent
TODO = HERE.parent / "HELPER_TODO.md"
DEAD = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files/helper-102/DEAD_ENDS.md"
LESSONS = pathlib.Path.home() / "workspace/lessons-2026-12-11.md"

lines = TODO.read_text().splitlines()
items = [(int(m.group(1)), l) for l in lines if (m := re.match(r'^(\d+)\.\s*(.*)', l))]
done = [(i, l) for i, l in items if '✅' in l]
print(f"TODO items={len(items)} done_check={len(done)} undone={len(items)-len(done)} "
      f"number_range={min(i for i,_ in items)}..{max(i for i,_ in items)} gaps={max(i for i,_ in items)-len(items)}")
for k in ['证伪', 'formal_pass=0', 'formal_pass=1', '未过线', '不过线', '关闭', '观察']:
    print(f"done_lines_containing[{k}]={sum(k in l for _, l in done)}")
print("note: 一行可含多关键词/多格试验, 上数为行数非独立试验数; 真实参数格数未核实(LESSONS载前轮试1.5万组参数)")

dead_rows = [l for l in DEAD.read_text().splitlines() if re.match(r'^\| D\d+ \|', l)]
print(f"DEAD_ENDS_102_rows={len(dead_rows)} source={DEAD}")
lessons_dead = [l[2:] for l in LESSONS.read_text().splitlines()
                if l.startswith('- ') and any(x in l for x in
                ['追强势', '竞价高开', '择时：', '启动前形态', '板块轮动', '单只满仓', '爆发周后'])]
print(f"LESSONS_dead_bullets={len(lessons_dead)} source={LESSONS}")
for b in lessons_dead: print("LESSON:", b)

post = [(i, l) for i, l in done if i > 102 and '证伪' in l]
print(f"post102_done_lines_with_证伪={len(post)} item_numbers={[i for i,_ in post]}")

out = ["# DEAD_LIST — 被证伪方向清单（4419 更新，2026-12-15）", "",
       "formal_pass=0（清单任务，非策略候选）。只抄已有数字、注明来源，不新编、不新跑回测。",
       f"累计试验数（多重检验折扣分母，下限口径）：HELPER_TODO 工单行 {len(items)} 条、已标✅ {len(done)} 条"
       f"（编号 1..{max(i for i,_ in items)}，缺号 {max(i for i,_ in items)-len(items)}）；"
       f"其中✅行含 formal_pass=0 的 {sum('formal_pass=0' in l for _,l in done)} 行、"
       f"formal_pass=1 的 {sum('formal_pass=1' in l for _,l in done)} 行、含「证伪」{sum('证伪' in l for _,l in done)} 行。"
       "一行常含多格参数/多变体，真实参数格总数未核实——LESSONS 载前轮「试了1.5万组参数」，"
       "故折扣分母至少按工单行数计、实际更大（未核实）。", "",
       "## 一、前轮 LESSONS 已证伪（7 条）",
       f"来源：`{LESSONS}`（转述 research/all/LESSONS.md commit 272a797）。", ""]
out += [f"- {b}" for b in lessons_dead]
out += ["", "## 二、DEAD_ENDS 48 条（102 项，2026-12-11）",
        f"来源：`{DEAD}` 表行逐字复制（证伪数字+工单号+重测条件在表内）。", "",
        "| # | 方向 | 证伪数字（终值/t/两段） | 工单 | 重测条件 |",
        "|---|---|---|---|---|"] + dead_rows
out += ["", f"## 三、102 之后新增证伪（TODO✅行含「证伪」{len(post)} 行，原文复制）",
        f"来源：`{TODO}`。每行含方向、证伪数字与交付路径（括号内目录）；"
        "与上表重复方向为复现加重，不删。未含「证伪」字样的未过线/观察行不入本表（不等于证伪）。", ""]
out += [f"- {l}" for _, l in post]
out += ["", "## 使用规则（抄 DEAD_ENDS 102）",
        "- 新假设先查本表：同方向同机制直接停，不许换参数/切状态/切市值/拉长持有期变相重做（D26）。",
        "- 唯一例外：条目写明重测条件且已满足，预注册只测1格、扣0.5%、报两段与周t，仍不过线永久关闭。",
        "- 后续新增证伪续加不删旧条；推翻须附样本外新证据并注明理由。"]
(HERE / "DEAD_LIST.md").write_text("\n".join(out) + "\n")
print(f"wrote DEAD_LIST.md lines={len(out)} dead_total_entries=7+{len(dead_rows)}+{len(post)}={7+len(dead_rows)+len(post)} (含复现重复, 非独立方向数)")
print("formal_pass=0")
