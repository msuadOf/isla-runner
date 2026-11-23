import { createHash } from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

import { resolveWorkspaceRoot } from "./workspace.mjs";

const STATE_VERSION = 1;
// 不再依赖官方插件的数据目录（卸载插件会删掉它）；可用 CODEX_COMPANION_DATA 覆盖。
const PLUGIN_DATA_ENV = "CODEX_COMPANION_DATA";
const FALLBACK_STATE_ROOT_DIR = path.join(os.homedir(), ".codex-companion", "state");
const STATE_FILE_NAME = "state.json";
const JOBS_DIR_NAME = "jobs";
// state.json 只放在线（queued/running）任务；结束的任务追加进 archive.jsonl，列表时只读尾部这么多行。
const ARCHIVE_FILE_NAME = "archive.jsonl";
const ARCHIVE_READ_LINES = 600;
const TERMINAL_STATUSES = new Set(["completed", "failed", "cancelled"]);

function nowIso() {
  return new Date().toISOString();
}

function defaultState() {
  return {
    version: STATE_VERSION,
    config: {
      stopReviewGate: false
    },
    jobs: []
  };
}

export function resolveStateDir(cwd) {
  const workspaceRoot = resolveWorkspaceRoot(cwd);
  let canonicalWorkspaceRoot = workspaceRoot;
  try {
    canonicalWorkspaceRoot = fs.realpathSync.native(workspaceRoot);
  } catch {
    canonicalWorkspaceRoot = workspaceRoot;
  }

  const slugSource = path.basename(workspaceRoot) || "workspace";
  const slug = slugSource.replace(/[^a-zA-Z0-9._-]+/g, "-").replace(/^-+|-+$/g, "") || "workspace";
  const hash = createHash("sha256").update(canonicalWorkspaceRoot).digest("hex").slice(0, 16);
  const pluginDataDir = process.env[PLUGIN_DATA_ENV];
  const stateRoot = pluginDataDir ? path.join(pluginDataDir, "state") : FALLBACK_STATE_ROOT_DIR;
  return path.join(stateRoot, `${slug}-${hash}`);
}

export function resolveStateFile(cwd) {
  return path.join(resolveStateDir(cwd), STATE_FILE_NAME);
}

export function resolveArchiveFile(cwd) {
  return path.join(resolveStateDir(cwd), ARCHIVE_FILE_NAME);
}

export function resolveJobsDir(cwd) {
  return path.join(resolveStateDir(cwd), JOBS_DIR_NAME);
}

export function ensureStateDir(cwd) {
  fs.mkdirSync(resolveJobsDir(cwd), { recursive: true });
}

export function loadState(cwd) {
  const stateFile = resolveStateFile(cwd);
  if (!fs.existsSync(stateFile)) {
    return defaultState();
  }

  try {
    const parsed = JSON.parse(fs.readFileSync(stateFile, "utf8"));
    return {
      ...defaultState(),
      ...parsed,
      config: {
        ...defaultState().config,
        ...(parsed.config ?? {})
      },
      jobs: Array.isArray(parsed.jobs) ? parsed.jobs : []
    };
  } catch {
    return defaultState();
  }
}

function removeFileIfExists(filePath) {
  if (filePath && fs.existsSync(filePath)) {
    fs.unlinkSync(filePath);
  }
}

export function saveState(cwd, state) {
  ensureStateDir(cwd);
  // 在线索引只留未结束的任务；已结束的（含旧版本留在索引里的）移到归档文件，job 文件和日志一律保留。
  const allJobs = state.jobs ?? [];
  const activeJobs = allJobs.filter((job) => !TERMINAL_STATUSES.has(job.status));
  const finishedJobs = allJobs.filter((job) => TERMINAL_STATUSES.has(job.status));
  if (finishedJobs.length > 0) {
    fs.appendFileSync(resolveArchiveFile(cwd), finishedJobs.map((job) => JSON.stringify(job)).join("\n") + "\n", "utf8");
  }
  const nextState = {
    version: STATE_VERSION,
    config: {
      ...defaultState().config,
      ...(state.config ?? {})
    },
    jobs: activeJobs
  };

  // 先写临时文件再改名，避免并发读到写了一半的 state.json。
  const stateFile = resolveStateFile(cwd);
  const tmpFile = `${stateFile}.${process.pid}.tmp`;
  fs.writeFileSync(tmpFile, `${JSON.stringify(nextState, null, 2)}\n`, "utf8");
  fs.renameSync(tmpFile, stateFile);
  return nextState;
}

