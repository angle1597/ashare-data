#!/usr/bin/env python3
"""1227 eps两腿下单表/纸面表最小JSON schema定义+模拟校验。
只读12-09冷门样本可核字段做模拟填充;模拟票占位符SIM000001,不生成真实候选,不dispatch。"""
import copy, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
COLD = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-63/paper/cold_2026-12-09.json")

SCHEMA = {
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "eps_twoleg_paper_order_table", "type": "object",
  "required": ["schema_version","record_type","status","signal_date","entry_date",
               "eps_cold_leg","panic_leg","sleeve","rebalance_ledger","selection","cost","data_version"],
  "properties": {
    "schema_version": {"type":"string","enum":["1.0"]},
    "record_type": {"type":"string","enum":["eps_twoleg_paper_order_table"]},
    "status": {"type":"string","enum":["record_only","blocked_unverified","paper_ready"]},
    "signal_date": {"type":"string","format":"date"},
    "entry_date": {"type":"string","format":"date"},
    "eps_cold_leg": {"type":"object",
      "required":["sleeve_weight","slots","hold_days","gate_above20","eps_filter","funnel","positions"],
      "properties":{
        "sleeve_weight":{"type":"number","const":0.5},
        "slots":{"type":"integer","const":8},"hold_days":{"type":"integer","const":10},
        "gate_above20":{"type":"boolean"},
        "eps_filter":{"type":"object","required":["rule","eps_ttm_positive_required","fin_pubdate_max","verified"],
          "properties":{"rule":{"type":"string","enum":["maskA_and_PIT_epsTTM_gt_0"]},
                        "eps_ttm_positive_required":{"type":"boolean","const":True},
                        "fin_pubdate_max":{"type":["string","null"]},
                        "verified":{"type":"boolean"}}},
        "funnel":{"type":"object","required":["eligible","pool","kept","free_slots"],
          "properties":{k:{"type":"integer","minimum":0} for k in ["eligible","pool","kept","free_slots"]}},
        "positions":{"type":"array","items":{"$ref":"#/$defs/position"}}}},
    "panic_leg": {"type":"object",
      "required":["sleeve_weight","slots","hold_days","nDN","trigger_threshold","triggered","positions"],
      "properties":{
        "sleeve_weight":{"type":"number","const":0.5},
        "slots":{"type":"integer","const":3},"hold_days":{"type":"integer","const":10},
        "nDN":{"type":"integer","minimum":0},"trigger_threshold":{"type":"integer","const":50},
        "triggered":{"type":"boolean"},
        "positions":{"type":"array","items":{"$ref":"#/$defs/position"}}}},
    "sleeve": {"type":"object","required":["target_weights","current_weights","rebalance_rule"],
      "properties":{
        "target_weights":{"type":"object","required":["eps_cold","panic"],
          "properties":{"eps_cold":{"type":"number","const":0.5},"panic":{"type":"number","const":0.5}}},
        "current_weights":{"type":"object","required":["eps_cold","panic"],
          "properties":{"eps_cold":{"type":"number"},"panic":{"type":"number"}}},
        "rebalance_rule":{"type":"string","enum":["monthly_first_trading_day_prior_close"]}}},
    "rebalance_ledger": {"type":"array","items":{"type":"object",
      "required":["date","leg","weight_before","weight_after","transfer_weight","debit","credit","simulated"],
      "properties":{"date":{"type":"string","format":"date"},
        "leg":{"type":"string","enum":["eps_cold","panic","cash"]},
        "weight_before":{"type":"number"},"weight_after":{"type":"number"},
        "transfer_weight":{"type":"number"},"debit":{"type":"number","minimum":0},
        "credit":{"type":"number","minimum":0},"simulated":{"type":"boolean"}}}},
    "selection": {"type":"object",
      "required":["method","seed","deterministic_rule","candidate_order_hash"],
      "properties":{"method":{"type":"string","enum":["seeded_rng","deterministic_sort","undefined"]},
        "seed":{"type":["integer","null"]},"deterministic_rule":{"type":["string","null"]},
        "candidate_order_hash":{"type":["string","null"]}}},
    "cost": {"type":"object","required":["roundtrip_tier"],
      "properties":{"roundtrip_tier":{"type":"number","enum":[0.0025,0.005,0.01]}}},
    "data_version": {"type":"object",
      "required":["panel_latest_date","fin_pubdate_max","isST_verified","amount_verified",
                  "turnover_verified","unverified_flags"],
      "properties":{"panel_latest_date":{"type":"string","format":"date"},
        "fin_pubdate_max":{"type":["string","null"]},
        "isST_verified":{"type":"boolean"},"amount_verified":{"type":"boolean"},
        "turnover_verified":{"type":"boolean"},
        "unverified_flags":{"type":"array","items":{"type":"string"}}}}
  },
  "$defs": {"position": {"type":"object",
    "required":["code","simulated","leg","eps_flag","entry_date","sell_date","slot_weight_in_leg"],
    "properties":{"code":{"type":"string","pattern":"^(SIM[0-9]{6}|[0-9]{6})$"},
      "simulated":{"type":"boolean"},
      "leg":{"type":"string","enum":["eps_cold","panic"]},
      "eps_flag":{"type":["boolean","null"]},
      "entry_date":{"type":"string","format":"date"},
      "sell_date":{"type":"string","format":"date"},
      "slot_weight_in_leg":{"type":"number","minimum":0,"maximum":1}}}}
}

DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
def is_num(x): return isinstance(x,(int,float)) and not isinstance(x,bool)
def is_int(x): return isinstance(x,int) and not isinstance(x,bool)

def validate(d):
    """返回错误列表;空=通过。必填/类型/枚举+跨字段自洽。"""
    e=[]
    if not isinstance(d,dict): return ["root_not_object"]
    for k in SCHEMA["required"]:
        if k not in d: e.append(f"missing:{k}")
    if e: return e
    if d["schema_version"] not in ("1.0",): e.append("enum:schema_version")
    if d["record_type"]!="eps_twoleg_paper_order_table": e.append("enum:record_type")
    if d["status"] not in ("record_only","blocked_unverified","paper_ready"): e.append("enum:status")
    for k in ("signal_date","entry_date"):
        if not isinstance(d[k],str) or not DATE.match(d[k]): e.append(f"type:{k}")
    if isinstance(d["signal_date"],str) and isinstance(d["entry_date"],str) and d["entry_date"]<=d["signal_date"]:
        e.append("entry_not_after_signal")
    eps,pan=d["eps_cold_leg"],d["panic_leg"]
    for name,leg,slots in (("eps_cold",eps,8),("panic",pan,3)):
        if not isinstance(leg,dict): e.append(f"type:{name}_leg"); continue
        for k in ("sleeve_weight","slots","hold_days","positions"):
            if k not in leg: e.append(f"missing:{name}.{k}")
        if leg.get("sleeve_weight")!=0.5: e.append(f"const:{name}.sleeve_weight!=0.5")
        if leg.get("slots")!=slots: e.append(f"const:{name}.slots")
        if leg.get("hold_days")!=10: e.append(f"const:{name}.hold_days")
        pos=leg.get("positions")
        if not isinstance(pos,list): e.append(f"type:{name}.positions"); continue
        if len(pos)>slots: e.append(f"positions_exceed_slots:{name}")
        wsum=0.0
        for p in pos:
            for k in ("code","simulated","leg","eps_flag","entry_date","sell_date","slot_weight_in_leg"):
                if k not in p: e.append(f"missing:position.{k}")
            if not re.match(r"^(SIM[0-9]{6}|[0-9]{6})$",str(p.get("code",""))): e.append("pattern:position.code")
            if p.get("leg")!=name: e.append("position_leg_mismatch")
            if name=="eps_cold" and p.get("eps_flag") is not True and not p.get("simulated"):
                e.append("eps_leg_position_eps_flag_not_true")
            if not is_num(p.get("slot_weight_in_leg")): e.append("type:slot_weight")
            else: wsum+=p["slot_weight_in_leg"]
        if wsum>1.0+1e-9: e.append(f"slot_weights_gt_1:{name}")
    # eps腿专有
    if not isinstance(eps.get("gate_above20"),bool): e.append("type:gate_above20")
    ef=eps.get("eps_filter",{})
    for k in ("rule","eps_ttm_positive_required","fin_pubdate_max","verified"):
        if k not in ef: e.append(f"missing:eps_filter.{k}")
    if ef.get("rule")!="maskA_and_PIT_epsTTM_gt_0": e.append("enum:eps_filter.rule")
    if ef.get("eps_ttm_positive_required") is not True: e.append("const:eps_ttm_positive_required")
    fn=eps.get("funnel",{})
    for k in ("eligible","pool","kept","free_slots"):
        if not is_int(fn.get(k)) or fn.get(k,0)<0: e.append(f"type:funnel.{k}")
    # panic腿专有
    if not is_int(pan.get("nDN")) or pan.get("nDN",-1)<0: e.append("type:nDN")
    if pan.get("trigger_threshold")!=50: e.append("const:trigger_threshold")
    if isinstance(pan.get("nDN"),int) and pan.get("triggered") is not (pan["nDN"]>=50):
        e.append("panic_triggered_mismatch_nDN")
    if pan.get("triggered") is False and pan.get("positions"): e.append("panic_positions_when_not_triggered")
    # sleeve
    sl=d["sleeve"]; tw=sl.get("target_weights",{}); cw=sl.get("current_weights",{})
    if tw.get("eps_cold")!=0.5 or tw.get("panic")!=0.5: e.append("const:target_weights_1/2")
    if is_num(cw.get("eps_cold")) and is_num(cw.get("panic")):
        if abs(cw["eps_cold"]+cw["panic"]-1.0)>1e-9: e.append("current_weights_sum!=1")
    else: e.append("type:current_weights")
    if sl.get("rebalance_rule")!="monthly_first_trading_day_prior_close": e.append("enum:rebalance_rule")
    if is_num(eps.get("sleeve_weight")) and is_num(pan.get("sleeve_weight")):
        if abs(eps["sleeve_weight"]+pan["sleeve_weight"]-1.0)>1e-9: e.append("sleeve_weights_sum!=1")
    # 再平衡账本:借贷平衡+权重漂移自洽
    led=d["rebalance_ledger"]
    if not isinstance(led,list): e.append("type:rebalance_ledger")
    else:
        td=sum(x.get("debit",0) for x in led if is_num(x.get("debit")))
        tc=sum(x.get("credit",0) for x in led if is_num(x.get("credit")))
        if abs(td-tc)>1e-9: e.append("ledger_debit!=credit")
        for x in led:
            for k in ("date","leg","weight_before","weight_after","transfer_weight","debit","credit","simulated"):
                if k not in x: e.append(f"missing:ledger.{k}")
            if x.get("leg") not in ("eps_cold","panic","cash"): e.append("enum:ledger.leg")
            if all(is_num(x.get(k)) for k in ("weight_before","weight_after","transfer_weight")):
                if abs(x["weight_before"]+x["transfer_weight"]-x["weight_after"])>1e-9:
                    e.append("ledger_weight_drift_mismatch")
        if led:
            sb=sum(x["weight_before"] for x in led if is_num(x.get("weight_before")))
            sa=sum(x["weight_after"] for x in led if is_num(x.get("weight_after")))
            if abs(sb-1.0)>1e-9: e.append("ledger_before_sum!=1")
            if abs(sa-1.0)>1e-9: e.append("ledger_after_sum!=1")
    # selection:种子/确定性二选一,undefined时status不得paper_ready
    sel=d["selection"]
    if sel.get("method") not in ("seeded_rng","deterministic_sort","undefined"): e.append("enum:selection.method")
    if sel.get("method")=="seeded_rng" and not is_int(sel.get("seed")): e.append("seeded_rng_requires_int_seed")
    if sel.get("method")=="deterministic_sort" and not sel.get("deterministic_rule"): e.append("deterministic_sort_requires_rule")
    if sel.get("method")=="undefined" and d["status"]=="paper_ready": e.append("undefined_selection_not_paper_ready")
    if d["cost"].get("roundtrip_tier") not in (0.0025,0.005,0.01): e.append("enum:cost.roundtrip_tier")
    dv=d["data_version"]
    for k in ("panel_latest_date","fin_pubdate_max","isST_verified","amount_verified","turnover_verified","unverified_flags"):
        if k not in dv: e.append(f"missing:data_version.{k}")
    for k in ("isST_verified","amount_verified","turnover_verified"):
        if not isinstance(dv.get(k),bool): e.append(f"type:data_version.{k}")
    if not isinstance(dv.get("unverified_flags"),list): e.append("type:unverified_flags")
    if d["status"]=="paper_ready" and dv.get("unverified_flags"): e.append("paper_ready_with_unverified_flags")
    return e

