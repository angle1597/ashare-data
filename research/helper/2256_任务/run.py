import hashlib, itertools
FROZEN = "v3未生效：七槽位未齐，fail-closed，不下单。"
EXPECTED_HASH = hashlib.sha256(FROZEN.encode("utf-8")).hexdigest()
EXPECTED_RECIPIENT = "指定接收人"  # 真实接收人未核实，仅判据占位
DEADLINE = "09:00:00"

def judge(timestamp, text_hash, recipient):
    # 三证据位：时戳 / 原文哈希 / 接收人，缺一或不符视为未照发
    ts_ok = timestamp is not None and timestamp <= DEADLINE
    hash_ok = text_hash is not None and text_hash == EXPECTED_HASH
    rcpt_ok = recipient is not None and recipient == EXPECTED_RECIPIENT
    if ts_ok and hash_ok and rcpt_ok:
        return "SENT_AS_INSTRUCTED_FAIL_CLOSED"
    return "NOT_SENT_FAIL_CLOSED"

# 2^3 齐缺枚举：1=该证据位齐备且相符，0=缺位
present = {"ts": "09:00:00", "hash": EXPECTED_HASH, "rcpt": EXPECTED_RECIPIENT}
rows = []
for bits in itertools.product([1, 0], repeat=3):
    args = [present[k] if b else None for k, b in zip(("ts", "hash", "rcpt"), bits)]
    verdict = judge(*args)
    rows.append((bits, verdict))
    print("ts=%d hash=%d rcpt=%d" % bits, verdict)

# 证据位在场但不合格：时戳迟发 / 哈希不符 / 接收人不符
extra = [
    ("late_ts_09:00:01", judge("09:00:01", EXPECTED_HASH, EXPECTED_RECIPIENT)),
    ("hash_mismatch", judge("08:59:00", hashlib.sha256((FROZEN + "改").encode("utf-8")).hexdigest(), EXPECTED_RECIPIENT)),
    ("rcpt_mismatch", judge("08:59:00", EXPECTED_HASH, "非指定接收人")),
]
for name, verdict in extra:
    print(name, verdict)

checks = [
    judge("09:00:00", EXPECTED_HASH, EXPECTED_RECIPIENT) == "SENT_AS_INSTRUCTED_FAIL_CLOSED",
    judge("08:59:00", EXPECTED_HASH, EXPECTED_RECIPIENT) == "SENT_AS_INSTRUCTED_FAIL_CLOSED",
    all(v == "NOT_SENT_FAIL_CLOSED" for bits, v in rows if bits != (1, 1, 1)),
    sum(1 for _, v in rows if v.startswith("SENT")) == 1,
    all(v == "NOT_SENT_FAIL_CLOSED" for _, v in extra),
    judge(None, None, None) == "NOT_SENT_FAIL_CLOSED",
]
print("checks", sum(checks), "/", len(checks)); assert all(checks)
print("conclusion: 09:00照发回执须时戳（≤09:00:00）、原文哈希、接收人三证据齐备且相符，缺一/迟发/不符视为未照发维持fail-closed，只判据不下单。")
