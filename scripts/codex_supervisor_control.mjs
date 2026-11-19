#!/usr/bin/env node
// 监督任务直连托管 app-server。共享 broker 的生命周期不能归属单个任务的 cgroup。
import { CodexAppServerClient } from "../tools/codex-companion/scripts/lib/app-server.mjs";
import { readStoredJob, resolveCancelableJob } from "../tools/codex-companion/scripts/lib/job-control.mjs";
import { upsertJob, writeJobFile } from "../tools/codex-companion/scripts/lib/state.mjs";
import { appendLogLine, nowIso } from "../tools/codex-companion/scripts/lib/tracked-jobs.mjs";

function missingThread(error) {
  return /thread not found|no thread (?:found|with id)|no rollout found/i.test(error.message);
}

async function readStatus(client, threadId) {
  try {
    const { thread } = await client.request("thread/read", { threadId, includeTurns: false });
    return thread.status?.type ?? "unknown";
  } catch (error) {
    if (missingThread(error)) return "missing";
    throw error;
  }
}

async function cancel(client, reference) {
  const { workspaceRoot, job } = resolveCancelableJob(process.cwd(), reference);
  const stored = readStoredJob(workspaceRoot, job.id) ?? {};
  const threadId = stored.threadId ?? job.threadId;
  const turnId = stored.turnId ?? job.turnId;
  if (threadId && turnId) {
    try {
      await client.request("turn/interrupt", { threadId, turnId });
    } catch (error) {
      const status = await readStatus(client, threadId);
      if (!["idle", "notLoaded", "missing", "systemError"].includes(status)) throw error;
    }
  } else if (threadId && await readStatus(client, threadId) === "active") {
    throw new Error("线程仍活跃，等待 companion 记录回合 ID");
  }

  // 守护进程负责清理自己启动的进程组。接管时旧记录的 PID 可能已被复用。
  const completedAt = nowIso();
  const next = { id: job.id, status: "cancelled", phase: "cancelled", pid: null,
                 completedAt, errorMessage: "Cancelled by supervisor." };
  writeJobFile(workspaceRoot, job.id, { ...job, ...stored, ...next, cancelledAt: completedAt });
  upsertJob(workspaceRoot, next);
  appendLogLine(job.logFile, next.errorMessage);
  return { status: next.status };
}

async function control(command, reference) {
  let client;
  try {
    client = await CodexAppServerClient.connect(process.cwd(), { disableBroker: true });
    const result = command === "cancel" ? await cancel(client, reference)
      : { status: await readStatus(client, reference) };
    console.log(JSON.stringify(result));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  } finally {
    await client?.close();
  }
}

const [command, reference] = process.argv.slice(2);
if (command === "cancel" || command === "thread-status") {
  await control(command, reference);
} else {
  const connect = CodexAppServerClient.connect;
  CodexAppServerClient.connect = (cwd, options) => connect(cwd, { ...options, disableBroker: true });
  await import("../tools/codex-companion/scripts/codex-companion.mjs");
}
