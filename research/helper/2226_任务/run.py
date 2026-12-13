# 2226 2221采集人全缺首日必缺判（只判据不下单）
# 2221:F1-F5采集人全待指派,F3-F5无已核实命令,时刻全未定
slots={f"F{i}":dict(collector=False,command=(i<=2),time=False) for i in range(1,6)}
# F1/F2仅sha复拉部分有命令,diff/验收记录部分无 -> 全可执行=False
def executable(s): return s["collector"] and s["command_full"] and s["time"]
for i in range(1,6): slots[f"F{i}"]["command_full"]=False
checks=[]
def ck(n,c): checks.append(bool(c)); print(f"CHECK {n} {'PASS' if c else 'FAIL'}")
for k,v in slots.items(): print(f"SLOT {k} collector={v['collector']} command_partial={v['command']} command_full={v['command_full']} time={v['time']} executable={executable(v)}")
ready=all(executable(v) for v in slots.values())
print("CURRENT ready_by_0900_on_current_state=",ready,"verdict=ANNOUNCE_PREFINALIZED_FAIL_CLOSED")
ck("none_executable", not any(executable(v) for v in slots.values()))
ck("collectors_all_unassigned", not any(v["collector"] for v in slots.values()))
ck("F3_F5_no_command", not any(slots[f"F{i}"]["command"] for i in (3,4,5)))
ck("times_all_unset", not any(v["time"] for v in slots.values()))
# 假设指派齐备也只到可采集,不等于证据齐/采纳
hyp={k:dict(collector=True,command=True,command_full=True,time=True) for k in slots}
ck("hypothetical_ready_is_collect_only", all(executable(v) for v in hyp.values()))
p=sum(checks); print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p} trials=0 正式过线=0")
assert p==len(checks)
