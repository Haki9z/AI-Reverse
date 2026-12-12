from __future__ import annotations

import base64
import hashlib
import importlib.util
import json
import pathlib
import sys
import unittest


RUN_DIR = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = RUN_DIR / "pure_xhs_sign.py"
SPEC = importlib.util.spec_from_file_location("pure_xhs_sign", MODULE_PATH)
SIGN = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = SIGN
SPEC.loader.exec_module(SIGN)


def pinned_context() -> dict:
    return {
        "method": "GET",
        "uri": "/api/sns/web/v1/user_posted",
        "params": {
            "num": 30,
            "cursor": "",
            "user_id": "60bedd8f0000000001002e0e",
            "image_formats": "jpg,webp,avif",
            "xsec_token": "ABPMGOl898T7BFU0sxO_koNqF5lnS_ksAJYx2G_BGAFuQ=",
            "xsec_source": "pc_like",
        },
        "a1": "a" * 52,
        "b1": "b1" * 800,
        "web_build": "6.62.12",
    }


class PureXhsSignTests(unittest.TestCase):
    def test_canonical_request_preserves_order_and_encodes_token(self) -> None:
        canonical = SIGN.canonical_request("GET", "https://example.test/api", {
            "num": 30,
            "cursor": "",
            "xsec_token": "abc=",
        })
        self.assertEqual(canonical, "/api?num=30&cursor=&xsec_token=abc%3D")

    def test_payload_is_144_bytes_and_round_trips(self) -> None:
        result = SIGN.generate(
            pinned_context(),
            {
                "timestamp_ms": 1_797_033_247_927,
                "seed": 1_920_664_974,
                "page_load_timestamp": 1_797_033_209_223,
                "sequence_value": 26,
                "window_props_length": 1363,
                "session_start_ms": 1_796_807_121_126,
            },
        )
        self.assertEqual(len(bytes.fromhex(result["payload_hex"])), 144)
        self.assertEqual(len(SIGN.decode_x3(result["x3"])), 144)
        self.assertTrue(result["x3"].startswith("mns0301_"))
        self.assertTrue(result["x_s"].startswith("XYS_"))

    def test_ssk_proof_matches_published_formula(self) -> None:
        ssk = base64.b64encode(bytes(range(32))).decode()
        nonce = bytes.fromhex("01020304")
        proof = SIGN.build_ssk_proof(
            "00112233445566778899aabbccddeeff",
            {"xhs-pc-web": ssk},
            nonce,
        )
        self.assertIsNotNone(proof)
        x6, x7 = proof
        raw_x7 = base64.b64decode(x7["xhs-pc-web"])
        expected_x7 = nonce + hashlib.sha1(bytes(range(32)) + nonce).digest()
        self.assertEqual(raw_x7, expected_x7)
        expected_x6 = hashlib.sha1(
            bytes.fromhex("00112233445566778899aabbccddeeff") + expected_x7
        ).digest()
        self.assertEqual(base64.b64decode(x6["xhs-pc-web"]), expected_x6)

    def test_x_s_common_decodes_to_current_schema(self) -> None:
        result = SIGN.generate(
            pinned_context(),
            {
                "timestamp_ms": 1_797_033_247_927,
                "seed": 1_920_664_974,
                "page_load_timestamp": 1_797_033_209_223,
                "sequence_value": 26,
                "window_props_length": 1363,
                "session_start_ms": 1_796_807_121_126,
            },
        )
        plain = SIGN.decode_custom_base64(result["x_s_common"]).decode()
        parsed = json.loads(plain)
        self.assertEqual(parsed["s0"], 5)
        self.assertEqual(parsed["x1"], "4.4.3")
        self.assertEqual(parsed["x4"], "6.62.12")
        self.assertEqual(parsed["x5"], "a" * 52)
        self.assertEqual(parsed["x8"], "b1" * 800)
        self.assertEqual(parsed["x12"], "1797033247927;1796807121126")
        self.assertIsInstance(parsed["x9"], int)

    def test_x_s_outer_contains_expected_fields(self) -> None:
        result = SIGN.generate(
            pinned_context(),
            {
                "timestamp_ms": 1_797_033_247_927,
                "seed": 1_920_664_974,
                "page_load_timestamp": 1_797_033_209_223,
                "sequence_value": 26,
                "window_props_length": 1363,
                "session_start_ms": 1_796_807_121_126,
                "ssk_nonce": "01020304",
            },
        )
        parsed = SIGN.decode_x_s(result["x_s"])
        self.assertEqual(parsed["x0"], "4.4.3")
        self.assertEqual(parsed["x1"], "xhs-pc-web")
        self.assertEqual(parsed["x2"], "Windows")
        self.assertEqual(parsed["x4"], "")
        self.assertEqual(len(parsed["x5"]), 32)

    def test_crc32_is_signed_32_bit(self) -> None:
        value = SIGN.crc32_js_int("b1-example")
        self.assertGreaterEqual(value, -(2**31))
        self.assertLess(value, 2**31)


if __name__ == "__main__":
    unittest.main()
