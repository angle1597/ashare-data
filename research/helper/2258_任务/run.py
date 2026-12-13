from itertools import product

# 2258: 2253下一轮重判触发判据
# 四线输入清单冻结(顺序固定,不得增删/换序后冒充同一轮输入):
INPUT_LIST = ("L1_T4签字时戳", "L2_C5验收独立性", "L3_v3明示定版", "L4_B1-B8检测证据")
CUTOFF = "08:30:00"  # 2253快照冻结时刻;截止后齐备的证据只入下一轮


def judge(mask, complete_time, frozen, verified=True):
    """返回(终态, 最早重判时刻)。只判据不下单;全清也仅触发重判,不自动GO。"""
    if not verified:  # 时戳/证据来源未核实 -> 缺位fail-closed
        return "KEEP_NO_GO_STOP_UNVERIFIED", "NONE"
    if mask != "1111":  # 任一线未清 -> 不触发
        return "KEEP_NO_GO_STOP_NOT_TRIGGERED", "NONE"
    if not frozen:  # 四线齐但输入清单未冻结 -> 等冻结,不抢跑重判
        return "KEEP_NO_GO_STOP_WAIT_INPUT_FREEZE", "NONE"
    if complete_time > CUTOFF:  # 截止后才齐备 -> 最早下一轮08:30冻结时重判
        return "NEXT_ROUND_REJUDGE_NOT_AUTO_GO", "NEXT_ROUND_08:30:00_FREEZE"
    return "REJUDGE_AT_FREEZE_NOT_AUTO_GO", "08:30:00_FREEZE"


print("input_list_frozen:", ",".join(INPUT_LIST))
# 真实枚举四线齐缺全部2^4组合(截止后齐备+已冻结+已核实口径)
results = {}
for bits in product("01", repeat=4):
    mask = "".join(bits)
    state, earliest = judge(mask, "08:30:01", frozen=True)
    results[mask] = (state, earliest)
    missing = ",".join(INPUT_LIST[i] for i, b in enumerate(mask) if b == "0") or "-"
    print(mask, "missing=" + missing, state, "earliest=" + earliest)

# 重判触发终态补充:冻结/核实/时刻三道门
extra = [
    ("1111", "08:30:00", True, True),    # 截止内齐备
    ("1111", "08:30:01", True, True),    # 截止后齐备 -> 下一轮
    ("1111", "08:30:01", False, True),   # 未冻结输入清单
    ("1111", "08:30:01", True, False),   # 证据未核实
]
for c in extra:
    print(c, *judge(*c))

triggered = [m for m, (s, _) in results.items() if s.startswith("NEXT_ROUND_REJUDGE")]
kept = [m for m, (s, _) in results.items() if s.startswith("KEEP_NO_GO_STOP")]
checks = [
    len(results) == 16,                                            # 2^4全枚举
    triggered == ["1111"],                                         # 仅全清触发
    len(kept) == 15,                                               # 其余15组合维持
    all(results[m][0].startswith("KEEP") for m in
        ("1110", "1101", "1011", "0111")),                         # 任一单线缺位不触发
    all(e == "NONE" for m, (s, e) in results.items() if m != "1111"),  # 未触发无重判时刻
    judge("1111", "08:30:01", True)[1] == "NEXT_ROUND_08:30:00_FREEZE",  # 截止后->下一轮冻结
    judge("1111", "08:30:00", True)[1] == "08:30:00_FREEZE",       # 截止内->本轮冻结
    judge("1111", "08:30:01", False)[0].startswith("KEEP"),        # 未冻结不触发
    judge("1111", "08:30:01", True, False)[0].startswith("KEEP"),  # 未核实不触发
    all(s.endswith("NOT_AUTO_GO") or s.startswith("KEEP")
        for s, _ in list(results.values()) + [judge(*c) for c in extra]),  # 无自动GO终态
]
print("checks", sum(checks), "/", len(checks))
assert all(checks)
print("conclusion: 截止后四线证据齐备且输入清单冻结核实,最早于下一轮08:30冻结时重判;任一线未清/未冻结/未核实维持NO_GO+STOP,全清仅重判不自动GO、不下单。")
