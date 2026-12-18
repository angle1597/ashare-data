#!/usr/bin/env python3
"""6576 632模板版本号与纸面账本表头衔接合成校验 (只打印, 不接源, 不写真账).

机制: 增持公告备账须版本可追溯. 纸面账本表头须写入模板版本号;
版本不一致拒绝计数, 旧版行不回填改写 (append-only, 旧字节前缀不变),
表头缺版本拒绝. 合成数据只证校验逻辑可判定, 不证真源/真账.
注: 6571模板报告执行时未落盘, TEMPLATE_VERSION为合成占位, 真值未核实;
6571落盘后须以其定版号替换本常量, 届时旧占位账本将被本校验拒绝(预期行为).
632背景(6563): 中标后31-365日内增持计划x低位冷票, 纸面0/30, 未接源.
"""
TEMPLATE_VERSION = "632-ledger-v1"  # 合成占位, 真值未核实(待6571定版)
COLUMNS = "code,win_bid_date,increase_plan_date,signal_date,counted"

def make_ledger(version, rows):
    head = f"# candidate=632 template_version={version}\n{COLUMNS}\n"
    return (head + "".join(r + "\n" for r in rows)).encode()

def parse_header_version(data: bytes):
    first = data.decode().splitlines()[0] if data else ""
    for tok in first.lstrip("# ").split():
        if tok.startswith("template_version="):
            return tok.split("=", 1)[1] or None
    return None

def counted_rows(data: bytes):
    lines = data.decode().splitlines()
    return sum(1 for ln in lines[2:] if ln.strip() and ln.rsplit(",", 1)[-1] == "1")

def append_row(data: bytes, row: str):
    """版本一致才追加计数; 不一致/缺版本拒绝, 原字节原样返回."""
    ver = parse_header_version(data)
    if ver is None:
        return data, "REJECT", "表头缺template_version"
    if ver != TEMPLATE_VERSION:
        return data, "REJECT", f"版本不一致 header={ver} template={TEMPLATE_VERSION}"
    return data + (row + "\n").encode(), "COUNT", f"版本一致 {ver}"

def rewrite_old_rows(data: bytes, new_version: str):
    """禁止把旧版行回填改写成新版: 一律拒绝, 原字节不变."""
    return data, "REJECT", f"旧版行不回填改写(目标{new_version}); 升版须另起新账本段, 旧段只读保留"

results = []
def scenario(name, ok, detail):
    results.append(ok)
    print(f"{name} | {'PASS' if ok else 'FAIL'} | {detail}")

ROW = "SYN000001,2026-01-05,2026-03-02,2026-03-03,1"  # 合成行, 非真票
ROW2 = "SYN000002,2026-01-06,2026-03-03,2026-03-04,1"

# S1 版本一致计数
led = make_ledger(TEMPLATE_VERSION, [ROW])
new, verdict, why = append_row(led, ROW2)
scenario("S1版本一致计数", verdict == "COUNT" and counted_rows(new) == 2
         and new.startswith(led),
         f"verdict={verdict} counted {counted_rows(led)}->{counted_rows(new)} 旧字节前缀不变={new.startswith(led)} {why}")

# S2 版本不一致拒绝计数
led_old = make_ledger("632-ledger-v0", [ROW])
new, verdict, why = append_row(led_old, ROW2)
scenario("S2版本不一致拒绝", verdict == "REJECT" and new == led_old
         and counted_rows(new) == 1,
         f"verdict={verdict} counted={counted_rows(new)}(不变) 字节不变={new == led_old} {why}")

# S3 旧版行不改写: 尝试原地升版改写旧行 -> 拒绝, 旧字节前缀(全文)不变
new, verdict, why = rewrite_old_rows(led_old, TEMPLATE_VERSION)
scenario("S3旧版行不回填改写", verdict == "REJECT" and new == led_old
         and new.startswith(led_old),
         f"verdict={verdict} 旧字节前缀不变={new.startswith(led_old)} 全文不变={new == led_old} {why}")

# S4 表头缺版本拒绝
led_nover = (f"# candidate=632\n{COLUMNS}\n{ROW}\n").encode()
new, verdict, why = append_row(led_nover, ROW2)
scenario("S4表头缺版本拒绝", verdict == "REJECT" and new == led_nover
         and counted_rows(new) == 1,
         f"verdict={verdict} counted={counted_rows(new)}(不变) 字节不变={new == led_nover} {why}")

# S5 版本号为空值拒绝 (有键无值同缺版本)
led_empty = make_ledger("", [ROW])
new, verdict, why = append_row(led_empty, ROW2)
scenario("S5版本空值拒绝", verdict == "REJECT" and new == led_empty,
         f"verdict={verdict} 字节不变={new == led_empty} {why}")

print(f"漏斗: 场景{len(results)} 通过{sum(results)} 失败{len(results)-sum(results)}")
print("合成只打印不接源; 632纸面0/30未接源; 模板真版本号未核实(待6571定版替换占位)")
assert all(results), "合成校验未全过"
print("SELF-CHECK PASS")
print("formal_pass=0")
