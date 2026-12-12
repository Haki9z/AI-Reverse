import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const taskDir = path.resolve(scriptDir, "..");
const taskJsonPath = path.join(taskDir, "task.json");
const closeoutScript = path.join(scriptDir, "closeout.mjs");
const validateOnly = process.argv.includes("--validate-only");
const task = JSON.parse(fs.readFileSync(taskJsonPath, "utf8"));
const inferredSkillRoot = path.resolve(scriptDir, "..", "..", "..", "..");
const configuredSkillRoot = task.roots?.skillRoot;
const skillRoot = configuredSkillRoot && fs.existsSync(path.join(configuredSkillRoot, "tools", "task", "validation.mjs"))
  ? path.resolve(configuredSkillRoot)
  : inferredSkillRoot;
const configuredWorkspaceRoot = task.roots?.workspaceRoot;
const workspaceRoot = configuredWorkspaceRoot && fs.existsSync(configuredWorkspaceRoot)
  ? path.resolve(configuredWorkspaceRoot)
  : path.resolve(taskDir, "..", "..", "..");

function fail(prefix, result) {
  console.error(prefix);
  if (result?.error) {
    console.error(`- ${result.error.message}`);
  }
  for (const message of [result?.stdout, result?.stderr].filter(Boolean)) {
    console.error(message.trim());
  }
  process.exit(1);
}

const fixturePath = path.join(scriptDir, "fixtures.json");
const signatureFixturePath = path.join(scriptDir, "signature-fixtures.json");
const algorithmFixturePath = path.join(scriptDir, "algorithm-fixtures.json");
const fixtures = JSON.parse(fs.readFileSync(fixturePath, "utf8"));
const signatureFixtures = JSON.parse(fs.readFileSync(signatureFixturePath, "utf8"));

if (fixtures.acceptance?.liveStatus !== 200 || fixtures.acceptance?.paginationContinuity !== true) {
  fail("verify-once: live request fixture is incomplete");
}
if (fixtures.cases?.length < 2 || signatureFixtures.request?.signFields?.length < 1) {
  fail("verify-once: pagination or signature fixture is incomplete");
}
if (signatureFixtures.session?.cookieCopiedIntoRepository !== false) {
  fail("verify-once: repository fixture must not contain raw cookies");
}
if (
  fixtures.purePython?.liveHeaderAcceptance?.status !== 200 ||
  fixtures.purePython?.liveHeaderAcceptance?.success !== true ||
  fixtures.purePython?.x3MatchesBrowser !== true ||
  fixtures.purePython?.fullXsMatchesBrowser !== true ||
  fixtures.purePython?.xscMatchesBrowser !== true
) {
  fail("verify-once: pure Python browser-conformance evidence is incomplete");
}

const unitTests = spawnSync(
  process.execPath,
  ["--test", path.join(scriptDir, "tests", "user-posted-bridge.test.mjs")],
  {
    cwd: workspaceRoot,
    env: process.env,
    encoding: "utf8",
    timeout: 30000
  }
);
if (unitTests.error || unitTests.status !== 0 || !String(unitTests.stdout || "").trim()) {
  fail("verify-once: browser bridge tests failed", unitTests);
}

const pythonCandidates = [
  process.env.XHS_PYTHON,
  "C:\\Users\\13973\\anaconda3\\python.exe",
  "python",
  "python3"
].filter(Boolean);
const python = pythonCandidates.find((candidate) => {
  const probe = spawnSync(candidate, ["--version"], { encoding: "utf8", timeout: 10000 });
  return !probe.error && probe.status === 0;
});
if (!python) {
  fail("verify-once: Python 3 interpreter was not found");
}

const pythonTests = spawnSync(
  python,
  [
    "-m",
    "unittest",
    "discover",
    "-s",
    path.join(scriptDir, "tests"),
    "-p",
    "test_*.py",
    "-v"
  ],
  {
    cwd: workspaceRoot,
    env: process.env,
    encoding: "utf8",
    timeout: 30000
  }
);
if (pythonTests.error || pythonTests.status !== 0) {
  fail("verify-once: pure Python unit tests failed", pythonTests);
}

const algorithmCheck = spawnSync(
  python,
  [
    path.resolve(skillRoot, "scripts", "verify", "verify-algo.py"),
    "--impl",
    path.join(scriptDir, "tests", "pure_xhs_fixture_adapter.py"),
    "--fixtures",
    algorithmFixturePath
  ],
  {
    cwd: workspaceRoot,
    env: process.env,
    encoding: "utf8",
    timeout: 30000
  }
);
if (algorithmCheck.error || algorithmCheck.status !== 0) {
  fail("verify-once: deterministic algorithm self-check failed", algorithmCheck);
}

process.env.WEB_REVERSE_SKILL_ROOT = skillRoot;
process.env.WEB_REVERSE_WORKSPACE_ROOT = workspaceRoot;

const validationModule = await import(
  pathToFileURL(path.join(skillRoot, "tools", "task", "validation.mjs")).href
);
const { persistValidation, runFormalValidation } = validationModule;

const result = runFormalValidation(taskDir);
persistValidation(taskDir, result);

if (!result.ok) {
  console.error("verify-once: FAILED");
  for (const finding of result.findings) {
    console.error(`- ${finding}`);
  }
  process.exit(1);
}

console.log("verify-once: browser bridge tests passed");
console.log("verify-once: pure Python tests passed");
console.log("verify-once: deterministic algorithm self-check passed");
console.log("verify-once: live fixture invariants passed");
console.log("verify-once: formal validation passed");

if (!validateOnly) {
  const closeout = spawnSync(process.execPath, [closeoutScript], {
    cwd: scriptDir,
    env: {
      ...process.env,
      WEB_REVERSE_SKILL_ROOT: skillRoot,
      WEB_REVERSE_WORKSPACE_ROOT: workspaceRoot
    },
    stdio: "inherit"
  });
  if (closeout.status !== 0) {
    process.exit(closeout.status ?? 1);
  }
}
