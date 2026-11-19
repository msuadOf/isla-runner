### 最终v4默认对照

| 输入/选项 | 根成功/已结束（%） | 失败根分布 | 正常/异常终态 | 正常/异常终态每分钟 | RSS峰GiB | 深度最大 | 真实check数 / P50 / P95 / 最大秒 |
|---|---:|---|---:|---:|---:|---:|---|
| final30_new_load | 117/225（52.0） | region_escaped:81, solver_unknown:23, state_effect:4 | 0/7 | 0.00/14.00 | 2.542 | 6 | 1040 / 0.0018 / 0.1096 / 8.6330 |
| final30_new_store | 119/226（52.7） | exit:2, region_escaped:76, solver_unknown:24, state_effect:5 | 0/11 | 0.00/22.00 | 2.313 | 6 | 1008 / 0.0013 / 0.0664 / 6.7040 |
| final30_old_load | 118/223（52.9） | region_escaped:76, solver_unknown:23, state_effect:6 | 0/8 | 0.00/16.00 | 2.302 | 6 | 1015 / 0.0012 / 0.0746 / 6.3940 |
| final30_old_store | 114/218（52.3） | region_escaped:74, solver_unknown:24, state_effect:6 | 0/9 | 0.00/18.00 | 2.521 | 6 | 979 / 0.0013 / 0.0984 / 7.9996 |

### v1旧新默认120秒

| 输入/选项 | 根成功/已结束（%） | 失败根分布 | 正常/异常终态 | 正常/异常终态每分钟 | RSS峰GiB | 深度最大 | 真实check数 / P50 / P95 / 最大秒 |
|---|---:|---|---:|---:|---:|---:|---|
| s120r2_new_load | 171/276（62.0） | region_escaped:74, solver_unknown:23, state_effect:8 | 0/10 | 0.00/5.00 | 8.101 | 6 | 1050 / 0.0012 / 0.1144 / 59.0412 |
| s120r2_new_store | 169/274（61.7） | region_escaped:76, solver_unknown:24, state_effect:5 | 0/11 | 0.00/5.50 | 7.952 | 6 | 1006 / 0.0013 / 0.1217 / 55.9992 |
| s120r2_old_load | 166/272（61.0） | region_escaped:76, solver_unknown:23, state_effect:7 | 0/9 | 0.00/4.50 | 8.358 | 6 | 1050 / 0.0015 / 0.1259 / 55.5123 |
| s120r2_old_store | 170/279（60.9） | exit:2, region_escaped:76, solver_unknown:24, state_effect:7 | 1/13 | 0.50/6.50 | 8.079 | 6 | 1041 / 0.0013 / 0.1304 / 59.6382 |

### v1旧新默认30秒

| 输入/选项 | 根成功/已结束（%） | 失败根分布 | 正常/异常终态 | 正常/异常终态每分钟 | RSS峰GiB | 深度最大 | 真实check数 / P50 / P95 / 最大秒 |
|---|---:|---|---:|---:|---:|---:|---|
| s30_new_load | 121/227（53.3） | region_escaped:75, solver_unknown:23, state_effect:8 | 0/11 | 0.00/22.00 | 2.173 | 6 | 1037 / 0.0011 / 0.0650 / 6.0393 |
| s30_new_store | 110/212（51.9） | exit:2, region_escaped:69, solver_unknown:24, state_effect:7 | 1/8 | 2.00/16.00 | 2.566 | 6 | 946 / 0.0014 / 0.1060 / 9.7324 |
| s30_old_load | 116/219（53.0） | region_escaped:75, solver_unknown:23, state_effect:5 | 0/6 | 0.00/12.00 | 2.159 | 6 | 995 / 0.0012 / 0.0754 / 6.6753 |
| s30_old_store | 113/217（52.1） | exit:4, region_escaped:69, solver_unknown:24, state_effect:7 | 1/8 | 2.00/16.00 | 2.659 | 6 | 970 / 0.0012 / 0.0930 / 9.9051 |

### v1深度单变量30秒（步数8192）

