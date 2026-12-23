# 后端：ArcGIS Pro（Add-in 桥）· P1

## 安装 4 步
1. Pro 装 Add-in 桥（.NET named pipe 服务，默认 `\\.\pipe\arcgis_pro_mcp`）。
2. 用 Pro 自带 conda 的 python（`...\arcgispro-py3\python.exe`）起 FastMCP Server。
3. 客户端 `tools/call pro.project_info` 冒烟。
4. 布局类任务必须走 GUI 会话内执行（headless 渲染结果与 GUI 不一致，K-M26）。

## 关键约束
- Pro conda 环境不可乱升 pip 包。
- 工程 .aprx 独占锁（K-M19）。
- 布局导出/符号渲染验收必须与 GUI 目检一致。

## 降级对象
`qgis`。
