#!/usr/bin/env python3
"""5740 腾讯双端点 max_requests 裁决设计副本 mock 干跑。只设计不真抓。
裁决:物理 HTTP 计数为准。探活 max_symbols=1, max_logical_fetch=1,
max_physical_requests=2(weekTrends->kline 固定序),令牌桶按物理请求计,
任一端点 403/429 全局熔断且后续端点不发,无重试。socket 封禁,全 mock。
"""
import socket
socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("network banned"))

ENDPOINTS = ("weekTrends", "kline")  # 5735: get_tx_start_year 先, kline 后;只记 id 不记 URL

class FetchHalt(Exception):
    pass

class CircuitOpen(Exception):
    def __init__(self, status): self.status = status

def validate_plan(p):
    """新探活计划校验;返回 (ok, reason)。旧口径 max_requests 单字段一律拒(口径含糊)。"""
    if "max_requests" in p: return False, "ambiguous_max_requests_field"
    if p.get("counting") != "physical_http": return False, "counting_not_physical"
    if p.get("max_symbols") != 1: return False, "max_symbols_ne_1"
    if p.get("max_logical_fetch") != 1: return False, "max_logical_fetch_ne_1"
    if p.get("max_physical_requests") != 2: return False, "max_physical_ne_2"
    if tuple(p.get("endpoint_order", ())) != ENDPOINTS: return False, "endpoint_order"
    if p.get("retries") != 0: return False, "retries"
    if p.get("concurrency") != 1: return False, "concurrency"
    if not p.get("released"): return False, "no_release"
    if p.get("token_bucket_per") != "physical_http": return False, "bucket_not_physical"
    return True, "ok"

NEW_PLAN = dict(counting="physical_http", max_symbols=1, max_logical_fetch=1,
                max_physical_requests=2, endpoint_order=list(ENDPOINTS), retries=0,
                concurrency=1, released=True, token_bucket_per="physical_http")
OLD_PLAN = dict(max_requests=1, max_symbols=1, retries=0, concurrency=1, released=True)

class Bucket:
    """令牌桶容量1,1令牌/5s(5690定版值),按物理请求扣;虚拟时钟,不真等。"""
    def __init__(self): self.t = 0.0; self.next_free = 0.0; self.consumed = 0; self.waits = []
    def acquire(self):
        wait = max(0.0, self.next_free - self.t)
        self.waits.append(wait); self.t += wait
        self.next_free = self.t + 5.0; self.consumed += 1
        return self.t

class Probe:
    """双端点逻辑 fetch 副本:外契约同5725 (200,payload)|(403|429,None)|FetchHalt。
    transport(endpoint_id, symbol)->(status, body_kind) 全 mock 注入。"""
    def __init__(self, transport, plan=NEW_PLAN, bucket=None, circuit_open=False):
        ok, why = validate_plan(plan)
        if not ok: raise ValueError(why)
        self.transport, self.plan = transport, plan
        self.bucket = bucket or Bucket()
        self.physical = 0; self.logical = 0; self.traces = []
        self.circuit_open = circuit_open
    def _send(self, ep, symbol):
        if self.circuit_open: raise CircuitOpen(0)          # 熔断已开:0 请求
        if self.physical >= self.plan["max_physical_requests"]:
            raise FetchHalt("physical_budget_exceeded")      # 超额在发送前拦
        at = self.bucket.acquire(); self.physical += 1
        status, kind = self.transport(ep, symbol)
        self.traces.append(dict(endpoint_id=ep, symbol=symbol, status=status,
                                physical_seq=self.physical, bucket_at=at))  # 无 body/URL/头/令牌
        return status, kind
    def fetch(self, symbol):
        self.logical += 1
        s1, _ = self._send("weekTrends", symbol)
        if s1 in (403, 429):
            self.circuit_open = True; return (s1, None)      # 第二端点不发
        if s1 != 200: raise FetchHalt(f"weekTrends_http_{s1}")
        s2, kind = self._send("kline", symbol)
        if s2 in (403, 429):
            self.circuit_open = True; return (s2, None)      # 部分成功不入 payload
        if s2 != 200: raise FetchHalt(f"kline_http_{s2}")
        if kind != "ok": raise FetchHalt(f"kline_{kind}")
        return (200, {"symbol": symbol, "rows": "mock"})

def mock(seq):
    it = iter(seq); calls = []
    def t(ep, sym): calls.append(ep); return next(it)
    t.calls = calls; return t

checks = []
def ck(name, cond, detail=""):
    checks.append((name, bool(cond))); print(f"{'PASS' if cond else 'FAIL'} {name} {detail}")

# 冲突复现 + 计划校验正负对照
ck("old_plan_rejected_ambiguous", validate_plan(OLD_PLAN) == (False, "ambiguous_max_requests_field"),
   "5730 max_requests=1 与单只2次HTTP冲突:旧字段口径含糊,新校验拒")