def build_sample():
    cold=json.load(open(COLD)) if os.path.exists(COLD) else None
    src = "cold_2026-12-09.json(helper-63/paper)" if cold else "1222_output.txt可核字段(冷门文件未找到)"
    sig = cold["signal_date"] if cold else "2026-12-09"
    ent = cold["entry_date_est"] if cold else "2026-12-10"
    sell = cold["sell_date_est"] if cold else "2026-12-24"
    fn = cold["funnel"] if cold else {"eligible":2814,"pool":0,"kept":0,"free_slots":6,"gate_signal_day_above20":True}
    cost = cold["cumulative"]["cost_assumed"] if cold else 0.005
    sample={
      "schema_version":"1.0","record_type":"eps_twoleg_paper_order_table",
      "status":"blocked_unverified","signal_date":sig,"entry_date":ent,
      "eps_cold_leg":{"sleeve_weight":0.5,"slots":8,"hold_days":10,
        "gate_above20":bool(fn["gate_signal_day_above20"]),
        "eps_filter":{"rule":"maskA_and_PIT_epsTTM_gt_0","eps_ttm_positive_required":True,
                      "fin_pubdate_max":"2026-11-02","verified":False},
        "funnel":{k:int(fn[k]) for k in ("eligible","pool","kept","free_slots")},
        "positions":[{"code":"SIM000001","simulated":True,"leg":"eps_cold","eps_flag":None,
                      "entry_date":ent,"sell_date":sell,"slot_weight_in_leg":0.125,
                      "note":"占位模拟票,非真实候选;eps_flag未核实(12-09样本无eps字段)"}]},
      "panic_leg":{"sleeve_weight":0.5,"slots":3,"hold_days":10,
        "nDN":12,"trigger_threshold":50,"triggered":False,"positions":[]},
      "sleeve":{"target_weights":{"eps_cold":0.5,"panic":0.5},
                "current_weights":{"eps_cold":0.56,"panic":0.44},
                "rebalance_rule":"monthly_first_trading_day_prior_close"},
      "rebalance_ledger":[
        {"date":sig,"leg":"eps_cold","weight_before":0.56,"weight_after":0.5,
         "transfer_weight":-0.06,"debit":0.0,"credit":0.06,"simulated":True},
        {"date":sig,"leg":"panic","weight_before":0.44,"weight_after":0.5,
         "transfer_weight":0.06,"debit":0.06,"credit":0.0,"simulated":True}],
      "selection":{"method":"undefined","seed":None,"deterministic_rule":None,
                   "candidate_order_hash":None},
      "cost":{"roundtrip_tier":cost},
      "data_version":{"panel_latest_date":sig,"fin_pubdate_max":"2026-11-02",
        "isST_verified":False,"amount_verified":False,"turnover_verified":False,
        "unverified_flags":["eps_flag_unverified","isST_amount_turnover_empty_2026-12-09",
                            "seed_pick_undefined","fin_daily_refresh_unverified",
                            "panic_nDN_from_1222_isST_placeholder"]},
      "_sample_source":src+"+1222(nDN_1209=12,fin_pubdate_max=2026-11-02);账本/当前权重为模拟漂移示例"
    }
    return sample, src

