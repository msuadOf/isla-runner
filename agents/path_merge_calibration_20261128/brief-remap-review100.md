# 简报：审核 path-merge 场景重映射表（astra high，只读，2026-12-03）

## 背景

`isla/test/path-merge/scenarios/` 下的 208 个场景按“提出要求的批次”分在 11 个目录：
- `merge-failures` 和 `merge-everything` 现在都期望合并成功，目录名表达的是当时为什么加，不是测什么能力；
- 同一能力散在多个目录，例如提前返回、退出分布在 control、merge-failures、merge-everything 三处。

Claude 起草了按能力重分为 9 组的映射表，要你审核。

- **映射表**：`/data2/baiyifan/workplace/isla-runner/agents/isarch_tests_refactor_20261203/remap-v1.md`，生成脚本在同目录 `remap-v1.py`。
- **场景源码**：`/data2/baiyifan/workplace/isla-runner/isla/test/path-merge/scenarios/`。每个 `.sail` 开头的 TOML 注释里有 `title`、`intent`、`must_merge`、`must_not_merge`、`expected_outcomes`、`join_probes`。字段含义见 `isla/test/path-merge/README.md`。

## 要审什么

1. **分组定义**：9 组的边界是否清楚、互不重叠。有没有更好的切法？例如 `registers` 和 `memory` 是否该合成“效应”，`widths` 是否该并入 `values`。
2. **逐项归属**：对照每个场景的 `intent` 和 Sail 源码，判断它主要测的能力是否就是所放的组。
   - 同时涉及多种能力的，按“让合并变难的那个成分”归类，例如提前返回加寄存器引用加格式化。
   - 列出你认为放错的，给出建议的新组和理由。
3. **成对场景的改名**：原 `X` 与 `X-merges`，后者是去掉阻碍合并成分的对照版，改为同一主干加区分后缀，例如 `read-address-symbolic`／`read-address-constant`。审核：
   - 后缀是否准确说明了两个变体的差别；
   - 两个文件是否落在同一组。
4. **重复与可删**：找出测的是同一件事的场景。例如 `symbolic-width/symbolic-read-size` 与 `merge-failures/symbolic-read-width`、`values/union-width` 与 `merge-failures/union-payload-width`。说明是真重复（可删一个）还是有差别（写出差别）。
5. **命名**：新文件名是否按功能命名、全局唯一、不带批次或计划编号。

## 规则

- 只读，不改任何文件，不跑 isarch 或矩阵。
- 读源码判断，不要只看标题。

## 报告

写到 `/data2/baiyifan/workplace/isla-runner/agents/isarch_tests_refactor_20261203/review-remap-v1.md`。中文，先写结论（总体意见、需要改的项数），再按上面 5 点分节，每条写：场景、现状、建议、理由。总时长上限 1.5 小时。
