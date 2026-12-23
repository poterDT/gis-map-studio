# 后端：QGIS（qgis-mcp）· 首选

## 安装 4 步
1. QGIS 装 qgis-mcp 桥接插件（插件目录或 zip 安装），启用后在 QGIS 内启动内置 socket 服务（默认 127.0.0.1:9876）。
2. 确认端口在听：`Test-NetConnection 127.0.0.1 -Port 9876`。
3. 起 FastMCP Server：解释器 `D:\QGIS\apps\Python312\python.exe`，命令见 `config/backends.json` 的 qgis.command；stdio 配进 MCP Host。
4. 客户端 `tools/call qgis.project_info` 冒烟，返回 QGIS 版本即通。

## 环境
- PATH 前置：`D:\QGIS\apps\qgis-ltr\bin;D:\QGIS\bin;D:\QGIS\apps\qt5\bin`
- headless：`QT_QPA_PLATFORM=offscreen`、`QT_QPA_FONTDIR=C:\Windows\Fonts`、`PYTHONPATH=D:\QGIS\apps\qgis-ltr\python;...\plugins`
- QGIS python 无 ssl → HTTPS 请求走系统 curl。

## 坑（详见 references/pitfalls-mcp.md）
- K-M01 stdout 污染：PyQGIS 脚本进度打印必须重定向 stderr。
- K-M27 插件生命周期：绑主窗口；最小化/切工程 API 行为变化；服务异常退出不自动重启 → 健康检查失败即重连，写操作串行化。
- K-M19 文件锁：工程/shp 被 QGIS 打开时独占。

## 降级对象
`legacy-local`（本地 scripts/ 链）→ `pure-python`。
