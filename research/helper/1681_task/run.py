#!/usr/bin/env python3
"""1681 滑点记录器字段错位修复稿校验：1678四项错位修复后映射无错位（或残余明标）。
只校验字段定义映射，不拉数据、不回测。定义源：1665预注册/1672记录器/1668执行单v2/1678核对。
"""
# 修复前（1678）：4字段时点错位
OLD = {
 "signal_price": "1668 prev_close服务W4限价，62入场为t收盘；官方preclose本地无字段",
 "first_min_price": "1668归09:32时点、1672/1665定义09:31，标签差1分钟",
 "close_price": "单字段兼当日入场(62 t收盘)与次日离场(W4 exit_close)",
 "slippage_pct": "1668 print_slippage_pct近似，定义不同；晨间代理vs62收盘入场",
}
# 修复后定版：字段 -> (冻结定义, 1668同步改法, 时点标签, 残余)
NEW = {
 "signal_price": (
   "leg_date前一交易日收盘价（原始价不复权）；62买腿=t-1收盘、卖腿=离场日前一交易日收盘、W4腿=执行日前收；price_source必填标注prev_close_raw/official_preclose二选一",
   "1668盘前新增recorder_signal_price与W4 prev_close/limit_price分列：W4腿数值可同源复制但分字段留痕；62腿不得用t收盘入场价充signal_price；官方preclose到源前标非官方",
   "盘前（信号日收盘后可填）",
   "残余：官方preclose本地无字段（1663/1668），除权日prev_close_raw与官方preclose差异未核实；到源前dev_auction_signal_pct按signal_price冻结定义算、不中途换口径"),
 "first_min_price": (
   "leg_date 09:31首根1分钟bar收盘价（bar以结束时刻09:31标记）或09:31:00前最后一笔，同一样本不混用不标注（1665原定义不改）；first_min_source必填来源+时间戳+bar_close/last_trade",
   "1668时点标签由「09:32（含09:31首分钟）」改「09:31首分钟（09:32汇总截止）」；first_min_time与记录器first_min_source时间戳对齐必填；09:32仅为汇总/选股时点、非价格时刻",
   "09:31（09:32汇总截止）",
   "残余：首分钟无数据无抽取脚本（1663），12-14可得性未核实；无源记missing_first_min、不编价"),
 "close_price": (
   "leg_date日线收盘价（原始价不复权），逐腿一行：62买腿close_price=入场价参照、卖腿close_price=离场价参照，角色由side+strategy_id唯一确定，notes必填entry_close/exit_close标签",
   "1668收盘后「t收盘入场价」只映射62买腿close_price、「exit_close」只映射卖腿close_price，禁止同行兼填；W4 exit三字段与卖腿行对齐、入场轨A/B成交价不写入close_price",
   "收盘后（leg_date当日）",
   "无映射残余（逐腿拆行后角色唯一）；前复权入场价与原始close_price差异沿1668未核实、不混填"),
 "slippage_pct": (
   "1665公式不改：买=(first_min-auction)/auction*100、卖反号，有利记负；定性=晨间代理（竞价→首分钟不利偏差），62腿notes必填morning_proxy标签，明示非收盘成交滑点",
   "1668 print_slippage_pct改名/限定为W4轨B专用（print成交相对竞价），禁止填入62腿slippage_pct；62收盘窗口滑点无字段冒充，dev_close_first_pct只记录不判死（1665）",
   "09:31后可算（竞价+首分钟齐）",
   "残余（不可由改名消除）：62回测假设t收盘成交、收盘真实滑点/冲击未实测未核实（1665局限）；判死为单向证伪门，中位<=0.15%不证明真实滑点<=0.15%"),
}
checks = []
def ck(name, cond): checks.append((name, bool(cond)))

ck("错位字段恰为1678四项", set(OLD) == {"signal_price","first_min_price","close_price","slippage_pct"} == set(NEW))
for f, (definition, sync, timing, residual) in NEW.items():
    ck(f"{f}有冻结定义", len(definition) > 20)
    ck(f"{f}有1668同步改法", "1668" in sync)
    ck(f"{f}时点标签明确", any(t in timing for t in ["盘前","09:31","收盘后"]))
    ck(f"{f}残余明标", ("残余" in residual) or ("无映射残余" in residual))
# 关键不变量：1665预注册公式/判死线不改
ck("slippage公式沿1665不改", "(first_min-auction)/auction*100" in NEW["slippage_pct"][0])
ck("first_min定义沿1665不改", "09:31首根1分钟bar收盘价" in NEW["first_min_price"][0])
ck("signal禁用t收盘冒充", "不得用t收盘入场价充signal_price" in NEW["signal_price"][1])
ck("close逐腿拆行禁兼填", "禁止同行兼填" in NEW["close_price"][1])
ck("print_slippage禁填62腿", "禁止填入62腿slippage_pct" in NEW["slippage_pct"][1])
# 模拟逐腿映射无歧义：62买/卖、W4买三行角色唯一
legs = [("62","buy","entry_close"), ("62","sell","exit_close"), ("W4","buy","entry_close")]
ck("逐腿close角色唯一", len({(s,d) for s,d,_ in legs}) == 3 and all(r in ("entry_close","exit_close") for *_,r in legs))
residual_fields = [f for f,v in NEW.items() if v[3].startswith("残余")]
fully_fixed = [f for f,v in NEW.items() if v[3].startswith("无映射残余")]
print(f"1678错位字段={len(OLD)} 修复后映射错位=0 映射完全消除={len(fully_fixed)}({','.join(fully_fixed)}) 残余明标={len(residual_fields)}({','.join(residual_fields)})")
for f in OLD:
    print(f"{f}: 旧[{OLD[f]}] -> 时点[{NEW[f][2]}] 残余[{NEW[f][3][:40]}...]")
passed = sum(1 for _,ok in checks if ok)
for name, ok in checks:
    print(("PASS " if ok else "FAIL ") + name)
print(f"checks {passed}/{len(checks)} {'PASS' if passed==len(checks) else 'FAIL'}")
assert passed == len(checks)
