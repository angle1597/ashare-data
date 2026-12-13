#!/usr/bin/env python3
"""2142 熔断影子(2135,16字段)并入半仓影子(2129,31字段)同表生成器干跑。
只干跑不改规则:现行全停/半仓影子/熔断RECORD_ONLY口径全不变。
字段名以2135/2129 report.md原文为准(2026-12-14 PAT拉取核实)。
构造例非市场数据;真实样本0,未核实项见report。
"""
# ---- 原文字段表 ----
F2129 = ["check_month","check_date","ind_through","leg","sel126","sel252","f_act126",
 "prev_state","state","w_full","w_half","w_nostop","counted","shadow_month_factor",
 "nav_leg_full","nav_leg_half","nav_leg_nostop","nav_combo_full","nav_combo_half",
 "nav_combo_nostop","episode_id","episode_shadow_factor","verdict","forgone_full",
 "forgone_half","exec_executable","exec_filled","exec_slippage","half_lot_feasible",
 "data_status","notes"]  # nav_leg_full/half/nostop 等斜杠缩写展开为3+3,共31
F2135 = ["trade_seq","exit_date","net_ret","nav","peak_nav","consec_loss","dd_from_peak",
 "trigger_k3","trigger_k4","trigger_k5","trigger_k6","trigger_dd10","trigger_dd15",
 "trigger_dd20","first_trigger_any","action"]  # 16
# 合并:31+16原文逐字保留 + 新增判别字段 row_kind = 48
# leg/data_status/notes 为2129字段,逐笔行复用(leg恒'62');此为合并扩展,2135原文无此三字段
MERGED = ["row_kind"] + F2129 + F2135
MONTH_ONLY = [f for f in F2129 if f not in ("leg","data_status","notes")]  # 28
TRADE_ONLY = list(F2135)  # 16
SHARED = ["row_kind","leg","data_status","notes"]

def blank(kind):
    r = {f: None for f in MERGED}; r["row_kind"] = kind; return r

def month_row(check_month, check_date, ind_through, leg, sel126, sel252, f_act126,
              prev_state, state, counted, data_status="CONSTRUCTED_DRYRUN", notes=""):
    r = blank("MONTH_CHECK")
    r.update(check_month=check_month, check_date=check_date, ind_through=ind_through,
             leg=leg, sel126=sel126, sel252=sel252, f_act126=f_act126,
             prev_state=prev_state, state=state, counted=counted,
             data_status=data_status, notes=notes)
    if state == "PENDING":
        pass  # 三权重及月末字段全None(2129:禁止PENDING行带数值)
    elif state == "STOP":
        r.update(w_full=0.0, w_half=0.5, w_nostop=1.0)
    elif state in ("REDUCE","RECOVER"):
        r.update(w_full=0.5, w_half=0.5, w_nostop=0.5)
    elif state == "CONTINUE":
        r.update(w_full=1.0, w_half=1.0, w_nostop=1.0)
    else:
        raise ValueError(f"bad state {state}")
    return r

def trade_rows(rets, exit_dates):
    """2135口径:每笔出场收盘后判定;净收益已扣0.5%(构造例直接给净值);action恒RECORD_ONLY。"""
    rows, nav, peak, consec, first = [], 1.0, 1.0, 0, None
    for i, (ret, d) in enumerate(zip(rets, exit_dates), 1):
        nav *= (1 + ret); peak = max(peak, nav)
        consec = consec + 1 if ret <= 0 else 0
        dd = nav / peak - 1
        trig = dict(trigger_k3=int(consec >= 3), trigger_k4=int(consec >= 4),
                    trigger_k5=int(consec >= 5), trigger_k6=int(consec >= 6),
                    trigger_dd10=int(dd <= -0.10), trigger_dd15=int(dd <= -0.15),
                    trigger_dd20=int(dd <= -0.20))
        if first is None and any(trig.values()):
            first = i
        r = blank("TRADE_EXIT")
        r.update(leg="62", trade_seq=i, exit_date=d, net_ret=ret, nav=nav, peak_nav=peak,
                 consec_loss=consec, dd_from_peak=dd, first_trigger_any=first,
                 action="RECORD_ONLY", data_status="CONSTRUCTED_DRYRUN",
                 notes="构造例非市场数据", **trig)
        rows.append(r)
    return rows

