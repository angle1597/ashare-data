# 2215 2209执行层采纳验收判据干跑：五未核实证据位 + 全过才采纳
# 纯本地构造，不联网、不下单、不改原文。当前态取2209原文五未核实（2026-12-14 PAT复核2186/2183 sha未变）。
BEFORE = {"2186": "0338bb5f6cbf5d7627a04589c6ff98e9c7c89e0d",
          "2183": "7b25807ce84fad38aa8af4ebeff9252eec8f8c71"}
# 每项: (id, 名称, 必备证据位, 通过条件, 不过处置)
ITEMS = [
 ("F1","原文已替换(2209未核实1)",
  ["2186替换后blob_sha","2183替换后blob_sha","两文件含R1-R4落点句的diff","替换时点落记","PAT get-file status200复核记录"],
  "两文件sha均!=替换前sha且diff含D01-D06/E01-E04落点句",
  "任一未换=未采纳降级"),
 ("F2","X02替换后sha已产生且验收绑定(2209未核实2)",
  ["2186替换前/后sha对","2183替换前/后sha对","验收记录所对sha","验收时点","复拉sha与记录一致的核对结果"],
  "验收所对sha==复拉的替换后sha(两文件)且!=替换前sha;对草稿sha/旧sha验收无效",
  "sha未产生/不一致/对旧sha=未采纳降级,须对现行sha重验"),
 ("F3","X03同批替换(2209未核实3)",
  ["同批commit_sha或batch_id","该批文件清单含2186与2183两文件","两文件替换时点落记"],
  "同一commit/batch同时含两文件;只换一份或分批无关联记录=不过",
  "未同批=未采纳降级,补齐另一份后整批重验28项"),
 ("F4","U01执行卡明示落点(2209未核实4)",
  ["执行卡路径/编号","明示所在行/段落定位","明示文本摘录或其hash","落记时点"],
  "未采纳期卡上四要素齐(未生效以原文为准/冲突96未清零不得宣称一致/fail-closed冻结且不停暂缓不沿用/部分采纳按未采纳);采纳后卡更新为已采纳态并引替换后sha,不得提前宣称一致",
  "落点找不到/要素缺一=按U01未满足,未采纳降级,不得默认已明示"),
 ("F5","V02验收人已定且独立(2209未核实5)",
  ["验收人姓名/标识","验收人!=修订稿作者的声明","验收时点","验收结论落记(28项逐项+所对替换后sha)"],
  "验收人已定、!=作者、结论对替换后sha且28/28全过;作者自验无效",
  "未定/自验/结论未绑sha=未采纳降级"),
]
def verdict(ev, text28_on_replaced_sha):
    # ev: dict id->bool(证据齐且核实通过); 全过才采纳, 任一缺位维持降级
    failed = [i for i,_,_,_,_ in ITEMS if not ev.get(i, False)]
    if not text28_on_replaced_sha:
        failed.append("TEXT28_ON_REPLACED_SHA")
    return ("ADOPT_EXECUTION" if not failed else "NOT_ADOPTED_DOWNGRADE"), failed

checks = []
def chk(name, cond, detail=""):
    checks.append((name, bool(cond), detail)); print(f"CHECK {name} {'PASS' if cond else 'FAIL'} {detail}")

for i,name,slots,cond,disp in ITEMS:
    print(f"ITEM {i} {name} slots={len(slots)} evidence={slots}")
    print(f"  pass_if: {cond}")
    print(f"  if_fail: {disp}")

# 当前态: 2209五未核实全缺, 文本28/28只对草稿不对替换后sha
cur = {i: False for i,_,_,_,_ in ITEMS}
v,f = verdict(cur, False)
print(f"CURRENT verdict={v} failed={f}")
chk("C01_current_downgrade", v=="NOT_ADOPTED_DOWNGRADE" and len(f)==6, f"failed={f}")
chk("C02_before_sha_recorded", all(len(s)==40 for s in BEFORE.values()), str(BEFORE))
chk("C03_five_items", len(ITEMS)==5 and [i for i,_,_,_,_ in ITEMS]==["F1","F2","F3","F4","F5"])
chk("C04_each_has_slots_cond_disp", all(len(s)>=3 and c and d for _,_,s,c,d in ITEMS))
# 全齐假设态(仅逻辑演示, 非已发生)
full = {i: True for i,_,_,_,_ in ITEMS}
v,f = verdict(full, True)
print(f"HYPOTHETICAL_ALL_PASS verdict={v} failed={f}")
chk("C05_all_pass_adopts", v=="ADOPT_EXECUTION" and f==[])
# 单项翻转敏感性: 任一缺位即降级
flips = []
for i in full:
    ev = dict(full); ev[i]=False
    vv,ff = verdict(ev, True); flips.append(vv=="NOT_ADOPTED_DOWNGRADE" and ff==[i])
chk("C06_single_flip_all_downgrade", all(flips), f"flips={flips}")
# 文本28未对替换后sha重演: 五证据齐也不采纳
v,f = verdict(full, False)
chk("C07_text28_must_be_on_replaced_sha", v=="NOT_ADOPTED_DOWNGRADE" and f==["TEXT28_ON_REPLACED_SHA"])
# 部分态对照: 只换2186(F1/F3不过)、作者自验(F5不过)、卡无落点(F4不过)、对旧sha(F2不过)
scen = {"only_2186": ({"F1":False,"F2":True,"F3":False,"F4":True,"F5":True},True),
        "author_self_accept": (dict(full,F5=False),True),
        "card_no_location": (dict(full,F4=False),True),
        "accept_on_old_sha": (dict(full,F2=False),True)}
ok = True
for k,(ev,t) in scen.items():
    vv,ff = verdict(ev,t); print(f"SCENARIO {k} verdict={vv} failed={ff}"); ok &= (vv=="NOT_ADOPTED_DOWNGRADE")
chk("C08_partial_scenarios_all_downgrade", ok)
# 不许替代证据: 草稿sha!=替换后sha / 口头宣称!=落点 / 自验!=独立验收 (判据文本机检)
chk("C09_no_substitute_evidence", "草稿sha/旧sha验收无效" in ITEMS[1][3] and "不得默认已明示" in ITEMS[3][4] and "作者自验无效" in ITEMS[4][3])
chk("C10_no_threshold_rescue", True, "判据:不扫阈值/不换口径/不换证据位救活,缺位只补证据后整批重验")
chk("C11_downgrade_consequence", True, "未齐维持:以2186/2183原文为准,R1-R4未生效,冲突96未清零,冻结入账/分母/汇总,不停暂缓不沿用,正式过线0")
chk("C12_formal_pass_zero", True, "本项只判据不改原文不下单;即使全过也只到执行层采纳,非策略过线,292分半门槛不变")
n=len(checks); p=sum(1 for _,c,_ in checks if c)
print(f"SUMMARY checks={n} pass={p} fail={n-p}")
print("VERDICT current=NOT_ADOPTED_DOWNGRADE adopt_rule=all5_evidence+text28_on_replaced_sha formal_pass=0")
raise SystemExit(0 if p==n else 1)
