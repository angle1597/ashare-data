#!/usr/bin/env python3
"""2393: merge governance-criteria items into one-page list; stop self-continuing them.
Scope (stated, deterministic): ALL numbered items in the frozen HELPER_TODO.md snapshot.
Governance item := title (text before first '：' or '。') contains '判据'
                   AND full line contains 'checks' or 'NO_GO' or 'fail-closed'.
No threshold scan, no re-splitting; counts are descriptive only.
"""
import re, hashlib, collections, pathlib

SRC = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-0957-1214/HELPER_TODO.md"
OUTDIR = pathlib.Path(__file__).resolve().parent
raw = SRC.read_bytes(); text = raw.decode("utf-8")
sha = hashlib.sha256(raw).hexdigest()

items = []
for line in text.splitlines():
    m = re.match(r"^(\d+)\.\s+(.*)$", line)
    if m:
        items.append((int(m.group(1)), m.group(2)))
def title(s): return re.split(r"[：。]", s)[0]
gov = [(n,s) for n,s in items if "判据" in title(s) and ("checks" in s or "NO_GO" in s or "fail-closed" in s)]
judge_only = [(n,s) for n,s in items if "判据" in title(s)]
excluded = [(n,s) for n,s in judge_only if (n,s) not in gov]
nums = [n for n,_ in gov]
# contiguous ranges
ranges=[]
for n in nums:
    if ranges and n==ranges[-1][1]+1: ranges[-1][1]=n
    else: ranges.append([n,n])
longest = max(ranges, key=lambda r: r[1]-r[0]+1)
checks = collections.Counter(re.findall(r"checks(\d+/\d+)", "\n".join(s for _,s in gov)))
checks_total = sum(checks.values()); checks_pass = sum(int(k.split("/")[0])*v for k,v in checks.items())
dates = sorted(re.findall(r"✅\s*(\d{4}-\d{2}-\d{2})", "\n".join(s for _,s in gov)))

# Primary-theme grouping: ordered keyword rules on title, each item counted once.
GROUPS = [
 ("独立性/同源/同人", r"独立|同源|同人|分离|共同上游",
  "核验/复核/批准/生成人须异于裁定/复核/变更/照发人，证据须无共同上游；同人或同源即不采信、维持 fail-closed/NO_GO。"),
 ("留痕", r"留痕",
  "结论逐项留痕（人+时点+与变更/分歧一一对应、判定前出具）；无可核验留痕维持 fail-closed/NO_GO。"),
 ("覆盖", r"覆盖",
  "清单事前冻结，复核/核验/重查须覆盖全部项；未全覆盖维持 NO_GO+STOP/fail-closed。"),
 ("冻结/清单变更", r"冻结|清单.*变更|变更.*清单|名单变更|增删|版本",
  "清单/身份/基准事前冻结；冻结后增删须留痕、重冻结并按新清单全量重核，不沿用旧结论，未重冻结重核维持 NO_GO/fail-closed。"),
 ("复核/重核/核验/重查", r"复核|重核|核验|重查|复算",
  "变更后按新清单/新身份全量复核、重核或核验且判定前完成；未核完不 ENABLE、维持原 NO_GO/fail-closed。"),
 ("裁定/重裁/判定", r"裁定|重裁|判定|重判",
  "规则变更后按新规则重裁/重判并覆盖全部分歧，不沿用旧裁定；未覆盖维持 fail-closed/NO_GO。"),
 ("其他治理（时限/队列/衔接等）", r".*",
  "时限、队列、衔接、补证等流程处置一律 fail-closed：条件未齐不恢复采信、不自动恢复、不沿用旧基准。"),
]
grouped = collections.OrderedDict((name, []) for name,_,_ in GROUPS)
for n,s in gov:
    t = title(s)
    for name, pat, _ in GROUPS:
        if re.search(pat, t):
            grouped[name].append(n); break
assert sum(len(v) for v in grouped.values()) == len(gov)

def reps(v):
    r = v[:3] + ([v[-1]] if len(v)>3 and v[-1] not in v[:3] else [])
    return "/".join(map(str,r))
def rng(v): return f"{v[0]}–{v[-1]}" if v else "—"

