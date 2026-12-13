#!/usr/bin/env python3
# 2172: 2165占位->None转换点写成2129生成器最小补丁规格+174行回归预期干跑(只规格,不改生成器)
# 2129 run.py实测(PAT拉取): "UNVERIFIED"共4处=落点调用1+模板调用2(同行两参)+LAND打印字面1; HIST174行零占位.
# 最小补丁P1-P3(规格,本项不落码到2129):
#  P1 落点行: make_row("2026-12",None,"2026-11-30",...)  # 原"UNVERIFIED"->None,仅check_date
#  P2 模板行: make_row("2027-01",None,None,leg,None,None,None,"STOP",1,...)  # 两日期占位->None
#  P3 LAND打印字面 check_date=UNVERIFIED -> check_date=None (或改 f"check_date={r['check_date']}")
#  P4 禁改: make_row签名/validate_row/判别线/权重/data_status一律不动;禁全文件全局替换
#       (data_status=="UNVERIFIED"是2159保留合法值,2165 S1);校验器不加静默转换,残留占位恒拒(2165 S2/S7).
# 回归预期: HIST174行逐行零差异;落点3+模板3仅9个日期格变;转换层日志由9->0(=改净,2165判据).
import copy, datetime
from collections import Counter
LEGS=["62","W4","PANIC"]; STOP_W={"full":0.0,"half":0.5,"nostop":1.0}
BASE_W={"CONTINUE":1.0,"HALVE":0.5,"RECOVER":0.5}
FIELDS=["check_month","check_date","ind_through","leg","sel126","sel252","f_act126","prev_state","state","w_full","w_half","w_nostop","counted","shadow_month_factor","nav_leg_full","nav_leg_half","nav_leg_nostop","nav_combo_full","nav_combo_half","nav_combo_nostop","episode_id","episode_shadow_factor","verdict","forgone_full","forgone_half","exec_executable","exec_filled","exec_slippage","half_lot_feasible","data_status","notes"]
def next_state(prev,s126,s252,f):
    if prev=="STOP": return "RECOVER" if s126>=0.98 else "STOP"
    if s126<0.94 or s252<0.96: return "STOP"
    if s126<0.98 or s252<1.00 or f<0.85: return "HALVE"
    return "CONTINUE"
def weights(st):
    if st=="STOP": return dict(STOP_W)
    w=BASE_W[st]; return {"full":w,"half":w,"nostop":w}
def make_row(cm,cd,ind,leg,s126,s252,f,prev,counted,notes=""):  # 2129原样逻辑
    if s126 is None: st,w="PENDING",{"full":None,"half":None,"nostop":None}
    else: st=next_state(prev,s126,s252,f); w=weights(st)
    row=dict.fromkeys(FIELDS)
    row.update(check_month=cm,check_date=cd,ind_through=ind,leg=leg,sel126=s126,sel252=s252,
        f_act126=f,prev_state=prev,state=st,w_full=w["full"],w_half=w["half"],
        w_nostop=w["nostop"],counted=counted,notes=notes)
    return row
def validate2129(row):  # 2129原样逻辑(不查日期格式)
    v=[]
    if list(row.keys())!=FIELDS: return ["field_set_mismatch"]
    if row["leg"] not in LEGS: v.append("bad_leg")
    if row["state"]=="PENDING":
        if row["sel126"] is not None or row["w_full"] is not None: v.append("pending_with_values")
        return v
    if row["state"]!=next_state(row["prev_state"],row["sel126"],row["sel252"],row["f_act126"]): v.append("state_path_mismatch")
    w=weights(row["state"])
    if (row["w_full"],row["w_half"],row["w_nostop"])!=(w["full"],w["half"],w["nostop"]): v.append("weight_mismatch")
    if row["check_month"]=="2026-12" and row["counted"]!=0: v.append("dec2026_retroactive_counted")
    if row["check_month"]>="2027-01" and row["counted"]!=1: v.append("future_not_counted")
    return v
def s7(row):  # 2165 S7日期条件(2159修订稿)
    for f in ("check_date","ind_through"):
        if row[f]=="UNVERIFIED": return f"REJECT:BAD_FORMAT:{f}"
    if row["state"]!="PENDING":
        if row["check_date"] is None and row["counted"]!=0: return "REJECT:MISSING:check_date"
        if row["ind_through"] is None: return "REJECT:MISSING:ind_through"
    for f in ("check_date","ind_through"):
        if row[f] is not None:
            try: datetime.date.fromisoformat(row[f])
            except Exception: return f"REJECT:BAD_FORMAT:{f}"
    return "PASS"
