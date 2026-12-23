# -*- coding: utf-8 -*-
"""QGIS 环境解析器 —— 让脚本不再假设 QGIS 装在 D:\\QGIS。

解析顺序（先命中先用）：
  1. 环境变量 GIS_QGIS_PREFIX
  2. config/env.local.json 的 qgis_prefix（由 install_windows.ps1 / 本文件 --write 生成）
  3. PATH 里能找到 qgis-ltr-bin.exe / qgis-bin.exe
  4. 常见安装位置扫描（C:\\OSGeo4W、D:\\QGIS、C:\\Program Files\\QGIS 3.* …）

注入的环境变量（幂等，可重复调用）：
  PATH / QGIS_PREFIX_PATH / PYTHONPATH / QT_QPA_PLATFORM / QT_QPA_FONTDIR / QT_PLUGIN_PATH

CLI：
  python scripts/qgis_env.py              # 人读状态
  python scripts/qgis_env.py --json       # 机读（doctor / PowerShell 解析）
  python scripts/qgis_env.py --write      # 探测结果写入 config/env.local.json
  python scripts/qgis_env.py --prefix D:\\QGIS --write
"""
import glob, json, os, shutil, sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL_CFG = os.path.join(SKILL, "config", "env.local.json")

_CACHE = {}
_LAST_SHADOW = []   # 本次进程里被剔除的遮蔽目录（apply 写入，info 回传）
_DLL_DIRS = {}   # normcase(path) -> handle；必须常驻，否则目录会从 DLL 搜索路径里掉出去
_QGIS_APP_DIRS = ("qgis-ltr", "qgis")


class EnvError(RuntimeError):
    """QGIS 不可用，且附带可执行的修复指引。"""


def _valid(prefix):
    """一个目录算不算 QGIS 安装根：要有 apps/qgis* 与 python。"""
    if not prefix or not os.path.isdir(prefix):
        return False
    has_app = any(os.path.isdir(os.path.join(prefix, "apps", d)) for d in _QGIS_APP_DIRS)
    has_py = bool(glob.glob(os.path.join(prefix, "apps", "Python3*", "python.exe")))
    return has_app and has_py


def _from_local_cfg():
    try:
        with open(LOCAL_CFG, encoding="utf-8-sig") as f:
            return (json.load(f) or {}).get("qgis_prefix")
    except (OSError, ValueError):
        return None


def _from_path():
    for exe in ("qgis-ltr-bin.exe", "qgis-bin.exe", "qgis-ltr-bin-x64.exe"):
        hit = shutil.which(exe)
        if hit:
            # <prefix>\apps\qgis-ltr\bin\qgis-ltr-bin.exe → <prefix>
            p = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(hit))))
            if _valid(p):
                return p
    return None


def _scan():
    homes = []
    for var in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA", "SystemDrive"):
        v = os.environ.get(var)
        if v:
            homes.append(v)
    pats = []
    for h in homes:
        pats += [os.path.join(h, "QGIS*"), os.path.join(h, "Programs", "QGIS*")]
    pats += [r"C:\OSGeo4W", r"C:\OSGeo4W64", r"D:\QGIS", r"C:\QGIS", r"E:\QGIS", r"D:\OSGeo4W"]
    found = []
    for p in pats:
        for hit in glob.glob(p):
            if _valid(hit) and hit not in found:
                found.append(hit)
    return found


def candidates():
    out = []
    env = os.environ.get("GIS_QGIS_PREFIX")
    if env:
        out.append(env)
    cfg = _from_local_cfg()
    if cfg:
        out.append(cfg)
    p = _from_path()
    if p:
        out.append(p)
    out += _scan()
    seen, uniq = set(), []
    for x in out:
        k = os.path.normcase(os.path.normpath(x))
        if k not in seen:
            seen.add(k)
            uniq.append(x)
    return uniq


def detect(force=False):
    if not force and "prefix" in _CACHE:
        return _CACHE["prefix"]
    for c in candidates():
        if _valid(c):
            _CACHE["prefix"] = os.path.normpath(c)
            return _CACHE["prefix"]
    _CACHE["prefix"] = None
    return None


