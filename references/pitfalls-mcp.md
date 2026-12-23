# MCP/Windows 桥接坑表（八大组 · v1 · 2026-12-22）

> 五字段格式：触发条件 → 动作 → 验收 → 证据 → 落点。新坑先进 `inbox.md`，满 5 条合并，编号 K-M## 永久。

## 组1 stdio 传输层（翻车最多）

- **K-M01 stdout 污染**：任何 print/banner/库自带输出/GIS 进度打印进 stdout → 打断单行 JSON-RPC 断连。动作：stdout 只许 MCP 消息；日志全走 stderr；GIS 脚本进度重定向到 stderr。验收：抓包 0 污染行（回归 T6）。
- **K-M02 编码不统一**：Windows 控制台默认非 UTF-8；中文图层名/路径乱码。动作：`chcp 65001`、Python `-X utf8`、子进程 env 显式 `PYTHONIOENCODING=utf-8`。验收：中文路径往返一致。
- **K-M03 管道死锁**：stderr 大量输出塞满缓冲 → 进程卡住无报错。动作：Host 持续消费 stderr；批量分析/渲染时分批输出。验收：10 分钟长任务不挂。
- **K-M04 消息格式**：一条 JSON 一行；pretty-print 多行 JSON 直接解析失败。动作：`json.dumps` 单行输出。验收：同 K-M01。
- **K-M05 进程残留**：Windows 无 SIGTERM 语义；关 stdin 后桥不退 → 锁工程文件/端口占用。动作：stdin EOF 看门狗自杀；退出前释放工程锁。验收：连续启停 10 次无残留进程。
- **K-M06 .cmd 不可直接 spawn**：`npx/uvx` 是 cmd 脚本，直接 spawn 报 ENOENT/EINVAL。动作：`cmd /c npx …` 或绝对路径 exe。验收：冷启动成功。

## 组2 路径/配置/JSON 转义

