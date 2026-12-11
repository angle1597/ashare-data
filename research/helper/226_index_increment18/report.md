# 226. 00_index增量核查十八：221–225目录存在性与索引过期量核对，缺失标未核实不猜。

- 时间: 2026-12-12 02:17 Asia/Shanghai
- 结论: 221–225五目录report全存在5/5（PAT get-file均200），00_index总数行131仍过期、确切总量未核实，无过线候选。
- 口径: 只核对既有文件/运行状态, 不跑新回测、不跑新参数挖掘; 数字不确定标未核实。
- 可复跑命令: python research/helper/226_index_increment18/run.py
- 输出: output.txt
