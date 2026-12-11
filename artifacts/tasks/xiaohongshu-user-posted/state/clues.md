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