def convert2165(row):  # 2165 S2过渡转换层(仅两日期字段)
    r=copy.deepcopy(row); log=[]
    for f in ("check_date","ind_through"):
        if r.get(f)=="UNVERIFIED": r[f]=None; log.append(f"{f}:UNVERIFIED->None")
    return r,log
LANDING=[("62",0.9678,0.8752,0.9371,"RECOVER"),("W4",0.7738,0.9483,0.7494,"STOP"),("PANIC",0.8818,0.8780,0.8050,"STOP")]
HIST=[
('62', '2022-02-07', '2022-01-28', 0.9713, 0.7848, 1.0513, 'CONTINUE', 'STOP'),
('62', '2022-03-01', '2022-02-28', 0.9703, 0.7794, 1.051, 'STOP', 'STOP'),
('62', '2022-04-01', '2022-03-31', 0.967, 0.7566, 0.94, 'STOP', 'STOP'),
('62', '2022-05-05', '2022-04-29', 0.9793, 0.7812, 0.9413, 'STOP', 'STOP'),
('62', '2022-06-01', '2022-05-31', 0.9984, 0.7939, 0.987, 'STOP', 'RECOVER'),
('62', '2022-07-01', '2022-06-30', 0.9506, 0.8109, 0.9805, 'RECOVER', 'STOP'),
('62', '2022-08-01', '2022-07-29', 0.9558, 0.963, 0.9676, 'STOP', 'STOP'),
('62', '2022-09-01', '2022-08-31', 1.0562, 0.9991, 1.1071, 'STOP', 'RECOVER'),
('62', '2022-10-10', '2022-09-30', 1.1189, 1.0635, 1.1919, 'RECOVER', 'CONTINUE'),
('62', '2022-11-01', '2022-10-31', 1.088, 1.0756, 1.1497, 'CONTINUE', 'CONTINUE'),
('62', '2022-12-01', '2022-11-30', 1.0421, 1.1215, 1.1501, 'CONTINUE', 'CONTINUE'),
('62', '2023-01-03', '2022-12-30', 1.103, 1.0782, 1.0815, 'CONTINUE', 'CONTINUE'),
('62', '2023-02-01', '2023-01-31', 1.2327, 1.1531, 1.2345, 'CONTINUE', 'CONTINUE'),
('62', '2023-03-01', '2023-02-28', 1.1968, 1.1885, 1.1818, 'CONTINUE', 'CONTINUE'),
('62', '2023-04-03', '2023-03-31', 1.1135, 1.1941, 1.1648, 'CONTINUE', 'CONTINUE'),
('62', '2023-05-04', '2023-04-28', 1.0607, 1.1265, 1.1506, 'CONTINUE', 'CONTINUE'),
('62', '2023-06-01', '2023-05-31', 1.0175, 1.135, 1.0401, 'CONTINUE', 'CONTINUE'),
('62', '2023-07-03', '2023-06-30', 1.0409, 1.165, 1.1161, 'CONTINUE', 'CONTINUE'),
('62', '2023-08-01', '2023-07-31', 0.9914, 1.2301, 1.0748, 'CONTINUE', 'CONTINUE'),
('62', '2023-09-01', '2023-08-31', 1.1495, 1.3906, 1.1035, 'CONTINUE', 'CONTINUE'),
('62', '2023-10-09', '2023-09-28', 1.1612, 1.2362, 1.1106, 'CONTINUE', 'CONTINUE'),
('62', '2023-11-01', '2023-10-31', 1.2157, 1.2416, 1.1544, 'CONTINUE', 'CONTINUE'),
('62', '2023-12-01', '2023-11-30', 1.2113, 1.2606, 1.1918, 'CONTINUE', 'CONTINUE'),
('62', '2024-01-02', '2023-12-29', 1.1634, 1.2099, 1.1182, 'CONTINUE', 'CONTINUE'),
('62', '2024-02-01', '2024-01-31', 1.1704, 1.1627, 1.0687, 'CONTINUE', 'CONTINUE'),
('62', '2024-03-01', '2024-02-29', 0.9846, 1.1307, 0.9309, 'CONTINUE', 'CONTINUE'),
('62', '2024-04-01', '2024-03-29', 0.9091, 1.0649, 0.9284, 'CONTINUE', 'STOP'),
('62', '2024-05-06', '2024-04-30', 0.8638, 1.098, 0.8525, 'STOP', 'STOP'),
('62', '2024-06-03', '2024-05-31', 0.8598, 1.0833, 0.7953, 'STOP', 'STOP'),
('62', '2024-07-01', '2024-06-28', 0.8666, 1.065, 0.8165, 'STOP', 'STOP'),
('62', '2024-08-01', '2024-07-31', 0.862, 0.9916, 0.8386, 'STOP', 'STOP'),
('62', '2024-09-02', '2024-08-30', 0.8828, 0.9239, 0.8378, 'STOP', 'STOP'),
('62', '2024-10-08', '2024-09-30', 1.0203, 0.9011, 1.106, 'STOP', 'RECOVER'),
('62', '2024-11-01', '2024-10-31', 1.0268, 0.8897, 1.2323, 'RECOVER', 'STOP'),
('62', '2024-12-02', '2024-11-29', 1.1111, 1.0001, 1.4082, 'STOP', 'RECOVER'),
('62', '2025-01-02', '2024-12-31', 1.108, 0.9956, 1.4323, 'RECOVER', 'HALVE'),
('62', '2025-02-05', '2025-01-27', 1.1013, 0.9876, 1.3582, 'HALVE', 'HALVE'),
('62', '2025-03-03', '2025-02-28', 1.0295, 0.9288, 1.3672, 'HALVE', 'STOP'),
('62', '2025-04-01', '2025-03-31', 0.9971, 1.0588, 1.3801, 'STOP', 'RECOVER'),
('62', '2025-05-06', '2025-04-30', 1.0427, 1.1081, 1.1146, 'RECOVER', 'CONTINUE'),
('62', '2025-06-03', '2025-05-30', 1.1596, 1.1638, 1.1906, 'CONTINUE', 'CONTINUE'),
('62', '2025-07-01', '2025-06-30', 1.1409, 1.2437, 1.176, 'CONTINUE', 'CONTINUE'),
('62', '2025-08-01', '2025-07-31', 1.2445, 1.3081, 1.4073, 'CONTINUE', 'CONTINUE'),
('62', '2025-09-01', '2025-08-29', 1.2686, 1.2385, 1.4377, 'CONTINUE', 'CONTINUE'),
('62', '2025-10-09', '2025-09-30', 1.1766, 1.1437, 1.3619, 'CONTINUE', 'CONTINUE'),
('62', '2025-11-03', '2025-10-31', 1.1276, 1.1929, 1.4093, 'CONTINUE', 'CONTINUE'),
('62', '2025-12-01', '2025-11-28', 1.0467, 1.2409, 1.2511, 'CONTINUE', 'CONTINUE'),
('62', '2026-01-05', '2025-12-31', 0.9584, 1.0921, 1.124, 'CONTINUE', 'HALVE'),
('62', '2026-02-02', '2026-01-30', 0.8543, 1.1017, 1.0097, 'HALVE', 'STOP'),
('62', '2026-03-02', '2026-02-27', 0.8433, 1.0903, 1.0044, 'STOP', 'STOP'),
('62', '2026-04-01', '2026-03-31', 0.8936, 1.0784, 0.9425, 'STOP', 'STOP'),
('62', '2026-05-06', '2026-04-30', 0.9038, 1.005, 0.9819, 'STOP', 'STOP'),
('62', '2026-06-01', '2026-05-29', 0.9235, 0.9837, 0.9542, 'STOP', 'STOP'),
('62', '2026-07-01', '2026-06-30', 0.9267, 0.9646, 0.9955, 'STOP', 'STOP'),
('62', '2026-08-03', '2026-07-31', 0.9689, 0.8912, 0.9424, 'STOP', 'STOP'),
('62', '2026-09-01', '2026-08-31', 1.0506, 0.9305, 1.0365, 'STOP', 'RECOVER'),
('62', '2026-10-08', '2026-09-30', 1.0148, 0.9158, 1.0154, 'RECOVER', 'STOP'),
('62', '2026-11-02', '2026-10-30', 1.032, 0.9283, 0.986, 'STOP', 'RECOVER'),
('W4', '2022-02-07', '2022-01-28', 1.127, 1.2649, 1.2105, 'CONTINUE', 'CONTINUE'),
('W4', '2022-03-01', '2022-02-28', 1.1206, 1.272, 1.2175, 'CONTINUE', 'CONTINUE'),
('W4', '2022-04-01', '2022-03-31', 1.6236, 1.7798, 1.6848, 'CONTINUE', 'CONTINUE'),
('W4', '2022-05-05', '2022-04-29', 1.5341, 1.9258, 1.3898, 'CONTINUE', 'CONTINUE'),
('W4', '2022-06-01', '2022-05-31', 1.5223, 1.8886, 1.4253, 'CONTINUE', 'CONTINUE'),
('W4', '2022-07-01', '2022-06-30', 1.4808, 1.8371, 1.3952, 'CONTINUE', 'CONTINUE'),
('W4', '2022-08-01', '2022-07-29', 1.4808, 1.7343, 1.3952, 'CONTINUE', 'CONTINUE'),
('W4', '2022-09-01', '2022-08-31', 1.5155, 1.6679, 1.3871, 'CONTINUE', 'CONTINUE'),
('W4', '2022-10-10', '2022-09-30', 1.0565, 1.705, 0.9294, 'CONTINUE', 'CONTINUE'),
('W4', '2022-11-01', '2022-10-31', 1.1722, 1.6816, 1.0822, 'CONTINUE', 'CONTINUE'),
('W4', '2022-12-01', '2022-11-30', 0.9464, 1.4386, 0.9128, 'CONTINUE', 'HALVE'),
('W4', '2023-01-03', '2022-12-30', 0.9714, 1.4363, 0.9298, 'HALVE', 'HALVE'),
('W4', '2023-02-01', '2023-01-31', 0.9714, 1.4363, 0.9298, 'HALVE', 'HALVE'),
('W4', '2023-03-01', '2023-02-28', 0.9659, 1.5138, 0.9225, 'HALVE', 'HALVE'),
('W4', '2023-04-03', '2023-03-31', 0.9589, 1.0944, 0.9198, 'HALVE', 'HALVE'),
('W4', '2023-05-04', '2023-04-28', 0.9749, 1.126, 0.9698, 'HALVE', 'HALVE'),
('W4', '2023-06-01', '2023-05-31', 1.0921, 0.9705, 1.0912, 'HALVE', 'HALVE'),
('W4', '2023-07-03', '2023-06-30', 1.1722, 1.1386, 1.1472, 'HALVE', 'CONTINUE'),
('W4', '2023-08-01', '2023-07-31', 1.2356, 1.2002, 1.2221, 'CONTINUE', 'CONTINUE'),
('W4', '2023-09-01', '2023-08-31', 1.1861, 1.194, 1.17, 'CONTINUE', 'CONTINUE'),
('W4', '2023-10-09', '2023-09-28', 1.1895, 1.215, 1.1867, 'CONTINUE', 'CONTINUE'),
('W4', '2023-11-01', '2023-10-31', 1.3171, 1.3091, 1.3054, 'CONTINUE', 'CONTINUE'),
('W4', '2023-12-01', '2023-11-30', 1.2603, 1.3231, 1.2446, 'CONTINUE', 'CONTINUE'),
('W4', '2024-01-02', '2023-12-29', 1.1582, 1.3577, 1.1706, 'CONTINUE', 'CONTINUE'),
('W4', '2024-02-01', '2024-01-31', 1.0699, 1.3219, 1.1269, 'CONTINUE', 'CONTINUE'),
('W4', '2024-03-01', '2024-02-29', 1.1022, 1.3618, 1.189, 'CONTINUE', 'CONTINUE'),
('W4', '2024-04-01', '2024-03-29', 1.13, 1.3409, 1.2235, 'CONTINUE', 'CONTINUE'),
('W4', '2024-05-06', '2024-04-30', 1.0882, 1.469, 1.1808, 'CONTINUE', 'CONTINUE'),
('W4', '2024-06-03', '2024-05-31', 1.1513, 1.5359, 1.2382, 'CONTINUE', 'CONTINUE'),
('W4', '2024-07-01', '2024-06-28', 1.3456, 1.5367, 1.3572, 'CONTINUE', 'CONTINUE'),
('W4', '2024-08-01', '2024-07-31', 1.3111, 1.4593, 1.3317, 'CONTINUE', 'CONTINUE'),
('W4', '2024-09-02', '2024-08-30', 1.3351, 1.4295, 1.2814, 'CONTINUE', 'CONTINUE'),
('W4', '2024-10-08', '2024-09-30', 1.3178, 1.4054, 1.1971, 'CONTINUE', 'CONTINUE'),
('W4', '2024-11-01', '2024-10-31', 1.3453, 1.2508, 1.2392, 'CONTINUE', 'CONTINUE'),
('W4', '2024-12-02', '2024-11-29', 1.2102, 1.2657, 1.0898, 'CONTINUE', 'CONTINUE'),
('W4', '2025-01-02', '2024-12-31', 0.9437, 1.2416, 0.892, 'CONTINUE', 'HALVE'),
('W4', '2025-02-05', '2025-01-27', 0.9695, 1.2787, 0.9495, 'HALVE', 'HALVE'),
('W4', '2025-03-03', '2025-02-28', 0.9582, 1.2313, 0.975, 'HALVE', 'HALVE'),
('W4', '2025-04-01', '2025-03-31', 0.9128, 1.1679, 0.9601, 'HALVE', 'STOP'),
('W4', '2025-05-06', '2025-04-30', 1.0958, 1.3859, 1.0892, 'STOP', 'RECOVER'),
('W4', '2025-06-03', '2025-05-30', 1.098, 1.2621, 1.1066, 'RECOVER', 'CONTINUE'),
('W4', '2025-07-01', '2025-06-30', 1.0838, 1.1403, 1.1184, 'CONTINUE', 'CONTINUE'),
('W4', '2025-08-01', '2025-07-31', 1.039, 1.0089, 1.0486, 'CONTINUE', 'CONTINUE'),
('W4', '2025-09-01', '2025-08-29', 1.0634, 1.0205, 1.0603, 'CONTINUE', 'CONTINUE'),
('W4', '2025-10-09', '2025-09-30', 1.3406, 1.2379, 1.3171, 'CONTINUE', 'CONTINUE'),
('W4', '2025-11-03', '2025-10-31', 1.2313, 1.2379, 1.2838, 'CONTINUE', 'CONTINUE'),
('W4', '2025-12-01', '2025-11-28', 1.1639, 1.2779, 1.165, 'CONTINUE', 'CONTINUE'),
('W4', '2026-01-05', '2025-12-31', 1.1791, 1.2779, 1.1527, 'CONTINUE', 'CONTINUE'),
('W4', '2026-02-02', '2026-01-30', 1.1362, 1.1398, 1.1111, 'CONTINUE', 'CONTINUE'),
('W4', '2026-03-02', '2026-02-27', 1.1174, 1.1882, 1.1155, 'CONTINUE', 'CONTINUE'),
('W4', '2026-04-01', '2026-03-31', 1.4807, 1.598, 1.4694, 'CONTINUE', 'CONTINUE'),
('W4', '2026-05-06', '2026-04-30', 1.2013, 1.6774, 1.2271, 'CONTINUE', 'CONTINUE'),
('W4', '2026-06-01', '2026-05-29', 1.2145, 1.372, 1.2396, 'CONTINUE', 'CONTINUE'),
('W4', '2026-07-01', '2026-06-30', 0.9824, 1.1434, 1.0122, 'CONTINUE', 'CONTINUE'),
('W4', '2026-08-03', '2026-07-31', 0.9616, 1.0925, 1.0152, 'CONTINUE', 'HALVE'),
('W4', '2026-09-01', '2026-08-31', 1.0763, 1.2027, 1.1418, 'HALVE', 'CONTINUE'),
('W4', '2026-10-08', '2026-09-30', 0.7862, 1.1162, 0.8436, 'CONTINUE', 'STOP'),
('W4', '2026-11-02', '2026-10-30', 0.7838, 0.9503, 0.7928, 'STOP', 'STOP'),
('PANIC', '2022-02-07', '2022-01-28', 1.1151, 1.0959, 1.256, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-03-01', '2022-02-28', 0.9846, 1.1064, 1.0784, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-04-01', '2022-03-31', 1.0415, 1.1574, 1.1427, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-05-05', '2022-04-29', 1.0031, 1.1159, 0.97, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-06-01', '2022-05-31', 1.056, 1.1802, 1.0315, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-07-01', '2022-06-30', 1.056, 1.1802, 1.0315, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-08-01', '2022-07-29', 1.0376, 1.1597, 1.0054, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-09-01', '2022-08-31', 1.0265, 1.0107, 0.9695, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-10-10', '2022-09-30', 1.0619, 1.085, 0.9543, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-11-01', '2022-10-31', 1.0404, 1.1048, 1.0018, 'CONTINUE', 'CONTINUE'),
('PANIC', '2022-12-01', '2022-11-30', 1.0761, 1.1364, 1.1201, 'CONTINUE', 'CONTINUE'),
('PANIC', '2023-01-03', '2022-12-30', 1.0761, 1.1364, 1.1201, 'CONTINUE', 'CONTINUE'),
('PANIC', '2023-02-01', '2023-01-31', 1.0952, 1.1364, 1.1492, 'CONTINUE', 'CONTINUE'),
('PANIC', '2023-03-01', '2023-02-28', 1.0952, 1.1344, 1.1492, 'CONTINUE', 'CONTINUE'),
('PANIC', '2023-04-03', '2023-03-31', 1.0334, 1.1262, 1.113, 'CONTINUE', 'CONTINUE'),
('PANIC', '2023-05-04', '2023-04-28', 1.0234, 1.1141, 1.1238, 'CONTINUE', 'CONTINUE'),
('PANIC', '2023-06-01', '2023-05-31', 0.9766, 1.051, 0.9948, 'CONTINUE', 'HALVE'),
('PANIC', '2023-07-03', '2023-06-30', 0.9766, 1.051, 0.9948, 'HALVE', 'HALVE'),
('PANIC', '2023-08-01', '2023-07-31', 0.9766, 1.0695, 0.9948, 'HALVE', 'HALVE'),
('PANIC', '2023-09-01', '2023-08-31', 0.9766, 1.0695, 0.9948, 'HALVE', 'HALVE'),
('PANIC', '2023-10-09', '2023-09-28', 0.9766, 1.0092, 0.9948, 'HALVE', 'HALVE'),
('PANIC', '2023-11-01', '2023-10-31', 0.9766, 1.0092, 0.9948, 'HALVE', 'HALVE'),
('PANIC', '2023-12-01', '2023-11-30', 1.0, 0.9766, 1.0, 'HALVE', 'HALVE'),
('PANIC', '2024-01-02', '2023-12-29', 1.0079, 0.9843, 1.0333, 'HALVE', 'HALVE'),
('PANIC', '2024-02-01', '2024-01-31', 0.9421, 0.92, 0.8997, 'HALVE', 'STOP'),
('PANIC', '2024-03-01', '2024-02-29', 0.9268, 0.9051, 0.9196, 'STOP', 'STOP'),
('PANIC', '2024-04-01', '2024-03-29', 0.9226, 0.901, 0.9467, 'STOP', 'STOP'),
('PANIC', '2024-05-06', '2024-04-30', 0.9952, 0.9719, 1.1105, 'STOP', 'RECOVER'),
('PANIC', '2024-06-03', '2024-05-31', 0.9952, 0.9952, 1.1105, 'RECOVER', 'HALVE'),
('PANIC', '2024-07-01', '2024-06-28', 1.0205, 1.0205, 1.0772, 'HALVE', 'CONTINUE'),
('PANIC', '2024-08-01', '2024-07-31', 1.0395, 1.0205, 1.097, 'CONTINUE', 'CONTINUE'),
('PANIC', '2024-09-02', '2024-08-30', 1.0973, 1.0205, 1.1916, 'CONTINUE', 'CONTINUE'),
('PANIC', '2024-10-08', '2024-09-30', 1.106, 1.0205, 1.1378, 'CONTINUE', 'CONTINUE'),
('PANIC', '2024-11-01', '2024-10-31', 0.9972, 0.9455, 1.0246, 'CONTINUE', 'STOP'),
('PANIC', '2024-12-02', '2024-11-29', 1.0969, 1.0916, 1.1081, 'STOP', 'RECOVER'),
('PANIC', '2025-01-02', '2024-12-31', 1.0465, 1.0679, 1.0959, 'RECOVER', 'CONTINUE'),
('PANIC', '2025-02-05', '2025-01-27', 1.0621, 1.104, 1.1472, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-03-03', '2025-02-28', 1.0621, 1.2687, 1.1472, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-04-01', '2025-03-31', 1.093, 1.2089, 1.2417, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-05-06', '2025-04-30', 1.184, 1.2134, 1.411, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-06-03', '2025-05-30', 0.9855, 1.1249, 1.1392, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-07-01', '2025-06-30', 1.0563, 1.0638, 1.1773, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-08-01', '2025-07-31', 1.0329, 1.097, 1.1766, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-09-01', '2025-08-29', 1.0329, 1.097, 1.1766, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-10-09', '2025-09-30', 1.0037, 1.097, 1.0871, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-11-03', '2025-10-31', 1.0, 1.125, 1.0, 'CONTINUE', 'CONTINUE'),
('PANIC', '2025-12-01', '2025-11-28', 1.0194, 1.0298, 1.0431, 'CONTINUE', 'CONTINUE'),
('PANIC', '2026-01-05', '2025-12-31', 1.036, 1.0944, 1.07, 'CONTINUE', 'CONTINUE'),
('PANIC', '2026-02-02', '2026-01-30', 0.985, 0.9891, 1.0375, 'CONTINUE', 'HALVE'),
('PANIC', '2026-03-02', '2026-02-27', 0.9691, 1.001, 1.0631, 'HALVE', 'HALVE'),
('PANIC', '2026-04-01', '2026-03-31', 0.9805, 0.9841, 1.1021, 'HALVE', 'HALVE'),
('PANIC', '2026-05-06', '2026-04-30', 0.9957, 1.0, 1.1424, 'HALVE', 'CONTINUE'),
('PANIC', '2026-06-01', '2026-05-29', 0.9957, 0.9957, 1.1424, 'CONTINUE', 'HALVE'),
('PANIC', '2026-07-01', '2026-06-30', 0.9303, 0.9638, 0.9619, 'HALVE', 'STOP'),
('PANIC', '2026-08-03', '2026-07-31', 0.9215, 0.9237, 0.9006, 'STOP', 'STOP'),
('PANIC', '2026-09-01', '2026-08-31', 1.0044, 0.9734, 1.0308, 'STOP', 'RECOVER'),
('PANIC', '2026-10-08', '2026-09-30', 0.979, 0.9591, 0.9658, 'RECOVER', 'STOP'),
('PANIC', '2026-11-02', '2026-10-30', 0.8756, 0.8718, 0.776, 'STOP', 'STOP')
]

# ---- 补丁前(2129现状) vs 补丁后(P1/P2规格) ----
hist_pre=[make_row(c[:7],c,ind,leg,a,b,f,prev,0,"hist_dryrun_not_shadow_sample") for leg,c,ind,a,b,f,prev,_ in HIST]
hist_post=[make_row(c[:7],c,ind,leg,a,b,f,prev,0,"hist_dryrun_not_shadow_sample") for leg,c,ind,a,b,f,prev,_ in HIST]  # P1/P2不触HIST构造,独立重生成逐格验
land_pre=[make_row("2026-12","UNVERIFIED","2026-11-30",leg,a,b,f,prev,0,"landing_recorded_not_counted_2124") for leg,a,b,f,prev in LANDING]
land_post=[make_row("2026-12",None,"2026-11-30",leg,a,b,f,prev,0,"landing_recorded_not_counted_2124") for leg,a,b,f,prev in LANDING]
jan_pre=[make_row("2027-01","UNVERIFIED","UNVERIFIED",leg,None,None,None,"STOP",1,"first_counted_shadow_month_indicators_pending") for leg in LEGS]
jan_post=[make_row("2027-01",None,None,leg,None,None,None,"STOP",1,"first_counted_shadow_month_indicators_pending") for leg in LEGS]
pre,post=hist_pre+land_pre+jan_pre,hist_post+land_post+jan_post
def ph(rows): return sum(r[f]=="UNVERIFIED" for r in rows for f in ("check_date","ind_through"))
diff=[(i,f) for i,(a,b) in enumerate(zip(pre,post)) for f in FIELDS if a[f]!=b[f]]
months={leg:Counter(r["state"] for r in hist_post if r["leg"]==leg) for leg in LEGS}
print(f"PATCH2172 P1 landing check_date UNVERIFIED->None x3; P2 jan2027 check_date+ind_through UNVERIFIED->None x3rows; P3 LAND print literal; P4 no-global-replace/no-validator-conversion")
print(f"REG2172 hist_rows={len(hist_post)} hist_placeholder_pre={ph(hist_pre)} hist_diff_cells={sum(1 for i,f in diff if i<174)} state_regen_match={all(r['state']==h[7] for r,h in zip(hist_post,HIST))} violations2129={sum(bool(validate2129(r)) for r in hist_post)} stop_leg_months={sum(months[l]['STOP'] for l in LEGS)}/174")
for leg in LEGS: print(f"REG2172 {leg} CONT/HALVE/STOP/RECOVER={months[leg]['CONTINUE']}/{months[leg]['HALVE']}/{months[leg]['STOP']}/{months[leg]['RECOVER']}")
print(f"REG2172 placeholder_cells pre={ph(pre)}(hist{ph(hist_pre)}+land{ph(land_pre)}+jan{ph(jan_pre)}) post={ph(post)} diff_cells_total={len(diff)} diff_fields={sorted(set(f for _,f in diff))} diff_rows={sorted(set(i for i,_ in diff))}")
for r in land_post: print(f"LAND2172 {r['leg']} check_date={r['check_date']} ind_through={r['ind_through']} state={r['state']} counted={r['counted']} validate2129={validate2129(r)} s7={s7(r)}")
for r in jan_post: print(f"TEMPLATE2172 2027-01 {r['leg']} check_date={r['check_date']} ind_through={r['ind_through']} state={r['state']} counted={r['counted']} validate2129={validate2129(r)} s7={s7(r)}")
conv_pre=[convert2165(r) for r in pre]; conv_post=[convert2165(r) for r in post]
print(f"EQUIV2172 convert2165(pre)==post:{[r for r,_ in conv_pre]==post} log_pre={sum(len(l) for _,l in conv_pre)} log_post={sum(len(l) for _,l in conv_post)} (log_post=0即生成器改净,2165判据)")
print(f"S7PRE2172 land_pre={[s7(r) for r in land_pre]} jan_pre={[s7(r) for r in jan_pre]} (补丁前残留占位恒拒,属预期)")
checks=[]
def ck(n,c,d=""): checks.append(bool(c)); print(f"{'PASS' if c else 'FAIL'} {n} {d}")
ck("hist174_zero_placeholder_zero_diff",len(hist_post)==174 and ph(hist_pre)==0 and not [1 for i,f in diff if i<174])
ck("hist_state_regen_and_violations0",all(r["state"]==h[7] for r,h in zip(hist_post,HIST)) and not any(validate2129(r) for r in hist_post))
ck("hist_months_stop33_unchanged",[(months[l]["CONTINUE"],months[l]["HALVE"],months[l]["STOP"],months[l]["RECOVER"]) for l in LEGS]==[(26,3,22,7),(43,11,3,1),(34,13,8,3)] and sum(months[l]["STOP"] for l in LEGS)==33)
ck("placeholder_9_to_0",ph(pre)==9 and ph(land_pre)==3 and ph(jan_pre)==6 and ph(post)==0)
ck("diff_scope_only_9_date_cells",len(diff)==9 and set(f for _,f in diff)=={"check_date","ind_through"} and set(i for i,_ in diff)=={174,175,176,177,178,179})
ck("land_post_none_stop_counted0_s7pass",all(r["check_date"] is None and r["ind_through"]=="2026-11-30" and r["state"]=="STOP" and r["counted"]==0 and not validate2129(r) and s7(r)=="PASS" for r in land_post))
ck("jan_post_double_none_pending_counted1_s7pass",all(r["check_date"] is None and r["ind_through"] is None and r["state"]=="PENDING" and r["counted"]==1 and not validate2129(r) and s7(r)=="PASS" for r in jan_post))
ck("patch_equiv_2165_S2_conversion",[r for r,_ in conv_pre]==post and sum(len(l) for _,l in conv_pre)==9)
ck("post_conversion_log_zero_clean",sum(len(l) for _,l in conv_post)==0)
ck("pre_residual_placeholder_s7_reject",all(s7(r)=="REJECT:BAD_FORMAT:check_date" for r in land_pre+jan_pre))
ck("weights_state_counted_unchanged_180",all((a["state"],a["w_full"],a["w_half"],a["w_nostop"],a["counted"])==(b["state"],b["w_full"],b["w_half"],b["w_nostop"],b["counted"]) for a,b in zip(pre,post)) and len(pre)==180)
ck("data_status_untouched_none",all(r["data_status"] is None for r in pre+post))
syn=dict(jan_post[0]); syn["data_status"]="UNVERIFIED"; syn2,log=convert2165(syn)
ck("no_global_replace_data_status_legal_kept",syn2["data_status"]=="UNVERIFIED" and log==[])
bad=dict(land_post[0]); bad["counted"]=1
ck("patch_no_manufactured_pass_counted1_missing",s7(bad)=="REJECT:MISSING:check_date")
bad2=dict(land_post[0]); bad2["ind_through"]=None
ck("land_ind_through_none_missing",s7(bad2)=="REJECT:MISSING:ind_through")
ck("2129_validator_blind_to_dates_patch_needed_for_2159",not any(validate2129(r) for r in land_pre+jan_pre))  # 现校验器不查日期,补丁价值在2159/2165口径
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
assert all(checks)