def _app_dir(prefix):
    for d in _QGIS_APP_DIRS:
        p = os.path.join(prefix, "apps", d)
        if os.path.isdir(p):
            return p
    return os.path.join(prefix, "apps", "qgis-ltr")


def info(prefix=None):
    """返回环境描述；QGIS 找不到时 ok=False 但不抛异常。"""
    prefix = prefix or detect()
    if not prefix:
        return {"ok": False, "reason": "未找到 QGIS 安装",
                "searched": candidates(),
                "hint": "装 QGIS LTR 后重跑，或设 GIS_QGIS_PREFIX，或跑 install\\install_windows.ps1"}
    app = _app_dir(prefix)
    pys = sorted(glob.glob(os.path.join(prefix, "apps", "Python3*", "python.exe")))
    qt = [p for p in (os.path.join(prefix, "apps", "qt5", "bin"),
                      os.path.join(prefix, "apps", "Qt6", "bin")) if os.path.isdir(p)]
    bin_dirs = [os.path.join(app, "bin"), os.path.join(prefix, "bin")] + qt
    d = {
        "ok": True,
        "prefix": prefix,
        "app_dir": app,
        "python": pys[-1] if pys else None,
        "bin_dirs": [b for b in bin_dirs if os.path.isdir(b)],
        "qgis_pythonpath": [os.path.join(app, "python"), os.path.join(app, "python", "plugins")],
        "svg_arrows": os.path.join(app, "svg", "arrows"),
        "svg_arrows_exists": os.path.isdir(os.path.join(app, "svg", "arrows")),
        "source": ("env" if prefix == os.environ.get("GIS_QGIS_PREFIX") else
                   ("local_cfg" if prefix == _from_local_cfg() else "scan")),
    }
    if _LAST_SHADOW:
        d["path_shadowed"] = list(_LAST_SHADOW)   # 回传给 doctor / 调用方看
    return d


def _dll_names(dirs):
    """收集这些目录里的 DLL 文件名（小写），用于检测 PATH 遮蔽。"""
    names = set()
    for d in dirs:
        try:
            for fn in os.listdir(d):
                if fn.lower().endswith(".dll"):
                    names.add(fn.lower())
        except OSError:
            pass
    return names


def _is_system_dir(p):
    """系统目录永不剔除：删了 system32 会让 curl / where / msiexec 都找不着。"""
    root = os.environ.get("SystemRoot", r"C:\Windows").lower().rstrip("\\")
    q = os.path.normcase(os.path.abspath(p)).rstrip("\\")
    return q == root or q.startswith(root + "\\system32") or q.startswith(root + "\\syswow64") \
        or q.startswith(root + "\\windows")


def _shadowing_dirs(ours, others):
    """找出 others 里含同名 DLL 的目录 —— 它们会让 QGIS 的依赖解析到错版本。"""
    bad = []
    for d in others:
        if not os.path.isdir(d) or _is_system_dir(d):
            continue
        try:
            for fn in os.listdir(d):
                if fn.lower().endswith(".dll") and fn.lower() in ours:
                    bad.append(d)
                    break
        except OSError:
            pass
    return bad


