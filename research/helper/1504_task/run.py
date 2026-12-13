#!/usr/bin/env python3
"""1504 DAILY增量二十:自包含生成增量节并校验。只写本地,不推仓库。"""
import hashlib, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
DONE = {'1495': '1495. W4窄带lt020三尺桥逐年残差登记：2021 offset份额-0.0159残差来源与三尺求和恒等式构成，只描述不设过滤。交付 research/helper/1495_task/（report.md+run.py+output.txt，按P2固定表） ✅ 2026-12-13 10:22 2021 offset份额-0.0159全部来自4个含2026不含2022/2024基底的边际-0.0540(权重和0.083333、乘积-0.004500),余28基底边际为0故枢轴/门槛为0,三尺求和=1中仅offset尺正负抵消(正项+1.0159、负项-0.0159),2023/2025严格全零哑元,只描述不设过滤无过线(1495_task)。', '1496': '1496. 冷门Q1老段间隙内外age对照登记：间隙内5样本age与带外快上/慢下/慢上三组age中位范围对照，只登记不升级。交付 research/helper/1496_task/（report.md+run.py+output.txt，按P2固定表） ✅ 2026-12-13 10:22 间隙内5样本age中位203.0、范围[199,218],与带外快上203.5[202,219]/慢下205.0[199,219]/慢上203.0[199,205]全面重叠(落入各组范围4/5、5/5、4/5),age不能区分间隙内外,只登记不升级无过线(1496_task)。', '1497': '1497. 12-14三账裁定建议待批清单干跑：1492两不采纳两待证的批复字段与实日志取证顺序演练，只干跑不实抓。交付 research/helper/1497_task/（report.md+run.py+output.txt，按P2固定表） ✅ 2026-12-13 10:22 四项批复字段必填校验合法记录6/6通过,B02/B04各6步取证顺序8场景全过2、缺失/失败/乱序6场景结论保持未核实,B01/B03关闭条件明确,变异16/16检出,rules_adopted=0 approvals_applied=0 real_fetch=0,只干跑不实抓、12-14实日志未核实无过线(1497_task)。', '1498': '1498. 接受恐慌符号稳健域下界构成登记：k1/k2稳健上界16.42%/11.71%由哪组扰动决定与分子零点区间对照，事后描述不可交易。交付 research/helper/1498_task/（report.md+run.py+output.txt，按P2固定表） ✅ 2026-12-13 10:22 稳健上界16.42%/11.71%均由分子back单一角点(eb0=+0.00005、eb2=-0.00005,任意front角点共4/16组合)决定,是分子零点扰动区间k1[16.42,21.69]%宽5.27pp/k2[11.71,13.29]%宽1.58pp的下端,下界0只是成本≥0截断,1%以上外推、零点未核实,事后描述不可交易无过线(1498_task)。', '1499': '1499. DAILY_2026-12-13增量十九：1490–1494并入预写版，22:00终版待填项更新。交付 research/helper/1499_task/（report.md+run.py+output.txt，按P2固定表） ✅ 2026-12-13 10:22 1490–1494共5/5并入增量节正式过线仍0校验14/14,1495–1498列待填,DAILY全文未推仓库未核实不编字符数,22:00终版待填更新4条(1499_task)。'}
PENDING = {'1500': '1500. W4窄带lt020 2021负边际基底构成登记：4个含2026不含2022/2024基底逐一构成与加入2022或2024后边际归零对照，只描述不设过滤。交付 research/helper/1500_task/（report.md+run.py+output.txt，按P2固定表）', '1501': '1501. 冷门Q1老段间隙内外age重叠系数登记：间隙内5样本与带外三组age范围重叠长度与落入比例构成，只登记不升级。交付 research/helper/1501_task/（report.md+run.py+output.txt，按P2固定表）', '1502': '1502. 12-14三账待批清单字段缺失检出边界干跑：批复字段逐一缺失/错序/未批先改的检出与误报演练，只干跑不实抓。交付 research/helper/1502_task/（report.md+run.py+output.txt，按P2固定表）', '1503': '1503. 接受恐慌符号不定区宽度构成登记：k1[16.42,21.69)%/k2[11.71,13.29)%不定区由哪组角点围成与稳健域对照，事后描述不可交易。交付 research/helper/1503_task/（report.md+run.py+output.txt，按P2固定表）'}