stats = dict(
 total_lines=len(items), unique=len({n for n,_ in items}), maxn=max(n for n,_ in items),
 gov=len(gov), judge=len(judge_only), excluded=len(excluded),
 gov_min=min(nums), gov_max=max(nums), gov_ge2200=sum(n>=2200 for n in nums),
 longest=longest, longest_n=longest[1]-longest[0]+1,
 formal0=sum("正式过线0" in s for _,s in gov), nogo=sum("NO_GO" in s for _,s in gov),
 failclosed=sum("fail-closed" in s for _,s in gov), stop=sum("STOP" in s for _,s in gov),
 enable=sum("才ENABLE" in s for _,s in gov), done=sum("✅" in s for _,s in gov),
 date_min=dates[0] if dates else "NA", date_max=dates[-1] if dates else "NA",
 after_done=sum(1 for n,s in items if 2374<=n<=2393 and "✅" in s),
 after_total=sum(1 for n,s in items if 2374<=n<=2393),
)
print(f"INPUT {SRC} sha256={sha} bytes={len(raw)}")
print(f"SCOPE all_numbered_items lines={stats['total_lines']} unique_numbers={stats['unique']} max_number={stats['maxn']} (duplicate numbers in source kept as separate lines)")
print("DEF governance := title(before first ：/。) contains 判据 AND line contains checks|NO_GO|fail-closed")
print(f"GOV count={stats['gov']} range={stats['gov_min']}-{stats['gov_max']} share_of_lines={stats['gov']/stats['total_lines']:.4f} ge2200={stats['gov_ge2200']} done={stats['done']}/{stats['gov']} done_dates={stats['date_min']}..{stats['date_max']}")
print(f"TITLE_JUDGE count={stats['judge']} excluded_by_def={stats['excluded']} excluded_numbers={[n for n,_ in excluded]}")
print(f"RANGES {ranges}")
print(f"LONGEST_CONTIGUOUS {longest[0]}-{longest[1]} n={stats['longest_n']}")
print(f"CONCLUSIONS formal_pass0_mentioned={stats['formal0']}/{stats['gov']} NO_GO={stats['nogo']} fail_closed={stats['failclosed']} STOP={stats['stop']} conditional_ENABLE={stats['enable']}")
print(f"CHECKS items_with_checks={checks_total} sum_checks_passed={checks_pass} dist={dict(sorted(checks.items()))}")
for name,_,rule in GROUPS:
    v=grouped[name]; print(f"GROUP {name} n={len(v)} range={rng(v)} reps={reps(v)} numbers={v}")
print(f"AFTER_2373 items_2374_2393={stats['after_total']} done={stats['after_done']}")
print("NOTE descriptive merge only; no strategy, no backtest, no new market evidence; formal passing candidates unchanged (0 per source conclusions)")

# ---- report.md (P2 fixed table first; NA where not applicable) ----
L=[]
L.append("# 2393 停止自续写治理类判据：合并为一页清单，其后只做实证项\n")
L.append("| 项目 | 0.25% | 0.5% | 1% | 说明 |")
L.append("|---|---|---|---|---|")
rows=[
 ("样本数（笔数/独立周数）","NA（非策略回测，无交易样本）"),
 ("区间",f"NA（非回测区间；统计对象为 HELPER_TODO 全部编号行 {stats['total_lines']} 行、唯一编号 {stats['unique']}、最大编号 {stats['maxn']}，快照 sha256={sha[:16]}…）"),
 ("宇宙与ST/退市口径","NA（不涉及股票宇宙/ST/退市）"),
 ("入场与离场时点","NA（不涉及交易时点）"),
 ("终值中位（p10/p90）","NA（无净值曲线）"),
 ("最大回撤中位（最差）","NA（无净值曲线）"),
 ("两段","NA（无收益分段）"),
 ("逐年","NA（无收益逐年表；治理项完成日期 "+stats['date_min']+".."+stats['date_max']+"）"),
 ("按周等权 t","NA（无周收益序列）"),
 ("对照组：同期随机终值中位（p10/p90）","NA（无对照组回测）"),
 ("对照组：主板等权及差值 t","NA（无对照组回测）"),
 ("滚动样本外","NA（无样本外回测）"),
 ("结论一句",f"治理类判据共 {stats['gov']} 项（{stats['gov_min']}–{stats['gov_max']}，其中 {longest[0]}–{longest[1]} 连续 {stats['longest_n']} 项为自续写链）已按主题合并为下方一页清单，正式过线仍为 0；其后只立实证项，治理项不再单独立项。"),
]
for k,v in rows: L.append(f"| {k} | NA | NA | NA | {v} |")
L.append("")
L.append("## 口径与计数（数字来自 output.txt）\n")
L.append(f"- 范围：全部编号项（不只 2200 号后），共 {stats['total_lines']} 行（源文件有重复编号，唯一编号 {stats['unique']}，最大 {stats['maxn']}）；重复行如实保留、不去重。")
L.append("- 治理类定义（脚本判定）：标题（首个「：」或「。」之前）含「判据」，且该行结论含 `checks` / `NO_GO` / `fail-closed` 之一。")
L.append(f"- 命中 {stats['gov']} 项，占全部编号行 {stats['gov']/stats['total_lines']:.2%}；编号区间 {stats['gov_min']}–{stats['gov_max']}，其中 ≥2200 号 {stats['gov_ge2200']} 项；{stats['done']}/{stats['gov']} 已标 ✅（{stats['date_min']}..{stats['date_max']}）。")
L.append(f"- 标题含「判据」共 {stats['judge']} 项，被定义排除 {stats['excluded']} 项（编号 {[n for n,_ in excluded]}，结论无 checks/NO_GO/fail-closed，其中 2393 为本项本身），不并入本清单。")
L.append(f"- 最长连续段 {longest[0]}–{longest[1]} 共 {stats['longest_n']} 项，即 2369–2373 所属的自续写链主体；其余为早期散布项（区间见 output.txt 的 RANGES）。")
L.append(f"- 共同结论：{stats['formal0']}/{stats['gov']} 项明写「正式过线0」；含 NO_GO {stats['nogo']} 项、fail-closed {stats['failclosed']} 项、STOP {stats['stop']} 项；{stats['enable']} 项写明「全真才 ENABLE」的条件式放行——即默认维持 NO_GO/fail-closed，条件全真才放行，无一产出新市场证据。")
L.append(f"- checks：{checks_total} 项带 checks 计数，合计通过 {checks_pass} 项次（分布见 output.txt）；checks 全过只证明流程判据自洽，不等于策略过线。")
L.append("")
L.append("## 一页清单：已合并的治理判据（按主题分组，每项只计入一组）\n")
L.append("| 主题组 | 项数 | 编号区间 | 代表编号 | 共同规则（一句） |")
L.append("|---|---|---|---|---|")
for name,_,rule in GROUPS:
    v=grouped[name]
    L.append(f"| {name} | {len(v)} | {rng(v)} | {reps(v)} | {rule} |")