| 输入/选项 | 根成功/已结束（%） | 失败根分布 | 正常/异常终态 | 正常/异常终态每分钟 | RSS峰GiB | 深度最大 | 真实check数 / P50 / P95 / 最大秒 |
|---|---:|---|---:|---:|---:|---:|---|
| depth_d32_load | 120/230（52.2） | exit:2, region_escaped:80, solver_unknown:23, state_effect:5 | 0/10 | 0.00/20.00 | 2.345 | 6 | 1062 / 0.0014 / 0.0753 / 10.4249 |
| depth_d32_store | 118/223（52.9） | region_escaped:73, solver_unknown:24, state_effect:8 | 0/11 | 0.00/22.00 | 2.330 | 6 | 983 / 0.0012 / 0.0830 / 10.0003 |
| depth_d64_load | 117/225（52.0） | exit:2, region_escaped:77, solver_unknown:23, state_effect:6 | 1/7 | 2.00/14.00 | 2.451 | 6 | 1038 / 0.0013 / 0.0789 / 10.6377 |
| depth_d64_store | 119/222（53.6） | region_escaped:71, solver_unknown:24, state_effect:8 | 0/11 | 0.00/22.00 | 2.136 | 6 | 974 / 0.0012 / 0.0705 / 2.2896 |
| depth_unlimited_load | 119/223（53.4） | region_escaped:73, solver_unknown:23, state_effect:8 | 0/9 | 0.00/18.00 | 2.260 | 6 | 1024 / 0.0011 / 0.0595 / 6.6208 |
| depth_unlimited_store | 117/220（53.2） | region_escaped:70, solver_unknown:24, state_effect:9 | 0/9 | 0.00/18.00 | 2.387 | 6 | 980 / 0.0011 / 0.0662 / 5.9431 |

### v2范围义务30秒

| 输入/选项 | 根成功/已结束（%） | 失败根分布 | 正常/异常终态 | 正常/异常终态每分钟 | RSS峰GiB | 深度最大 | 真实check数 / P50 / P95 / 最大秒 |
|---|---:|---|---:|---:|---:|---:|---|
| range30_off_load | 119/223（53.4） | region_escaped:73, solver_unknown:23, state_effect:8 | 0/9 | 0.00/18.00 | 2.158 | 6 | 1021 / 0.0012 / 0.0727 / 2.1278 |
| range30_off_store | 116/218（53.2） | region_escaped:72, solver_unknown:24, state_effect:6 | 0/8 | 0.00/16.00 | 2.357 | 6 | 964 / 0.0011 / 0.0669 / 6.6512 |
| range30_on_load | 133/223（59.6） | exit:2, region_escaped:69, solver_unknown:9, state_effect:10 | 1/11 | 2.00/22.00 | 3.321 | 6 | 1053 / 0.0019 / 2.1031 / 9.4415 |
| range30_on_store | 112/205（54.6） | exit:6, region_escaped:62, solver_unknown:12, state_effect:13 | 4/10 | 8.00/20.00 | 4.370 | 6 | 947 / 0.0017 / 2.6476 / 7.9930 |

### v3构造子义务30秒

| 输入/选项 | 根成功/已结束（%） | 失败根分布 | 正常/异常终态 | 正常/异常终态每分钟 | RSS峰GiB | 深度最大 | 真实check数 / P50 / P95 / 最大秒 |
|---|---:|---|---:|---:|---:|---:|---|
| ctor30_off_load | 115/220（52.3） | region_escaped:78, solver_unknown:23, state_effect:4 | 0/8 | 0.00/16.00 | 2.462 | 6 | 1012 / 0.0013 / 0.0709 / 9.9111 |
| ctor30_off_store | 119/222（53.6） | region_escaped:70, solver_unknown:24, state_effect:9 | 0/11 | 0.00/22.00 | 2.164 | 6 | 965 / 0.0012 / 0.0716 / 0.5962 |
| ctor30_on_load | 119/230（51.7） | exit:2, region_escaped:82, solver_unknown:23, state_effect:4 | 0/9 | 0.00/18.00 | 2.433 | 6 | 1061 / 0.0012 / 0.0806 / 8.5602 |
| ctor30_on_store | 118/222（53.2） | region_escaped:72, solver_unknown:24, state_effect:8 | 0/10 | 0.00/20.00 | 2.307 | 6 | 987 / 0.0012 / 0.0708 / 6.0624 |

### 新诊断的来源计数

此表查询次数为defer内被拦截或转义务的调用次数；根拒绝用上表root计数，二者不能混用。

