# 后端：GeoServer（REST 封装）· P2

## 安装 4 步
1. GeoServer 起服务（默认 http://127.0.0.1:8080/geoserver）。
2. 起 geoserver-mcp（FastMCP 包 REST），凭据走环境变量（`GS_USER`/`GS_PASS`），禁写进日志与仓库。
3. `tools/call gs.version` 返回版本号即通。
4. 冒烟：发布测试图层 → REST GET 200 → 删除清理。

## 工具面（最小集）
`gs.version` / `gs.publish_layer` / `gs.set_style` / `gs.create_workspace` / `gs.delete_layer`。

## 关键约束
- 工作区/数据存储名冲突先查后建。
- 错误信息脱敏（K-M34）。
- 发布类验收= REST GET 200 + 预览无异常 + 清理无残留。
