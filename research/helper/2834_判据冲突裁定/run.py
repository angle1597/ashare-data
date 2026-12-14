#!/usr/bin/env python3
"""2834 双轨判据冲突裁定：只裁定程序，不改任何阈值数值。
轨：COLD62=2821-v1（只里程碑10/20/30/40/50查，禁逐笔偷看）
    W4_MID=2743-v1.1（每笔结算后连续查早退役，里程碑10/20/30/50判读）
    W4_ALL=2743-v1.1对照（不触发早退役，verdict只作对照记录）
台账字段/verdict集沿2826。合成夹具仅验裁定逻辑，非纸面记录、非收益。
"""
PRIORITY = {"RETIRE": 3, "EXTEND": 2, "RETAIN": 1, "CONTINUE": 0}  # 写死
TERMINAL = {"RETIRE", "RETAIN"}          # 吸收态：判读点后队列关闭
VERSION = {"COLD62": "2821-v1", "W4_MID": "2743-v1.1", "W4_ALL": "2743-v1.1对照"}
COLD_MS = {10, 20, 30, 40, 50}
W4_MS = {10, 20, 30, 50}
NON_COUNTING = {"BLOCKED", "PENDING", "UNRESOLVED"}  # 不计笔、不触发、不重置窗口

def resolve(candidates):
    """同(track,k,version)多候选verdict -> 按优先级取唯一；空->None。"""
    c = [x for x in candidates if x in PRIORITY]
    return max(c, key=lambda x: PRIORITY[x]) if c else None

def cold_candidates(k, nav):
    """2821-v1阈值原样。非里程碑返回None=NO_CHECK（偷看拦截）。"""
    if k not in COLD_MS:
        return None
    if k == 10: return ["RETIRE"] if nav <= 0.70 else ["CONTINUE"]
    if k == 20: return ["RETIRE"] if nav <= 0.65 else ["CONTINUE"]
    if k == 30:
        if nav <= 0.70: return ["RETIRE"]
        if nav >= 1.30: return ["RETAIN"]
        return ["EXTEND"]
    if k == 40: return ["RETIRE"] if nav <= 0.60 else ["CONTINUE"]  # 仅延长段可达
    if k == 50: return ["RETAIN"] if nav >= 1.35 else ["RETIRE"]   # 无二次延长

def w4_early_retire(k, nav, recent15):
    """2743-v1.1连续查原样：k>=10累计<=0.80 或 k>=15近15笔<=0.85（未舍入、等号触发）。"""
    return (k >= 10 and nav <= 0.80) or (k >= 15 and recent15 is not None and recent15 <= 0.85)

def w4_candidates(k, nav, recent15, net_mean, win, max_dd, nav10):
    """返回候选列表；非里程碑且未触发早退役返回[]（只报二值状态、无verdict行）。
    早退役候选与里程碑候选并列生成，冲突由resolve()按优先级裁定（2773第3条）。"""
    cand = []
    if w4_early_retire(k, nav, recent15):
        cand.append("RETIRE")
    if k == 30:
        if nav <= 0.90 or net_mean <= -0.005 or (nav <= 1.00 and win < 0.45):
            cand.append("RETIRE")
        elif nav >= 1.10 and net_mean > 0.003 and win >= 0.50 and max_dd > -0.35 and nav10 > 1.00:
            cand.append("RETAIN")
        else:
            cand.append("EXTEND")
    elif k == 50:
        if nav >= 1.20 and net_mean > 0.003 and win >= 0.50 and max_dd > -0.35 and nav10 > 1.05:
            cand.append("RETAIN")
        else:
            cand.append("RETIRE")  # 未达维持线即退役，无二次延长
    elif k in (10, 20):
        cand.append("CONTINUE")
    return cand

