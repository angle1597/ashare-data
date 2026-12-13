# -*- coding: utf-8 -*-
"""2232 2228宣告v2落点与照发核对判据（只判据不下单，纯本地构造，不联网）"""
import hashlib, copy

# 2228 report.md 宣告文案v2终版原文（逐字基准；来源 research/helper/2228_任务/report.md）
ORIGINAL = '[首窗fail-closed宣告 v2 09:00唯一宣告] 首窗不可判: 三前置明示位P1逐行分类/P2 main_counted/P3对账PASS均无真实已核实数据源命令(2206, 未核实不编命令), filled_verified=None不填0, 落NO_GO_REFUSE_DENOM; 2200的R1-R4修订稿未通过采纳验收(2207: 2186/2183原文未替换, 逐字替换仍漏D04-D06), R1-R4未生效, 以原文为准, 120组合冲突96未清零, 不得宣称时序一致; 首日记录模板校验31穿透全放行(2216), 22例可致GO误判、回填五列全列污染, STOP停汇总复核不入S9(2222), 加层稿可采纳但生产未采纳(2220)、C6加层验收未满足(2223/2224), 五证据位采集人全待指派、09:00前齐备必缺(2221/2226); 按2208动作表, 前置缺位fail-closed覆盖一切GO, A/B不得落GO_PAPER_MAIN、D不得落GO_RECORD_ONLY; 冻结入账/分母/汇总, 降级前不停/暂缓判定不得沿用; 只判据不下单, 正式过线0。解除条件(缺一不解除, 解除后须重判不自动落GO): P1/P2/P3逐位真实命令核实+2207的28项采纳验收全过+C6加层验收全过+STOP五列清零与22例全拒重演, 或人工裁决落记且C6满足。'

SLOTS = [
    ("E1_落点预期登记", "预登记的宣告落点（渠道/群/邮箱等唯一标识），事后补登不算"),
    ("E2_实际落点证据", "实际落点标识 + 消息ID/回执/链接等可回查指针，仅口头声称不算"),
    ("E3_发送人预期授权", "预登记的授权发送人唯一标识"),
    ("E4_实际发送人证据", "实际发送人唯一标识 + 来源指针（消息元数据/回执）"),
    ("E5_时刻预期窗登记", "预登记宣告时刻窗（含日期与时区），事后划窗不算"),
    ("E6_实际时刻证据", "实际发送时刻（日期+时分秒+时区）+ 来源指针（消息元数据/回执）"),
    ("E7_原文基准", "2228 v2原文基准全文及其哈希"),
    ("E8_实收原文证据", "落点处实收全文 + 来源指针，不得以摘要/转述替代"),
]