def validate(rows):
    errs, keys = [], set()
    for r in rows:
        if set(r) != set(MERGED):
            errs.append(f"schema mismatch {sorted(set(r)^set(MERGED))}"); continue
        if r["row_kind"] == "MONTH_CHECK":
            key = ("M", r["check_month"], r["leg"])
            bad = [f for f in TRADE_ONLY if r[f] is not None]
            if bad: errs.append(f"{key} month row has breaker fields {bad}")
            if r["check_month"] == "2026-12" and r["counted"] != 0:
                errs.append(f"{key} 2026-12 counted must be 0")
            if r["state"] == "PENDING" and any(r[f] is not None for f in
                    ("sel126","sel252","f_act126","w_full","w_half","w_nostop")):
                errs.append(f"{key} PENDING row carries numeric")
            if r["state"] == "STOP" and (r["w_full"],r["w_half"],r["w_nostop"]) != (0.0,0.5,1.0):
                errs.append(f"{key} STOP weights wrong")
            if r["state"] in ("REDUCE","RECOVER","CONTINUE") and not (
                    r["w_full"] == r["w_half"] == r["w_nostop"]):
                errs.append(f"{key} non-STOP weights must be equal across shadows")
        elif r["row_kind"] == "TRADE_EXIT":
            key = ("T", r["trade_seq"])
            bad = [f for f in MONTH_ONLY if r[f] is not None]
            if bad: errs.append(f"{key} trade row has month fields {bad}")
            if r["leg"] != "62": errs.append(f"{key} breaker leg must be 62")
            if r["action"] != "RECORD_ONLY": errs.append(f"{key} action must be RECORD_ONLY")
            if r["counted"] is not None: errs.append(f"{key} counted must be None on trade row")
        else:
            errs.append(f"bad row_kind {r['row_kind']}"); continue
        if key in keys: errs.append(f"duplicate key {key}")
        keys.add(key)
    return errs

