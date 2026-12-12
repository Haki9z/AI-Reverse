import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const runDir = path.dirname(fileURLToPath(import.meta.url));
const result = spawnSync(
  process.execPath,
  [path.join(runDir, "local-repro-example.js")],
  { stdio: "inherit" }
);

process.exit(result.status ?? 1);
