#!/usr/bin/env python3
"""Pure-Python Xiaohongshu web signature generator.

The implementation reproduces the observed x-s 4.4.3 mns0301 payload,
X-S-Common, and the optional webSsk proof fields. It has no runtime
dependency on a browser or on a third-party crypto package.

Attribution: algorithm cross-checked against the MIT-licensed projects
Cloxl/xhshow and ikenxuan/xhshow-ts.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import random
import secrets
import struct
import time
import urllib.parse
from dataclasses import dataclass
from typing import Any, Mapping


STANDARD_BASE64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
CUSTOM_BASE64 = "ZmserbBoHQtNP+wOcza/LpngG8yJq42KWYj0DSfdikx3VT16IlUAFM97hECvuRX5"
X3_BASE64 = "MfgqrsbcyzPQRStuvC7mn501HIJBo2DEFTKdeNOwxWXYZap89+/A4UVLhijkl63G"

VERSION_BYTES = bytes((121, 104, 96, 41))
XOR_KEY = bytes.fromhex(
    "71a302257793271ddd273bcee3e4b98d9d7935e1da33f5765e2ea8afb6dc77a5"
    "1a499d23b67c20660025860cbf13d4540d92497f58686c574e508f46e1956344"
    "f39139bf4faf22a3eef120b79258145b2feb5193b6478669961298e79bedca6"
    "46e1a693a926154a5a7a1bd1cf0dedb742f917a747a1e388b234f2277516db711"
    "6035439730fa61e9822a0eca7bff72d8"
)
CHECKSUM_VERSION = 1
CHECKSUM_XOR_KEY = 115
CHECKSUM_FIXED_TAIL = bytes(
    (249, 65, 103, 103, 201, 181, 129, 99, 94, 7, 68, 250, 132, 21)
)
A3_PREFIX = bytes((2, 97, 51, 16))
HASH_IV = (1831565813, 461845907, 2246822507, 3266489909)
MAX32 = 0xFFFFFFFF


@dataclass(frozen=True)
class SignState:
    page_load_timestamp: int
    sequence_value: int
    window_props_length: int
    uri_length: int


def _le_bytes(value: int, width: int) -> bytes:
    return int(value & ((1 << (width * 8)) - 1)).to_bytes(width, "little")


def _rotate_left(value: int, shift: int) -> int:
    return ((value << shift) | (value >> (32 - shift))) & MAX32


def custom_hash_v2(data: bytes) -> bytes:
    if len(data) % 8:
        raise ValueError("custom_hash_v2 input must be a multiple of 8 bytes")

    s0, s1, s2, s3 = HASH_IV
    length = len(data)
    s0 ^= length
    s1 ^= length << 8
    s2 ^= length << 16
    s3 ^= length << 24

    for offset in range(0, length, 8):
        v0, v1 = struct.unpack("<II", data[offset : offset + 8])
        s0 = _rotate_left(((s0 + v0) & MAX32) ^ s2, 7)
        s1 = _rotate_left(((v0 ^ s1) + s3) & MAX32, 11)
        s2 = _rotate_left(((s2 + v1) & MAX32) ^ s0, 13)
        s3 = _rotate_left(((s3 ^ v1) + s1) & MAX32, 17)

    t0 = s0 ^ length
    t1 = s1 ^ t0
    t2 = (s2 + t1) & MAX32
    t3 = s3 ^ t2

    s0 = (_rotate_left(t0, 9) + _rotate_left(t2, 17)) & MAX32
    s1 = _rotate_left(t1, 13) ^ _rotate_left(t3, 19)
    s2 = (_rotate_left(t2, 17) + s0) & MAX32
    s3 = _rotate_left(t3, 19) ^ s1
    return b"".join(_le_bytes(value, 4) for value in (s0, s1, s2, s3))


def _translate_base64(data: bytes, alphabet: str) -> str:
    standard = base64.b64encode(data).decode("ascii")
    return standard.translate(str.maketrans(STANDARD_BASE64, alphabet))


def _untranslate_base64(value: str, alphabet: str) -> bytes:
    standard = value.translate(str.maketrans(alphabet, STANDARD_BASE64))
    return base64.b64decode(standard)


def encode_custom_base64(data: bytes) -> str:
    return _translate_base64(data, CUSTOM_BASE64)


def decode_custom_base64(value: str) -> bytes:
    return _untranslate_base64(value, CUSTOM_BASE64)


def encode_x3(data: bytes) -> str:
    return _translate_base64(data, X3_BASE64)


def decode_x3(value: str) -> bytes:
    if value.startswith("mns0301_"):
        value = value[len("mns0301_") :]
    transformed = bytearray(_untranslate_base64(value, X3_BASE64))
    for index, byte in enumerate(transformed):
        transformed[index] = byte ^ (XOR_KEY[index] if index < len(XOR_KEY) else 0)
    return bytes(transformed)


def _query_value(value: Any) -> str:
    if isinstance(value, (list, tuple)):
        return ",".join(str(item) for item in value)
    if value is None:
        return ""
    return str(value)


def canonical_request(method: str, uri: str, payload: Mapping[str, Any] | None = None) -> str:
    payload = payload or {}
    normalized_method = method.upper()
    parsed = urllib.parse.urlsplit(uri)
    path = parsed.path or "/"

    if normalized_method == "POST":
        body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
        return path + body

    if not payload:
        query = parsed.query
        return path + (f"?{query}" if query else "")

    pairs = []
    for key, value in payload.items():
        encoded = urllib.parse.quote(_query_value(value), safe=",")
        pairs.append(f"{key}={encoded}")
    return path + "?" + "&".join(pairs)


def build_payload(
    content_md5: str,
    path_md5: str,
    a1: str,
    app_id: str,
    canonical: str,
    timestamp_ms: int,
    state: SignState,
    seed: int,
) -> bytes:
    digest = bytes.fromhex(content_md5)
    path_digest = bytes.fromhex(path_md5)
    seed_byte = seed & 0xFF

    payload = bytearray(VERSION_BYTES)
    payload.extend(_le_bytes(seed, 4))
    timestamp_bytes = _le_bytes(timestamp_ms, 8)
    payload.extend(timestamp_bytes)
    payload.extend(_le_bytes(state.page_load_timestamp, 8))
    payload.extend(_le_bytes(state.sequence_value, 4))
    payload.extend(_le_bytes(state.window_props_length, 4))
    payload.extend(_le_bytes(state.uri_length, 4))
    payload.extend(byte ^ seed_byte for byte in digest[:8])

    a1_bytes = a1.encode("utf-8")[:52].ljust(52, b"\x00")
    payload.append(len(a1_bytes))
    payload.extend(a1_bytes)

    app_bytes = app_id.encode("utf-8")[:10].ljust(10, b"\x00")
    payload.append(len(app_bytes))
    payload.extend(app_bytes)

    payload.append(CHECKSUM_VERSION)
    payload.append(seed_byte ^ CHECKSUM_XOR_KEY)
    payload.extend(CHECKSUM_FIXED_TAIL)

    payload.extend(A3_PREFIX)
    payload.extend(
        byte ^ seed_byte for byte in custom_hash_v2(timestamp_bytes + path_digest)
    )

    result = bytes(payload)
    if len(result) != 144:
        raise AssertionError(f"mns0301 payload must be 144 bytes, got {len(result)}")
    return result


def xor_payload(payload: bytes) -> bytes:
    return bytes(
        byte ^ (XOR_KEY[index] if index < len(XOR_KEY) else 0)
        for index, byte in enumerate(payload)
    )


def _signed32(value: int) -> int:
    unsigned = value & MAX32
    return unsigned - 0x100000000 if unsigned & 0x80000000 else unsigned


def crc32_js_int(data: str | bytes) -> int:
    table = []
    for index in range(256):
        value = index
        for _ in range(8):
            value = ((value >> 1) ^ 0xEDB88320) if value & 1 else value >> 1
            value &= MAX32
        table.append(value)

    state = MAX32
    iterable = data.encode("utf-8") if isinstance(data, str) else data
    for byte in iterable:
        state = (table[(state & 0xFF) ^ byte] ^ (state >> 8)) & MAX32
    return _signed32(MAX32 ^ state ^ 0xEDB88320)


def parse_web_ssk(value: Any) -> dict[str, str]:
    if not value:
        return {}
    if isinstance(value, Mapping):
        return {str(key): str(item) for key, item in value.items()}
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return {}
        if isinstance(parsed, dict):
            return {str(key): str(item) for key, item in parsed.items()}
    return {}


def build_ssk_proof(
    content_md5: str,
    web_ssk: Any,
    nonce: bytes | None = None,
) -> tuple[dict[str, str], dict[str, str]] | None:
    digest = bytes.fromhex(content_md5)
    proofs: tuple[dict[str, str], dict[str, str]] = ({}, {})
    x6, x7 = proofs

    for app_id, encoded in parse_web_ssk(web_ssk).items():
        try:
            ssk = base64.b64decode(encoded, validate=True)
        except ValueError:
            continue
        if not app_id or len(ssk) < 32:
            continue

        current_nonce = nonce or _le_bytes(
            (int(time.time() * 1000) + secrets.randbits(32)) & MAX32, 4
        )
        encrypted = current_nonce + hashlib.sha1(ssk + current_nonce).digest() + ssk[32:]
        x6[app_id] = base64.b64encode(hashlib.sha1(digest + encrypted).digest()).decode()
        x7[app_id] = base64.b64encode(encrypted).decode()

    return proofs if x7 else None


def build_x_s_common(
    a1: str,
    b1: str,
    timestamp_ms: int,
    session_start_ms: int,
    *,
    web_build: str = "6.62.12",
    platform: str = "Windows",
    app_id: str = "xhs-pc-web",
    sdk_version: str = "4.4.3",
    platform_code: int = 5,
) -> str:
    data = {
        "s0": platform_code,
        "s1": "",
        "x0": "1",
        "x1": sdk_version,
        "x2": platform,
        "x3": app_id,
        "x4": web_build,
        "x5": a1,
        "x6": "",
        "x7": "",
        "x8": b1,
        "x9": crc32_js_int(b1),
        "x10": 0,
        "x11": "normal",
        "x12": f"{timestamp_ms};{session_start_ms}",
    }
    compact = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
    return encode_custom_base64(compact.encode("utf-8"))


def _trace_headers(timestamp_ms: int, sequence: int, pinned: Mapping[str, Any]) -> dict[str, str]:
    if pinned.get("x_b3_traceid") and pinned.get("x_xray_traceid"):
        return {
            "x-b3-traceid": str(pinned["x_b3_traceid"]),
            "x-xray-traceid": str(pinned["x_xray_traceid"]),
        }

    alphabet = "abcdef0123456789"
    b3 = "".join(secrets.choice(alphabet) for _ in range(16))
    xray_first = ((timestamp_ms << 23) | (sequence & 0x7FFFFF)) & ((1 << 64) - 1)
    xray = f"{xray_first:016x}" + "".join(secrets.choice(alphabet) for _ in range(16))
    return {"x-b3-traceid": b3, "x-xray-traceid": xray}


def generate(context: Mapping[str, Any], pinned: Mapping[str, Any] | None = None) -> dict[str, Any]:
    pinned = dict(pinned or {})
    method = str(context.get("method", "GET")).upper()
    uri = str(context.get("uri") or context.get("path") or "")
    if not uri:
        raise ValueError("context.uri is required")

    a1 = str(context.get("a1") or "").strip()
    if not a1:
        raise ValueError("context.a1 is required")

    timestamp_ms = int(
        pinned.get("timestamp_ms")
        or context.get("timestamp_ms")
        or time.time_ns() // 1_000_000
    )
    page_load_timestamp = int(
        pinned.get("page_load_timestamp")
        or context.get("page_load_timestamp")
        or timestamp_ms
    )
    sequence_value = int(
        pinned.get("sequence_value")
        if pinned.get("sequence_value") is not None
        else context.get("sequence_value", random.randint(15, 50))
    )
    window_props_length = int(
        pinned.get("window_props_length")
        if pinned.get("window_props_length") is not None
        else context.get("window_props_length", random.randint(1000, 1200))
    )
    payload = context.get("params") if method == "GET" else context.get("payload")
    canonical = canonical_request(method, uri, payload)
    content_md5 = hashlib.md5(canonical.encode("utf-8")).hexdigest()
    path_md5 = (
        content_md5
        if method == "GET"
        else hashlib.md5(urllib.parse.urlsplit(uri).path.encode("utf-8")).hexdigest()
    )
    seed = int(pinned.get("seed", secrets.randbits(32)))
    state = SignState(
        page_load_timestamp,
        sequence_value,
        window_props_length,
        len(canonical.encode("utf-8")),
    )

    raw_payload = build_payload(
        content_md5,
        path_md5,
        a1,
        str(context.get("app_id", "xhs-pc-web")),
        canonical,
        timestamp_ms,
        state,
        seed,
    )
    x3 = "mns0301_" + encode_x3(xor_payload(raw_payload))

    signature_data: dict[str, Any] = {
        "x0": str(context.get("sdk_version", "4.4.3")),
        "x1": str(context.get("app_id", "xhs-pc-web")),
        "x2": str(context.get("platform", "Windows")),
        "x3": x3,
        "x4": "object" if method == "POST" else "",
        "x5": content_md5,
    }
    nonce_value = pinned.get("ssk_nonce")
    nonce = bytes.fromhex(str(nonce_value)) if nonce_value else None
    if nonce is not None and len(nonce) != 4:
        raise ValueError("pinned.ssk_nonce must be four bytes of hex")
    proof = build_ssk_proof(content_md5, context.get("web_ssk"), nonce)
    if proof:
        signature_data["x6"], signature_data["x7"] = proof

    x_s_json = json.dumps(signature_data, separators=(",", ":"), ensure_ascii=False)
    x_s = "XYS_" + encode_custom_base64(x_s_json.encode("utf-8"))

    session_start_ms = int(
        pinned.get("session_start_ms")
        or context.get("session_start_ms")
        or page_load_timestamp
    )
    b1 = str(context.get("b1") or "")
    x_s_common = (
        build_x_s_common(
            a1,
            b1,
            timestamp_ms,
            session_start_ms,
            web_build=str(context.get("web_build", "6.62.12")),
            platform=str(context.get("platform", "Windows")),
            app_id=str(context.get("app_id", "xhs-pc-web")),
            sdk_version=str(context.get("sdk_version", "4.4.3")),
            platform_code=int(context.get("platform_code", 5)),
        )
        if b1
        else None
    )

    headers = {
        "Accept": "application/json, text/plain, */*",
        **({"X-S-Common": x_s_common} if x_s_common else {}),
        **{key.upper(): value for key, value in _trace_headers(timestamp_ms, sequence_value, pinned).items()},
    }
    headers["X-s"] = x_s
    headers["X-t"] = str(timestamp_ms)

    return {
        "method": method,
        "uri": urllib.parse.urlsplit(uri).path,
        "canonical": canonical,
        "content_md5": content_md5,
        "payload_hex": raw_payload.hex(),
        "x3": x3,
        "x_s": x_s,
        "x_t": str(timestamp_ms),
        "x_s_common": x_s_common,
        "headers": headers,
        "state": {
            "timestamp_ms": timestamp_ms,
            "page_load_timestamp": state.page_load_timestamp,
            "sequence_value": state.sequence_value,
            "window_props_length": state.window_props_length,
            "uri_length": state.uri_length,
            "seed": seed,
        },
    }


def decode_x_s(x_s: str) -> dict[str, Any]:
    if x_s.startswith("XYS_"):
        x_s = x_s[4:]
    return json.loads(decode_custom_base64(x_s).decode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Xiaohongshu web signature headers")
    parser.add_argument("--context-file", help="JSON file containing signing context")
    parser.add_argument("--context-json", help="Inline JSON signing context")
    parser.add_argument("--path", default="/api/sns/web/v1/user_posted")
    parser.add_argument("--params", help="JSON object containing GET query parameters")
    parser.add_argument("--a1", help="a1 cookie value")
    parser.add_argument("--b1", help="localStorage b1 value for X-S-Common")
    parser.add_argument("--web-ssk", help="localStorage webSsk JSON for x6/x7")
    args = parser.parse_args()

    if args.context_file:
        with open(args.context_file, encoding="utf-8") as handle:
            context = json.load(handle)
    elif args.context_json:
        context = json.loads(args.context_json)
    else:
        context = {}

    context.setdefault("method", "GET")
    context.setdefault("uri", args.path)
    if args.params:
        context.setdefault("params", json.loads(args.params))
    if args.a1:
        context.setdefault("a1", args.a1)
    if args.b1:
        context.setdefault("b1", args.b1)
    if args.web_ssk:
        context.setdefault("web_ssk", args.web_ssk)

    print(json.dumps(generate(context), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
