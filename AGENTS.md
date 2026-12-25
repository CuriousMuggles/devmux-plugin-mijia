# 插件开发约定

- 本仓是 DevMux 官方插件 `mijia` 的独立仓库；宿主 SDK 与打包/发布工具在主仓 `DevMux`。
- 规则入口：位于 repo 工作区时先读工作区根 `AGENTS.md`，再读本文件；改代码前 `repo start codex/<任务> plugins/mijia` 或 `git switch -c codex/<任务>`，不直接提交 detached HEAD。
- 插件运行期只允许依赖 Python 标准库、`plugin_sdk`、本仓模块与已登记的第三方依赖（`mijiaAPI`、`qrcode`、`requests`）；禁止导入主仓内部模块。
- 单仓自足：`python tools/dev.py bootstrap` 按 `devmux.json` 把锁定主仓拉到 `.deps/DevMux`，之后统一走 `python tools/dev.py ci`（check + pack + test），测试入口为 `tests/run_all.py`；跨仓联调可设置 `DEVMUX_MAIN_ROOT`。
- 米家测试：`tests/test_mijia_service` 的 Windows DPAPI 测试需要当前用户的凭据环境；受限沙箱导致失败时，在有权限的沙箱外重跑同一测试并同时报告两次结果，不得忽略真实失败；DPAPI 预检失败记 `ENV-BLOCKED` 并判失败，不要删除或修改用户米家凭据来排查。
- 不把 `build/`、`dist/`、`.deps/` 等构建产物提交入库；修改 `manifest.json` 需同步递增 `version` 并在提交说明写明。
- 基线与发布：本仓提交后由 `devmux-manifest` 更新 `<project revision>` 并打发布 tag；不要在本仓或主仓手改 manifest/lock。
- 文档：`README.md`、`AGENTS.md` 随本仓维护；引用主仓文档写文字路径，不写跨仓相对链接。
- 提交前展示完整 message 并取得明确确认，首行格式 `NEW/FIX/ENH：简单内容`。