class Track:
    """单轨顺序裁定：事件按台账原始正式行序逐笔喂入（同日亦然）。"""
    def __init__(self, name):
        self.name, self.k, self.closed, self.verdicts = name, 0, False, {}  # k->唯一verdict
    def feed(self, row):
        """row: dict(kind=SETTLED/BLOCKED/..., nav, recent15, net_mean, win, max_dd, nav10, version)
        返回 (status, verdict_or_None)。"""
        if row.get("version", VERSION[self.name]) != VERSION[self.name]:
            return ("LEDGER_ERROR_VERSION", None)      # 串版fail-closed，不出verdict、不计笔
        if row["kind"] in NON_COUNTING:
            return (row["kind"], None)                  # 不计笔、不触发、不重置近15窗口
        if self.closed:
            return ("POST_CLOSE_EXCLUDED", None)        # 终局后行不计笔、不能复活
        self.k += 1
        if self.name == "COLD62":
            cand = cold_candidates(self.k, row["nav"])
            if cand is None:
                return ("NO_CHECK_NON_MILESTONE", None) # 里程碑间跌穿也不查（2821禁偷看）
        elif self.name == "W4_MID":
            cand = w4_candidates(self.k, row["nav"], row.get("recent15"),
                                 row.get("net_mean", 0), row.get("win", 0),
                                 row.get("max_dd", 0), row.get("nav10", 0))
            if not cand:
                return ("NOT_TRIGGERED", None)          # 里程碑外只报二值状态（2773第6条）
        else:  # W4_ALL 对照：不查早退役，里程碑只记CONTINUE类对照状态，永不覆盖主判轨
            cand = ["CONTINUE"] if self.k in W4_MS else []
            if not cand:
                return ("CONTROL_RECORD", None)
        v = resolve(cand)
        assert self.k not in self.verdicts, "verdict唯一性被破坏"
        self.verdicts[self.k] = v
        if v in TERMINAL:
            self.closed = True                          # RETIRE/RETAIN吸收，后续行排除
        return ("EARLY_RETIRE_TRIGGERED" if v == "RETIRE" and self.name == "W4_MID"
                and self.k not in W4_MS else "VERDICT", v)

def adjudicate_day(day_rows):
    """同日双轨：写账顺序固定COLD62->W4_MID->W4_ALL（仅定序），verdict互不影响。
    day_rows: {track: [row,...]}，各轨内部按台账原始行序。返回{track:[(status,verdict)]}。
    两轨独立：不合并NAV、不转移笔数、一轨RETIRE不关另一轨、一轨RETAIN不救另一轨。"""
    out = {}
    for name in ("COLD62", "W4_MID", "W4_ALL"):
        t = adjudicate_day.tracks.setdefault(name, Track(name))
        out[name] = [t.feed(r) for r in day_rows.get(name, [])]
    return out
adjudicate_day.tracks = {}

def S(nav, **kw):  # 合成结算行夹具
    d = {"kind": "SETTLED", "nav": nav}; d.update(kw); return d
def feed_n(track, n, nav, **kw):
    r = None
    for _ in range(n):
        r = track.feed(S(nav, **kw))
    return r