def apply(prefix=None, headless=True, strict=True):
    """注入 QGIS 运行环境；返回 info 字典。"""
    d = info(prefix)
    if not d["ok"]:
        if strict:
            raise EnvError("找不到 QGIS。修复：1) 安装 QGIS LTR；2) 或设 GIS_QGIS_PREFIX=<QGIS 根目录>；"
                           " 3) 或跑 install\\install_windows.ps1。已查：%s" % ", ".join(d["searched"]) or "(空)")
        return d
    path = os.environ.get("PATH", "")
    parts = [b for b in d["bin_dirs"]]
    # 必须前置而不是"缺了才加"：ArcGIS / PostgreSQL 等会往 PATH 塞自己的 gdal/qt，
    # 排在 QGIS 前面就会让 _core.pyd 的依赖解析到错版本。
    norm = {os.path.normcase(p) for p in parts}
    rest = [p for p in path.split(os.pathsep) if p and os.path.normcase(p) not in norm]
    # 修剪遮蔽目录：实测 JDK 的 bin 在 PATH 上就会让 `import qgis.core` 报「找不到指定的模块」
    shadow = _shadowing_dirs(_dll_names(parts), rest)
    if shadow:
        snorm = {os.path.normcase(p) for p in shadow}
        rest = [p for p in rest if os.path.normcase(p) not in snorm]
        d["path_shadowed"] = shadow
        _LAST_SHADOW[:] = shadow
    os.environ["PATH"] = os.pathsep.join(parts + rest)
    os.environ["QGIS_PREFIX_PATH"] = d["app_dir"]
    pp = os.environ.get("PYTHONPATH", "")
    for p in reversed(d["qgis_pythonpath"]):
        if p not in pp.split(os.pathsep):
            pp = p + os.pathsep + pp if pp else p
    os.environ["PYTHONPATH"] = pp
    # 当前进程已经启动过了，PYTHONPATH 不会再生效 —— 必须同时进 sys.path，否则 import qgis 失败
    for p in reversed([x for x in d["qgis_pythonpath"] if os.path.isdir(x)]):
        if p not in sys.path:
            sys.path.insert(0, p)
    # Python 3.8+ 起扩展模块的 DLL 依赖走 add_dll_directory，只改 PATH 不够（_core.pyd 会报找不到模块）。
    # 关键：返回的句柄必须持有 —— 一旦被 GC 回收，目录就从搜索路径里消失（偶发 ImportError 的元凶）。
    if os.name == "nt" and hasattr(os, "add_dll_directory"):
        for b in d["bin_dirs"]:
            key = os.path.normcase(b)
            if key in _DLL_DIRS:
                continue
            try:
                _DLL_DIRS[key] = os.add_dll_directory(b)
            except OSError:
                pass
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    os.environ.setdefault("NO_PROXY", "localhost,127.0.0.1")
    fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    if os.path.isdir(fonts):
        os.environ.setdefault("QT_QPA_FONTDIR", fonts)
    if headless:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        os.environ.setdefault("QGIS_HEADLESS", "1")
    return d


def prefix():
    return detect()


def python_exe():
    d = info()
    return d.get("python") if d["ok"] else None


def svg_arrows():
    return info().get("svg_arrows", "")


def set_prefix(p):
    """显式指定并落盘（等价 --prefix X --write）。"""
    _CACHE.pop("prefix", None)
    d = info(p)
    if not d["ok"]:
        raise EnvError("指定目录不像 QGIS 安装根（需要 apps\\qgis-ltr 与 apps\\Python3*）：%s" % p)
    write_local(p)
    return d


def write_local(p=None):
    p = os.path.normpath(p or detect() or "")
    if not p:
        raise EnvError("没有可写入的 QGIS 路径")
    os.makedirs(os.path.dirname(LOCAL_CFG), exist_ok=True)
    with open(LOCAL_CFG, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"qgis_prefix": p,
                   "_note": "本机路径，勿提交；由 install/install_windows.ps1 或 qgis_env.py --write 生成"},
                  f, ensure_ascii=False, indent=2)
        f.write("\n")
    return LOCAL_CFG


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    if "--prefix" in argv:
        p = argv[argv.index("--prefix") + 1]
        set_prefix(p)
    if "--write" in argv:
        write_local()
    d = info()
    if as_json:
        print(json.dumps(d, ensure_ascii=False, indent=2))
        return 0 if d["ok"] else 2
    if not d["ok"]:
        print("QGIS  : 未找到")
        print("已查  :", ", ".join(d["searched"]) or "(无候选)")
        print("修复  : 1) 装 QGIS LTR  2) 设 GIS_QGIS_PREFIX  3) 跑 install\\install_windows.ps1")
        return 2
    print("QGIS  :", d["prefix"], "(来自 %s)" % d["source"])
    print("app   :", d["app_dir"])
    print("python:", d["python"])
    print("bin   :", " | ".join(d["bin_dirs"]))
    print("箭头  :", d["svg_arrows"], "(存在)" if d["svg_arrows_exists"] else "(缺失)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
