#!/usr/bin/env python3
"""1983: 贴门槛过门须附单样本翻转率的固定附表草案（只设计，不改判定）。

自包含：仅用上游 1978 已给数字回填示例，不读外部数据、不扫阈值、不报过线。
报告触发阈值 REPORT_TRIGGER 只是“是否必须附表”的报告口径，
不参与过/不过判定，改它不改变任何判定结果。
"""
from copy import deepcopy

# 固定报告触发：任一门边距 <= 0.005（0.5 个百分点，含恰等门槛的 0）须附表。
# 预先写死、版本化；禁止事后为某结论调它（那等于扫阈值救活，见 report.md）。
REPORT_TRIGGER = 0.005

REQUIRED_FIELDS = ("gate", "margin", "perturbation_type",
                   "flip_count", "perturbation_total", "flip_rate", "chain_gates")

# 上游 1978 回填示例（仅用已给数字；逐门翻转数上游未给，不编，记 None=未核实）
EXAMPLE = {
    "judgment_pass": True,          # 1978 贴门槛例的 AND 结果（仅作示例输入）
    "gates": [                       # 七门边距全零或近零；已给三项，其余记 0/近零未细分
        {"gate": "份额门A", "margin": 0.0},     # 份额 0.30 恰等门槛
        {"gate": "份额门B", "margin": 0.0},     # 份额 0.50 恰等门槛
        {"gate": "Wilson下界门", "margin": 0.0018},  # 0.7018，仅高 0.0018
    ],
    "appendix": [
        {"gate": "AND(全门)", "margin": 0.0, "perturbation_type": "单样本扰动(全部)",
         "flip_count": 21, "perturbation_total": 24,
         "flip_rate": 21 / 24, "chain_gates": []},
        {"gate": "AND(全门)", "margin": 0.0, "perturbation_type": "有利增样",
         "flip_count": 0, "perturbation_total": 3,
         "flip_rate": 0.0, "chain_gates": []},
        {"gate": "G1+G2", "margin": None, "perturbation_type": "删样(分母连锁)",
         "flip_count": None, "perturbation_total": None,
         "flip_rate": None, "chain_gates": ["G1", "G2"]},
    ],
}


def appendix_required(gates):
    """报告触发：任一已知边距 <= REPORT_TRIGGER（含 0 与负边距）即须附表。"""
    return any(g["margin"] is not None and g["margin"] <= REPORT_TRIGGER
               for g in gates)


def validate(record):
    """返回错误列表；空列表=报告口径合格。绝不改 judgment_pass。"""
    errors = []
    if appendix_required(record["gates"]):
        app = record.get("appendix")
        if not app:
            return ["缺表拦截: 边距触发附表但 appendix 缺失/为空"]
        for i, row in enumerate(app):
            for f in REQUIRED_FIELDS:
                if f not in row:
                    errors.append(f"缺字段拦截: 第{i}行缺 {f}")
            fc, tot, rate = (row.get("flip_count"), row.get("perturbation_total"),
                             row.get("flip_rate"))
            if None not in (fc, tot, rate):
                if tot <= 0 or not (0 <= fc <= tot):
                    errors.append(f"计数拦截: 第{i}行 flip_count/total 非法")
                elif abs(rate - fc / tot) > 1e-12:
                    errors.append(f"篡改拦截: 第{i}行 flip_rate != flip_count/total")
            elif not (fc is None and tot is None and rate is None):
                errors.append(f"半填拦截: 第{i}行计数三项须全填或全记未核实(None)")
            if not isinstance(row.get("chain_gates"), list):
                errors.append(f"连锁门拦截: 第{i}行 chain_gates 须为列表")
    return errors


def main():
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))
        print(f"{'PASS' if cond else 'FAIL'}  {name}")

    flip_rate = 21 / 24
    print(f"1978回填: 单样本扰动 24 种, 翻转 21 种, 有利增样保持过 3 种")
    print(f"翻转率 = 21/24 = {flip_rate:.4f}")
    print(f"报告触发阈值 REPORT_TRIGGER = {REPORT_TRIGGER} (仅决定须否附表, 不改判定)")

    check("翻转率实算 21/24=0.8750", abs(flip_rate - 0.8750) < 1e-12)
    check("翻转+保持=总数 21+3=24", 21 + 3 == 24)
    check("边距0触发附表(份额0.30/0.50恰等门槛)",
          appendix_required([{"gate": "x", "margin": 0.0}]))
    check("Wilson边距0.0018触发附表(<=0.005)",
          appendix_required([{"gate": "x", "margin": 0.0018}]))
    check("边距0.02不触发附表", not appendix_required([{"gate": "x", "margin": 0.02}]))
    check("触发边界0.005恰等须附表",
          appendix_required([{"gate": "x", "margin": REPORT_TRIGGER}]))
    check("1978示例附表校验通过", validate(deepcopy(EXAMPLE)) == [])

    missing = deepcopy(EXAMPLE); missing["appendix"] = None
    check("缺表拦截演练", any("缺表拦截" in e for e in validate(missing)))

    tampered = deepcopy(EXAMPLE); tampered["appendix"][0]["flip_rate"] = 0.10
    check("篡改翻转率拦截演练", any("篡改拦截" in e for e in validate(tampered)))

    no_field = deepcopy(EXAMPLE); del no_field["appendix"][0]["chain_gates"]
    check("缺字段拦截演练", any("缺字段拦截" in e for e in validate(no_field)))

    half = deepcopy(EXAMPLE); half["appendix"][2]["flip_count"] = 1
    check("半填(未核实混填)拦截演练", any("半填拦截" in e for e in validate(half)))

    # 判定不变性：触发/不触发、附表合格/被拦，都不改 judgment_pass 本身
    before = EXAMPLE["judgment_pass"]
    _ = validate(missing); _ = validate(tampered)
    check("只设计不改判定: 校验前后 judgment_pass 不变",
          EXAMPLE["judgment_pass"] is before)

    passed = sum(ok for _, ok in checks)
    print(f"checks {passed}/{len(checks)}")
    assert passed == len(checks), "有 check 未过"
    print("结论: 贴门槛(边距<=0.005)过门报告须附单样本翻转率固定附表, 缺表/篡改即拦截, 判定阈值与过/不过本身不变。")


if __name__ == "__main__":
    main()