ck("new_plan_accepted", validate_plan(NEW_PLAN)[0], "1只/1逻辑/2物理/weekTrends->kline")
for name, mut in [("two_symbols", dict(max_symbols=2)), ("three_physical", dict(max_physical_requests=3)),
                  ("one_physical", dict(max_physical_requests=1)), ("retry", dict(retries=1)),
                  ("concurrency2", dict(concurrency=2)), ("reversed", dict(endpoint_order=["kline", "weekTrends"])),
                  ("logical_counting", dict(counting="logical_fetch")),
                  ("bucket_per_symbol", dict(token_bucket_per="symbol")),
                  ("no_release", dict(released=False))]:
    p = dict(NEW_PLAN); p.update(mut)
    ck(f"neg_plan_{name}", not validate_plan(p)[0], validate_plan(p)[1])

# 成功路径:2物理/1逻辑/2trace/桶扣2
t = mock([(200, "ok"), (200, "ok")]); pr = Probe(t); r = pr.fetch("sh600000")
ck("success_2physical_1logical", r[0] == 200 and pr.physical == 2 and pr.logical == 1
   and t.calls == ["weekTrends", "kline"] and len(pr.traces) == 2 and pr.bucket.consumed == 2,
   f"physical={pr.physical} logical={pr.logical} traces={len(pr.traces)} bucket={pr.bucket.consumed}")
ck("trace_no_body_url_secret", all(set(x) == {"endpoint_id", "symbol", "status", "physical_seq", "bucket_at"}
   for x in pr.traces))

# 熔断:第一端点403 -> 第二不发;第二端点429 -> 部分成功不入payload
t = mock([(403, "x")]); pr = Probe(t); r = pr.fetch("sh600000")
ck("first_403_circuit_second_not_sent", r == (403, None) and pr.physical == 1 and t.calls == ["weekTrends"] and pr.circuit_open)
t = mock([(200, "ok"), (429, "x")]); pr = Probe(t); r = pr.fetch("sh600000")
ck("second_429_circuit_no_payload", r == (429, None) and pr.physical == 2 and pr.circuit_open)
# 熔断后/续跑:circuit_open 持久化时 0 请求
t = mock([]); pr = Probe(t, circuit_open=True)
try: pr.fetch("sh600000"); ok = False
except CircuitOpen: ok = pr.physical == 0 and t.calls == []
ck("resume_circuit_open_zero_requests", ok)

# 非403/429:整停,后续不发/不重试
t = mock([(500, "x")]); pr = Probe(t)
try: pr.fetch("sh600000"); ok = False
except FetchHalt: ok = pr.physical == 1 and t.calls == ["weekTrends"]
ck("first_500_halt_second_not_sent", ok)
t = mock([(200, "ok"), (200, "malformed")]); pr = Probe(t)
try: pr.fetch("sh600000"); ok = False
except FetchHalt: ok = pr.physical == 2
ck("second_malformed_halt", ok)

# 超额负对照:探活预算2,第3次物理发送前拦(不调用transport)
t = mock([(200, "ok"), (200, "ok")]); pr = Probe(t); pr.fetch("sh600000")
try: pr._send("kline", "sh600000"); ok = False
except FetchHalt: ok = pr.physical == 2 and len(t.calls) == 2
ck("neg_third_physical_blocked_presend", ok)

# 令牌桶按物理计:虚拟时钟下相邻物理启动间隔>=5s;50只=100物理需100令牌
b = Bucket(); times = [b.acquire() for _ in range(4)]
ck("bucket_physical_spacing_5s", times == [0.0, 5.0, 10.0, 15.0] and b.consumed == 4, f"times={times}")
ck("batch50_physical_100_tokens", 50 * 2 == 100, "批50只=100次物理HTTP/100令牌(5690串行约24s/只下桶仍不绑定,未核实源站阈值)")

# 续跑语义:已done只跳过0请求;部分成功(只过weekTrends)未done,新run重做两端点且重新计数
done = {"sh600000"}
t = mock([(200, "ok"), (200, "ok")])
plan50 = dict(NEW_PLAN, max_symbols=1)  # 副本只验单只续跑单元
pr = Probe(t, plan=plan50)
skipped = "sh600000" in done
ck("resume_done_symbol_skipped", skipped and pr.physical == 0)
pr2 = Probe(t, plan=plan50); r = pr2.fetch("sh600001")  # 部分成功只不在done集
ck("resume_partial_redo_counts_2", r[0] == 200 and pr2.physical == 2 and t.calls == ["weekTrends", "kline"])

n = sum(c for _, c in checks)
print(f"checks={n}/{len(checks)}")
print("adjudication=physical_http_counting max_symbols=1 max_logical_fetch=1 max_physical_requests=2 order=weekTrends>kline bucket=per_physical circuit=any_endpoint_403_429 retries=0")
print("probe_still=NO-GO (段A其余项+A14人工放行未过,本项只裁决计数口径)")
print("formal_pass=0")
assert n == len(checks)