- regionutil_ctor30_off_load: [{"key": {"purpose": "general", "location": {"file": 35, "line1": 283, "char1": 9, "line2": 283, "char2": 32}}, "count": 9}, {"key": {"purpose": "range_proof", "location": {"file": 75, "line1": 87, "char1": 31, "line2": 87, "char2": 63}}, "count": 14}]
- regionutil_ctor30_off_store: [{"key": {"purpose": "general", "location": {"file": 35, "line1": 283, "char1": 9, "line2": 283, "char2": 32}}, "count": 12}, {"key": {"purpose": "range_proof", "location": {"file": 75, "line1": 87, "char1": 31, "line2": 87, "char2": 63}}, "count": 12}]
- regionutil_ctor30_on_load: [{"key": {"purpose": "general", "location": {"file": 35, "line1": 283, "char1": 9, "line2": 283, "char2": 32}}, "count": 9}, {"key": {"purpose": "range_proof", "location": {"file": 75, "line1": 87, "char1": 31, "line2": 87, "char2": 63}}, "count": 14}]
- regionutil_ctor30_on_store: [{"key": {"purpose": "general", "location": {"file": 35, "line1": 283, "char1": 9, "line2": 283, "char2": 32}}, "count": 12}, {"key": {"purpose": "range_proof", "location": {"file": 75, "line1": 87, "char1": 31, "line2": 87, "char2": 63}}, "count": 12}]
- regionutil_range30_off_load: [{"key": {"purpose": "general", "location": {"file": 35, "line1": 283, "char1": 9, "line2": 283, "char2": 32}}, "count": 9}, {"key": {"purpose": "range_proof", "location": {"file": 75, "line1": 87, "char1": 31, "line2": 87, "char2": 63}}, "count": 14}]
- regionutil_range30_off_store: [{"key": {"purpose": "general", "location": {"file": 35, "line1": 283, "char1": 9, "line2": 283, "char2": 32}}, "count": 12}, {"key": {"purpose": "range_proof", "location": {"file": 75, "line1": 87, "char1": 31, "line2": 87, "char2": 63}}, "count": 12}]
- regionutil_range30_on_load: [{"key": {"purpose": "general", "location": {"file": 35, "line1": 283, "char1": 9, "line2": 283, "char2": 32}}, "count": 9}, {"key": {"purpose": "model_or_general", "location": {"file": 75, "line1": 87, "char1": 27, "line2": 87, "char2": 63}}, "count": 14}, {"key": {"purpose": "range_obligation", "location": {"file": 75, "line1": 87, "char1": 31, "line2": 87, "char2": 63}}, "count": 14}]
- regionutil_range30_on_store: [{"key": {"purpose": "general", "location": {"file": 35, "line1": 283, "char1": 9, "line2": 283, "char2": 32}}, "count": 12}, {"key": {"purpose": "model_or_general", "location": {"file": 75, "line1": 87, "char1": 27, "line2": 87, "char2": 63}}, "count": 12}, {"key": {"purpose": "range_obligation", "location": {"file": 75, "line1": 87, "char1": 31, "line2": 87, "char2": 63}}, "count": 12}]
- regionutil_s120r2_new_load: [{"key": {"purpose": "general", "location": {"file": 35, "line1": 283, "char1": 9, "line2": 283, "char2": 32}}, "count": 9}, {"key": {"purpose": "range_proof", "location": {"file": 75, "line1": 87, "char1": 31, "line2": 87, "char2": 63}}, "count": 14}]
- regionutil_s120r2_new_store: [{"key": {"purpose": "general", "location": {"file": 35, "line1": 283, "char1": 9, "line2": 283, "char2": 32}}, "count": 12}, {"key": {"purpose": "range_proof", "location": {"file": 75, "line1": 87, "char1": 31, "line2": 87, "char2": 63}}, "count": 12}]
- regionutil_s120r2_old_load: [{"key": {"purpose": "general", "location": {"file": 35, "line1": 283, "char1": 9, "line2": 283, "char2": 32}}, "count": 9}, {"key": {"purpose": "range_proof", "location": {"file": 75, "line1": 87, "char1": 31, "line2": 87, "char2": 63}}, "count": 14}]
- regionutil_s120r2_old_store: [{"key": {"purpose": "general", "location": {"file": 35, "line1": 283, "char1": 9, "line2": 283, "char2": 32}}, "count": 12}, {"key": {"purpose": "range_proof", "location": {"file": 75, "line1": 87, "char1": 31, "line2": 87, "char2": 63}}, "count": 12}]
