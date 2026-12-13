#!/usr/bin/env python3
# 1928: 1923 dual-column revision of 1918 appendix; backfill 1908/1903/1913 layers. Design only.
# Numbers transcribed from 1923 output.txt (1908/1903 layers) and 1918 output.txt (1913 layer).
# No data read, no upstream code executed.
TOL=0.0002
# step: name,L,U,main(declared),share; total L,U,main; conventions step1/step2; range step1
LAYERS={
 "1908":dict(claim="1908来源层: M1->E2对称部按来源拆(代理选择 vs 偏差侧)",
   endpoints="起点M1(S2分段加权均值修正) -> 终点E2(全局极值格包络), 对称部0.3861pp(精确)/0.3862pp(1903公布锚点)",
   intermediate="无中间构造, 端点恒等式逐端拆(预设沿1908)",
   steps=[("代理选择(换代理)",0.0163,0.0000,0.0326,8.45,0.0000),("偏差侧(段间修正->全局极值)",0.1767,0.2352,0.3535,91.55,0.3535)],
   total=(0.1931,0.2352,0.3861),binding="lower",
   conv={"own_min":(0.0000,0.3861),"seq_step1_first":(0.0000,0.3861),"seq_step2_first":(0.0326,0.3535),"shapley":(0.0163,0.3698),"binding_primary":(0.0326,0.3535),"prorata":(0.0147,0.3714)},
   rng1=(0.0000,0.0326),rng2=(0.3535,0.3861),
   alt="总端点改经E1: 第一步对称0.1944 vs 经M2的0.2478, 差0.0534pp; 来源层单独备选未计算=未核实",
   purity="代理步下端unlabeled->coh_2000_09换代理、上端两构造同为argmax故U=0; 偏差侧捆绑段间漂移+跨代理偏差离散+已弃段权重, 非纯漂移. 禁因果措辞",
   cite="经端点恒等式逐端拆(无中间构造)、绑定端主账(双列: 主账对称/自有min对称): 代理选择步0.0326/0.0000pp(8.45%)、偏差侧步0.3535/0.3535pp(91.55%); 约定全距步1 0.0000..0.0326pp; 交叉配对残差0.0326pp单列; 换中间步敏感性见附表; 行业口径未核实"),
 "1903":dict(claim="1903路径层: M1->E2经M2中间步拆(塌缩段均值步 vs 取极值步)",
   endpoints="起点M1(S2分段加权均值修正) -> 终点E2(全局极值格包络), 对称部0.3862pp(1903公布)",
   intermediate="M2段均值包络 (预设, 沿1898/1903; 非事后挑选)",
   steps=[("塌缩为段均值包络步(M1->M2,含代理移动)",0.1239,0.1633,0.2478,64.16,0.2478),("弃段均值取极值步(M2->E2)",0.0692,0.0719,0.1384,35.84,0.1384)],
   total=(0.1931,0.2352,0.3862),binding="lower",
   conv={"own_min":(0.2478,0.1384),"seq_step1_first":(0.2478,0.1384),"seq_step2_first":(0.2478,0.1384),"shapley":(0.2478,0.1384),"binding_primary":(0.2478,0.1384),"prorata":(0.2590,0.1272)},
   rng1=(0.2478,0.2590),rng2=(0.1272,0.1384),
   alt="改经E1段加权包络: 第一步对称0.1944 vs 经M2的0.2478, 差0.0534pp; 第二步0.1918 vs 0.1384; 两路总和同为0.3862pp",
   purity="段均值步捆绑代理移动(下端0.0163pp)+段间漂移+代理偏离+已弃权重, 非纯漂移; 极值步=段内跨代理离散. 禁因果措辞",
   cite="经M2段均值包络中间步、绑定端主账(双列: 主账对称/自有min对称): 塌缩为段均值包络步(M1->M2)0.2478/0.2478pp(64.16%)、弃段均值取极值步(M2->E2)0.1384/0.1384pp(35.84%); 约定全距步1 0.2478..0.2590pp; 交叉配对残差0.0000pp; 换中间步敏感性见附表; 行业口径未核实"),
 "1913":dict(claim="1913偏差侧层: 1908偏差侧经M2中间步再拆(漂移步 vs 极值步)",
   endpoints="起点M1(代理自身加权偏差eff_bias) -> 终点E2(全局极值格包络) 的偏差侧部分, 对称部0.3535pp",
   intermediate="M2段均值包络 (预设, 沿1898/1908; 非事后挑选)",
   steps=[("段间漂移修正步(M1->M2偏差部分)",0.1075,0.1633,0.2150,60.84,0.2150),("弃段均值取极值步(M2->E2)",0.0692,0.0719,0.1384,39.16,0.1384)],
   total=(0.1767,0.2352,0.3535),binding="lower",
   conv={"own_min":(0.2150,0.1384),"seq_step1_first":(0.2150,0.1384),"seq_step2_first":(0.2150,0.1384),"shapley":(0.2150,0.1384),"binding_primary":(0.2150,0.1384),"prorata":(0.2324,0.1211)},
   rng1=(0.2150,0.2324),rng2=(0.1211,0.1384),
   alt="总端点改经E1: 第一步对称0.1944 vs 经M2的0.2478, 差0.0534pp(含代理移动); 偏差侧单独备选中间步未计算=未核实",
   purity="漂移步捆绑段间漂移+代理相对段均值偏离+已弃w21/w24权重; 极值步=段内跨代理离散. 禁因果措辞",
   cite="经M2段均值包络中间步、绑定端主账(双列: 主账对称/自有min对称): 段间漂移修正步(M1->M2偏差部分)0.2150/0.2150pp(60.84%)、弃段均值取极值步(M2->E2)0.1384/0.1384pp(39.16%); 约定全距步1 0.2150..0.2324pp; 交叉配对残差0.0001pp(4dp舍入,容差0.0002内); 换中间步敏感性见附表; 行业口径未核实"),
}
FIELDS=["claim","endpoints","intermediate","steps_dual","total_dual","binding","conventions","convention_range","primary_predeclared","cross_pairing_residual","alt_intermediate","label_purity","extrapolation","judgment_firewall"]
# 13 fields of 1918, field3 now dual: count stays 13 (steps_dual is field3,total+binding fields4-5 merged in list above -> map explicitly)
FIELD13=["1_claim_endpoints","2_intermediate","3_steps_dual_main+ownmin","4_total_identity","5_binding_end","6_conventions5","7_convention_range","8_primary_predeclared","9_cross_pairing_residual","10_alt_intermediate","11_label_purity","12_extrapolation","13_judgment_firewall"]
def build(k):
    d=dict(LAYERS[k]); steps=[]
    for name,L,U,main,share,own in d["steps"]:  # own transcribed precise (4dp L doubling can differ 0.0001, tol-checked)
        steps.append(dict(name=name,L=L,U=U,main=main,own=own,share=share,width=round(L+U,4),asym=round(U-L,4),dual_gap=round(main-own,4)))
    d["steps_d"]=steps
    d["residual"]=round(d["total"][2]-sum(s["own"] for s in steps),4)
    d["residual_mandatory"]=any(abs(s["dual_gap"])>TOL or s["L"]==0 or s["U"]==0 or s["L"]*s["U"]<0 for s in steps)
    d["fields"]=list(FIELD13)
    d["extrapolation"]="偏差标定于有标签234笔(全2015年前IPO), 套用于无标签351笔(95.16%为>=2016年IPO)纯属算术外推; 行业口径未核实"
    d["judgment_firewall"]="附表只描述分配不唯一性; 不改变任何过线/不过线判定, 不扫阈值, 不挑构造, 不换分半"
    d["primary_predeclared"]="绑定端主账 (预声明; 禁止事后换约定救结论); 双列并列: 主账对称=2*L_binding, 自有min对称=2min(L,U), 份额只按主账列计"
    return d
