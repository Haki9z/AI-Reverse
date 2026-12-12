<!-- generated: task-contract; source=task.taskContract; do-not-edit-directly -->

# 任务契约

- 目标: 提供不依赖浏览器和第三方加密库的纯 Python 签名器，生成 user_posted 所需的 X-s/X-t/X-S-Common，并支持 webSsk 的 x6/x7。
- 不可退让约束: 不得保存或提交原始 cookie、b1 或 webSsk | 每次代码改动必须提交 Git | 每次交付必须通过 Node、Python 和算法自检 | 签名算法必须与当前浏览器样本逐字节一致
- 当前交付层级: pure-python-browser-accepted
- 完成判据: 纯 Python 生成的 x3 与浏览器给定共同随机输入时逐字节一致 | 完整 X-s 与浏览器一致 | X-S-Common 与浏览器一致 | 纯 Python X-s 请求返回 HTTP 200 且 success=true
- 禁止回退 / workaround: 把浏览器桥接冒充纯 Python 交付 | 提交原始会话 token | 把本地载荷可解码冒充服务端接受
- 禁止冒充完成的替代态: 浏览器直调 t8 | 仅生成载荷 | 仅测试字符串长度 | 仅本地解码
- 当前 claimLevel: delivered
- 契约状态: active
