# -*- coding: utf-8 -*-
"""环境体检 —— 装完之后先跑这个，一条命令说清「哪一步会挂、怎么修」。

用法：<QGIS python> scripts/doctor.py [--json] [--strict]
退出码：0 全通 / 2 致命（QGIS 或 GDAL 不可用）/ 3 只有告警
"""
import json, os, platform, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import qgis_env  # noqa: E402

ROWS = []


def row(level, name, detail, fix=""):
    ROWS.append({"level": level, "name": name, "detail": str(detail), "fix": fix})


def check_python():
    row("ok", "解释器", "%s (%s)" % (sys.version.split()[0], sys.executable))
    in_qgis = True
    try:
        import qgis  # noqa: F401
    except Exception:
        in_qgis = False
    if in_qgis:
        row("ok", "运行在 QGIS Python 内", "是")
    else:
        row("warn", "运行在 QGIS Python 内", "否 —— 地形/线路执行器需要 QGIS 自带 Python",
            "用 <QGIS>/apps/Python3*/python.exe 运行，或跑 install\\install_windows.ps1")
    if os.name != "nt":
        row("warn", "平台", "%s —— 本仓库脚本按 Windows 路径与 PowerShell 口径编写" % platform.system(),
            "Linux/macOS 需自行改写路径层")
    return in_qgis


def check_qgis():
    d = qgis_env.info()
    if not d["ok"]:
        row("fail", "QGIS", "未找到", d.get("hint", ""))
        return None
    row("ok", "QGIS 根目录", "%s（来源 %s）" % (d["prefix"], d["source"]))
    row("ok" if d["python"] else "fail", "QGIS python", d["python"] or "缺失")
    row("ok" if d["svg_arrows_exists"] else "warn", "指北针 SVG 箭头库", d["svg_arrows"],
        "" if d["svg_arrows_exists"] else "缺 svg/arrows，qgis_terrain 的指北针会退化")
    return d


def check_libs():
    ok = True
    # 先说一句 PATH 里被剔掉的遮蔽目录：这是 import qgis.core 失败的最常见外因
    env = qgis_env.info()
    shadow = env.get("path_shadowed") or []
    if shadow:
        row("warn", "PATH 遮蔽", "已临时剔除 %d 个含同名 DLL 的目录：%s" % (len(shadow), "; ".join(shadow[:3])),
            "无需处理（仅本进程剔除）；若要用这些目录里的命令行工具，请显式写全路径")
    for mod, label in [("osgeo.gdal", "GDAL"), ("numpy", "numpy"), ("shapely", "shapely"),
                       ("scipy", "scipy"), ("matplotlib", "matplotlib"), ("PIL", "Pillow")]:
        try:
            m = __import__(mod, fromlist=["*"])
            v = getattr(m, "__version__", "")
            row("ok", label, v or "已装")
        except Exception as ex:
            ok = False
            row("fail", label, "缺失：%s" % ex, "重装 QGIS（自带完整栈），不要用系统 Python pip 装 GDAL")
    try:
        from qgis.core import Qgis
        row("ok", "PyQGIS", getattr(Qgis, "QGIS_VERSION", "已装"))
    except Exception as ex:
        ok = False
        row("fail", "PyQGIS", "import 失败：%s" % ex, "确认用 QGIS 自带 Python，且已 apply 环境（PATH/QGIS_PREFIX_PATH）")
    return ok


def check_fonts():
    try:
        import fonts as F
    except Exception as ex:
        row("warn", "字体模块", "导入失败：%s" % ex)
        return
    rep = F.report()
    if rep["cjk_ok"]:
        row("ok", "中文字体", "可用（%d 个家族）" % rep["families"])
        if rep["missing"]:
            row("warn", "白名单替代", "、".join("%s→%s" % (k, rep["mapped"][k]) for k in rep["missing"]),
                "版式观感会变，不影响出图；要还原请装对应字体")
    else:
        row("fail", "中文字体", "机上没有任何中文字体 —— 会整片豆腐块", rep.get("hint"))


def check_dirs():
    work = os.environ.get("QGIS_TERRAIN_WORK", os.path.expanduser("~/gis_work"))
    try:
        os.makedirs(work, exist_ok=True)
        probe = os.path.join(work, ".doctor_probe")
        with open(probe, "w", encoding="utf-8") as f:
            f.write("ok")
        os.remove(probe)
        row("ok", "工作目录", work)
    except Exception as ex:
        row("fail", "工作目录", "%s 不可写：%s" % (work, ex), "设 QGIS_TERRAIN_WORK 指向可写目录")
    cfgdir = os.environ.get("GIS_MAPS_CFG_DIR", os.path.join(SKILL, "config"))
    row("ok" if os.path.isdir(cfgdir) else "warn", "配置目录", cfgdir)


def check_backends():
    try:
        import backends as B
        st = B.status()
    except Exception as ex:
        row("warn", "后端注册表", "解析失败：%s" % ex)
        return
    ready = [k for k, v in st["backends"].items() if v["ready"] and v["enabled"]]
    pend = [k for k, v in st["backends"].items() if not v["ready"] and v["enabled"]]
    if ready:
        row("ok", "MCP 后端就绪", "、".join(ready))
    if pend:
        row("warn", "MCP 后端待装", "、".join(pend), "install\\install_windows.ps1 -WithMcp")
    if not ready and not pend:
        row("warn", "MCP 后端", "全部未启用 —— 只用本地 QGIS 脚本时可忽略")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    qgis_env.apply(strict=False)
    ok_py = check_python()
    d = check_qgis()
    ok_lib = check_libs() if d else False
    check_fonts()
    check_dirs()
    check_backends()

    fatal = [r for r in ROWS if r["level"] == "fail"]
    warns = [r for r in ROWS if r["level"] == "warn"]
    if "--json" in argv:
        print(json.dumps({"rows": ROWS, "fatal": len(fatal), "warn": len(warns),
                          "qgis": d, "qgis_python": ok_py}, ensure_ascii=False, indent=2))
    else:
        icon = {"ok": " OK ", "warn": "WARN", "fail": "FAIL"}
        print("gis-map-studio 环境体检")
        print("-" * 74)
        for r in ROWS:
            print("[%s] %-18s %s" % (icon[r["level"]], r["name"], r["detail"]))
            if r["fix"] and r["level"] != "ok":
                print("        ↳ 修复：%s" % r["fix"])
        print("-" * 74)
        print("结论：%s（失败 %d / 告警 %d）" % ("可出图" if not fatal else "不可出图", len(fatal), len(warns)))
    if fatal:
        return 2
    return 3 if warns else 0


if __name__ == "__main__":
    sys.exit(main())