def validate(d):
    e=[]
    if d.get("fields")!=FIELD13: e.append("fields_not_13_dual")
    for s in d["steps_d"]:
        if "own" not in s or s["own"] is None: e.append(f"missing_ownmin_column:{s['name']}"); continue
        bind=s["L"] if d["binding"]=="lower" else s["U"]
        if abs(s["main"]-2*bind)>TOL: e.append(f"main_not_2Lbinding:{s['name']} main={s['main']:.4f} 2Lbinding={2*bind:.4f}")
        if abs(s["own"]-2*min(s["L"],s["U"]))>TOL: e.append(f"ownmin_not_2min:{s['name']} own={s['own']:.4f} 2min={2*min(s['L'],s['U']):.4f}")
    tL,tU,tM=d["total"]
    if abs(sum(s["L"] for s in d["steps_d"])-tL)>TOL: e.append("identity_L_open")
    if abs(sum(s["U"] for s in d["steps_d"])-tU)>TOL: e.append("identity_U_open")
    if abs(sum(s["main"] for s in d["steps_d"])-tM)>TOL: e.append("identity_main_open")
    resid=round(tM-sum(s["own"] or 0 for s in d["steps_d"]),4)
    if abs(d.get("residual",999)-resid)>TOL: e.append(f"residual_mismatch declared={d.get('residual')} computed={resid:.4f}")
    if d.get("residual_mandatory") and "9_cross_pairing_residual" not in d.get("fields",[]): e.append("residual_row_missing_when_mandatory")
    if abs(sum(s["share"] for s in d["steps_d"])-100)>0.02: e.append("share_sum_not_100")
    for c in ["own_min","seq_step1_first","seq_step2_first","shapley","binding_primary","prorata"]:
        if c not in d["conv"]: e.append(f"missing_convention:{c}")
    if not (d["rng1"][0]-TOL<=d["steps_d"][0]["main"]<=d["rng1"][1]+TOL): e.append("main_outside_range_step1")
    if "未核实" not in d["extrapolation"]: e.append("extrapolation_missing_unverified")
    if "预声明" not in d["primary_predeclared"]: e.append("primary_not_predeclared")
    return e
