//! 草稿（Claude 手写，未编译、未运行）：区域嵌套任意深度下，内层失败后的局部化与外层合并。
//!
//! 交给 Codex 完善：放到 isla-lib/src/executor/tests/region_any_depth_tests.rs，并在 executor.rs 的测试模块列表里加
//! `mod region_any_depth_tests;`。仿照同目录 nested_merge_failure_tests.rs 的写法：
//! - 复用其中的 Program、Strategy、strategies()、observe、Observation、copy_return、string_region、input、
//!   empty_shared_state、paths_with_state、equivalent_paths；若它们是私有的，改成 pub(super)，不要复制一份。
//! - 失败注入用 crate::smt::test_queries::with_results / with_unknown_purposes；配置在进程内冻结，需要子进程
//!   重跑自己（参照 partial_commit_unknown_z3_keeps_outer_merge 的 args/current_exe 写法）。
//! - 下面用到的开关名（partial_commit_unknown_z3、partial_commit_prefix）以最终实现为准。
//! 草稿里的数字（路径数上界、注入位置范围）是按“理想行为”写的期望，Codex 先跑出现状、核对语义后再定，
//! 但不得为了让测试通过而放宽“理想行为”这一条；现状做不到的写成红测试再改代码。
//!
//! 理想行为（用户 2026-11-24 定）：区域可任意深度嵌套，没有“最外层/最内层”特殊层。任一层区域在某一步失败时：
//! 1. 该层失败点之前已合并的前缀保留；失败点之后只在该层岔开（普通分叉）；
//! 2. 外层区域把该层剩下的片段当普通到达项，在自己的汇合点仍能合并；
//! 3. 在外层汇合点，出口状态等价的到达项合并成尽量少的组（最少路径数）。

use super::nested_merge_failure_tests::{strategies, Strategy};
use super::region_merge_tests::{equivalent_paths, input, paths_with_state};
use super::*;
use crate::config::RegionOptions;

type Program = Vec<Instr<Name, B64>>;

fn copy_return(value: Exp<Name>) -> Instr<Name, B64> {
    Instr::Copy(Loc::Id(RETURN), value, info())
}

/// d 层嵌套菱形：第 level 层以 input(level) 为条件，then 臂是下一层，else 臂返回 input(depth + level)。
/// 各层 else 臂返回不同的输入，使每层的合并都是非平凡的 Ite。最内层 then 臂返回 input(depth)。
/// 用到 2*depth+1 个布尔输入。普通分叉的完成路径数为 depth + 1。
fn nested_diamonds(depth: usize) -> Program {
    fn level(depth: usize, level: usize, base: usize) -> Program {
        if level == depth {
            return vec![copy_return(input(depth as u32))];
        }
        let inner = level_body(depth, level + 1, base + 1);
        let else_pc = base + 1 + inner.len() + 1;
        let join = else_pc + 1;
        let mut code = vec![Instr::Jump(input(level as u32), else_pc, info())];
        code.extend(inner);
        code.push(Instr::Goto(join));
        code.push(copy_return(input((depth + level) as u32)));
        code
    }
    fn level_body(depth: usize, lvl: usize, base: usize) -> Program {
        level(depth, lvl, base)
    }
    let mut program = level(depth, 0, 0);
    program.push(Instr::End);
    program
}

fn plain_paths(program: &Program, inputs: usize) -> Vec<Path> {
    paths_with_state(
        program.clone(),
        &empty_shared_state(),
        inputs,
        ExecutionLimits::default().with_path_merging(false),
        crate::memory::Memory::new(),
        |_| (),
    )
}

/// 在第 k 次分支可行性查询处注入一次 Unknown（k 之前的查询都正常返回），返回合并后的路径。
fn merged_with_unknown_at(program: &Program, inputs: usize, strategy: Strategy, k: usize) -> Vec<Path> {
    let mut results = vec![None; k];
    results.push(Some(z3_sys::Z3_L_UNDEF));
    let shared = empty_shared_state();
    super::path_failure_policy_tests::with_solver_dead(|| {
        crate::smt::test_queries::with_results(results, || {
            paths_with_state(program.clone(), &shared, inputs, strategy.limits(), crate::memory::Memory::new(), |_| ())
        })
    })
}

/// 局部化开关在进程内冻结：开启后重跑自己（写法同 nested_merge_failure_tests 的子进程模式）。
fn run_in_partial_commit_process(test: &str, run: impl FnOnce()) {
    let args = ["--exact", test, "--nocapture", "--test-threads=1"];
    if !std::env::args().skip(1).eq(args) {
        let result = std::process::Command::new(std::env::current_exe().unwrap()).args(args).output().unwrap();
        assert!(
            result.status.success(),
            "{}{}",
            String::from_utf8_lossy(&result.stdout),
            String::from_utf8_lossy(&result.stderr)
        );
        return;
    }
    // 实现后把 partial_commit_prefix 也在这里打开（字段名以实际为准）。
    RegionOptions { partial_commit_unknown_z3: true, ..Default::default() }.configure();
    run();
}

