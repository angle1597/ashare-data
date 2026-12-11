#!/usr/bin/env python3
"""315 死掉方向清单: parse HELPER_TODO + 262/290 conclusions -> graveyard.md.

No new backtest, no new judgement: entries are copied verbatim from
(1) 262_conclusions/DEAD_ENDS_AND_LIVE.md '死掉' section,
(2) 290_summary/SUMMARY.md '死掉' section,
(3) HELPER_TODO items 291-314 whose checked conclusion explicitly negates
    the tested change (keyword asserted below); title+conclusion copied.
"""
import argparse, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# 291-314 explicit-negation items: id -> keyword that must appear in conclusion
POST290 = {292: "全输", 293: "不赚钱", 296: "全败", 298: "不作换手过滤",
           300: "不加门", 305: "基本杀死", 311: "排除不了", 313: "不调参"}

def find(cands):
    for c in cands:
        if c and Path(c).exists():
            return Path(c)
    return None

def section(text, start_pat, end_pat):
    m = re.search(start_pat, text)
    if not m:
        raise SystemExit(f"section not found: {start_pat}")
    rest = text[m.end():]
    e = re.search(end_pat, rest)
    return rest[:e.start()] if e else rest

def bullets(sec):
    return [ln.strip() for ln in sec.splitlines() if ln.strip().startswith("- **")]

def ids_of(lines):
    out = []
    for ln in lines:
        m = re.match(r"- \*\*([A-Za-z]?\d+)", ln)
        out.append(m.group(1) if m else "?")
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--todo"); ap.add_argument("--dead262")
    ap.add_argument("--summary290"); ap.add_argument("--out")
    a = ap.parse_args()
    todo_p = find([a.todo, HERE/"../../HELPER_TODO.md", HERE/"../HELPER_TODO.md",
                   Path("/tmp/HELPER_TODO.md")])
    d262_p = find([a.dead262, HERE/"../262_conclusions/DEAD_ENDS_AND_LIVE.md",
                   HERE/"../262_DEAD.md"])
    s290_p = find([a.summary290, HERE/"../290_summary/SUMMARY.md",
                   HERE/"../290_SUMMARY.md"])
    for name, p in [("todo", todo_p), ("262", d262_p), ("290", s290_p)]:
        if p is None:
            raise SystemExit(f"missing source: {name}")
    todo = todo_p.read_text(encoding="utf-8")
    dead262 = bullets(section(d262_p.read_text(encoding="utf-8"),
                              r"## 死掉（\d+）", r"\n## 一句话总览"))
    dead290 = bullets(section(s290_p.read_text(encoding="utf-8"),
                              r"## 死掉 / 未过线 / 不改（\d+项）", r"\n## 一句总判"))
    post = []
    for num, kw in POST290.items():
        m = re.search(rf"^{num}\. (.+)$", todo, re.M)
        if not m or "✅" not in m.group(1):
            raise SystemExit(f"TODO {num} not checked/found")
        line = m.group(1)
        title = re.split(r"交付 research/helper/", line)[0].strip().rstrip("。")
        concl = line.split("✅", 1)[1].strip()
        concl = re.sub(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2} ", "", concl)
        if kw not in concl:
            raise SystemExit(f"TODO {num} keyword {kw!r} not in conclusion")
        post.append(f"- **{num} {title}**：{concl}")
    total = len(dead262) + len(dead290) + len(post)
    out = Path(a.out) if a.out else (HERE/"../graveyard.md")
    body = f"""# 死掉方向清单 graveyard（315）

用途：防止重复研究。开新题前先查本表；同方向已有条目者不得原样重跑，重开须注明与原文不同的新数据/新口径（原文未规定重开条件者，未核实）。
口径：只摘原文已证伪/关闭/明确否定的方向，每条一句话＋数字，原文照抄，不新增判定、不新算数字；未核实处保留原文标注。重复条目（如9/104、11/112、88/93）按原文保留以便溯源，不合并改判。
来源：research/helper/262_conclusions/DEAD_ENDS_AND_LIVE.md 死掉节（{len(dead262)}条）＋research/helper/290_summary/SUMMARY.md 死掉节（{len(dead290)}条）＋research/HELPER_TODO.md 第291–314项中结论原文明确否定改法者（{len(post)}条，编号{','.join(map(str,POST290))}，关键词校验见315_graveyard/run.py）。合计{total}条。

## 一、262 死掉（{len(dead262)}条，覆盖至261）

""" + "\n".join(dead262) + f"""

## 二、290 死掉/未过线/不改（{len(dead290)}条，266–289）

""" + "\n".join(dead290) + f"""

## 三、291–314 原文明确否定改法（{len(post)}条）

""" + "\n".join(post) + f"""

## 一句总判

死掉{total}条（262:{len(dead262)}＋290:{len(dead290)}＋291–314:{len(post)}）：公告追买、观察池分流、龙虎榜/尾盘/融资跟随、板块轮动、情绪/日历/宏观/风格择时、打分排雷、横盘/粘合突破、改门/改持有/加过滤/加止损/加排序等均已被原文证伪或明确否定，不得原样重研；活着候选不在本表（见262活着节与290活着节，正式过线无）。
"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8")
    print(f"todo={todo_p}")
    print(f"dead262={len(dead262)} ids={','.join(ids_of(dead262))}")
    print(f"dead290={len(dead290)} ids={','.join(ids_of(dead290))}")
    print(f"post290={len(post)} ids={','.join(map(str,POST290))}")
    print(f"total={total}")
    print(f"wrote {out} bytes={len(body.encode('utf-8'))}")

if __name__ == "__main__":
    main()
