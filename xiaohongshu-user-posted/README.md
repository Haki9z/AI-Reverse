# 小红书 user_posted 签名逆向

接口：`GET https://edith.xiaohongshu.com/api/sns/web/v1/user_posted`。
实现对应仓库已记录的 SDK `4.4.3`、网页版本 `6.62.12`、`mns0301` 格式。

## 使用

`sign.py` 仅用 Python 3.10+ 标准库，计算 X-s、X-t、可选 X-S-Common 和 SSK 证明。
不读取浏览器、不发送请求；已移除原版 CLI、追踪头生成及调试解码函数。
在本项目目录使用：

```python
from sign import generate

result = generate({
    "method": "GET",
    "uri": "/api/sns/web/v1/user_posted",
    "params": {
        "num": 30,
        "cursor": "",
        "user_id": "目标用户 ID",
        "image_formats": "jpg,webp,avif",
        "xsec_token": "页面 URL 中的 xsec_token",
        "xsec_source": "pc_like",
    },
    "a1": "同一会话的 a1 cookie 值",
    "b1": "同一会话的 localStorage.b1",
    # "web_ssk": {"xhs-pc-web": "localStorage.webSsk 中的 Base64 值"},
})
headers = result["headers"]
```

`generate(context, pinned=None)` 返回 `headers`，以及 canonical、content_md5、payload_hex、x3、x_s、x_t、x_s_common 和 state，便于检查。

## 输入

| 字段 | 说明 |
| --- | --- |
| `uri` / `path` | 必填，请求路径，path 是兼容别名 |
| `a1` | 必填；载荷内 UTF-8 截断 / 补零至 52 字节 |
| `method` | 默认 GET；保留原实现的 POST JSON 分支 |
| `params` | GET 参数，顺序应与实际请求一致 |
| `payload` | POST JSON 对象，应与实际发送的紧凑 JSON 一致 |
| `b1` | 同会话环境数据；缺省不生成 X-S-Common |
| `web_ssk` | 可选，Base64 SSK 字典或其 JSON 字符串，生成 x6/x7 |
| `timestamp_ms` / `page_load_timestamp` / `session_start_ms` | 毫秒时间 |
| `common_timestamp_ms` | Common 的独立时间输入，浏览器可能缓存该值；缺省沿用请求时间 |
| `sequence_value` / `window_props_length` | 序号、window 属性数；默认沿用原版随机值 |
| `sdk_version` / `web_build` / `platform` / `app_id` / `platform_code` | 默认 4.4.3 / 6.62.12 / Windows / xhs-pc-web / 5 |

测试用 `pinned` 固定时间（含 `common_timestamp_ms`）、序号、window 属性数、`seed` 和 `ssk_nonce`（4 字节十六进制）。真实请求应使用当前会话状态；随机默认值不能视为真实浏览器环境采样。

## 逆向过程

原记录从 XHR initiator 定位 `fetchNotes → getApiSnsWebV1UserPosted → HTTP client`，再定位 `xhsSign / window.mnsv2`。
采集 canonical、摘要、签名头和共同随机输入，对照解码载荷，确认 144 字节布局及编码链。
历史 Webpack 模块 `25717.t8` 调用需 `{params: {...}}` 包装；模块编号仅供历史定位。