def main():
    checks = []
    def ck(name, got, want):
        checks.append((name, got, want, got == want))

    # A 优先级与唯一性（候选冲突矩阵）
    ck("A1 RETIRE>RETAIN", resolve(["RETAIN", "RETIRE"]), "RETIRE")
    ck("A2 RETIRE>EXTEND", resolve(["EXTEND", "RETIRE"]), "RETIRE")
    ck("A3 EXTEND>RETAIN", resolve(["RETAIN", "EXTEND"]), "EXTEND")
    ck("A4 RETAIN>CONTINUE", resolve(["CONTINUE", "RETAIN"]), "RETAIN")
    ck("A5 EXTEND>CONTINUE", resolve(["CONTINUE", "EXTEND"]), "EXTEND")
    ck("A6 四候选唯一", resolve(["CONTINUE", "RETAIN", "EXTEND", "RETIRE"]), "RETIRE")
    ck("A7 空候选无verdict", resolve([]), None)
    ck("A8 BLOCKED非轨verdict", resolve(["BLOCKED"]), None)

    # B 冷门里程碑查（2821原线）
    t = Track("COLD62"); ck("B1 冷门@9跌穿不查", feed_n(t, 9, 0.50), ("NO_CHECK_NON_MILESTONE", None))
    ck("B2 冷门@10=0.70等号退役", t.feed(S(0.70)), ("VERDICT", "RETIRE"))
    ck("B3 退役后行排除不复活", t.feed(S(2.00)), ("POST_CLOSE_EXCLUDED", None))
    t = Track("COLD62"); feed_n(t, 29, 1.00)
    ck("B4 冷门@30中间延长", t.feed(S(1.00)), ("VERDICT", "EXTEND"))
    ck("B5 冷门@40延长段0.60退役", feed_n(t, 10, 0.60), ("VERDICT", "RETIRE"))
    t = Track("COLD62"); feed_n(t, 29, 1.30)
    ck("B6 冷门@30=1.30维持", t.feed(S(1.30)), ("VERDICT", "RETAIN"))
    ck("B7 维持吸收后行排除", t.feed(S(0.50)), ("POST_CLOSE_EXCLUDED", None))
    t = Track("COLD62"); feed_n(t, 30, 1.00); feed_n(t, 19, 1.34)
    ck("B8 冷门@50<1.35退役无二延", t.feed(S(1.34)), ("VERDICT", "RETIRE"))

    # C W4连续查（2743-v1.1原线）
    t = Track("W4_MID"); feed_n(t, 9, 0.50, recent15=0.50)
    ck("C1 W4 k<10不查", (t.k, t.closed), (9, False))
    ck("C2 W4@10累计0.80等号退役", t.feed(S(0.80, recent15=0.80)), ("VERDICT", "RETIRE"))
    t = Track("W4_MID"); feed_n(t, 14, 1.00, recent15=0.90)
    ck("C3 W4@15近15=0.85里程碑外退役", t.feed(S(1.00, recent15=0.85)),
       ("EARLY_RETIRE_TRIGGERED", "RETIRE"))
    t = Track("W4_MID")
    feed_n(t, 29, 1.15, recent15=0.90, net_mean=0.01, win=0.6, max_dd=-0.1, nav10=1.05)
    ck("C4 W4@30维持线全过但近15触发->RETIRE优先",
       t.feed(S(1.15, recent15=0.85, net_mean=0.01, win=0.6, max_dd=-0.1, nav10=1.05)),
       ("VERDICT", "RETIRE"))
    t = Track("W4_MID")
    feed_n(t, 29, 1.15, recent15=0.90, net_mean=0.01, win=0.6, max_dd=-0.1, nav10=1.05)
    ck("C5 W4@30维持", t.feed(S(1.15, recent15=0.90, net_mean=0.01, win=0.6,
                                  max_dd=-0.1, nav10=1.05)), ("VERDICT", "RETAIN"))
    t = Track("W4_MID")
    feed_n(t, 29, 1.05, recent15=0.90, net_mean=0.001, win=0.5, max_dd=-0.1, nav10=1.0)
    ck("C6 W4@30中间延长", t.feed(S(1.05, recent15=0.90, net_mean=0.001, win=0.5,
                                    max_dd=-0.1, nav10=1.0)), ("VERDICT", "EXTEND"))
    ck("C7 W4延长段@31连续查仍退役", t.feed(S(1.05, recent15=0.84)),
       ("EARLY_RETIRE_TRIGGERED", "RETIRE"))

    # D BLOCKED不计笔/不触发/不重置；串版fail-closed
    t = Track("W4_MID"); feed_n(t, 9, 1.00, recent15=0.90)
    ck("D1 BLOCKED不计笔", (t.feed({"kind": "BLOCKED", "nav": 0.10}), t.k),
       (("BLOCKED", None), 9))
    ck("D2 PENDING不计笔", (t.feed({"kind": "PENDING", "nav": 0.10}), t.k),
       (("PENDING", None), 9))
    ck("D3 UNRESOLVED不计笔", (t.feed({"kind": "UNRESOLVED", "nav": 0.10}), t.k),
       (("UNRESOLVED", None), 9))
    ck("D4 串版不出verdict不计笔",
       (t.feed(S(0.10, version="2821-v1")), t.k), (("LEDGER_ERROR_VERSION", None), 9))
    ck("D5 BLOCKED后第10笔照常判", t.feed(S(1.00, recent15=0.90)), ("VERDICT", "CONTINUE"))

    # E 同日双轨独立：冷门退役不关W4，W4维持不救冷门（顺序只定写账）
    adjudicate_day.tracks = {}
    cold = Track("COLD62"); feed_n(cold, 9, 1.00)
    w4 = Track("W4_MID")
    feed_n(w4, 29, 1.15, recent15=0.90, net_mean=0.01, win=0.6, max_dd=-0.1, nav10=1.05)
    adjudicate_day.tracks = {"COLD62": cold, "W4_MID": w4}
    out = adjudicate_day({"COLD62": [S(0.70)],
                          "W4_MID": [S(1.15, recent15=0.90, net_mean=0.01, win=0.6,
                                       max_dd=-0.1, nav10=1.05)]})
    ck("E1 同日冷门RETIRE且W4独立RETAIN",
       (out["COLD62"], out["W4_MID"]), ([("VERDICT", "RETIRE")], [("VERDICT", "RETAIN")]))
    ck("E2 各轨笔数不转移", (cold.k, w4.k), (10, 30))
    # 反向：W4退役、冷门继续
    cold2 = Track("COLD62"); feed_n(cold2, 9, 1.00)
    w42 = Track("W4_MID"); feed_n(w42, 14, 1.00, recent15=0.90)
    adjudicate_day.tracks = {"COLD62": cold2, "W4_MID": w42}
    out = adjudicate_day({"W4_MID": [S(1.00, recent15=0.80)], "COLD62": [S(1.00)]})
    ck("E3 同日W4退役冷门CONTINUE不受影响",
       (out["COLD62"], out["W4_MID"]), ([("VERDICT", "CONTINUE")],
                                       [("EARLY_RETIRE_TRIGGERED", "RETIRE")]))
    # W4_ALL对照不救主判
    a = Track("W4_ALL"); feed_n(a, 29, 0.50, recent15=0.50)
    ck("E4 W4_ALL不触发早退役只对照", a.feed(S(0.50, recent15=0.50)), ("VERDICT", "CONTINUE"))

    # F 同轨同日多结算顺序：先到先判，终局后同日后续行排除（单槽下本不应发生，防数据异常）
    t = Track("W4_MID"); feed_n(t, 14, 1.00, recent15=0.90)
    r1 = t.feed(S(1.00, recent15=0.85)); r2 = t.feed(S(1.50, recent15=1.50))
    ck("F1 同日先触发退役后行排除", (r1, r2, t.k),
       (("EARLY_RETIRE_TRIGGERED", "RETIRE"), ("POST_CLOSE_EXCLUDED", None), 15))
    # verdict唯一性：每轨每k至多一条
    ck("F2 verdict每k唯一", t.verdicts, {10: "CONTINUE", 15: "RETIRE"})

    print("2834 双轨判据冲突裁定自检（合成夹具，非纸面记录）")
    print("priority=RETIRE>EXTEND>RETAIN>CONTINUE terminal=RETIRE/RETAIN")
    print("tracks=COLD62:2821-v1里程碑查 W4_MID:2743-v1.1连续查 W4_ALL:对照不触发")
    for name, got, want, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'} {name} got={got} want={want}")
    n_ok = sum(ok for *_, ok in checks)
    print(f"checks={n_ok}/{len(checks)} formal_pass=0 paper=COLD62 0笔/W4 0/30 thresholds_changed=0")
    assert n_ok == len(checks)

if __name__ == "__main__":
    main()
