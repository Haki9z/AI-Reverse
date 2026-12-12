# 原始资料归档

此目录保留整理前的材料，当前入口为上级 README.md 和 sign.py。

- run/pure_xhs_sign.py：未改动的原版签名器，用于精简前后对照。
- run/browser-repro-script.js 等：历史浏览器桥接和复现脚本。
- run/*fixtures.json：原始脱敏样本和历史验证声明。
- report.md、state/、task.json、core-task.json：原任务快照，含旧路径和部分矛盾状态，不作为本次验收结论。
- original-README.md：整理前根说明，路径按历史原样保留。

可在本目录运行 npm test，检查旧浏览器桥接及旧 Python 单测；原 npm 命令绑定个人 Python 路径的问题已改为使用 python。
npm run verify 保留历史入口，但依赖原作者本机 web-reverse skill 验证器及任务环境，不是可移植公共验证命令。
常规验证请在上级项目目录执行 python -m unittest discover -s test -v。
