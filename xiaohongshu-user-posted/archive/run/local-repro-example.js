#!/usr/bin/env node

import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const runDir = path.dirname(fileURLToPath(import.meta.url));

const pythonCandidates = [
  process.env.XHS_PYTHON,
  "C:\\Users\\13973\\anaconda3\\python.exe",
  "python",
  "python3"
].filter(Boolean);

const python = pythonCandidates.find((candidate) => {
  const probe = spawnSync(candidate, ["--version"], { encoding: "utf8" });
  return !probe.error && probe.status === 0;
});

if (!python) {
  console.error("Python 3 was not found");
  process.exit(1);
}

const context = {
  method: "GET",
  uri: "/api/sns/web/v1/user_posted",
  params: {
    num: 30,
    cursor: "",
    user_id: "60bedd8f0000000001002e0e",
    image_formats: "jpg,webp,avif",
    xsec_token: "ABPMGOl898T7BFU0sxO_koNqF5lnS_ksAJYx2G_BGAFuQ=",
    xsec_source: "pc_like"
  },
  a1: "a".repeat(52),
  b1: "b1".repeat(800),
  web_build: "6.62.12"
};

const result = spawnSync(
  python,
  [
    path.join(runDir, "pure_xhs_sign.py"),
    "--context-json",
    JSON.stringify(context)
  ],
  {
    encoding: "utf8",
    timeout: 30000
  }
);

if (result.error) {
  console.error(result.error.message);
  process.exit(1);
}
if (result.status !== 0) {
  console.error(result.stderr || result.stdout);
  process.exit(result.status ?? 1);
}

const generated = JSON.parse(result.stdout);
console.log(JSON.stringify({
  x_s_prefix: generated.x_s.slice(0, 7),
  x_t_digits: generated.x_t.length,
  x_s_common_length: generated.x_s_common.length,
  content_md5: generated.content_md5,
  payload_bytes: generated.payload_hex.length / 2
}, null, 2));
