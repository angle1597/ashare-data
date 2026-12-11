# v2 数据（2026-12-11 推）

HELPER_TODO.md 第 1 项：v2 数据推仓库。

## 文件

| 文件 | 大小 | 日期范围 | 形状 | SHA256 前 16 位 |
|---|---|---|---|---|
| cache_full5_v2.npz | 83,061,558 | 2020-09-28 → 2026-12-08 | 1500×3446 | d302e4b91669f91b |
| cache_full5_9y.npz | 122,883,988 | 2018-01-02 → 2026-12-08 | 2167×3446 | 840f6d2f053aa328 |
| bs_aligned_v2.npz | 28,960,007 | 2020-09-28 → 2026-12-08 | 1500×3446 | 9da1f1817e67ccd2 |
| bs_aligned_9y.npz | 40,545,077 | 2018-01-02 → 2026-12-08 | 2167×3446 | e4eeb1bd576f029e |
| turn_aligned_v2.npz | 16,213,104 | 2020-09-28 → 2026-12-08 | 1500×3446 | 43e4695b4dceeec8 |

完整 SHA 与分块 SHA 见 `MANIFEST.json`。

## 口径

- v2 规范宇宙：3446 只主板股，时点 isST 过滤，含退市历史。
- cache_full5 键：O / C / H / L / V / days / syms。
- bs_aligned 键：isST（时点）/ amt（成交额）/ close_bs / days / syms。
- turn_aligned 键：turn（换手率）/ days / syms。
- 旧 ST 过滤版 cache_full5（1500×3223）已作废，终值数字不得再用。

## 重组

大文件按 38MB（38,000,000 字节）分块——GitHub Contents API 对 41,943,040 字节的文件返回 422「file is too large」，40,545,077 字节可通过。重组顺序按字母序：

```bash
cat cache_full5_v2.npz.part00a cache_full5_v2.npz.part00b cache_full5_v2.npz.part01 > cache_full5_v2.npz
cat cache_full5_9y.npz.part00a cache_full5_9y.npz.part00b cache_full5_9y.npz.part01a cache_full5_9y.npz.part01b cache_full5_9y.npz.part02 > cache_full5_9y.npz
cat bs_aligned_v2.npz.part00 > bs_aligned_v2.npz
cat bs_aligned_9y.npz.part00 > bs_aligned_9y.npz
cat turn_aligned_v2.npz.part00 > turn_aligned_v2.npz
sha256sum cache_full5_v2.npz
# 应为 d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605
```

分块前本地已校验重组 SHA 与原件一致。

## 说明

- 只含数值型行情数组，不含令牌、密码、邮件、持仓。
- 数据截止 2026-12-08；2026-12-09/10 的 OHLC 当时本地面板缺失，见当日选股记录。
