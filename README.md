# mijia

DevMux 官方插件：米家设备登录、设备目录与开关控制。独立 Git 仓库，宿主 SDK 与打包工具由主仓提供。

## 单仓开发与 CI

只克隆本仓即可编译与跑测试，`tools/dev.py` 会按 `devmux.json` 把主仓依赖拉到 `.deps/DevMux`：

```powershell
python tools/dev.py bootstrap
python -m pip install -r .deps/DevMux/requirements.txt
python tools/dev.py check          # 校验 manifest
python tools/dev.py pack           # 生成 dist/mijia.dmp
python tools/dev.py test           # 运行 tests/run_all.py
python tools/dev.py ci             # check + pack + test
```

- `tests/run_all.py` 含 DPAPI 预检：受限环境无法加解密用户凭据时记 `ENV-BLOCKED` 并判失败，需在获授权的当前用户环境重跑，不修改用户凭据。
- 主仓 revision 默认跟随 `devmux.json` 的 `master`，可用 `DEVMUX_HOST_REVISION` 固定；跨仓联调可设置 `DEVMUX_MAIN_ROOT`。

## 目录

- `mijia_service.py`、`main.py`、`index.html`、`mijia.js`、`mijia.css`、`desktop-mijia.*`：插件主体
- `tests/`：米家安全/会话测试、凭据上下文测试与 `run_all.py` 入口
- `manifest.json`：插件清单