def main():
    print("===1928 DUAL_COLUMN_APPENDIX_REVISION (1918 field3 symmetric -> main+ownmin dual columns; 1908/1903/1913 backfill, design only)===")
    print("REVISION1928 field3 逐步列由 L/U/对称(单列,1918误设=2min) 改为 L/U/主账对称(2*L_binding)/自有min对称(2min(L,U))/双列差(主账-自有min)/宽/非对称/份额(只按主账); field4恒等分三账: L和/U和/主账和=总计, 且 自有min和+交叉配对残差=总主账; field9残差行在任一步双列差!=0或端点为零/异号时强制单列, 否则仍列0.0000; 校验两列各验其定义, 不再报symmetric_not_2min")
    checks=[]
    for k in ["1908","1903","1913"]:
        d=build(k)
        print(f"APPENDIX1928[{k}] claim={d['claim']}")
        print(f"APPENDIX1928[{k}] endpoints={d['endpoints']}")
        print(f"APPENDIX1928[{k}] intermediate={d['intermediate']}")
        for s in d["steps_d"]:
            print(f"APPENDIX1928[{k}] step {s['name']} L_pp={s['L']:.4f} U_pp={s['U']:.4f} main_symmetric_pp={s['main']:.4f} ownmin_symmetric_pp={s['own']:.4f} dual_gap_pp={s['dual_gap']:.4f} share_pct={s['share']:.2f} width_pp={s['width']:.4f} asym_pp={s['asym']:+.4f}")
        tL,tU,tM=d["total"]; own_sum=round(sum(s['own'] for s in d['steps_d']),4)
        print(f"APPENDIX1928[{k}] total L_pp={tL:.4f} U_pp={tU:.4f} main_symmetric_pp={tM:.4f} ownmin_sum_pp={own_sum:.4f} cross_pairing_residual_pp={d['residual']:.4f} residual_mandatory={d['residual_mandatory']}")
        print(f"APPENDIX1928[{k}] binding_end=下端 (总计L<U" + ("; 代理步U=0<L该步自身min在上端, 双列差即残差)" if k=="1908" else "; 两步与总计均L<U, 双列重合为同侧绑定数值巧合非结构保证)"))
        for c,v in d["conv"].items(): print(f"APPENDIX1928[{k}] convention {c} step1_main_pp={v[0]:.4f} step2_main_pp={v[1]:.4f}")
        print(f"APPENDIX1928[{k}] convention_range step1 {d['rng1'][0]:.4f}..{d['rng1'][1]:.4f}pp width_pp={d['rng1'][1]-d['rng1'][0]:.4f}")
        print(f"APPENDIX1928[{k}] convention_range step2 {d['rng2'][0]:.4f}..{d['rng2'][1]:.4f}pp width_pp={d['rng2'][1]-d['rng2'][0]:.4f}")
        print(f"APPENDIX1928[{k}] primary_convention={d['primary_predeclared']}")
        print(f"APPENDIX1928[{k}] alt_intermediate={d['alt']}")
        print(f"APPENDIX1928[{k}] label_purity={d['purity']}")
        print(f"APPENDIX1928[{k}] extrapolation={d['extrapolation']}")
        print(f"APPENDIX1928[{k}] judgment_firewall={d['judgment_firewall']}")
        print(f"CITE1928[{k}] 「{d['cite']}」")
        errs=validate(d); print(f"VALIDATE1928[{k}] errors={errs}")
        checks.append((f"layer{k}_valid_under_dual_rules",errs==[]))
    # cross-layer anchors
    d08,d03,d13=build("1908"),build("1903"),build("1913")
    checks.append(("1908_dual_gap_eq_residual_0.0326",abs(d08["steps_d"][0]["dual_gap"]-0.0326)<1e-9 and abs(d08["residual"]-0.0326)<1e-9))
    checks.append(("1903_1913_dual_columns_coincide_residual_within_tol",all(abs(s["dual_gap"])<1e-9 for s in d03["steps_d"]+d13["steps_d"]) and d03["residual"]==0 and abs(d13["residual"]-0.0001)<1e-9))
    checks.append(("1913_total_eq_1908_bias_step",abs(d13["total"][2]-d08["steps_d"][1]["main"])<1e-9 and abs(d13["total"][0]-d08["steps_d"][1]["L"])<1e-9))
    checks.append(("1908_1903_total_gap_0.0001_rounding",abs(abs(d08["total"][2]-d03["total"][2])-0.0001)<1e-9))
    # tamper tests
    import copy
    t=copy.deepcopy(d08); t["steps_d"][0]["own"]=None; checks.append(("tamper_missing_ownmin_rejected",any("missing_ownmin" in x for x in validate(t))))
    t=copy.deepcopy(d08); t["steps_d"][0]["main"],t["steps_d"][0]["own"]=t["steps_d"][0]["own"],t["steps_d"][0]["main"]; checks.append(("tamper_swapped_columns_rejected",len(validate(t))>0))
    t=copy.deepcopy(d08); t["residual"]=0.0; checks.append(("tamper_residual_zeroed_rejected",any("residual_mismatch" in x for x in validate(t))))
    t=copy.deepcopy(d13); del t["conv"]["prorata"]; checks.append(("tamper_missing_prorata_rejected",any("missing_convention:prorata" in x for x in validate(t))))
    t=copy.deepcopy(d03); t["steps_d"][1]["main"]=0.2000; checks.append(("tamper_main_changed_rejected",len(validate(t))>0))
    for name,ok in checks: print(f"CHECK1928 {name} {'ok' if ok else 'FAIL'}")
    print(f"CHECK1928 all {sum(ok for _,ok in checks)}/{len(checks)} checks passed")
    assert all(ok for _,ok in checks)
    print("TRIALS1928 design_only=1 layers=3 (1908来源层/1903路径层/1913偏差侧层) template_fields=13 field3_dual_columns=2 conventions_required=5+prorata; numbers transcribed from 1923/1918 output.txt, ownmin/dual_gap/residual computed in-script by stated formulas; no new data, no upstream code executed; new_param_search=0; does not change any pass/fail judgment, no threshold scan, no split-half change; industry口径未核实; descriptive only, no pass claim")
if __name__=="__main__": main()