算法参考 MIT 项目 [Cloxl/xhshow](https://github.com/Cloxl/xhshow) 和 [ikenxuan/xhshow-ts](https://github.com/ikenxuan/xhshow-ts)。原报告记录了页面环境校验值与公开实现的差异；当前常量以已有 Python 实现为准。

## 算法

1. GET canonical 为路径加 query，保持参数插入顺序。值做 URL 编码并保留逗号；空串保留、None 转空串、列表用逗号连接。无显式参数时保留 URI 原 query。POST 为路径加紧凑 JSON，保留中文。
2. `content_md5 = MD5(canonical UTF-8)`。GET 的 path_md5 使用同一摘要；POST 的 path_md5 仅计算路径。这里以代码为准，修正旧报告笼统写为 MD5(path) 的歧义。
3. 按下表组装 144 字节载荷，多字节整数均为小端。
4. 载荷 XOR 固定 key，用 x3 专用 Base64 字母表编码，加 `mns0301_` 前缀。
5. 外层 JSON 为 x0=SDK、x1=app、x2=平台、x3=内层签名、x4=POST 时 object / GET 时空串、x5=content_md5，可选加入 x6/x7。用另一套 Base64 字母表编码，加 `XYS_` 得到 X-s。
6. X-t 为毫秒时间戳的十进制字符串。

| 偏移 | 字节数 | 内容 |
| --- | --- | --- |
| 0 | 4 | 版本常量 79 68 60 29（十六进制） |
| 4 | 4 | seed |
| 8 | 8 | 请求时间戳 |
| 16 | 8 | 页面加载时间戳 |
| 24 | 4 | 序号 |
| 28 | 4 | window 属性数 |
| 32 | 4 | canonical UTF-8 字节长度 |
| 36 | 8 | content_md5 前 8 字节 XOR seed 低字节 |
| 44 | 53 | 长度字节 52 + 补齐后的 a1 |
| 97 | 11 | 长度字节 10 + 补齐后的 app_id |
| 108 | 16 | 校验版本、seed 低字节 XOR 115、固定校验尾部 |
| 124 | 4 | a3 前缀 02 61 33 10 |
| 128 | 16 | custom_hash_v2(timestamp_le64 + path_md5_bytes) XOR seed 低字节 |

SSK 对每个有效 app 的解码密钥 ssk 计算：

```text
x7_bytes = nonce4 + SHA1(ssk + nonce4) + ssk[32:]
x7[app] = Base64(x7_bytes)
x6[app] = Base64(SHA1(content_md5_bytes + x7_bytes))
```

X-S-Common 是固定字段顺序的紧凑 JSON 经外层自定义 Base64 编码：x5=a1、x8=b1、x9=原实现的带符号 JS CRC32 变体、x12=Common 生成毫秒;会话开始毫秒。其余为版本和环境字段。两套字母表、XOR key、自定义哈希和 CRC 常量均在 sign.py。

## 测试

在项目目录执行，无需联网或安装依赖：

```bash
python -m unittest discover -s test -v
```

- `test/vectors.json` 从原 algorithm-fixtures.json 原样迁入，固定 x3 / X-s / X-S-Common 的 SHA-256 预期值，不在运行时生成预期值。
- GET / POST、含 / 不含 SSK：精简版与 archive 中未改动原实现逐字段对照。
- 检查参数编码、144 字节载荷、SSK 公式、外层字段和 Common 结构。

## 验证边界

固定向量只有一个 GET 用例，是已有仓库回归基线，不能单独证明当前线上接受。原版对照用于确认精简未改变行为，也不等同于独立浏览器验证。
2026-12-12 已补做登录会话实测，详见下节；历史记录保存在 archive 中。
站点版本、b1、SSK 和风控策略可能变化；x-rap-param 不在此算法范围内。
现有序列化不是通用 JS 序列化器，布尔值、复杂嵌套值、数值格式和特殊字符应单独核对后再扩展到其他接口。

`archive/` 保存原始资料，历史路径和任务状态按原样保留，当前用法以本文为准。


## 2026-12-12 线上验收

时间为 Asia/Hong_Kong（UTC+8）。签名由本地 sign.py 生成，HTTP 由 Python urllib.request 直接发送，未调用浏览器签名器或浏览器 fetch 代发；Cookie 取自用户授权的已登录 Chrome 会话。
所有主验收请求使用新时间和随机数，不重放浏览器原始 X-s；保留同一会话的环境、b1、SSK 及 Common 缓存时间。上一请求完成后等待 8 秒再发下一条。

| 时间 | 方法 | 接口 | HTTP | success | code | 业务结果 |
| --- | --- | --- | --- | --- | --- | --- |
| 09:12:46 | GET | /api/sns/web/v2/user/me | 200 | true | 0 | guest=false，登录有效 |
| 09:12:54 | POST | /api/sns/web/v1/homefeed | 200 | true | 0 | items=22 |
| 09:13:04 | GET | /api/sns/web/v1/search/trending/query | 200 | true | 1000 | queries=8 |

搜索趋势接口的成功业务码为 1000，应结合 success 和业务数据判断。
控制共同输入时，三个浏览器原请求的 x3、完整 X-s、X-S-Common 均与 Python 逐字节一致。
实测发现 Common 的首时间值可缓存，故新增独立 common_timestamp_ms 输入，避免强制绑定 X-t。

另做两条错误签名对照：首页推荐中篡改 x3 的单个摘要字节仍返回成功；将 X-s 改为无效的 XYS_invalid 后返回 HTTP 406、success=false、code=-1。
因此证据支持这些接口接受本实现输出、且拒绝无效外层签名；不能据此断言服务端严格校验每一个内层字段，也不保证其他接口或未来版本。

脱敏记录见 [test/live-result.json](test/live-result.json)，包含时间、HTTP/业务状态、数据数量、响应哈希、签名哈希和 request-id，不包含 Cookie、a1、b1、SSK、完整签名或响应正文。
原始会话文件在验证后删除，未加入仓库。

### 复验脚本

[test/verify_live.py](test/verify_live.py) 使用本次执行过的流程，输入路径已改成可配置，不绑定个人环境。
先通过浏览器网络工具为上述三个接口各导出一个 all 格式 JSON 到仓库外，另准备仓库外的 storage.json：`{"web_ssk": "同会话 localStorage.webSsk 的原始字符串"}`（无 SSK 时可为空字符串）。原始导出包含会话凭据，应只在本地使用。

```bash
# 不加 --send 时只做浏览器样本的签名逐字节对照
python test/verify_live.py --captures /external/me.json /external/homefeed.json /external/trending.json --storage-file /external/storage.json --report /external/conformance.json

# 加 --send 后发送三个真实请求，间隔 8 秒
python test/verify_live.py --captures /external/me.json /external/homefeed.json /external/trending.json --storage-file /external/storage.json --report /external/live-result.json --send
```

脚本在签名对照不通过时不会发送请求；HTTP 或 success 未通过时以非零状态退出。复验需要新鲜、同会话的样本，过期凭据不能使用。报告文件必须使用新路径，避免覆盖历史证据。


### user_posted 三页补充实测

2026-12-12 09:16:38 / 09:16:46 / 09:16:55（UTC+8），目标 user_id=60bedd8f0000000001002e0e，num=30，使用上页返回 cursor 连续翻页，每页完成后间隔 8 秒。
三页均 HTTP 200、success=true、code=0，分别返回 31 / 30 / 30 条，共 91 条不重复笔记，分页游标连续。第一页返回条数由服务端决定；第三页 has_more=true。
脱敏验收摘要已加入 test/live-result.json；完整公开笔记 JSON 作为本次运行数据另行交付，不加入算法仓库。