L.append(f"| **合计** | **{stats['gov']}** | **{stats['gov_min']}–{stats['gov_max']}** | — | **默认 fail-closed/NO_GO+STOP，条件全真才 ENABLE；正式过线 0。** |")
L.append("")
L.append("分组口径：按标题关键词顺序归入首个命中组（独立性/同源/同人 → 留痕 → 覆盖 → 冻结/清单变更 → 复核/重核/核验/重查 → 裁定/重裁/判定 → 其他），故组间项数是主主题计数、非关键词出现次数；每组全部编号见 output.txt 的 GROUP 行。2369–2373 分属冻结/清单变更（2369）、覆盖（2370、2373）、独立性（2371）、留痕（2372），已全部并入上表，不再逐项续写。")
L.append("")
L.append("## 其后执行规则（只做实证项）\n")
L.append("1. **治理项不再单独立项**：独立性、留痕、冻结、覆盖、复核、裁定类新问题直接引用本页对应组规则处置，不新开编号、不自续写下一批。")
L.append("2. **新项须产出新数据证据**：立项时写明新证据是什么（新数据、新回测、新核对结果）、口径与可复跑交付（report.md+run.py+output.txt，P2 固定表）；只改流程/只写判据的项不立项。")
L.append("3. **例外须说明**：确需改治理规则时，在实证项报告内一并说明改了哪条、为什么，不单独派治理项；规则变更后按本页冻结/覆盖/复核规则全量重核，不沿用旧结论。")
L.append("4. **报告门槛不变**：五线全过不先报过线，须代码末位奇偶分半、两半各过五线才报过线候选；任一半不过只写文件、降级观察，不换分半方式、不扫阈值救活。")
L.append(f"5. **现状衔接**：2373 之后 2374–2393 共 {stats['after_total']} 项已是实证/治理收尾项，其中 {stats['after_done']} 项已标 ✅（本快照时点）；2393 即本项，为治理自续写的收尾合并。")
L.append("")
L.append("## 边界\n")
L.append("- 本项只统计与合并既有条目，不复核各治理项报告内容是否属实（未核实），不改变任何策略结论；正式过线候选仍为 0。")
L.append("- 计数依赖上述标题/结论关键词定义；换定义数字会变，故口径写死在 run.py，不扫定义挑数字。试验数：1 种定义、1 次统计，无参数搜索。")
L.append("- 纸面工作，不动真钱、不下单；未推 GitHub、未改 HELPER_TODO。")
L.append("")
L.append("可复跑命令：`cd ~/workspace/helper2393 && python3 run.py > output.txt 2>&1`")
(OUTDIR/"report.md").write_text("\n".join(L)+"\n", encoding="utf-8")
print(f"WROTE {OUTDIR/'report.md'}")