def sha(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()

def verbatim_ok(received):
    # 逐字法：UTF-8全文逐字相等；仅容忍末尾单个换行符；内部空格/标点/全半角/增删字一律判不一致
    if received is None: return False
    r = received[:-1] if received.endswith("\n") else received
    return r == ORIGINAL

def evaluate(ev):
    """ev: dict 槽位->值或None；另含 expected_destination/actual_destination 等比对字段。
    返回 (生效判据满足?, 缺失/不一致清单, 明示文案)。缺一即宣告未生效。"""
    problems = []
    for slot, _desc in SLOTS:
        if not ev.get(slot):
            problems.append(f"缺{slot}")
    # 已填槽位仍须逐项比对，填了但对不上同样未生效
    if ev.get("E1_落点预期登记") and ev.get("E2_实际落点证据"):
        if ev.get("actual_destination") != ev.get("expected_destination"):
            problems.append("落点与预登记不一致")
        if not ev.get("actual_message_pointer"):
            problems.append("缺E2消息ID/回执指针")
    if ev.get("E3_发送人预期授权") and ev.get("E4_实际发送人证据"):
        if ev.get("actual_sender") != ev.get("expected_sender"):
            problems.append("发送人与授权不一致")
        if not ev.get("actual_sender_pointer"):
            problems.append("缺E4发送人来源指针")
    if ev.get("E5_时刻预期窗登记") and ev.get("E6_实际时刻证据"):
        t, w = ev.get("actual_time"), ev.get("expected_window")
        if not t or not w or not (w[0] <= t <= w[1]):
            problems.append("实际时刻不在预登记窗内或时刻证据不全")
        if not ev.get("actual_time_pointer"):
            problems.append("缺E6时刻来源指针")
    if ev.get("E7_原文基准") and ev.get("E8_实收原文证据"):
        if ev.get("baseline_sha256") != sha(ORIGINAL):
            problems.append("原文基准哈希与2228 v2不一致")
        if not verbatim_ok(ev.get("received_text")):
            problems.append("实收原文与2228 v2逐字不一致")
        if not ev.get("received_pointer"):
            problems.append("缺E8实收原文来源指针")
    if problems:
        return False, problems, "宣告未生效：" + "；".join(problems) + "。不得宣称已宣告/已生效，维持fail-closed，只判据不下单，正式过线0。"
    return True, [], "宣告生效判据满足（仅宣告本身生效，不等于策略GO，正式过线0，只判据不下单）。"

# 构造假设齐备态（示例标识均为构造占位，非真实落点/发送人/时刻，未核实）
FULL = {slot: "构造占位" for slot, _ in SLOTS}
FULL.update({
    "expected_destination": "构造落点A", "actual_destination": "构造落点A",
    "actual_message_pointer": "构造消息ID占位",
    "expected_sender": "构造发送人A", "actual_sender": "构造发送人A",
    "actual_sender_pointer": "构造元数据占位",
    "expected_window": ("构造日09:00:00+08:00", "构造日09:05:00+08:00"),
    "actual_time": "构造日09:01:00+08:00", "actual_time_pointer": "构造元数据占位",
    "baseline_sha256": sha(ORIGINAL), "received_text": ORIGINAL,
    "received_pointer": "构造落点全文占位",
})

checks = []
def chk(name, cond): checks.append((name, bool(cond)))

chk("原文基准非空且含v2唯一宣告标记", len(ORIGINAL) > 100 and "v2 09:00唯一宣告" in ORIGINAL)
chk("原文基准含NO_GO_REFUSE_DENOM与正式过线0", "NO_GO_REFUSE_DENOM" in ORIGINAL and "正式过线0" in ORIGINAL)

# 当前态：2228自述“宣告实际落点/发送未核实”；仅E7原文基准可由2228 report.md取得，其余七槽位缺
cur_ok, cur_prob, cur_msg = evaluate({"E7_原文基准": "2228 report.md v2原文", "baseline_sha256": sha(ORIGINAL)})
chk("当前态缺七槽位判宣告未生效", (not cur_ok) and len(cur_prob) == 7)
chk("当前态明示含宣告未生效与fail-closed", "宣告未生效" in cur_msg and "fail-closed" in cur_msg)

full_ok, full_prob, full_msg = evaluate(copy.deepcopy(FULL))
chk("假设齐备态生效判据满足", full_ok and not full_prob)
chk("生效不等于GO且正式过线0", "不等于策略GO" in full_msg and "正式过线0" in full_msg)

for slot, _ in SLOTS:
    ev = copy.deepcopy(FULL); ev[slot] = None
    ok, prob, msg = evaluate(ev)
    chk(f"缺一未生效:{slot}", (not ok) and any(slot in p for p in prob) and "宣告未生效" in msg)

def variant(**kw):
    ev = copy.deepcopy(FULL); ev.update(kw); return evaluate(ev)[0]

chk("落点不一致未生效", not variant(actual_destination="构造落点B"))
chk("落点无消息指针未生效", not variant(actual_message_pointer=None))
chk("发送人不一致未生效", not variant(actual_sender="构造发送人B"))
chk("时刻出窗未生效", not variant(actual_time="构造日09:06:00+08:00"))
chk("时刻无时区/格式不全未生效", not variant(actual_time="09:01"))
chk("逐字差一字未生效", not variant(received_text=ORIGINAL.replace("唯一宣告", "唯一宣吿", 1)))
chk("逐字截断未生效", not variant(received_text=ORIGINAL[:-10]))
chk("逐字多前缀未生效", not variant(received_text="通知：" + ORIGINAL))
chk("逐字内部空格改动未生效", not variant(received_text=ORIGINAL.replace("首窗不可判: ", "首窗不可判:", 1)))
chk("仅末尾换行容忍", variant(received_text=ORIGINAL + "\n"))
chk("基准哈希不对未生效", not variant(baseline_sha256="0" * 64))

passed = sum(1 for _, c in checks if c)
print("2232 2228宣告v2落点与照发核对判据（只判据不下单）")
print(f"原文基准: 2228 v2, 字符数={len(ORIGINAL)}, sha256={sha(ORIGINAL)}")
print("证据槽位(缺一宣告未生效):")
for slot, desc in SLOTS:
    print(f"  {slot}: {desc}")
print(f"当前态: {cur_msg}")
print(f"假设齐备态(构造占位,未核实): {full_msg}")
for name, c in checks:
    print(f"  [{'PASS' if c else 'FAIL'}] {name}")
print(f"checks {passed}/{len(checks)}")
print("正式过线0")
assert passed == len(checks), "checks未全过"
