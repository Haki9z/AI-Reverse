# 逆向报告

<!-- snapshot-selfcheck:begin -->
> ⚠ **此为 task-snapshot 中止快照，非验收交付**。以下项未达交付门槛：
> - report.md 控制字段 taskMode 仍为占位（pending-mode-selection）——尚未选定主模式，未达可交付。
> - report.md 控制字段 primaryTopic 仍为占位（pending-topic-selection）——尚未选定主专题，未达可交付。
<!-- snapshot-selfcheck:end -->


## 任务摘要

- workspaceRoot: C:\Users\13973\Documents\ChatGPT\xhs
- taskLocalRoot: C:\Users\13973\Documents\ChatGPT\xhs\artifacts\tasks\xiaohongshu-user-posted
- artifactTruthRoot: C:\Users\13973\Documents\ChatGPT\xhs\artifacts\tasks\xiaohongshu-user-posted
- workspaceKind: external-workspace
- taskMode: 本地复现 / Port
- fallbackMode: 纯算法提取
- deliverableTier: pure-python-browser-accepted
- primaryTopic: signature
- secondaryTopics: (none)
- claimLevel: delivered
- evidenceStatus: validated-delivery
- whyNotDeliveredYet: n/a
- acceptanceGap: 
- nextEvidenceGate: none

## 当前阶段

- 当前阶段：`Port`
- 活跃切入点：EP-001

## 任务契约

- 目标: 提供不依赖浏览器和第三方加密库的纯 Python 签名器，生成 user_posted 所需的 X-s/X-t/X-S-Common，并支持 webSsk 的 x6/x7。
- 不可退让约束: 不得保存或提交原始 cookie、b1 或 webSsk | 每次代码改动必须提交 Git | 每次交付必须通过 Node、Python 和算法自检 | 签名算法必须与当前浏览器样本逐字节一致
- 当前交付层级: pure-python-browser-accepted
- 完成判据: 纯 Python 生成的 x3 与浏览器给定共同随机输入时逐字节一致 | 完整 X-s 与浏览器一致 | X-S-Common 与浏览器一致 | 纯 Python X-s 请求返回 HTTP 200 且 success=true
- 禁止冒充完成的替代态: 浏览器直调 t8 | 仅生成载荷 | 仅测试字符串长度 | 仅本地解码

## 自动续跑决策

- 执行状态：`ready-to-continue`
- 暂停类别: none
- 暂停原因: 
- 下一可执行动作：`运行 verify-once 并完成 task-close。`

## 执行状态机

- 当前执行状态: Port
- 主切入点: EP-001
- 主模式: 本地复现 / Port
- 主专题: signature
- 辅助专题: (none)
- 当前微路线: mns0301 payload -> custom base64 -> SSK proof
- 当前实验类别: pure-python-port
- 当前轮次预算: 6
- 当前已消耗轮次: 4
- 当前停损条件: 同类路线连续两轮无新增高价值证据时必须 retrospective / pivot。
- deepDivePermit.active: false
- deepDivePermit.maxRounds: 0
- deepDivePermit.currentMicroRoute: (none)
- deepDivePermit.subgoal: (none)
- deepDivePermit.milestone: (none)
- deepDivePermit.exitCondition: (none)
- deepDivePermit.expectedHighValueEvidence: (none)

## 验收闭环

- claimLevel: delivered
- acceptanceGap: 
- nextEvidenceGate: none
- acceptancePath: 浏览器抓包得到共同输入样本；纯 Python 生成 x3/X-s/X-S-Common；当前登录会话实测 HTTP 200 且 success=true
- validators: generic-contract
- completionBlockedBy: 
- userRejectedApproaches: （无）

## 关键线索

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

## 下一步

- 运行 verify-once 并完成 task-close。

## 产物路径

- report: report.md
- fixtures: run/fixtures.json
- task-contract: state/task-contract.md
- acceptance-checklist: state/acceptance-checklist.md
- fact-observations: state/fact-observations.json
- candidate-insights: state/candidate-insights.json
- route-state: state/route-state.json
- route-plan: state/route-plan.md
- clues: state/clues.md
- narrative: state/narrative.md
- progress: state/progress.md

## 切入点循环

- activeEntrypoints: EP-001
- entrypointStatuses: EP-001:EXPANDED
- execution.nextEntrypointId: EP-001
- execution.nextExecutableAction: 运行 verify-once 并完成 task-close。
- 候选切入点: EP-001
- 本轮实际验证的切入点: EP-001
- 为什么先试它: 复合场景先做中性分诊，避免一开始就把某个 topic 误当成唯一主线。
- 成功或失败的判据: 能明确缩窄主阻塞点，或激活下一条更高价值的切入点。 / 没有带来新的可执行分歧，且不能支持下一步判断。
- 切换理由 / 复盘:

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

- 成品脚本: run/pure_xhs_sign.py
- 依赖与安装命令: （待补：如 pip install / npm i）
- 完整运行命令: node run/local-repro-example.js
- 样例输入: ⚠ 待补（脱敏）
- 预期输出片段: 浏览器抓包得到共同输入样本；纯 Python 生成 x3/X-s/X-S-Common；当前登录会话实测 HTTP 200 且 success=true
- API 调用示例: （非 API 任务，可省）
- 依赖与安装命令：仅使用 Python 3.10+ 标准库，无需安装依赖。
- 完整运行命令：`C:\Users\13973\anaconda3\python.exe artifacts\tasks\xiaohongshu-user-posted\run\pure_xhs_sign.py --context-file context.json`
- 输入：同一会话的 `a1`、`localStorage.b1`、可选 `localStorage.webSsk` 和 `user_posted` query 参数。
- 输出 / 响应摘要：`X-s` 以 `XYS_` 开头，`X-S-Common` 解码后含 `x0..x12`，服务端返回 HTTP 200 且 `success=true`。

## 本地复现交付

- 本地算法实现: run/pure_xhs_sign.py
- 调用示例: run/local-repro-example.js
- API 调用示例: 
- 运行命令: node run/local-repro-example.js
- 样例输入: 
- 输出 / 响应摘要: 浏览器抓包得到共同输入样本；纯 Python 生成 x3/X-s/X-S-Common；当前登录会话实测 HTTP 200 且 success=true

