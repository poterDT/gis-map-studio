# 后端选择与降级链（v1 · 2026-12-22）

## 1. 任务类型 → 默认后端映射

| 任务类型 | 首选 | 降级 1 | 降级 2 | 说明 |
|---|---|---|---|---|
| 专题出图（行政区/交通/线路） | qgis | legacy-local（matplotlib 链） | pure-python | 精细整饰优先 QGIS 布局 |
| 手册样式地形图 | legacy-local（qgis_terrain） | qgis | — | 已冻结口径，直接走模板法 |
| 空间分析（buffer/clip/overlay/interpolation） | pure-python | qgis | pro | 无 GUI 最稳 |
| 数据转换/投影变换 | pure-python | qgis | arcmap | ogr/gdal 直读 |
| 存量 mxd/10.x 数据 | arcmap | pro | pure-python（读 shp/gdb 受限） | py2.7 桥 experimental |
| Pro 工程/精细布局 | pro | qgis | — | headless 与 GUI 渲染有差异，布局走 GUI 会话 |
| 图层发布 | geoserver | — | — | REST |
| 大栅格处理 | pure-python（Rasterio） | qgis | — | 分块策略 |

## 2. auto 选择算法

```
def choose_backend(task, registry):
    candidates = mapping[task.type]                     # 上表
    for b in candidates:
        if registry[b].enabled and health_check(b).ok:  # 每会话首跑+缓存 5 min
            return b
    raise Blocked("无可用后端，触发门3 提醒")
```

- 每次选择写日志：`backend=qgis, reason=首选可用 / 降级(qgis 健康检查失败: …)`。
- 用户指定后端（G5）时只验该后端，失败触发门3。

## 3. 健康检查工具（每后端一个只读工具）

| 后端 | 工具 | 通过标准 |
|---|---|---|
| qgis | `qgis.project_info` | 返回版本号与工程路径 |
| pure-python | `py.versions` | 返回 geopandas/rasterio 版本 |
| arcmap | `arcmap.document_info` | 返回当前 mxd 名 |
| pro | `pro.project_info` | 返回 aprx 名 |
| geoserver | `gs.version` | REST `/about/version` 200 |

## 4. MCPHub 聚合规范

1. 每个后端 Server 注册进网关，声明 `name_prefix`（`qgis`/`pro`/`arcmap`/`py`/`gs`）。
2. 网关对 Agent 呈现合并工具列表，工具名 = `<prefix>.<tool>`。
3. 网关统一：鉴权（本地 token）、日志（每调用留痕）、路由（前缀分发）。
4. Agent 禁止调用无前缀裸名工具。

## 5. 并行执行规范

- 并行单位 = DAG 中无依赖的任务节点；同一工程文件/同一可写数据源加互斥锁（K-M19）。
- 读多写少：取数阶段可全并行；写同一工程串行。
- 并行调用间复用同一 MCP Server 连接；长任务超时阈值 ≥ P95（K-M32）。
