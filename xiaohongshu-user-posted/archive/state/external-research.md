<!-- generated: external-research; source=task.externalRefs; do-not-edit-directly -->

# 外部检索

- 状态: completed
- 提供方: web
- 模式: auto
- 搜索轮次: 2
- 查询: 小红书 window.mnsv2 X-s mns0301 reverse github | 小红书 X-S-Common mnsv2 逆向 Python
- 最后应用时间: 2026-12-12T00:00:00+08:00
- 最后决策摘要: 采纳公开算法骨架，以当前浏览器样本修正版本差异并完成服务端验收。
- 置信度: 0.9

## 策略评估

- 策略路径: docs/reference/search-decision-policy.md
- 策略版本: 1
- 评估时间: 2026-12-12T00:00:00+08:00
- 模式: auto
- 决策: search-completed
- 原因: known mns0301 provider | public implementations available
- 可检索性评分: 0.9

## 触发信号

- signature
- JSVMP signer

## 特征束

- Hosts: edith.xiaohongshu.com, www.xiaohongshu.com
- URL Path Hints: /api/sns/web/v1/user_posted
- Keywords: mns0301, X-s, X-S-Common, webSsk
- Function Names: window.mnsv2, seccore_signv2, xhsSign
- Route Tracks: signature, jsvmp
- Topic Hints: signature, jsvmp, session

## 结果摘要

- [object Object]

## 命中参考

- xhshow | https://github.com/Cloxl/xhshow | status=review
- xhshow-ts | https://unpkg.com/@ikenxuan/xhshow-ts@1.2.0/dist/index.mjs | status=review

## 已采纳结论

- 144-byte payload layout
- XOR key
- x3 and outer Base64 alphabets
- x6/x7 SSK proof formula
- X-S-Common schema

## 已拒绝结论

- （无）

## 未决问题

- x-rap-param 仍需单独生成或在浏览器会话内复用

## 候选切入点草案

- （无）

## Probe 草案

- （无）

## 草案对账

- Merge: 0
- Review: 0
- Reject: 0
- （无）

## 备注

- 外部实现仅作路线参考，最终以当前页面逐字节样本为准。
