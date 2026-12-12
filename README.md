# AI-Reverse

签名逆向项目集合。根目录下每个业务文件夹对应一个独立项目。

| 项目 | 接口 / 算法 | 实现 | 测试 |
| --- | --- | --- | --- |
| [小红书 user_posted](xiaohongshu-user-posted/README.md) | X-s、X-t、X-S-Common；SDK 4.4.3 / mns0301 | Python 标准库 | 固定向量、原版对照、结构测试 |

## 项目约定

```text
项目名/
├── README.md       # 接口、逆向过程、输入、算法、用法、验证边界
├── sign.py         # 精简纯 Python 签名；不发请求、不调用 JS / 浏览器
├── test/           # 可选：独立测试及脱敏向量
│   ├── __init__.py
│   ├── test_sign.py
│   └── vectors.json
└── archive/        # 可选：原始逆向资料和历史实现
```

每个项目独立运行。测试固定时间、随机数和环境状态，与已有预期值比较；记录向量来源和版本，不能只检查长度或编码可逆。

从仓库根目录运行：

```bash
python -m unittest discover -s xiaohongshu-user-posted/test -v
```

后续项目沿用上述结构，并在此表登记。真实会话数据放在仓库外；归档中的报告和路径属于历史记录，当前入口以项目 README 为准。
