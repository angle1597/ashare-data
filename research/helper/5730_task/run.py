#!/usr/bin/env python3
"""5730 腾讯适配层真抓前置清单终检 (只清单, socket封禁, 不联网不真抓不全量).

承接5725: 适配层三出口契约副本mock 41/41, 但真实transport/parser/端点全未核实.
本项只定核实路径与单只探活前置条件, 不实现transport、不写真实URL、不发请求.
关键分段 (避免鸡生蛋误判):
  段A 探活前门: transport构造/留痕/熔断/审批/选样等可离线核实项, 全过才可申请单只探活;
  段B 探活后parser门: 真实返回结构只能由那1次探活的隔离fixture核实, 全过才可申请首批50;
  段C 首批50门: parser fixture负对照+适配层契约复验+检查点/kill-switch, 另行放行.
任一段任一blocker未核实 -> 该段NO-GO; 探活成功本身不等于首批50放行.
"""
import copy, socket
socket.socket = lambda *a, **k: (_ for _ in ()).throw(AssertionError("network banned in 5730"))

checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")

# id, 段, 核实对象, 核实路径(怎么做), 通过证据, 当前状态
# 状态: design=5725副本设计已定(非真实核实) / unverified=未核实 / missing=尚不存在
ITEMS = [
 # ---- 段A transport离线核实 (探活前) ----
 ("A1","A","端点出处","查官方文档或既有已核实代码出处并记录版本/日期; 禁凭记忆拼URL、禁搜索引擎片段当出处",
  "出处引用+端点标识(endpoint_id)定版记录","unverified"),
 ("A2","A","请求构造","离线单测: symbol/日期范围参数拼装、编码、方法; 构造结果只断言形状不发送",
  "离线单测全过+参数表","missing"),
 ("A3","A","请求头最小化","只带必要头; 无cookie/令牌/账号标识; UA如实不伪装浏览器绕风控",
  "头清单审查记录","missing"),
 ("A4","A","TLS与重定向","证书校验开启不关; 3xx不自动跟随(5725 FetchHalt)",
  "transport配置断言","missing"),
 ("A5","A","超时/体积上限","timeout显式(0,60]内定值并说明理由; body流式上限1MB超限停(5725 oversize)",
  "配置定版+离线超限单测","unverified"),
 ("A6","A","恰1次请求","transport无重试循环/无并发/无预取; 计数器断言每fetch恰1次",
  "mock计数单测","design"),
 ("A7","A","三出口契约","只回(200,payload)/(403|429,None)或抛FetchHalt; 非403/429先留痕整跑停",
  "5725 mock 41/41复跑","design"),
 ("A8","A","trace sink生产形态","独立fetch_trace.jsonl append+fsync+目录fsync; 写失败不回payload",
  "临时目录落盘/失败注入单测","missing"),
 ("A9","A","kill-switch","请求前查停跑标记文件; 存在即0请求停; 探活中途无第二请求可杀",
  "标记存在/不存在双单测","missing"),
 ("A10","A","探活隔离目录","独立probe目录(非batch50检查点); 原始body隔离存放不入仓、不入trace/report",
  "目录不存在或为空的检查记录","missing"),
 ("A11","A","期望日期绑定","expected_dates为已收盘完整交易日、升序唯一, 与缺口口径对齐并记sha256",
  "日期清单+sha256","unverified"),
 ("A12","A","探活选样","恰1只: 首批50首只sh600000(5720选样首只), 非ST/未停牌/价格>=3探活日复核",
  "选样复核记录","unverified"),
 ("A13","A","探活时点","收盘后执行, 期望日期不含未收盘当日; 避开开盘/竞价时段",
  "计划时点记录","missing"),
 ("A14","A","人工放行","单只探活须另行明确放行; 本清单/5725设计均不构成放行",
  "放行记录(范围=1只1请求)","missing"),
 # ---- 段B parser核实 (只能探活后, 用隔离fixture) ----
 ("B1","B","编码/包装","探活body离线判定UTF-8/GBK/JSONP包装, 解码路径定版; 判定不了即停不猜",
  "fixture解码记录+body_sha256","unverified"),
 ("B2","B","行结构定位","定位日期行数组与字段名; 多余字段/嵌套层级记录, 不静默丢弃未知结构",
  "字段映射表","unverified"),
 ("B3","B","日期对齐","解析日期序列恰等于expected_dates(不多不少不乱序); 停牌日空值语义单列",
  "对齐断言记录","unverified"),
 ("B4","B","amount来源与单位","字段来源定版; 与本地已知日量级交叉核(价*量量级), 元/万元因子显式判定不默认",
  "交叉核记录+单位结论","unverified"),
 ("B5","B","turnover来源与单位","字段来源定版; %/小数因子显式判定; 与量级常识交叉核",
  "交叉核记录+单位结论","unverified"),
 ("B6","B","数值类型","amount/turnover有限非负数值或None; 字符串/bool/负数/NaN/全空按5725停",
  "fixture类型检查记录","unverified"),
 ("B7","B","403/429真实形态","仅当探活恰遇时记录status/Retry-After形态; 未遇则保持未核实, 不为核实而主动触发",
  "trace记录或未核实标注","unverified"),
 # ---- 段C 首批50门 (探活+parser全过后另行申请) ----
 ("C1","C","parser fixture负对照","真实fixture变异: 日期错位/缺字段/类型坏/全空/畸形/超大均FetchHalt",
  "负对照机检全过","missing"),
 ("C2","C","适配层契约复验","真实parser接5725适配层后41/41等价复验; 5715 run_merged零改动",
  "复验机检记录","missing"),
 ("C3","C","首批50选样/检查点","选样sha与5720定版一致; batch50目录干净; 探活payload不直接计入success",
  "sha复算+目录检查","unverified"),
 ("C4","C","节拍/熔断参数","串行/批50/令牌桶/冷却120s定版; 403/429全局熔断不缩短冷却",
  "参数定版记录","design"),
 ("C5","C","首批50人工放行","与探活放行分开; 全量/回填不在放行内",
  "放行记录(范围=首批50)","missing"),
]
SEG = {"A": "探活前门", "B": "探活后parser门", "C": "首批50门"}

