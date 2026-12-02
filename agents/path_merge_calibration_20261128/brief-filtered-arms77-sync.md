# 续跑 filtered-arms77：跟进主线并解决冲突

isarch 已前进到 9749c271，新合入了几项改动，其中包括 DAG 快速导出（c4dd7813，改了 src/isarch/path_cache.rs 的读取与校验，并新增 path_cache/dag_export.rs）和原子功能。本分支与它在 src/isarch/path_cache.rs 上冲突。

1. 在你的工作树执行 git merge --no-ff isarch 并解决冲突，两边的语义都要保留：schema 8 的过滤字段校验，以及 export-dag 的读取和校验。export-dag 的 golden 如果因为 schema 8 需要更新期望，就更新期望文件，并在报告里说明改了哪些字段。
2. 验收：isla-lib 库单测、isarch 二进制单测（含 path-cache、publish 和 export-dag golden）全部通过，cargo fmt 检查通过。冲突只涉及缓存读写，所以全矩阵和 SD/LOAD 都不必重跑。
3. 把结果追加到 codex-out/result-filtered-arms77.md，然后结束回合。
