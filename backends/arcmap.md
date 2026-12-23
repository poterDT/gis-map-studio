# 后端：ArcMap 10.4–10.8（arcmap-mcp）· experimental

## 安装 4 步
1. ArcMap 装 py2.7 socket 桥（Add-in/脚本工具），在 ArcMap 进程内启动本地端口。
2. 另起 py3 FastMCP Server（`server_py3.py`），配置见 `config/backends.json` 的 arcmap 节。
3. 两层各验一次：py2 桥直连 socket 发 ping；py3 Server 在 MCP Inspector 里 `tools/list`。
4. `tools/call arcmap.document_info` 返回当前 mxd 名即通。

## 关键约束
- **Python 2.7 孤岛**（K-M25）：arcpy 只能活在 ArcMap 进程；桥=py2 socket + py3 FastMCP 双层；跨层只传 JSON 可表达类型（dict/list/str/num），禁传 shapely 对象。
- 错误堆栈脱敏后再返回（K-M34）。
- 工程文件独占锁（K-M19）：并行写同一 mxd 必须加互斥锁。

## 降级对象
`pro` → `pure-python`（仅读 shp/gdb，不保 mxd 布局）。
