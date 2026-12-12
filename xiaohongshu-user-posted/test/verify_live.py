"""Live acceptance: local Python signatures, standard-library HTTP, redacted evidence."""
import argparse
import base64
import hashlib
import http.cookiejar
import importlib.util
import json
from pathlib import Path
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
SIGN_PATH = HERE.parent / 'sign.py'
SPEC = importlib.util.spec_from_file_location('xhs_sign', SIGN_PATH)
SIGN = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = SIGN
SPEC.loader.exec_module(SIGN)


def decode(text, alphabet):
    return base64.b64decode(text.translate(str.maketrans(alphabet, SIGN.STANDARD_BASE64)))


def capture_context(d, storage_path):
    headers = {k.lower(): v for k, v in d['requestHeaders'].items()}
    xs = json.loads(decode(headers['x-s'][4:], SIGN.CUSTOM_BASE64))
    common = json.loads(decode(headers['x-s-common'], SIGN.CUSTOM_BASE64))
    raw = SIGN.xor_payload(decode(xs['x3'][8:], SIGN.X3_BASE64))
    number = lambda start, width: int.from_bytes(raw[start:start+width], 'little')
    parsed = urllib.parse.urlsplit(d['url'])
    context = dict(method=d['method'], uri=parsed.path + ('?' + parsed.query if parsed.query else ''),
                   a1=common['x5'], b1=common['x8'], sdk_version=xs['x0'], app_id=xs['x1'],
                   platform=xs['x2'], web_build=common['x4'], platform_code=common['s0'])
    if d['method'] == 'POST':
        context['payload'] = json.loads(d['requestBody']['text'])
    pinned = dict(seed=number(4, 4), timestamp_ms=number(8, 8),
                  page_load_timestamp=number(16, 8), sequence_value=number(24, 4),
                  window_props_length=number(28, 4), session_start_ms=int(common['x12'].split(';')[1]),
                  common_timestamp_ms=int(common['x12'].split(';')[0]))
    if xs.get('x7'):
        pinned['ssk_nonce'] = base64.b64decode(next(iter(xs['x7'].values())))[:4].hex()
        context['web_ssk'] = json.loads(storage_path.read_text(encoding='utf-8'))['web_ssk']
    return context, pinned, headers, xs


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def run(capture_paths, storage_path, report_path, send=False, delay=8):
    captures = [json.loads(path.read_text(encoding='utf-8')) for path in capture_paths]
    if len({urllib.parse.urlsplit(d['url']).path for d in captures}) != 3:
        raise ValueError('Expected three distinct endpoint paths')
    allowed = {'/api/sns/web/v2/user/me', '/api/sns/web/v1/homefeed', '/api/sns/web/v1/search/trending/query'}
    if any(urllib.parse.urlsplit(d['url']).hostname != 'edith.xiaohongshu.com' or urllib.parse.urlsplit(d['url']).path not in allowed for d in captures):
        raise ValueError('Only the three documented read-only endpoints are supported')
    checks, cases = [], []
    for d in captures:
        context, pinned, headers, xs = capture_context(d, storage_path)
        result = SIGN.generate(context, pinned)
        checks.append(dict(path=urllib.parse.urlsplit(d['url']).path,
                           x3=result['x3'] == xs['x3'],
                           x_s=result['x_s'] == headers['x-s'],
                           x_s_common=result['x_s_common'] == headers['x-s-common'],
                           expected_xs_sha256=sha(headers['x-s']), actual_xs_sha256=sha(result['x_s'])))
        cases.append((d, context, pinned, headers))
    evidence = dict(checked_at=datetime.now(timezone.utc).isoformat(), signer_sha256=hashlib.sha256(SIGN_PATH.read_bytes()).hexdigest(),
                    algorithm_checks=checks, requests=[], interval_seconds=delay,
                    transport='Python urllib.request; no browser signer or browser transport')
    report_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'algorithm_checks': checks}, ensure_ascii=False), flush=True)
    if not all(c[k] for c in checks for k in ('x3', 'x_s', 'x_s_common')):
        raise SystemExit('Browser conformance failed; no live requests sent')
    if not send:
        return
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    for index, (d, context, pinned, old_headers) in enumerate(cases):
        if index:
            time.sleep(delay)
        # Fresh time and randomness; use observed page/environment and session inputs only.
        context.update({k: pinned[k] for k in ('page_load_timestamp', 'sequence_value', 'window_props_length', 'session_start_ms', 'common_timestamp_ms')})
        context['sequence_value'] += index + 1
        result = SIGN.generate(context)
        headers = {k: v for k, v in old_headers.items()
                   if not k.startswith(':') and k not in ('x-s', 'x-t', 'x-s-common', 'content-length', 'accept-encoding', 'x-rap-param', 'x-b3-traceid', 'x-xray-traceid')}
        headers.update(result['headers'])
        # Do not reuse any site's signature or anti-risk proof; all signature fields are local.
        headers['x-b3-traceid'] = hashlib.sha256(str(time.time_ns()).encode()).hexdigest()[:16]
        body = None if context['method'] == 'GET' else json.dumps(context['payload'], ensure_ascii=False, separators=(',', ':')).encode()
        req = urllib.request.Request('https://edith.xiaohongshu.com' + result['canonical'] if body is None else d['url'],
                                     data=body, headers=headers, method=context['method'])
        started = datetime.now(timezone.utc).isoformat()
        tick = time.monotonic()
        try:
            response = opener.open(req, timeout=25)
        except urllib.error.HTTPError as exc:
            response = exc
        except (urllib.error.URLError, TimeoutError) as exc:
            row = dict(index=index+1, method=context['method'], path=urllib.parse.urlsplit(d['url']).path,
                       started_at=started, error=type(exc).__name__, reason=str(getattr(exc, 'reason', exc)))
            evidence['requests'].append(row)
            report_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
            print(json.dumps(row, ensure_ascii=False), flush=True)
            continue
        with response:
            raw = response.read()
            try:
                payload = json.loads(raw)
            except (ValueError, UnicodeError):
                payload = {}
            data = payload.get('data')
            row = dict(index=index+1, method=context['method'], path=urllib.parse.urlsplit(d['url']).path,
                       started_at=started, elapsed_ms=round((time.monotonic()-tick)*1000),
                       http_status=response.status, success=payload.get('success'), code=payload.get('code'),
                       message=payload.get('msg', payload.get('message')), response_bytes=len(raw),
                       response_sha256=hashlib.sha256(raw).hexdigest(), x_s_sha256=sha(result['x_s']),
                       request_timestamp=result['x_t'], server_date=response.headers.get('date'),
                       request_id=response.headers.get('request-id'),
                       data_keys=list(data.keys()) if isinstance(data, dict) else [],
                       list_counts={k: len(v) for k,v in data.items() if isinstance(v,list)} if isinstance(data,dict) else {},
                       guest=data.get('guest') if isinstance(data,dict) else None)
            evidence['requests'].append(row)
            report_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
            print(json.dumps(row, ensure_ascii=False), flush=True)
    if len(evidence['requests']) != 3 or not all(r.get('http_status') == 200 and r.get('success') is True for r in evidence['requests']):
        raise SystemExit('Live acceptance failed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--captures', nargs=3, type=Path, required=True, help='Three js-reverse network exports (all), stored outside the repository')
    parser.add_argument('--storage-file', type=Path, required=True, help='External JSON with web_ssk if present in the browser sample')
    parser.add_argument('--report', type=Path, required=True, help='Redacted output JSON; use a new path to preserve earlier runs')
    parser.add_argument('--send', action='store_true', help='Send exactly three signed HTTP requests, 8 seconds apart')
    args = parser.parse_args()
    if args.report.exists():
        parser.error('Report already exists; choose another path')
    run(args.captures, args.storage_file, args.report, args.send)
