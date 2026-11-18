# 拷贝并加载一次缓存

本轮只验证 `public-4090server`，即 `baiyifan@192.168.221.161`，实际独立目录 `~/isla-cache-20261112-2008`。没有使用或修改 scheduler。两份缓存均为 partial；本轮远端只加载 LOAD。

实际执行入口为 [remote-load.py](remote-load.py)：脚本只启动一次 Rust isarch 并记录命令、退出码和墙钟；路径恢复及 judge 全在 Rust 中。结果在 [remote/load/](remote/load/)，完整命令在 [command.json](remote/load/command.json)。

已测结果：退出 0，整次运行 24.943 秒，148 条路径恢复，JSON / bin 交叉检查通过，12 个检查输入认证通过；与本机的类身份及后态逐字段一致。完整守卫类集合未验证。远端 glibc 2.35，本机 2.43，因此使用随包动态加载器和运行库，没有改远端系统库。

下面从仓库根目录复制到**新目录**后再运行。已有目录里的 `remote-load/` 不会被覆盖，重复实验须换一个新的 `REMOTE_CACHE`：

```sh
TASK_CACHE=agents/fuzz_strategy_20261112/exp/cache
REMOTE_HOST=baiyifan@192.168.221.161
REMOTE_CACHE=isla-cache-20261112-replay-01

ssh -o BatchMode=yes -o ConnectTimeout=10 "$REMOTE_HOST" "mkdir -p '$REMOTE_CACHE'"
rsync -a "$TASK_CACHE/bin" "$TASK_CACHE/inputs" "$TASK_CACHE/load" \
  "$TASK_CACHE/store" "$TASK_CACHE/remote-load.py" "$REMOTE_HOST:$REMOTE_CACHE/"
ssh -o BatchMode=yes -o ConnectTimeout=10 "$REMOTE_HOST" \
  "python3 '$REMOTE_CACHE/remote-load.py'"
rsync -a "$REMOTE_HOST:$REMOTE_CACHE/remote-load/" "$TASK_CACHE/remote/replay-01/"
```

同时复制 JSON 和 bin 是有意的：当前 manifest 声明两种格式，加载器会先检查所有声明文件存在，`--path-cache-crosscheck` 也会读取 JSON。只拷 `paths.bin` 或只拷整个 `samples.bin` 都不满足当前入口。

另一目标 `baiyifan@192.168.103.89` 可用相同命令形态替换 `REMOTE_HOST`，但本轮未连接或验证；不把一台验证外推到另一台。STORE 已复制，但本机认证失败，本轮未在远端继续运行它。