def conclusion(line):
    return re.sub(r"^.*✅ \d{4}-\d{2}-\d{2} \d{2}:\d{2} ", "", line)

def build():
    L=[]
    L.append("## DAILY_2026-12-13 增量二十(1504:1495–1499并入预写版)")
    L.append("")
    L.append("说明:DAILY预写版全文未推仓库,本地最新全文不在本机,全文字符数未核实,不编;本节为增量节文件,待22:00终版时并入全文。")
    L.append("")
    L.append("### 1495–1499 已打勾结论(逐字并入,5项)")
    for n in range(1495,1500):
        L.append(f"- {DONE[str(n)]}")
    L.append("")
    L.append("### 1500–1503 待填(未打勾标题逐字,4项)")
    for n in range(1500,1504):
        L.append(f"- [ ] 待填:{PENDING[str(n)]}")
    L.append("")
    L.append("### 22:00终版待填项更新")
    L.append("- 待填1:1500–1503四项打勾结论逐字并入(当前未打勾)。")
    L.append("- 待填2:DAILY预写版全文并入本增量节后通读去重(全文不在本机,未核实)。")
    L.append("- 待填3:22:00后新增打勾项(如有)逐字补入,无则明写无新增。")
    L.append("- 待填4:正式过线候选复核:当前正式过线0;终版如仍为0须明写正式过线0。")
    L.append("")
    L.append("正式过线:0(1495–1499五项均为登记/干跑/描述,无一过线;不报候选)。")
    L.append("")
    return "\n".join(L)

def main():
    text=build()
    p=HERE/"DAILY_increment_1504.md"
    p.write_text(text,encoding="utf-8")
    h1=hashlib.sha256(text.encode()).hexdigest()
    text2=build(); p.write_text(text2,encoding="utf-8")
    h2=hashlib.sha256(p.read_bytes()).hexdigest()
    checks=[]
    for n in range(1495,1500):
        c=conclusion(DONE[str(n)])
        checks.append((f"conclusion_{n}_verbatim", c in text and DONE[str(n)] in text))
    for n in range(1500,1504):
        checks.append((f"pending_{n}_verbatim", PENDING[str(n)] in text))
    checks.append(("pending_count_4", text.count("- [ ] 待填:")==4))
    checks.append(("formal_pass_0_explicit", "正式过线:0" in text))
    checks.append(("daily_fulltext_unverified", "未核实" in text and "不编" in text))
    checks.append(("final_2200_pending_4", text.count("- 待填")==4))
    checks.append(("idempotent", h1==h2 and text==text2))
    npass=sum(v for _,v in checks)
    print("task=1504 DAILY_2026-12-13增量二十")
    print("merged_done=1495-1499 count=5")
    for n in range(1495,1500):
        print(f"conclusion_{n}={conclusion(DONE[str(n)])}")
    print("pending=1500-1503 count=4")
    for n in range(1500,1504):
        print(f"pending_{n}={PENDING[str(n)]}")
    print("formal_pass=0")
    print("daily_fulltext=未核实(未推仓库,本地最新全文不在本机,不编字符数)")
    print("final_2200_pending_items=4")
    print(f"increment_chars={len(text)} increment_sha256={h2}")
    for k,v in checks: print(f"check {k}={'PASS' if v else 'FAIL'}")
    print(f"checks={npass}/{len(checks)}")
    print("new_params=0 trials_new=0")
    assert npass==len(checks)
if __name__=="__main__": main()
