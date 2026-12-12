(function installXhsUserPosted(root) {
  "use strict";

  if (!root) {
    throw new Error("XhsUserPosted requires a browser window");
  }

  const VERSION = "1.0.0";
  const USER_POSTED_MODULE_ID = 25717;
  const REQUEST_CACHE_KEY = "__xhsUserPostedWebpackRequire__";
  const DEFAULT_IMAGE_FORMATS = "jpg,webp,avif";

  function requiredString(value, name) {
    const normalized = String(value == null ? "" : value).trim();
    if (!normalized) {
      throw new TypeError(`${name} is required`);
    }
    return normalized;
  }

  function optionalString(value, fallback) {
    if (value == null) {
      return fallback;
    }
    return String(value);
  }

  function normalizePageSize(value) {
    const parsed = Number(value == null ? 30 : value);
    if (!Number.isInteger(parsed) || parsed < 1 || parsed > 100) {
      throw new RangeError("num must be an integer between 1 and 100");
    }
    return parsed;
  }

  function normalizeParams(input) {
    const source = input && typeof input === "object" ? input : {};
    const merged = Object.assign({}, source.params || {}, source);
    delete merged.params;

    return {
      num: normalizePageSize(merged.num),
      cursor: optionalString(merged.cursor, ""),
      user_id: requiredString(merged.user_id || merged.userId, "user_id/userId"),
      image_formats: optionalString(
        merged.image_formats || merged.imageFormats,
        DEFAULT_IMAGE_FORMATS
      ),
      xsec_token: optionalString(merged.xsec_token || merged.xsecToken, ""),
      xsec_source: optionalString(merged.xsec_source || merged.xsecSource, "")
    };
  }

  function captureWebpackRequire() {
    if (typeof root[REQUEST_CACHE_KEY] === "function") {
      return root[REQUEST_CACHE_KEY];
    }

    const chunks = root.webpackChunkxhs_pc_web;
    if (!chunks || typeof chunks.push !== "function") {
      throw new Error("Xiaohongshu Webpack runtime was not found on this page");
    }

    let capturedRequire = null;
    const probeName = `__xhs_user_posted_probe_${Date.now()}_${Math.random()
      .toString(16)
      .slice(2)}`;
    chunks.push([[probeName], {}, function captureRequire(requireFn) {
      capturedRequire = requireFn;
    }]);

    if (typeof capturedRequire !== "function") {
      throw new Error("Failed to capture the Xiaohongshu Webpack require function");
    }

    root[REQUEST_CACHE_KEY] = capturedRequire;
    return capturedRequire;
  }

  function isUserPostedModule(exportsObject) {
    return Boolean(exportsObject && typeof exportsObject.t8 === "function");
  }

  function findUserPostedModule(requireFn) {
    try {
      const knownModule = requireFn(USER_POSTED_MODULE_ID);
      if (isUserPostedModule(knownModule)) {
        return { id: USER_POSTED_MODULE_ID, exports: knownModule };
      }
    } catch {
      // Module ids change across releases; fall back to the runtime cache below.
    }

    const cache = requireFn.c || {};
    for (const [id, moduleRecord] of Object.entries(cache)) {
      const exportsObject = moduleRecord && moduleRecord.exports;
      if (!isUserPostedModule(exportsObject)) {
        continue;
      }
      const source = Function.prototype.toString.call(exportsObject.t8);
      if (source.includes("getApiSnsWebV1UserPosted")) {
        return { id, exports: exportsObject };
      }
    }

    throw new Error("Could not locate getApiSnsWebV1UserPosted in the Webpack runtime");
  }

  function normalizeResponse(response) {
    if (!response || typeof response !== "object") {
      throw new Error("user_posted returned an invalid response");
    }
    if (!Array.isArray(response.notes)) {
      throw new Error("user_posted response does not contain notes[]");
    }
    return {
      cursor: optionalString(response.cursor, ""),
      notes: response.notes,
      hasMore: Boolean(
        Object.prototype.hasOwnProperty.call(response, "hasMore")
          ? response.hasMore
          : response.has_more
      )
    };
  }

  async function request(input) {
    const params = normalizeParams(input);
    const requireFn = captureWebpackRequire();
    const api = findUserPostedModule(requireFn);
    const response = await api.exports.t8({ params });
    return normalizeResponse(response);
  }

  function parseQueryString(href) {
    const queryStart = String(href || "").indexOf("?");
    if (queryStart < 0) {
      return {};
    }
    const result = {};
    for (const pair of String(href).slice(queryStart + 1).split("&")) {
      if (!pair) {
        continue;
      }
      const separator = pair.indexOf("=");
      const rawKey = separator < 0 ? pair : pair.slice(0, separator);
      const rawValue = separator < 0 ? "" : pair.slice(separator + 1);
      result[decodeURIComponent(rawKey.replace(/\+/g, " "))] = decodeURIComponent(
        rawValue.replace(/\+/g, " ")
      );
    }
    return result;
  }

  function fromCurrentProfileUrl(href) {
    const currentHref = href || root.location?.href || "";
    const match = String(currentHref).match(/\/user\/profile\/([0-9a-fA-F]+)/);
    if (!match) {
      throw new Error("Current URL is not a Xiaohongshu user profile URL");
    }
    const query = parseQueryString(currentHref);
    return {
      userId: match[1],
      xsecToken: query.xsec_token || "",
      xsecSource: query.xsec_source || "pc_like"
    };
  }

  async function all(input) {
    const source = input && typeof input === "object" ? input : {};
    const maxPages = Number(source.maxPages == null ? 10 : source.maxPages);
    if (!Number.isInteger(maxPages) || maxPages < 1) {
      throw new RangeError("maxPages must be a positive integer");
    }

    const pages = [];
    const notes = [];
    const cursors = [];
    let cursor = optionalString(source.cursor, "");
    let stopReason = "max-pages";

    for (let page = 0; page < maxPages; page += 1) {
      const response = await request(Object.assign({}, source, { cursor }));
      pages.push(response);
      notes.push(...response.notes);
      cursors.push(response.cursor);

      if (!response.hasMore) {
        stopReason = "no-more";
        break;
      }
      if (!response.cursor || response.cursor === cursor) {
        stopReason = "missing-or-repeated-cursor";
        break;
      }
      cursor = response.cursor;
    }

    return { pages, notes, cursors, stopReason };
  }

  function getRuntimeStatus() {
    try {
      const requireFn = captureWebpackRequire();
      const api = findUserPostedModule(requireFn);
      return {
        ready: true,
        moduleId: api.id,
        moduleMethod: "t8",
        signerGlobals: {
          mnsv2: typeof root.mnsv2,
          webmsxyw: typeof root._webmsxyw
        }
      };
    } catch (error) {
      return { ready: false, error: error.message };
    }
  }

  root.XhsUserPosted = Object.freeze({
    version: VERSION,
    request,
    all,
    normalizeParams,
    fromCurrentProfileUrl,
    getRuntimeStatus
  });
})(window);