def gate(items, verified_ids):
    """段门: 该段全部条目有核实证据才GO; design(副本设计)不算真实核实."""
    missing = [i[0] for i in items if i[0] not in verified_ids]
    return (not missing), missing

def validate_probe_plan(p):
    """单只探活计划校验: 任一违规即拒 (fail-closed)."""
    e = []
    if p.get("symbols") != ["sh600000"]: e.append("symbols_not_exactly_batch50_head")
    if p.get("max_requests") != 1: e.append("max_requests_not_1")
    if p.get("retries") != 0: e.append("retries_not_0")
    if p.get("concurrency") != 1: e.append("concurrency_not_1")
    if not p.get("approval"): e.append("no_approval")
    if not p.get("kill_switch_checked"): e.append("kill_switch_unchecked")
    if not p.get("trace_fsync"): e.append("trace_not_fsync")
    if not p.get("isolated_dir"): e.append("not_isolated_from_batch50")
    if not p.get("after_close"): e.append("not_after_close")
    if p.get("follow_redirects"): e.append("redirect_follow_on")
    if not p.get("tls_verify"): e.append("tls_verify_off")
    if p.get("secrets_in_headers"): e.append("secrets_in_headers")
    if not (0 < p.get("timeout_s", 0) <= 60): e.append("timeout_not_explicit")
    if p.get("body_cap_bytes", 0) != 1_000_000: e.append("body_cap_not_1mb")
    if p.get("on_403_429") != "stop_no_retry_no_alternate_endpoint":
        e.append("circuit_disposition_wrong")
    if p.get("on_non200") != "halt_no_retry": e.append("non200_disposition_wrong")
    if p.get("counts_as_batch_success"): e.append("probe_counts_as_batch_success")
    return e

print("== 清单现状 (当前证据) ==")
for seg in "ABC":
    sub = [i for i in ITEMS if i[1] == seg]
    by = {s: sum(1 for i in sub if i[5] == s) for s in ("design", "unverified", "missing")}
    go, miss = gate(sub, set())  # 当前无任一条目有真实核实证据
    print(f"  段{seg} {SEG[seg]}: {len(sub)}项 design={by['design']} "
          f"unverified={by['unverified']} missing={by['missing']} -> {'GO' if go else 'NO-GO'} 缺:{','.join(miss)}")
