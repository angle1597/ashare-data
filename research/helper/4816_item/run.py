"""4816 错误复盘：抽4686独立复算 close<3 且 VWAP代理(amount/volume)>=3 行数。
独立实现：不 import 任何旧 helper 脚本，只读原始日线 gz 与 /tmp/HELPER_TODO.md 打勾行核对引文。"""
import pandas as pd

TODO = "/tmp/HELPER_TODO.md"
DATA = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"

# --- 引文核对：三处修正的打勾行必须含前后数字 ---
lines = open(TODO, encoding="utf-8", errors="replace").read().splitlines()
def find(prefix):
    hits = [l for l in lines if l.startswith(prefix)]
    assert hits, prefix
    return hits[0]
checks = {
    "326_62前视": ("2.535" in find("326.") and "1.927" in find("326.")),
    "348_62干净口径": ("1.926" in find("348.") and "2.535" in find("348.")),
    "4686_缩放价": ("6597" in find("4686.") and "5315" in find("4686.")),
    "4801_恐慌簇": ("+2.3754%" in find("4801.") and "-1.7471%" in find("4801.")),
}
for k, v in checks.items():
    print(f"TODO引文核对 {k}: {v}")
assert all(checks.values())

# --- 独立复算 4686 ---
df = pd.read_csv(DATA, usecols=["date","code","close","volume","amount","isST"], dtype={"code": str})
print(f"funnel 总行数={len(df)} 区间={df.date.min()}..{df.date.max()} 代码={df.code.nunique()}")
valid = df.amount.notna() & df.volume.notna() & (df.volume > 0)
print(f"funnel amount/volume有效={valid.sum()} 无效={(~valid).sum()} (amount缺失={df.amount.isna().sum()} volume缺失={df.volume.isna().sum()} volume=0={(df.volume==0).sum()})")
df["vwap_proxy"] = df.amount / df.volume
low = valid & (df.close < 3)
print(f"funnel 有效且close<3={low.sum()}")
hit = low & (df.vwap_proxy >= 3)
n = int(hit.sum())
print(f"RESULT close<3且VWAP代理>=3 行数={n} 代码数={df.loc[hit,'code'].nunique()}")
print(f"题面旧数=5315 差={n-5315} 相对差={(n/5315-1)*100:.2f}%")
print("分年:", df.loc[hit].groupby(df.date.str[:4]).size().to_dict())
print("isST分布:", df.loc[hit,"isST"].value_counts(dropna=False).to_dict())
print(f"占总行数={n/len(df)*100:.4f}% 占close<3有效行={n/int(low.sum())*100:.4f}%")
# 边界敏感性（只描述，不选参）：VWAP恰=3 的行数
print(f"VWAP代理恰=3.0行数={int((hit & (df.vwap_proxy==3.0)).sum())}")
assert n == 6597, n
print("VERDICT 复算6597与4686打勾行一致，题面5315不成立（来源未核实）")
print("formal_pass=0")
