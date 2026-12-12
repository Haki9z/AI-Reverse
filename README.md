# 小红书 `user_posted` 接口逆向

本项目复用小红书网页当前的登录会话、Webpack API 模块和 `X-s` 签名器，调用：

```text
GET https://edith.xiaohongshu.com/api/sns/web/v1/user_posted
```

交付脚本位于：

```text
artifacts/tasks/xiaohongshu-user-posted/run/browser-repro-script.js
```

使用方式：

1. 在已登录的小红书页面打开 Chrome DevTools Console。
2. 粘贴 `browser-repro-script.js` 的全部内容并回车。
3. 调用 `XhsUserPosted.request(...)` 或 `XhsUserPosted.all(...)`。

示例：

```js
const result = await XhsUserPosted.request({
  userId: "60bedd8f0000000001002e0e",
  cursor: "",
  num: 30,
  xsecToken: "页面 URL 中的 xsec_token",
  xsecSource: "pc_like"
});
```

脚本依赖当前浏览器中的真实会话与站点签名模块，不接收、保存或提交 cookie。

纯 Python 签名器位于：

```text
artifacts/tasks/xiaohongshu-user-posted/run/pure_xhs_sign.py
```

`generate(context, pinned=None)` 可生成 `X-s`、`X-t`、`X-S-Common` 和可选的
SSK `x6/x7`。核心算法只使用 Python 标准库；调用方需要提供同一会话的 `a1`、
`localStorage.b1` 和可选的 `localStorage.webSsk`。

示例：

```python
from pure_xhs_sign import generate

result = generate({
    "method": "GET",
    "uri": "/api/sns/web/v1/user_posted",
    "params": {
        "num": 30,
        "cursor": "",
        "user_id": "60bedd8f0000000001002e0e",
        "image_formats": "jpg,webp,avif",
        "xsec_token": "页面 URL 中的 xsec_token",
        "xsec_source": "pc_like",
    },
    "a1": "a1 cookie",
    "b1": "localStorage.b1",
    "web_ssk": "localStorage.webSsk",
})
print(result["headers"])
```

运行测试：

```powershell
npm test
npm run verify
```
