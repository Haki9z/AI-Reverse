# 浏览器内可控复用说明

## 验证环境

- 浏览器：Chrome，已登录小红书网页。
- 页面：`https://www.xiaohongshu.com/user/profile/60bedd8f0000000001002e0e`
- 调试通道：`js-reverse` / Chrome DevTools。
- 会话策略：复用现有 cookie、浏览器存储和页面签名运行时，不复制 cookie。

## 调用链

1. 页面异步模块 `User.e89f7325.js` 的 `fetchNotes` 发起用户笔记分页。
2. `vendor-dynamic.80f8fc33.js` 的生成函数 `getApiSnsWebV1UserPosted` 调用 HTTP client。
3. HTTP 请求拦截器 `xhsSign` 通过 `getRealUrl` 取得 path + query 规范化字符串。
4. `seccore_signv2` 对规范化字符串计算 32 位十六进制摘要，并调用 `window.mnsv2`。
5. 最终发出 `GET /api/sns/web/v1/user_posted`，携带 `X-s`、`X-t`、`X-S-Common` 和 `x-rap-param`。

## 桥接方式

向 `window.webpackChunkxhs_pc_web` 推入探针 chunk 后可以取得 Webpack 运行时
`require`。当前版本的 API 模块 id 为 `25717`，导出键 `t8` 对应
`getApiSnsWebV1UserPosted`。桥接脚本还支持从模块缓存中搜索同名函数，以降低版本升级后
module id 变化的影响。

生成函数的参数必须放在 `{ params: { ... } }` 中；如果参数放在顶层，请求路径不会带上
query。

## 使用

1. 在已登录的小红书页面打开 DevTools Console。
2. 粘贴 `browser-repro-script.js` 并执行。
3. 调用 `XhsUserPosted.getRuntimeStatus()` 检查桥接状态。

单页请求：

```js
const page = await XhsUserPosted.request({
  userId: "60bedd8f0000000001002e0e",
  cursor: "",
  num: 30,
  xsecToken: "从页面 URL 获取",
  xsecSource: "pc_like"
});
```

多页请求：

```js
const result = await XhsUserPosted.all({
  ...XhsUserPosted.fromCurrentProfileUrl(),
  maxPages: 3
});
```

## 请求与响应契约

- 方法：`GET`
- 端点：`https://edith.xiaohongshu.com/api/sns/web/v1/user_posted`
- 参数：`num`、`cursor`、`user_id`、`image_formats`、`xsec_token`、`xsec_source`
- 响应：`{ cursor, notes, hasMore }`
- 笔记：`notes` 数组；实际线上第一页返回 31 条（含置顶逻辑），后续页使用 `num=30`。

## 稳定性

已通过当前登录会话验证两页请求，均为 HTTP 200；第二页使用第一页返回的 cursor，返回
30 条笔记。脚本不依赖手工复制签名值，每次请求由页面原始 HTTP client 重新签名。

## 限制

- 必须在已登录的小红书网页中运行。
- 若站点更新 Webpack chunk 或移除模块导出 `t8`，需要重新定位生成函数。
- 本方案属于浏览器内可控复用；`window.mnsv2` 仍是站点内置混淆运行时，未迁移成纯 Node 算法。