- **K-M07 反斜杠转义**：JSON 里 `\g \t` 被吞。动作：全正斜杠或 `\\`。验收：长中文路径往返一致。
- **K-M08 带空格路径**：Program Files/AppData/安装目录引号处理不一致。动作：args 数组传参不拼字符串。验收：含空格安装目录启动成功。
- **K-M09 超长路径**：>260 字符/末尾点/保留名 → "看着正常打开是另一个文件"。动作：`\\?\` 前缀；栅格/多级目录预检长度。验收：300 字符路径读写一致。
- **K-M10 环境变量缺失**：spawn 不带终端 env；`PATH/PROJ_LIB/GDAL_DATA/PYTHONPATH/ComSpec/TMP` 缺 → GIS 库找不到驱动/投影。动作：后端配置显式 env 注入（config/backends.json env 节）。验收：裸 cmd 无环境启动健康检查 PASS。
- **K-M11 虚拟环境漂移**：venv/uv 路径写死后失效；多 GIS 自带 Python 混用。动作：解释器绝对路径入配置；四环境隔离（R-08）。验收：重启/换终端后健康检查 PASS。

## 组3 Python 运行时

- **K-M12 版本隔离冲突**：FastMCP/GeoPandas/arcpy/PyQGIS 各要不同 Python，共用一个解释器必炸。动作：一后端一解释器；禁跨环境共享 site-packages。
- **K-M13 SDK 版本不兼容**：mcp/fastmcp 大版本 API 不同；旧教程 import 失败。动作：锁版本进 backends/<name>.md；健康检查首跑。
- **K-M14 DLL 加载失败**：GDAL/Shapely/PyQGIS 依赖 DLL 不在 PATH。动作：QGIS 三 bin 前置 PATH（`qgis-ltr\bin;D:\QGIS\bin;qt5\bin`）。
- **K-M15 管道缓冲差异**：非交互管道下消息延迟/合并。动作：每条消息后 flush；`sys.stdout.reconfigure(line_buffering=True)`。

## 组4 进程/权限/安全软件

- **K-M16 UAC 权限不一致**：Host 与 GIS 权限不一致 → 目录读写拒绝。动作：Host 与 GIS 同权限级启动。
- **K-M17 Defender 静默拦截**：本地进程调外部程序被当自动化脚本隔离，日志无提示。动作：白名单桥接目录；现象=服务"消失"。
- **K-M18 端口/防火墙**：TCP 桥残留占端口；防火墙弹窗；127.0.0.1 与 localhost 解析差异。动作：固定端口+启动前探活；优先 named pipe/socket。
- **K-M19 文件锁**：ArcMap/QGIS 对 shp/gdb/mxd/工程持独占锁；并行调用报"文件正在使用"且错误非标准。动作：DAG 调度对同一工程文件加互斥锁。
- **K-M20 TEMP 漂移**：不同进程 TEMP/TMP 不一致 → 导出文件"成功但不存在"。动作：产物目录显式传绝对路径，不依赖 TEMP。

## 组5 HTTP/SSE 传输

- **K-M21 SSE≠Streamable HTTP**：老 SSE 双端点与新版不互通 → 连接成功但 tools/list 空。动作：客户端/服务端版本对齐；优先 stdio。
- **K-M22 Host 校验**：FastMCP 判 127.0.0.1≠localhost → 403。动作：白名单两者都加。
- **K-M23 系统代理污染**：回环请求被 WinHTTP 代理带走。动作：spawn env 置 `NO_PROXY=localhost,127.0.0.1`。
- **K-M24 自签证书**：Windows 根证书库与 Node/Python 自带库不一致。动作：内网一律 http 回环，不上 TLS。

## 组6 GIS 专属

- **K-M25 ArcMap py2.7 孤岛**：现代 MCP SDK 全 py3 → 必须双层桥（py2 socket 桥 + py3 FastMCP）；序列化只传 JSON 可表达类型；arcpy 不能脱离 ArcMap 进程。
- **K-M26 Pro 环境捆绑**：Pro conda 不可乱升 pip；headless 与 GUI 布局/符号渲染结果不一致 → 布局类必须 GUI 会话内跑。
- **K-M27 QGIS 插件生命周期**：插件绑主窗口；最小化/切工程 API 行为变；服务异常退出不自动重启；多图层并发线程不安全 → 健康检查+重连，写操作串行化。
- **K-M24b GDAL CLI 封装**：代码页/连接串引号诡异；stderr 警告混正常输出 → 以 exit code 判成败，警告只记录。
- **K-M28 大 GeoJSON 序列化**：单行超长某些客户端流解析出错；Agent 换行格式化破坏协议。动作：大结果写文件返回路径，不内联。

## 组7 客户端/工具发现

- **K-M29 配置不热加载**：改完 json 点刷新无效 → 整进程重启 Host。
- **K-M30 Inspector 能通≠Cursor 通**：Inspector 也受 PATH/shell/编码影响 → 排障以目标 Host 为准。
- **K-M31 工具描述特殊字符**：描述里换行/反斜杠/中文致部分客户端解析异常 → 描述单行纯文本。
- **K-M32 超时与并发**：GIS 重任务几十秒~几分钟；客户端超时短断开但 GIS 还在跑 → 超时阈值≥P95；断开后任务可查询可取消。

## 组8 安全

- **K-M33 stdio 无鉴权**：提示注入可驱使 MCP 读写本地空间数据/跑任意脚本 → 禁暴露任意脚本执行工具；工具白名单。
- **K-M34 错误泄露**：arcpy/PyQGIS 堆栈带本地路径/SDE 账号 → 错误脱敏后返回。
- **K-M35 工具名冲突**：多服务都有 buffer/clip → MCPHub 统一前缀（`qgis.buffer`），Agent 按前缀路由。

## 排障顺序（固化）

1. 终端裸跑 MCP Server，确认干净 MCP 流、日志全在 stderr。
2. `@modelcontextprotocol/inspector` 验证服务本身。
3. 核对：解释器绝对路径、PATH、GIS env、编码、是否 shell 启动。
4. 查有无库/脚本偷打 stdout。
5. 短任务+长任务压测：管道不卡、进程不残留、文件无锁。
6. 最后接 MCP 网关/Host。