print(f"  合计 {len(ITEMS)}项; 真实核实证据 0项; formal_pass=0")

print("== 正对照: 门逻辑非写死 ==")
all_ids = {i[0] for i in ITEMS}
for seg in "ABC":
    sub = [i for i in ITEMS if i[1] == seg]
    go, _ = gate(sub, all_ids)
    check(f"段{seg}全核实->GO", go)
# 段间独立: A全过只放行申请探活, B/C仍NO-GO
a_ids = {i[0] for i in ITEMS if i[1] == "A"}
check("仅A全过->B仍NO-GO(探活成功≠parser已验)", not gate([i for i in ITEMS if i[1]=="B"], a_ids)[0])
check("A+B全过->C仍NO-GO(首批50另行放行)",
      not gate([i for i in ITEMS if i[1]=="C"], a_ids | {i[0] for i in ITEMS if i[1]=="B"})[0])
check("design状态不算核实(A6/A7/C4在册仍NO-GO)",
      not gate(ITEMS, set())[0] and sum(1 for i in ITEMS if i[5]=="design") == 3)

print("== 负对照: 任一blocker缺证据即NO-GO (逐项翻转) ==")
flip_fail = []
for i in ITEMS:
    go, miss = gate(ITEMS, all_ids - {i[0]})
    if go or miss != [i[0]]:
        flip_fail.append(i[0])
check(f"逐项去掉1项证据->{len(ITEMS)}/{len(ITEMS)}全NO-GO且恰报该项", not flip_fail, str(flip_fail))

print("== 单只探活计划校验 正/负对照 ==")
good = dict(symbols=["sh600000"], max_requests=1, retries=0, concurrency=1,
            approval=True, kill_switch_checked=True, trace_fsync=True,
            isolated_dir=True, after_close=True, follow_redirects=False,
            tls_verify=True, secrets_in_headers=False, timeout_s=10,
            body_cap_bytes=1_000_000,
            on_403_429="stop_no_retry_no_alternate_endpoint",
            on_non200="halt_no_retry", counts_as_batch_success=False)
check("合规探活计划->通过校验(仅计划形状, 非放行)", validate_probe_plan(good) == [])
neg = {
 "两只探活": {"symbols": ["sh600000", "sh600004"]},
 "换非首只": {"symbols": ["sz000001"]},
 "请求上限2": {"max_requests": 2},
 "自动重试1": {"retries": 1},
 "并发2": {"concurrency": 2},
 "无放行": {"approval": False},
 "未查kill-switch": {"kill_switch_checked": False},
 "trace无fsync": {"trace_fsync": False},
 "共用batch50目录": {"isolated_dir": False},
 "盘中探活": {"after_close": False},
 "跟随重定向": {"follow_redirects": True},
 "关TLS校验": {"tls_verify": False},
 "头带令牌": {"secrets_in_headers": True},
 "timeout未定": {"timeout_s": 0},
 "无体积上限": {"body_cap_bytes": 0},
 "403换端点重试": {"on_403_429": "retry_alternate"},
 "500跳过继续": {"on_non200": "skip"},
 "探活计入batch成功": {"counts_as_batch_success": True},
}
for name, patch in neg.items():
    p = copy.deepcopy(good); p.update(patch)
    check(f"负对照[{name}]->拒绝", len(validate_probe_plan(p)) >= 1,
          ",".join(validate_probe_plan(p)))

print("== 探活结果处置定版 (计划层) ==")
disp = {
 "200且parser段B全过": "隔离fixture定版parser -> 申请段C, 不自动开首批50",
 "200但parser任一不过": "停; 人工对齐映射改版后复验fixture, 不再发请求补探",
 "403/429": "停; 不重试/不换端点/不换头, 冷却与复核后另行决定",
 "其余非200/超时/断连/空/畸形/超大": "FetchHalt整停(5725), 人工复核",
}
for k, v in disp.items():
    print(f"  {k}: {v}")
check("处置表4类齐全且无自动重试/扩围", len(disp) == 4 and
      all("自动开" not in v or "不自动开" in v for v in disp.values()))

npass = sum(1 for _, ok in checks if ok)
print(f"\n{npass}/{len(checks)} PASS formal_pass=0 verdict=NO-GO(探活前门A段未过, 不真抓)")
assert npass == len(checks), "FAIL present"
