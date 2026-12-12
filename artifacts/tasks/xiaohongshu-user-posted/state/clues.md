<!-- source-of-truth: 本文件就是线索唯一真源。直接用 Edit 在「## 线索」下追加 bullet；task-note 也追加到这里。不要等「之后一起写」。 -->

# 线索

## 记录规则

- 发现一条可复用线索就**立即**追加一行，成本极低；未落盘的线索 = 任务中断后必须重新分析。
- 格式（置信度、切入点可选）：`- [置信度] 内容 {EP-00N}`
  例：`- [route-ready] cb 由 load.min.js 的 t() 生成，自定义 base64 表 {EP-002}`
- 置信度取值：provisional / route-ready / acceptance-ready / delivered。
- 只记高价值、可验证线索；低置信度噪音不要写。最终 report.md 由本文件渲染，不记录 = 交付物为空。

## 线索
- [provisional] 目标为当前已登录小红书用户主页触发的 `user_posted` 接口；验收需覆盖请求协议、可复用调用和测试。 {EP-001}
- [provisional] 已捕获 v1 user_posted，GET 参数为 num=30、cursor、user_id、image_formats=jpg,webp,avif、xsec_token、xsec_source。 {EP-001}
- [provisional] 调用链为 async/User.e89f7325.js:fetchNotes → vendor-dynamic.80f8fc33.js:getApiSnsWebV1UserPosted → 21403.dJ HTTP client；签名由 xhsSign 使用 window.mnsv2 生成 X-s，并补 X-t。 {EP-001}
- [provisional] 可通过向 window.webpackChunkxhs_pc_web 推入探针 chunk 取得 __webpack_require__，再调用模块 25717 的 t8；生成函数参数必须放在 { params: {...} }，顶层字段不会进入 query。 {EP-001}
- [provisional] 已验证 __xhsRequire(25717).t8({params:{num,cursor,user_id,image_formats,xsec_token,xsec_source}}) 在登录浏览器中返回 31 条 notes，响应字段为 cursor/notes/hasMore。 {EP-001}
- [provisional] 用户明确要求最终交付纯 Python 签名算法，浏览器桥接降为中间证据；主模式升级为纯算法提取，需复现 window.mnsv2 与 X-S-Common。 {EP-001}
- [provisional] mns0301 当前 4.4.3 页面载荷已逐字节复现；相对旧 xhshow 配置，ENV_CHECKS_DEFAULT[7] 必须为 2，其余 payload/XOR/x3 自定义 Base64 一致。 {EP-001}
- [provisional] X-S-Common 明文字段为 s0,s1,x0..x12；x5=a1、x8=localStorage.b1、x9=JS CRC32、x12=请求毫秒时间戳;页面加载毫秒时间戳。 {EP-001}
- [provisional] X-s 的 x6/x7 已确认：x7=base64(nonce4+sha1(ssk+nonce)+ssk[32:])，x6=base64(sha1(md5(content)+x7_bytes))，SSK 来自 localStorage.webSsk。 {EP-001}
- [provisional] 纯 Python 已逐字节复现当前浏览器 x3（SHA-256 addfd127...）和含 x6/x7 的完整 X-s（SHA-256 458703ca...）。 {EP-001}
- [provisional] 纯 Python X-S-Common 使用同一 b1 与 x12 时与浏览器输出逐字节一致（SHA-256 474873c2...），x9 的 JS CRC32 已验证。 {EP-001}
- [provisional] 服务端验收通过：在浏览器会话中使用纯 Python 生成的 X-s 发起 user_posted 请求，返回 HTTP 200、success=true，data.notes 有 2 条。 {EP-001}
