# 2217 2211未扫描范围补扫清单完整性干跑（纯本地，不联网不抓取不下单）
# 依据2211原文：已扫描非helper文本644+helper>=2100文本329=973，tree共7999 blob；
# 未扫描：二进制/parquet/gz、helper<2100正文，该范围未核实。
WORDS = ["main_counted","classification_explicit","reconciliation_pass","filled_verified",
         "filled_downgraded","逐行分类","对账PASS","attempt_filled","NO_GO_REFUSE_DENOM"]
# 每类: (类别, 范围定义, 补扫方法, 不可扫判据, 状态)
CATS = [
 ("A helper<2100正文文本",
  "research/helper/编号<2100下md/py/txt/json/yml/csv/jsonl/log；与二进制重叠按路径去重只归一类",
  "先git/trees/main?recursive=1枚举并打印漏斗(总数/已扫973/待扫按扩展名与编号段计数,核对7999)；再git/blobs逐文件取文,utf-8解码,九词逐词检索,逐文件记status/bad/截断；命中须分规格词(report/run/output)与真实数据落盘(csv/json列名/键名),后者才算定位",
  "tree truncated=True、blob取文非200、解码bad>0、单文件超取文上限被截断、403/429(停并记录不重试)任一发生,该文件记不可扫/未核实,不得以0命中计入已扫",
  "未核实"),
 ("B parquet",
  "全仓*.parquet(含helper<2100与data/下者,2211未逐个枚举,个数未核实)",
  "不做文本grep；只读footer/schema列名与元数据键,列名与九词及三前置候选名逐一比对；记行数/列数/schema来源；列名命中才算字段定位,数据行内容不扫",
  "footer损坏/加密/无可用parquet读取库、文件为未合并分片(part)致schema不完整、列名为空或匿名列,记不可扫/未核实;不得以二进制grep无命中称字段不存在",
  "未核实"),
 ("C gz压缩文本",
  "全仓*.gz(含csv.gz等,2211未逐个枚举,个数未核实)",
  "流式解压后按文本处理:先取表头/首行列名,再九词检索解压流,设解压字节上限并记实际扫描字节与是否触顶；命中分表头列名与正文提及",
  "gzip流损坏/截断、多成员拼接无法确认完整、解压触顶未扫完、解压后非utf-8文本,记不可扫或部分扫/未核实,触顶部分不得称0命中",
  "未核实"),
 ("D pkl/npz/part等二进制数据",
  "2211统称二进制未细列;2212在research/data/+v2/核到.pkl6/.npz2/.parquet1/.part*18,全仓同类总数未核实",
  "npz只列zip成员名与数组名比对九词;part*先核合并清单与完整性,齐全后按合并后格式归B/C类;清单与字段说明文档优先于本体",
  "pkl禁止反序列化加载(任意代码执行风险),仅文件名/说明层可核,本体字段记不可扫/未核实;part分片缺失或顺序不明记不可扫;npz成员为对象数组需pickle者同pkl处理",
  "未核实"),
 ("E 其他二进制(图片/字体/可执行等)",
  "除B/C/D外扩展名,2211未枚举,构成未核实",
  "只做文件名与元数据(扩展名/大小/所在目录)清单,文件名含九词才单独标记;不做OCR不做strings猜字段",
  "无文本层或元数据不可读即不可扫/未核实;文件名无命中不构成字段不存在证据",
  "未核实"),
 ("F 跨类缺口(枚举与词表)",
  "7999-973=7026个未扫blob的构成、九词外同义名、大小写变体、非main分支/历史提交,2211均未核实",
  "补扫第一步先枚举7026构成并打印漏斗再定扫面;词表在九词外另列同义候选并与九词结果分开报告;分支/历史如要扫须单列范围不得混入main结论",
  "枚举对不上7999、词表未冻结、分支范围未声明,整轮补扫记未核实,不得宣称全仓不存在三前置字段",
  "未核实"),
]
checks = []
def chk(name, ok): checks.append((name, bool(ok)))
chk("类别数>=6", len(CATS) >= 6)
chk("每类五字段齐全", all(len(c)==5 and all(c) for c in CATS))
chk("每类含补扫方法与不可扫判据", all(len(c[2])>20 and len(c[3])>20 for c in CATS))
chk("补扫前每类维持未核实", all(c[4]=="未核实" for c in CATS))
chk("九词与2211一致", len(WORDS)==9 and "filled_verified" in WORDS and "NO_GO_REFUSE_DENOM" in WORDS)
chk("漏斗算术7999-973=7026", 7999-973==7026 and 644+329==973)
chk("含403/429停扫判据", any("403/429" in c[3] for c in CATS))
chk("含pkl禁反序列化判据", any("禁止反序列化" in c[3] for c in CATS))
chk("含parquet只读schema方法", any("schema" in c[2] for c in CATS if c[0].startswith("B")))
chk("无全仓不存在断言", not any("全仓不存在三" in c[2] for c in CATS))
for name, scope, method, crit, status in CATS:
    print(f"[{name}] 状态={status}\n  范围:{scope}\n  补扫方法:{method}\n  不可扫判据:{crit}")
print(f"\n九词:{'/'.join(WORDS)}")
print("漏斗:tree7999-已扫973(644+329)=未扫7026,构成未核实,补扫先枚举")
for n, ok in checks: print(f"check {'PASS' if ok else 'FAIL'}: {n}")
print(f"checks {sum(o for _,o in checks)}/{len(checks)}")
assert all(o for _,o in checks)
