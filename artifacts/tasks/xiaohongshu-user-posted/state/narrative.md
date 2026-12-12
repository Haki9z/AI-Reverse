<!-- source-of-truth: 本文件是「报告叙事」唯一真源。report.md 的「逆向分析过程 / 主要算法说明 / 难点与对抗 / 调用示例」四段优先取材于此。 -->
<!-- 直接用 Edit 在对应小节下追加 bullet；不写 = 渲染器在交付物里渲染显眼告警，且 reportDepth=deep 时阻断 closeout。 -->
<!-- 占位说明行（以 < / 填 / 示例： / 例如： 开头）不会被渲染，请删除占位、写入真实内容。 -->

# 报告叙事

## 逆向分析过程
- 从 `user_posted` 的 XHR initiator 定位到 `fetchNotes`、`getApiSnsWebV1UserPosted` 和站点 HTTP client。
- 在页面主上下文包装 `window.mnsv2` 与 XHR，捕获 canonical string、32 位摘要、`x3`、`X-t`、`X-S-Common` 和 SSK 证明字段。
- 通过 Webpack 探针取得 require，直接调用模块 `25717.t8`，确认 `{ params: {...} }` 参数包装并取得真实分页响应。
- 使用公开的 MIT 许可 xhshow 资料作为路线参照，但保留当前页面抓包作为最终算法基准。
- 对比 144 字节明文后发现当前版本环境校验第 8 位不同；修正后 `x3` 和完整 `X-s` 与浏览器逐字节一致。

## 主要算法说明
- 算法家族与判定依据：`mns0301` 使用固定 144 字节载荷、自定义哈希和两套独立 Base64 字母表。
- 输入清单：path、按原顺序编码的 query、`a1`、毫秒时间戳、32 位随机种子、页面加载时间、序号、window 属性数、可选 `webSsk`。
- 归一化规则：GET canonical 为 path 加 `?query`；值按 JavaScript `encodeURIComponent` 风格编码，逗号不编码。
- 摘要规则：`x5=md5(canonical)`；x3 嵌入 `md5(canonical)[0:8] XOR seed_byte`，a3 使用 `timestamp_le64 + md5(path)`。
- 混淆与 carrier：144 字节明文与固定 key 异或，随后用 x3 Base64 字母表编码；外层 JSON 再用另一套 Base64 字母表编码。
- 会话证明：`x7=base64(nonce4+sha1(ssk+nonce)+ssk[32:])`，`x6=base64(sha1(md5_bytes+x7_bytes))`。
- X-S-Common：`x5=a1`、`x8=localStorage.b1`、`x9=JS CRC32`、`x12=当前毫秒;页面加载毫秒`。
- 数据流：request params → canonical → MD5 → 144-byte mns0301 → XOR → x3 Base64 → XYS JSON → X-s。

## 难点与对抗
- 保护清单：Webpack 异步模块、JSVMP mnsv2、自定义 Base64 字母表、动态 `b1`、SSK 会话证明和 `x-rap-param`。
- 卡点与突破：直接尝试静态请求会丢失签名；先定位官方 HTTP client，再用签名 hook 和明文载荷对照锁定每一段。
- 当前版本差异：公开实现使用较旧的环境校验值；页面样本显示第 8 个有效校验值为 2，修正后逐字节一致。
- 残余风险：`b1` 会刷新，`x-rap-param` 是独立风控头；生产调用应使用同一会话的新鲜 `b1`，需要完整协议时还要生成或复用 `x-rap-param`。

## 调用示例
- 依赖与安装命令：仅使用 Python 3.10+ 标准库，无需安装依赖。
- 完整运行命令：`C:\Users\13973\anaconda3\python.exe artifacts\tasks\xiaohongshu-user-posted\run\pure_xhs_sign.py --context-file context.json`
- 输入：同一会话的 `a1`、`localStorage.b1`、可选 `localStorage.webSsk` 和 `user_posted` query 参数。
- 输出 / 响应摘要：`X-s` 以 `XYS_` 开头，`X-S-Common` 解码后含 `x0..x12`，服务端返回 HTTP 200 且 `success=true`。