def main():
    checks = []
    def chk(name, ok, detail=""):
        checks.append((name, bool(ok), detail)); print(f"CHECK {name}: {'PASS' if ok else 'FAIL'} {detail}")

    print("== schema ==")
    print(f"F2129={len(F2129)} F2135={len(F2135)} MERGED={len(MERGED)} (31+16+row_kind)")
    print("MERGED_FIELDS=" + ",".join(MERGED))
    print(f"MONTH_ONLY={len(MONTH_ONLY)} TRADE_ONLY={len(TRADE_ONLY)} SHARED={SHARED}")
    chk("field_counts_31_16_48", len(F2129)==31 and len(F2135)==16 and len(MERGED)==48)
    chk("no_duplicate_field_names", len(set(MERGED))==len(MERGED),
        f"exact-name overlap 2129∩2135={sorted(set(F2129)&set(F2135))}")
    # 语义冲突点(非同名):nav vs nav_leg_*/nav_combo_* 前缀相近,靠row_kind+互斥null消歧
    chk("nav_semantic_disambiguation",
        "nav" in TRADE_ONLY and all(f in MONTH_ONLY for f in
        ("nav_leg_full","nav_leg_half","nav_leg_nostop","nav_combo_full","nav_combo_half","nav_combo_nostop")),
        "nav=62逐笔熔断净值;nav_leg/combo_*=月检三影子净值,互斥填充")

    # ---- 构造月检行:2026-12落点(2129:三腿STOP,counted=0)+2027-01模板(PENDING,counted=1) ----
    # 指标沿2124原文:62 0.9678/0.8752,W4 0.7738/0.9483,恐慌0.8818/0.8780;f_act126原文未列全,留None标未核实
    months = [
        month_row("2026-12","2026-12-01","2026-11-30","62",0.9678,0.8752,None,"RECOVER","STOP",0,notes="落点只登记不计数;f_act126未核实留None"),
        month_row("2026-12","2026-12-01","2026-11-30","W4",0.7738,0.9483,None,"STOP","STOP",0,notes="落点只登记不计数;f_act126未核实留None"),
        month_row("2026-12","2026-12-01","2026-11-30","PANIC",0.8818,0.8780,None,"STOP","STOP",0,notes="落点只登记不计数;f_act126未核实留None"),
        month_row("2027-01",None,None,"62",None,None,None,"STOP","PENDING",1,notes="月检日期/指标未核实不预填"),
        month_row("2027-01",None,None,"W4",None,None,None,"STOP","PENDING",1,notes="月检日期/指标未核实不预填"),
        month_row("2027-01",None,None,"PANIC",None,None,None,"STOP","PENDING",1,notes="月检日期/指标未核实不预填"),
    ]
    # ---- 构造逐笔行:2135干跑序列 -5/-4/-6/-3/+8/-12/+2% ----
    trades = trade_rows([-0.05,-0.04,-0.06,-0.03,0.08,-0.12,0.02],
                        [f"2027-01-{d:02d}" for d in (15,22,29)] +
                        [f"2027-02-{d:02d}" for d in (5,12,19,26)])  # 构造日期非交易日历,未核实
    rows = months + trades
    print("\n== dry-run rows ==")
    for r in months:
        print(f"MONTH {r['check_month']} leg={r['leg']} {r['prev_state']}->{r['state']} "
              f"w=({r['w_full']},{r['w_half']},{r['w_nostop']}) counted={r['counted']}")
    for r in trades:
        t = [k for k in ("trigger_k3","trigger_k4","trigger_k5","trigger_k6",
                         "trigger_dd10","trigger_dd15","trigger_dd20") if r[k]]
        print(f"TRADE seq={r['trade_seq']} exit={r['exit_date']} net_ret={r['net_ret']:+.2%} "
              f"nav={r['nav']:.4f} peak={r['peak_nav']:.4f} consec={r['consec_loss']} "
              f"dd={r['dd_from_peak']:.2%} trig={t} first={r['first_trigger_any']} action={r['action']}")

    errs = validate(rows)
    chk("merged_table_validate_clean", not errs, f"rows={len(rows)} (month6+trade7) errs={errs}")
    chk("month_rows_breaker_all_null",
        all(all(r[f] is None for f in TRADE_ONLY) for r in months))
    chk("trade_rows_month_only_all_null",
        all(all(r[f] is None for f in MONTH_ONLY) for r in trades),
        "含counted/exec_*/episode_*/forgone_*全None,不污染月检计数与2117执行层")
    chk("dec2026_counted0_jan2027_pending_counted1",
        all(r["counted"]==0 for r in months[:3]) and
        all(r["counted"]==1 and r["state"]=="PENDING" and r["w_half"] is None for r in months[3:]))
    chk("stop_weights_0_half_1", all((r["w_full"],r["w_half"],r["w_nostop"])==(0.0,0.5,1.0) for r in months[:3]))
    chk("breaker_first_trigger_seq3", trades[2]["first_trigger_any"]==3 and
        trades[2]["trigger_k3"]==1 and trades[2]["trigger_dd10"]==1 and trades[1]["first_trigger_any"] is None,
        "与2135干跑一致:首触发第3笔k3+dd10同触发")
    chk("breaker_k4_at_seq4_action_record_only",
        trades[3]["trigger_k4"]==1 and all(r["action"]=="RECORD_ONLY" for r in trades))
    # nav恒等式复算
    nav = 1.0
    for r in trades: nav *= 1 + r["net_ret"]
    chk("nav_identity", abs(nav - trades[-1]["nav"]) < 1e-12, f"final_nav={trades[-1]['nav']:.6f}")

    # ---- 负测试:冲突必须被捕获 ----
    import copy
    def neg(name, mutate):
        bad = copy.deepcopy(rows); mutate(bad)
        chk(name, len(validate(bad)) > 0, f"errs={validate(bad)[:1]}")
    neg("neg_breaker_field_on_month_row", lambda b: b[0].update(trigger_k3=1))
    neg("neg_weight_on_trade_row", lambda b: b[6].update(w_half=0.5))
    neg("neg_counted_on_trade_row", lambda b: b[6].update(counted=1))
    neg("neg_dec2026_counted1", lambda b: b[0].update(counted=1))
    neg("neg_pending_with_weight", lambda b: b[3].update(w_half=0.5))
    neg("neg_action_not_record_only", lambda b: b[6].update(action="STOP_LEG"))
    neg("neg_duplicate_month_key", lambda b: b.append(copy.deepcopy(b[0])))
    neg("neg_breaker_wrong_leg", lambda b: b[6].update(leg="W4"))

    n_pass = sum(1 for _, ok, _ in checks if ok)
    print(f"\nCHECKS {n_pass}/{len(checks)} {'PASS' if n_pass==len(checks) else 'FAIL'}")
    print("CONCLUSION merged=48 fields (2129:31 + 2135:16 + row_kind:1), "
          "month6+trade7 constructed dry-run clean, conflicts captured by validator; "
          "rules unchanged, RECORD_ONLY, no pass claim.")
    assert n_pass == len(checks)

if __name__ == "__main__":
    main()
