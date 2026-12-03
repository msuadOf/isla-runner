# 跨函数汇合：现状与候选（2026-12-03）

用户 12-03 的想法：汇合点不必在被调函数的出口 `end`，也可以放到函数体外、调用方的某处。

## 一、现在已经有的跨函数汇合

都是“被调函数出口合不了”时，才把汇合推迟到调用方：

| 情形 | 为什么出口合不了 | 实际汇合点 | 实现 | 场景 |
| --- | --- | --- | --- | --- |
| 一臂正常返回，一臂抛异常，调用方 `try/catch` 接住 | 两臂离开被调函数的方式不同 | 调用方 `catch` 之后的公共续接 | `region_merge/exception_continuation.rs` | `merge-everything/caught-exception-at-caller` |
| 两臂返回值位宽不同 | 位宽不同不能合成一个值 | 调用方最后一次使用这个临时值处 | `region_merge/consumer_continuation.rs` | `width/*` 一批 |
| 两臂留下不同的字符串，调用方随后覆盖它 | 字符串不能合并 | 字符串不再存活的位置 | `region_merge/top_level_continuation.rs` | `merge-failures/top-level-dead-string-split` |

`.shape` 第四稿已经能写这类汇合：位置是“函数:行”，分叉在被调函数里，汇合可以在调用方，嵌套结构不要求分叉和汇合在同一个函数里。

## 二、还没有的候选：调用方马上按返回值分支

**最简例子**（即现有场景 `values/callee-result-match` 的骨架）：

```sail
union Result = { Ok : bits(8), Err : unit }

function access(x : bits(2)) -> Result =
  if x == 0b00 then Ok(0x30)               // @fork is-00
  else if x == 0b10 then Ok(0x50)          // @fork is-10
  else Err()

function prop(x : bits(2)) -> bool = {
  path_x = x;
  let result = access(x);
  let value : bits(8) = match result {     // @fork result-kind
    Ok(data) => data,
    Err()    => 0xEE
  };
  write_and_check(value, x)                // @join after-match
}
```

**现在的做法**：先在 `access` 的出口合并，再在调用方重新分开。
- `result` 合成 `ite(x==00, Ok(0x30), ite(x==10, Ok(0x50), Err()))`；
- 调用方的 `match` 要对这个合并值的构造子标签重新求解分叉，又分成 Ok、Err 两臂；
- 到 `write_and_check` 前再合并一次。

```kdl
fork is-00 at="access:5" { arm "(= path_x #b00)"; arm "(not (= path_x #b00))" { fork is-10 at="access:6" { arm "(= path_x #b10)"; arm "(not (= path_x #b10))" } } }
join access-return at="access:end"
fork result-kind at="prop:12" { arm "(or (= path_x #b00) (= path_x #b10))"; arm "(or (= path_x #b01) (= path_x #b11))" }
join after-match at="prop:16"
```

**候选做法**：被调函数出口先不合，各臂带着具体的 `Ok`／`Err` 回到调用方。`match` 在每一臂里都是确定的，不用求解；所有臂在 `match` 之后一次合并。

```kdl
fork is-00 at="access:5" { arm "(= path_x #b00)"; arm "(not (= path_x #b00))" { fork is-10 at="access:6" { arm "(= path_x #b10)"; arm "(not (= path_x #b10))" } } }
join after-match at="prop:16"
```

**省下的**：一次汇合（造 `ite` 并联合 union），以及调用方重新分叉的求解，每个 `match` 臂一次 SAT 查询。

**付出的**：`access` 返回到 `match` 之间的调用方代码要按臂各执行一次。只有调用方“很快就按返回值分支”时才划算；中间隔着大段计算时，反而比现在多执行。

## 三、有没有必要

- **正确性上不需要**：两种做法交付的路径语义相同，`.shape` 的期望会不同（汇合点位置不同）。
- **性能上可能有价值**：RISC-V 模型里这种模式很常见。例如地址翻译返回成功／失败、访存返回值／异常，调用方都是马上 `match` 结果，两臂后续差别很大，往往到指令末尾才汇合。现在每个这样的调用都是先合再分。
- **先量再做**：值不值得做，取决于冻结 SD／LOAD 里“被调函数出口合并后，调用方随即对合并值重新分叉”的次数和这部分耗时。量的办法是在合并诊断里统计：出口合并产生的值，在调用方第一个分支点被拆开的次数，以及对应的 SAT 查询耗时。数量级可观（例如占分叉查询的一成以上）再实现；否则不做。

## 四、结论（用户 12-03）

第二节的候选**不做**。符号执行到被调函数出口时，并不知道调用方后面会不会马上按返回值分支；如果一律推迟到调用方合并，调用方的代码会按臂重复执行，浪费更多。第一节已有的推迟汇合机制保留，那些都是出口确实合不了才推迟的。
