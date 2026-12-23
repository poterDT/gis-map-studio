# 安装器说明

一条命令把「别人的电脑」变成「能出图的环境」。

```powershell
powershell -ExecutionPolicy Bypass -File install\install_windows.ps1
```

## 参数

| 参数 | 作用 |
|---|---|
| （无） | 探测 → 没有 QGIS 就下载安装 → 写配置 → 补字体 → 体检 |
| `-WithMcp` | 额外建独立 venv 装 `qgis-mcp` + pure-python 后端依赖，并尝试把插件装进 QGIS |
| `-DryRun` | 只打印计划，不下载、不安装、不写配置 |
| `-SkipQgis` | 不碰 QGIS，只做配置回写 / 字体 / 体检（已有 QGIS 或只跑 matplotlib 图种时用） |
| `-Prefix <目录>` | 指定安装目录（MSI 支持 `INSTALLDIR` 时生效，装完仍以实际探测结果为准） |
| `-MsiUrl <url>` | 跳过索引解析，直接用指定 MSI（内网镜像/离线包场景） |
| `-SkipFonts` | 不处理字体（确信本机字体齐全时用） |

## 它按什么顺序判断 QGIS 在哪

`scripts/qgis_env.py` 的顺序，与安装器完全一致：

```
GIS_QGIS_PREFIX  →  config\env.local.json  →  PATH 里的 qgis-ltr-bin.exe  →  常见安装位扫描
```

扫描位包含 `C:\OSGeo4W`、`C:\OSGeo4W64`、`D:\QGIS`、`C:\QGIS`、`C:\Program Files\QGIS *`、
`%LOCALAPPDATA%\Programs\QGIS*`。命中后写 `config\env.local.json`（已 gitignore，含本机路径，别提交）。

## 常见失败

| 现象 | 原因 | 处理 |
|---|---|---|
| 提示需要管理员并弹 UAC | MSI 安装需要提权 | 同意即可；不想提权就手动装 QGIS 后重跑（会自动跳到配置阶段） |
| `没在 https://download.qgis.org/downloads/ 找到 MSI` | 断网 / 镜像改版 / 代理拦截 | `-MsiUrl <本地或镜像的 msi 地址>`；或手动装 QGIS（≥3.28）后重跑 |
| sha256 不符 | 下载被截断或中间人 | 删掉 `%TEMP%` 里的 msi 重下；长期出现就换镜像 |
| `msiexec 退出码 1603` | 权限/已有更高版本/杀软拦截 | 看日志 `%TEMP%\gis-map-studio-install.log` |
| 装完仍探测不到 QGIS | 装到了非常规目录 | `python scripts\qgis_env.py --prefix "<QGIS根目录>" --write` |
| `_core.pyd 找不到指定的模块` | ①没 `add_dll_directory`；②PATH 里有 JDK / MySQL Shell / 微信开发者工具等目录带同名 DLL，抢先命中 | ①本仓库脚本已内置该调用，自己写脚本也要调 `qgis_env.apply()`；②同样靠 `apply()` 自动前置 QGIS 目录并临时剔除遮蔽目录，`doctor.py` 会打 `PATH 遮蔽` 告警 |
| `创建 venv 失败` | QGIS python 缺 ensurepip | `uv venv --python "<QGIS python>" %LOCALAPPDATA%\gis-map-studio\venv-mcp` 后再 `-WithMcp` |
| `qgis-mcp 安装失败` | 出网被拦（PyPI 不可达） | 换镜像 `-i https://pypi.tuna.tsinghua.edu.cn/simple` 或手工装在 venv 里 |
| 字体下载失败 | GitHub raw 不可达 | 手动把任意中文字体装入系统；或把 `NotoSansSC-Regular.otf` 放进 `assets\fonts\` |

## 装完了怎么确认

```powershell
$PY = (python scripts\qgis_env.py --json | ConvertFrom-Json).python
& $PY scripts\doctor.py     # 9 项体检，FAIL 会直接给修复命令
& $PY tests\smoke.py        # 真渲染一张 PNG；PASS = 链路通
& $PY scripts\backends.py   # MCP 后端状态（-WithMcp 之后）
```