/// 对 2、3、4、5 层嵌套，在每个可能的查询位置注入一次 Unknown：
/// 结果必须与普通分叉等价（正确性），且路径数不超过 2（最少路径数：失败层岔成 2 个片段，其余全部合并）。
/// 注入位置 k 覆盖整个查询序列（0..查询总数，Codex 先数出现状的查询总数再定上界）。
#[test]
fn any_depth_single_failure_stays_local() {
    run_in_partial_commit_process("executor::tests::region_any_depth_tests::any_depth_single_failure_stays_local", || {
        for depth in 2..=5 {
            let inputs = 2 * depth + 1;
            let program = nested_diamonds(depth);
            let plain = plain_paths(&program, inputs);
            assert_eq!(plain.len(), depth + 1, "普通分叉的完成路径数");
            for strategy in strategies() {
                for k in 0..(4 * depth) {
                    let merged = merged_with_unknown_at(&program, inputs, strategy, k);
                    equivalent_paths(&plain, &merged, inputs, true);
                    assert!(
                        merged.len() <= 2,
                        "depth={depth} k={k} {strategy:?}：一次失败只应让失败层岔成两个片段，实际路径数={}",
                        merged.len()
                    );
                }
            }
        }
    });
}

/// 对照：没有任何注入时，d 层嵌套全部合并成一条路径，并保留一条根合并记录。
#[test]
fn any_depth_no_failure_merges_to_one_path() {
    for depth in 2..=5 {
        let inputs = 2 * depth + 1;
        let program = nested_diamonds(depth);
        let plain = plain_paths(&program, inputs);
        for strategy in strategies() {
            let shared = empty_shared_state();
            let merged =
                paths_with_state(program.clone(), &shared, inputs, strategy.limits(), crate::memory::Memory::new(), |_| ());
            assert_eq!(equivalent_paths(&plain, &merged, inputs, true), (depth + 1, 1), "depth={depth} {strategy:?}");
            assert!(merged[0].records.iter().any(|record| record.branch_pc == 0 && record.parent_record.is_none()));
        }
    }
}

/// 中间层失败：内、外两侧各有已合并内容，失败层只岔开它自己。
/// 程序：外层菱形包住“中间层（失败）”，中间层的 then 臂里还有一个内层菱形（先于失败点合并）。
/// 期望：外层根仍有合并记录；内层汇合点（失败点之前）已提交的记录保留；路径数 <= 2。
/// 具体注入位置按现状数出“内层合并完成后、中间层汇合点之前”的那次查询。
#[test]
fn middle_level_failure_keeps_inner_prefix_and_outer_merge() {
    run_in_partial_commit_process(
        "executor::tests::region_any_depth_tests::middle_level_failure_keeps_inner_prefix_and_outer_merge",
        || {
            let depth = 4;
            let inputs = 2 * depth + 1;
            let program = nested_diamonds(depth);
            let plain = plain_paths(&program, inputs);
            for strategy in strategies() {
                for k in 0..(4 * depth) {
                    let merged = merged_with_unknown_at(&program, inputs, strategy, k);
                    equivalent_paths(&plain, &merged, inputs, true);
                    // 任一注入位置：内层的已合并记录与外层根记录不得同时丢失。
                    let committed: Vec<_> =
                        merged.iter().flat_map(|path| &path.records).filter(|record| !record.dead).collect();
                    assert!(!committed.is_empty(), "k={k} {strategy:?}：整根归零，所有合并记录都丢了");
                }
            }
        },
    );
}

/// 被调函数里嵌套区域失败：三层调用链（f1 调 f2 调 f3，每个函数体内各有一个区域），
/// 最深一层的区域失败后，f2、f1 各自的区域仍能合并。仿 nested_merge_failure_tests::check_callee，把一层调用扩成三层。
/// 草稿只给骨架，Codex 参照 check_callee 的 access/call_access 写法补全函数定义。
#[test]
fn deep_call_chain_failure_stays_local() {
    // TODO(Codex)：
    // 1. 用 shared.functions.insert 定义 znested_f3（内含 string_region 的不兼容汇合点，作失败注入）、
    //    znested_f2（调用 f3，前后各有一个可合并的菱形）、znested_f1（调用 f2，同样）。
    // 2. 根程序调用 f1，observe 后断言：失败只记在 f3 的区域，f2、f1 的汇合点都提交，root 合并成功。
    // 3. 对照：把 f3 的字符串改成相同（different=false），所有汇合点都提交。
}

/// 最少路径数：外层汇合点有 n 个到达项，其中状态等价的合成同一组。
/// 构造：外层区域有两臂，每臂内各有一个内层区域，内层都因同一原因退化成两个片段；
/// 4 个片段中，内层 A 片段与内层 B 片段在外层出口处状态（寄存器、返回值）相同。
/// 期望：外层合并后路径数 == 不同出口状态的个数（这里是 2），不是 4。
#[test]
fn outer_join_merges_equivalent_fragments_to_fewest_paths() {
    // TODO(Codex)：
    // 1. 用字符串不兼容（string_region(…, different=true)）作为内层退化来源，两个内层区域写同一个字符串集合，
    //    使 4 个片段两两出口状态相同。
    // 2. 断言 merged.len() == 2，并且 equivalent_paths 与普通分叉一致。
    // 3. 再造一个反例：4 个片段出口状态两两不同，期望路径数 == 4（不得过度合并）。
    // 4. 同一组到达项以不同顺序到达（Strategy::Recursive 与 Flat），路径数必须相同——验证分组与到达顺序无关。
    //    若 Planner::partition 是贪心且依赖顺序，在这里会红，据此改成按状态等价类划分。
}
