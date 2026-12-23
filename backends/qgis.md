# 后端：QGIS（qgis-mcp）· 首选

> **许可提醒**：`qgis-mcp` 是上游 **GPL-2.0** 独立项目。本仓库**不分发**它，只提供「一台机器上安装并接线」的说明与安装器开关。不要把它的源码拷进本仓库再以 MIT 发布。

## 一条命令（推荐）

```powershell
powershell -ExecutionPolicy Bypass -File install\install_windows.ps1 -WithMcp
```

它做三件事：建独立 venv（`%LOCALAPPDATA%\gis-map-studio\venv-mcp`）→ `pip install qgis-mcp` 与 pure-python 依赖 → 尝试把 `qgis_mcp_plugin` 装进 QGIS 默认 profile。

## 手工 4 步

1. 装后端包（独立 venv，**不要**塞进 QGIS python）：
   ```powershell
   <QGIS python> -m venv %LOCALAPPDATA%\gis-map-studio\venv-mcp
   %LOCALAPPDATA%\gis-map-studio\venv-mcp\Scripts\python.exe -m pip install qgis-mcp
   ```
2. 装 QGIS 桥接插件：QGIS → 插件 → 管理并安装插件 → 搜 `qgis_mcp_plugin` → 启用；
   或跑上游的 `install.py --profile default --non-interactive`。启用后插件在 QGIS 内起 socket 服务（默认 `127.0.0.1:9876`）。
3. 确认端口在听：`Test-NetConnection 127.0.0.1 -Port 9876`。
4. 起 Server 并接进 MCP Host：命令取 `config/backends.json` 的 `qgis.command`
   （占位符由 `scripts/backends.py` 解析），客户端 `tools/call qgis.project_info` 返回 QGIS 版本即通。

## 环境

- QGIS 路径不写死：`python scripts/qgis_env.py` 探测；`QENV["bin_dirs"]` 就是需要前置的 PATH 段。
- 环境变量由 `qgis_env.apply()` 统一注入（PATH / PYTHONPATH / sys.path / `os.add_dll_directory` / `QT_QPA_*`）。
- QGIS python 无 ssl → HTTPS 请求走系统 curl（curl 会吃系统代理，代理坏了会表现为 timeout）。

## 坑（详见 references/pitfalls-mcp.md）

- K-M01 stdout 污染：PyQGIS 脚本进度打印必须重定向 stderr。
- K-M27 插件生命周期：绑主窗口；最小化/切工程 API 行为变化；服务异常退出不自动重启 → 健康检查失败即重连，写操作串行化。
- K-M19 文件锁：工程/shp 被 QGIS 打开时独占。

## 降级对象

`legacy-local`（本地 scripts/ 链）→ `pure-python`。