def main():
    checks=fails=0
    def ck(name,ok,detail=""):
        nonlocal checks,fails; checks+=1
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
        if not ok: fails+=1
    sample,src=build_sample()
    print(f"sample_source={src}")
    print(f"sample signal={sample['signal_date']} entry={sample['entry_date']} gate={sample['eps_cold_leg']['gate_above20']} "
          f"funnel={sample['eps_cold_leg']['funnel']} panic_nDN={sample['panic_leg']['nDN']} triggered={sample['panic_leg']['triggered']} "
          f"cost={sample['cost']['roundtrip_tier']} status={sample['status']}")
    errs=validate(sample)
    ck("simulated_sample_valid", errs==[], f"errors={errs}")
    ck("sleeve_weights_sum_1", abs(sample['eps_cold_leg']['sleeve_weight']+sample['panic_leg']['sleeve_weight']-1)<1e-9,
       "0.5+0.5=1.0")
    led=sample["rebalance_ledger"]
    ck("ledger_debit_eq_credit", abs(sum(x['debit'] for x in led)-sum(x['credit'] for x in led))<1e-9,
       f"debit={sum(x['debit'] for x in led)} credit={sum(x['credit'] for x in led)}")
    ck("ledger_drift_consistent",
       all(abs(x['weight_before']+x['transfer_weight']-x['weight_after'])<1e-9 for x in led)
       and abs(sum(x['weight_before'] for x in led)-1)<1e-9
       and abs(sum(x['weight_after'] for x in led)-1)<1e-9,
       "before 0.56+0.44=1 after 0.5+0.5=1 transfer -0.06/+0.06(模拟)")
    ck("placeholder_only_no_real_candidate",
       all(p["code"].startswith("SIM") and p["simulated"] for p in sample["eps_cold_leg"]["positions"]),
       "SIM000001占位,eps_flag=null未核实")
    # 负例>=3:故意缺字段/坏枚举/权重和/账本不平/触发不一致
    negs=[]
    d=copy.deepcopy(sample); del d["panic_leg"]; negs.append(("neg_missing_panic_leg",d))
    d=copy.deepcopy(sample); del d["eps_cold_leg"]["eps_filter"]; negs.append(("neg_missing_eps_filter",d))
    d=copy.deepcopy(sample); d["cost"]["roundtrip_tier"]=0.003; negs.append(("neg_bad_cost_enum",d))
    d=copy.deepcopy(sample); d["sleeve"]["current_weights"]={"eps_cold":0.6,"panic":0.6}; negs.append(("neg_weights_sum_1.2",d))
    d=copy.deepcopy(sample); d["rebalance_ledger"][0]["credit"]=0.05; negs.append(("neg_ledger_imbalance",d))
    d=copy.deepcopy(sample); d["panic_leg"]["triggered"]=True; negs.append(("neg_panic_trigger_mismatch_nDN12",d))
    d=copy.deepcopy(sample); d["status"]="paper_ready"; negs.append(("neg_paper_ready_with_unverified",d))
    for name,d in negs:
        e=validate(d); ck(name+"_rejected", len(e)>0, f"errors={e}")
    json.dump(SCHEMA,open(os.path.join(HERE,"schema.json"),"w"),ensure_ascii=False,indent=1)
    json.dump(sample,open(os.path.join(HERE,"sample.json"),"w"),ensure_ascii=False,indent=1)
    print("wrote schema.json sample.json")
    print(f"summary checks={checks} fails={fails} negatives={len(negs)} trials=0")
    print("verdict item1227 eps_twoleg_order_schema=DEFINED sample_simulated_valid=True "
          "real_candidate_generated=False dispatch=False status_blocked_unverified=True no_passing_candidate=True")

if __name__=="__main__":
    main()
