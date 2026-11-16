#!/usr/bin/env node
// 2026-11-16 本地新增：把“按行 JSON 的 stdio”桥接到 app-server 的 unix 套接字（专用实例，不与桌面应用共用）。
// 守护进程的 unix 套接字讲 WebSocket（HTTP Upgrade 握手 + 文本帧），
// `codex app-server proxy` 只做原始字节转发，所以这里自己完成握手与分帧。
// 对外表现与 `codex app-server`（stdio）一致：stdin 每行一个 JSON，stdout 每行一个 JSON。
import { spawn, spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { createHash, randomBytes } from "node:crypto";

// 连专用 app-server（见 scripts/start-app-server.sh），不连与桌面应用共用的托管守护进程。
const SOCK = process.env.CODEX_COMPANION_SOCK ?? `${process.env.HOME}/.codex-companion/app-server.sock`;
if (!existsSync(SOCK)) {
  const started = spawnSync("bash", [fileURLToPath(new URL("../start-app-server.sh", import.meta.url))], { stdio: "inherit" });
  if (started.status !== 0) {
    process.stderr.write("无法启动专用 app-server\n");
    process.exit(1);
  }
}
const proxy = spawn("codex", ["app-server", "proxy", "--sock", SOCK], { stdio: ["pipe", "pipe", "inherit"] });
const key = randomBytes(16).toString("base64");
const accept = createHash("sha1").update(`${key}258EAFA5-E914-47DA-95CA-C5AB0DC85B11`).digest("base64");
let buf = Buffer.alloc(0);
let upgraded = false;

proxy.stdin.write(
  `GET / HTTP/1.1\r\nHost: localhost\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: ${key}\r\nSec-WebSocket-Version: 13\r\n\r\n`
);

function sendFrame(opcode, payload) {
  const len = payload.length;
  const head = len < 126 ? Buffer.from([0x80 | opcode, 0x80 | len])
    : len < 65536 ? Buffer.from([0x80 | opcode, 0x80 | 126, len >> 8, len & 255])
    : (() => { const h = Buffer.alloc(10); h[0] = 0x80 | opcode; h[1] = 0x80 | 127; h.writeBigUInt64BE(BigInt(len), 2); return h; })();
  const mask = randomBytes(4);
  const body = Buffer.from(payload);
  for (let i = 0; i < body.length; i += 1) body[i] ^= mask[i % 4];
  proxy.stdin.write(Buffer.concat([head, mask, body]));
}

function parseFrames() {
  for (;;) {
    if (buf.length < 2) return;
    const opcode = buf[0] & 0x0f;
    let len = buf[1] & 0x7f;
    let off = 2;
    if (len === 126) { if (buf.length < 4) return; len = buf.readUInt16BE(2); off = 4; }
    else if (len === 127) { if (buf.length < 10) return; len = Number(buf.readBigUInt64BE(2)); off = 10; }
    if (buf.length < off + len) return;
    const payload = buf.subarray(off, off + len);
    buf = buf.subarray(off + len);
    if (opcode === 1) process.stdout.write(`${payload.toString("utf8")}\n`);
    else if (opcode === 9) sendFrame(10, payload);
    else if (opcode === 8) { proxy.kill(); process.exit(0); }
  }
}

proxy.stdout.on("data", (chunk) => {
  buf = Buffer.concat([buf, chunk]);
  if (!upgraded) {
    const end = buf.indexOf("\r\n\r\n");
    if (end < 0) return;
    const head = buf.subarray(0, end).toString("utf8");
    if (!/^HTTP\/1\.1 101/.test(head) || !head.includes(accept)) {
      process.stderr.write(`websocket 握手失败：${head.split("\r\n")[0]}\n`);
      process.exit(1);
    }
    upgraded = true;
    buf = buf.subarray(end + 4);
    pending.forEach((line) => sendFrame(1, Buffer.from(line)));
    pending.length = 0;
  }
  parseFrames();
});

const pending = [];
let lineBuf = "";
process.stdin.on("data", (chunk) => {
  lineBuf += chunk.toString("utf8");
  let idx;
  while ((idx = lineBuf.indexOf("\n")) >= 0) {
    const line = lineBuf.slice(0, idx).trim();
    lineBuf = lineBuf.slice(idx + 1);
    if (!line) continue;
    if (upgraded) sendFrame(1, Buffer.from(line)); else pending.push(line);
  }
});
process.stdin.on("end", () => { proxy.kill(); process.exit(0); });
proxy.on("exit", (code) => process.exit(code ?? 0));