const LOCK_STALE_MS = 30_000;
const LOCK_WAIT_MS = 60_000;

function sleepMs(ms) {
  Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
}

// 多个 companion 进程（并行任务各一个）会同时读改写 state.json。
// 没有锁时后写者会覆盖先写者的字段（例如丢掉 status），任务就从 status/steer/cancel 里“消失”。
export function withStateLock(cwd, fn) {
  ensureStateDir(cwd);
  const lockDir = `${resolveStateFile(cwd)}.lock`;
  const started = Date.now();
  for (;;) {
    try {
      fs.mkdirSync(lockDir);
      break;
    } catch (error) {
      if (error.code !== "EEXIST") {
        throw error;
      }
      try {
        if (Date.now() - fs.statSync(lockDir).mtimeMs > LOCK_STALE_MS) {
          fs.rmdirSync(lockDir);
          continue;
        }
      } catch {
        continue;
      }
      if (Date.now() - started > LOCK_WAIT_MS) {
        throw new Error(`等待状态锁超时：${lockDir}`);
      }
      sleepMs(20 + Math.floor(Math.random() * 30));
    }
  }
  try {
    return fn();
  } finally {
    try {
      fs.rmdirSync(lockDir);
    } catch {
      // 锁目录已被判定过期而清理时忽略。
    }
  }
}

export function updateState(cwd, mutate) {
  return withStateLock(cwd, () => {
    const state = loadState(cwd);
    mutate(state);
    return saveState(cwd, state);
  });
}

export function generateJobId(prefix = "job") {
  const random = Math.random().toString(36).slice(2, 8);
  return `${prefix}-${Date.now().toString(36)}-${random}`;
}

export function upsertJob(cwd, jobPatch) {
  return updateState(cwd, (state) => {
    const timestamp = nowIso();
    const existingIndex = state.jobs.findIndex((job) => job.id === jobPatch.id);
    if (existingIndex === -1) {
      state.jobs.unshift({
        createdAt: timestamp,
        updatedAt: timestamp,
        ...jobPatch
      });
      return;
    }
    state.jobs[existingIndex] = {
      ...state.jobs[existingIndex],
      ...jobPatch,
      updatedAt: timestamp
    };
  });
}

function readArchivedJobs(cwd) {
  const archiveFile = resolveArchiveFile(cwd);
  if (!fs.existsSync(archiveFile)) {
    return [];
  }
  const lines = fs.readFileSync(archiveFile, "utf8").split("\n").filter(Boolean).slice(-ARCHIVE_READ_LINES);
  const byId = new Map();
  for (const line of lines) {
    try {
      const job = JSON.parse(line);
      byId.set(job.id, job);
    } catch {
      // 跳过损坏行。
    }
  }
  return [...byId.values()];
}

export function listJobs(cwd) {
  const online = loadState(cwd).jobs;
  const onlineIds = new Set(online.map((job) => job.id));
  const archived = readArchivedJobs(cwd).filter((job) => !onlineIds.has(job.id));
  // 索引条目缺字段（旧版本无锁并发写留下的）时，用该任务自己的文件补全，保证 status/steer/cancel 能找到它。
  const healed = online.map((job) => {
    if (job.status) {
      return job;
    }
    try {
      const stored = readJobFile(resolveJobFile(cwd, job.id));
      return { ...stored, ...job, status: stored.status ?? job.status };
    } catch {
      return job;
    }
  });
  return [...healed, ...archived];
}

export function setConfig(cwd, key, value) {
  return updateState(cwd, (state) => {
    state.config = {
      ...state.config,
      [key]: value
    };
  });
}

export function getConfig(cwd) {
  return loadState(cwd).config;
}

export function writeJobFile(cwd, jobId, payload) {
  ensureStateDir(cwd);
  const jobFile = resolveJobFile(cwd, jobId);
  fs.writeFileSync(jobFile, `${JSON.stringify(payload, null, 2)}\n`, "utf8");
  return jobFile;
}

export function readJobFile(jobFile) {
  return JSON.parse(fs.readFileSync(jobFile, "utf8"));
}

function removeJobFile(jobFile) {
  if (fs.existsSync(jobFile)) {
    fs.unlinkSync(jobFile);
  }
}

export function resolveJobLogFile(cwd, jobId) {
  ensureStateDir(cwd);
  return path.join(resolveJobsDir(cwd), `${jobId}.log`);
}

export function resolveJobFile(cwd, jobId) {
  ensureStateDir(cwd);
  return path.join(resolveJobsDir(cwd), `${jobId}.json`);
}
