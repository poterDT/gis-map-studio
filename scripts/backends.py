# -*- coding: utf-8 -*-
"""后端注册表解析 —— 把占位符换成真路径，并判断每个后端「现在能不能起来」。

config/backends.json 里只允许占位符：
  {PY} {SKILL} {QGIS_PREFIX} {QGIS_APP} {MCP_PY} {HOME}

对外：
  load()            读 config/backends.json（未展开）
  expand(obj)       递归替换占位符
  status()          逐后端：enabled / 命令 / 可执行体是否存在 / 依赖是否齐 / 结论
  write_local()     展开结果落盘 config/backends.local.json（不入库）

CLI：python scripts/backends.py [--json] [--write]
"""
import json, os, shutil, sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qgis_env  # noqa: E402


def _mcp_py():
    if os.environ.get("GIS_MAPS_MCP_PY"):
        return os.environ["GIS_MAPS_MCP_PY"]
    base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
    return os.path.join(base, "gis-map-studio", "venv-mcp", "Scripts", "python.exe")


def placeholders():
    d = qgis_env.info()
    return {
        "PY": d.get("python") or "python",
        "SKILL": SKILL,
        "QGIS_PREFIX": d.get("prefix") or "",
        "QGIS_APP": d.get("app_dir") or "",
        "MCP_PY": _mcp_py(),
        "HOME": os.path.expanduser("~"),
    }


def expand(obj, table=None):
    table = table or placeholders()
    if isinstance(obj, str):
        for k, v in table.items():
            obj = obj.replace("{%s}" % k, v or "")
        return obj.replace("\\", "/") if os.name == "nt" else obj
    if isinstance(obj, list):
        return [expand(x, table) for x in obj]
    if isinstance(obj, dict):
        return {k: expand(v, table) for k, v in obj.items()}
    return obj


def load():
    with open(os.path.join(SKILL, "config", "backends.json"), encoding="utf-8") as f:
        return json.load(f)


def _exe_ok(cmd):
    if not cmd:
        return False, "未配置 command"
    exe = cmd[0]
    if os.path.isabs(exe):
        return (os.path.exists(exe), exe if not os.path.exists(exe) else "ok")
    return (shutil.which(exe) is not None, exe)


def _module_ok(py, rest):
    """"-m pkg.mod" 或 "路径/script.py" 是否存在。"""
    if not os.path.exists(py):
        return False, "解释器不存在"
    if len(rest) >= 2 and rest[0] == "-m":
        mod = rest[1]
        try:
            import importlib.util
            return (importlib.util.find_spec(mod.split(".")[0]) is not None, mod)
        except Exception:
            return (False, mod)
    for a in rest:
        if a.lower().endswith(".py"):
            return (os.path.exists(a), a)
    return (False, "未找到脚本或 -m 模块")


def status():
    reg = expand(load())
    out = {"qgis_env": qgis_env.info(), "mcp_python": _mcp_py(), "backends": {}}
    for name, b in reg["backends"].items():
        cmd = b.get("command") or []
        ok, detail = _exe_ok(cmd)
        if ok and len(cmd) > 1:
            ok, detail = _module_ok(cmd[0], cmd[1:])
        rec = {"enabled": bool(b.get("enabled")), "ready": ok, "command": cmd, "detail": detail,
               "install": b.get("install", {}), "notes": b.get("notes", "")}
        if not ok and b.get("command_fallback"):
            for alt in b["command_fallback"]:
                o2, d2 = _exe_ok(alt)
                if o2 and len(alt) > 1:
                    o2, d2 = _module_ok(alt[0], alt[1:])
                if o2:
                    rec.update({"ready": True, "command": alt, "detail": d2, "via": "fallback"})
                    break
        out["backends"][name] = rec
    return out


def write_local():
    dst = os.path.join(SKILL, "config", "backends.local.json")
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        json.dump(expand(load()), f, ensure_ascii=False, indent=2)
        f.write("\n")
    return dst


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--write" in argv:
        print("写入", write_local())
    st = status()
    if "--json" in argv:
        print(json.dumps(st, ensure_ascii=False, indent=2))
        return 0
    print("QGIS python:", st["qgis_env"].get("python") or "(未找到 QGIS)")
    print("MCP python :", st["mcp_python"], "" if os.path.exists(st["mcp_python"]) else "(不存在)")
    for name, r in st["backends"].items():
        flag = "就绪" if r["ready"] else ("缺依赖" if r["enabled"] else "未启用")
        print("  %-12s %-4s %s" % (name, flag, " ".join(r["command"])))
        if not r["ready"] and r["enabled"]:
            steps = (r["install"] or {}).get("steps") or []
            for s in steps:
                print("      ↳", s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
