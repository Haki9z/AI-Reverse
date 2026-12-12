import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const testDir = path.dirname(fileURLToPath(import.meta.url));
const runDir = path.resolve(testDir, "..");
const bridgeSource = fs.readFileSync(path.join(runDir, "browser-repro-script.js"), "utf8");
const fixtures = JSON.parse(fs.readFileSync(path.join(runDir, "fixtures.json"), "utf8"));
const signatureFixtures = JSON.parse(
  fs.readFileSync(path.join(runDir, "signature-fixtures.json"), "utf8")
);

function createWindow(api, moduleId = 25717) {
  const modules = {
    [moduleId]: { exports: api }
  };
  function fakeRequire(id) {
    return modules[id]?.exports;
  }
  fakeRequire.c = modules;

  const windowObject = {
    location: {
      href:
        "https://www.xiaohongshu.com/user/profile/60bedd8f0000000001002e0e?xsec_token=TOKEN%3D&xsec_source=pc_like"
    },
    webpackChunkxhs_pc_web: [],
    mnsv2() {},
    _webmsxyw() {}
  };
  windowObject.webpackChunkxhs_pc_web.push = function pushProbe(item) {
    const callback = item?.[2];
    if (typeof callback === "function") {
      callback(fakeRequire);
    }
    return Array.prototype.push.call(this, item);
  };
  return windowObject;
}

function installBridge(api, moduleId = 25717) {
  const windowObject = createWindow(api, moduleId);
  const context = vm.createContext({ window: windowObject, Math, Date, Error, TypeError, RangeError });
  vm.runInContext(bridgeSource, context, { filename: "browser-repro-script.js" });
  return windowObject;
}

function apiWithResponses(responses) {
  const calls = [];
  async function getApiSnsWebV1UserPosted(input) {
    calls.push(structuredClone(input));
    return responses[Math.min(calls.length - 1, responses.length - 1)];
  }
  return { api: { t8: getApiSnsWebV1UserPosted }, calls };
}

test("normalizes camelCase input and calls t8 with nested params", async () => {
  const { api, calls } = apiWithResponses([
    { cursor: "next", notes: [{ id: "n1" }], hasMore: true }
  ]);
  const bridge = installBridge(api).XhsUserPosted;

  const response = await bridge.request({
    userId: fixtures.profile.userId,
    cursor: "",
    xsecToken: fixtures.profile.xsecToken,
    xsecSource: fixtures.profile.xsecSource
  });

  assert.equal(calls.length, 1);
  assert.deepEqual(Object.keys(calls[0].params), [
    "num",
    "cursor",
    "user_id",
    "image_formats",
    "xsec_token",
    "xsec_source"
  ]);
  assert.equal(calls[0].params.user_id, fixtures.profile.userId);
  assert.equal(calls[0].params.image_formats, "jpg,webp,avif");
  assert.deepEqual(JSON.parse(JSON.stringify(response)), {
    cursor: "next",
    notes: [{ id: "n1" }],
    hasMore: true
  });
});

test("walks cursors until hasMore is false", async () => {
  const { api, calls } = apiWithResponses([
    { cursor: "c1", notes: [{ id: "n1" }], hasMore: true },
    { cursor: "c2", notes: [{ id: "n2" }], hasMore: true },
    { cursor: "", notes: [{ id: "n3" }], hasMore: false }
  ]);
  const bridge = installBridge(api).XhsUserPosted;

  const result = await bridge.all({
    userId: fixtures.profile.userId,
    maxPages: 5
  });

  assert.equal(calls.length, 3);
  assert.deepEqual(calls.map((call) => call.params.cursor), ["", "c1", "c2"]);
  assert.deepEqual(JSON.parse(JSON.stringify(result.cursors)), ["c1", "c2", ""]);
  assert.deepEqual(
    JSON.parse(JSON.stringify(result.notes.map((note) => note.id))),
    ["n1", "n2", "n3"]
  );
  assert.equal(result.stopReason, "no-more");
});

test("stops on a repeated cursor instead of looping forever", async () => {
  const { api, calls } = apiWithResponses([
    { cursor: "same", notes: [{ id: "n1" }], hasMore: true },
    { cursor: "same", notes: [{ id: "n2" }], hasMore: true }
  ]);
  const bridge = installBridge(api).XhsUserPosted;

  const result = await bridge.all({
    userId: fixtures.profile.userId,
    maxPages: 10
  });

  assert.equal(calls.length, 2);
  assert.equal(result.stopReason, "missing-or-repeated-cursor");
});

test("finds the API module by function name when the id moved", () => {
  const { api } = apiWithResponses([]);
  const bridge = installBridge(api, 99999).XhsUserPosted;

  const status = bridge.getRuntimeStatus();

  assert.equal(status.ready, true);
  assert.equal(status.moduleId, "99999");
  assert.equal(status.moduleMethod, "t8");
  assert.equal(status.signerGlobals.mnsv2, "function");
});

test("extracts profile parameters from the active URL", () => {
  const { api } = apiWithResponses([]);
  const bridge = installBridge(api).XhsUserPosted;

  assert.deepEqual(JSON.parse(JSON.stringify(bridge.fromCurrentProfileUrl())), {
    userId: fixtures.profile.userId,
    xsecToken: "TOKEN=",
    xsecSource: "pc_like"
  });
});

test("fixtures preserve the observed protocol without raw session material", () => {
  assert.equal(fixtures.acceptance.liveStatus, 200);
  assert.equal(fixtures.cases.length, 2);
  assert.deepEqual(fixtures.expected.responseKeys, ["cursor", "notes", "hasMore"]);
  assert.deepEqual(signatureFixtures.request.signFields, [
    "X-s",
    "X-t",
    "X-S-Common",
    "x-rap-param"
  ]);
  assert.equal(signatureFixtures.session.cookieCopiedIntoRepository, false);
  assert.equal(signatureFixtures.runtimeState.moduleExport, "t8");
});
