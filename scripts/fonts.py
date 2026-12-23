# -*- coding: utf-8 -*-
"""字体可用性治理 —— 缺字不再靠运气。

两种渲染栈的缺字行为完全不同，必须分开处理：
  · Qt / QGIS：缺字体时按字形回退（glyph fallback），只要机上有**任意**一款中文字体就不会出豆腐块；
    一款都没有时才是整片方块 —— 所以只需保证「至少一款 CJK」。
  · matplotlib：**不做回退**，字体名不存在就 warnings + 方框。必须显式把 R-05 白名单名
    映射到机上一款真字体（pick()）。

对外：
  pick(name)            白名单名 → 本机可用家族（带替代链）
  report()              缺失清单 + 映射结果 + CJK 是否可用
  ensure(fetch=False)   注册 assets/fonts/*.otf（若已下载）；仍无 CJK 时可 --fetch 下载 Noto
  patch_matplotlib()    设 rcParams 并返回映射，供 mapkit 使用

CLI：
  python scripts/fonts.py            # 体检报告
  python scripts/fonts.py --json
  python scripts/fonts.py --fetch    # 下载 Noto Sans/Serif SC（OFL）到 assets/fonts/
"""
import glob, json, os, subprocess, sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(SKILL, "assets", "fonts")

# R-05 白名单（含替代）
SUBSTITUTE = {
    "SimSun": ["SimSun", "宋体", "Songti SC", "Noto Serif SC", "Source Han Serif SC", "STZhongsong", "FangSong", "SimHei"],
    "NSimSun": ["NSimSun", "SimSun", "宋体", "Noto Serif SC", "SimHei"],
    "STZhongsong": ["STZhongsong", "华文中宋", "SimSun", "Noto Serif SC", "SimHei"],
    "FangSong": ["FangSong", "仿宋", "FangSong_GB2312", "Noto Serif SC", "STZhongsong", "SimSun"],
    "KaiTi": ["KaiTi", "楷体", "STKaiti", "Kaiti SC", "Noto Serif SC", "SimSun"],
    "STKaiti": ["STKaiti", "华文楷体", "KaiTi", "楷体", "Noto Serif SC"],
    "Microsoft YaHei": ["Microsoft YaHei", "微软雅黑", "Noto Sans SC", "Source Han Sans SC", "SimHei", "DengXian"],
    "SimHei": ["SimHei", "黑体", "Noto Sans SC", "Source Han Sans SC", "Microsoft YaHei", "DengXian"],
    "DengXian": ["DengXian", "等线", "Microsoft YaHei", "Noto Sans SC", "SimHei"],
    "Georgia": ["Georgia", "Times New Roman", "DejaVu Serif", "Liberation Serif"],
    "Times New Roman": ["Times New Roman", "Liberation Serif", "DejaVu Serif", "Georgia"],
}
CJK_HINTS = ("song", "hei", "kai", "fang", "yahei", "ming", "noto sans sc", "noto serif sc",
             "source han", "simsun", "simhei", "宋", "黑", "楷", "仿", "雅黑", "等线", "中宋", "苹方", "pingfang")
NOTO = {
    "NotoSansSC-Regular.otf": "https://raw.githubusercontent.com/googlefonts/noto-cjk/main/Sans/SubsetOTF/SC/NotoSansSC-Regular.otf",
    "NotoSerifSC-Regular.otf": "https://raw.githubusercontent.com/googlefonts/noto-cjk/main/Serif/SubsetOTF/SC/NotoSerifSC-Regular.otf",
}

_CACHE = {}


class FontError(RuntimeError):
    pass


def bundled():
    return sorted(glob.glob(os.path.join(FONT_DIR, "*.otf")) + glob.glob(os.path.join(FONT_DIR, "*.ttf")))


def _families():
    """本机可用家族名（小写→原名）。来源：matplotlib 字体表 + assets/fonts 内的文件名。"""
    if "fam" in _CACHE:
        return _CACHE["fam"]
    fam = {}
    try:
        from matplotlib import font_manager as fm
        for f in fm.fontManager.ttflist:
            fam.setdefault(f.name.lower(), f.name)
    except Exception:
        pass
    for p in bundled():
        base = os.path.basename(p).rsplit(".", 1)[0]
        name = base.replace("-", " ").replace("_", " ")
        for suf in (" Regular", " Bold", " Medium", " Light"):
            name = name.replace(suf, "")
        fam.setdefault(name.lower(), name)
    _CACHE["fam"] = fam
    return fam


def has_cjk():
    fam = _families()
    return any(any(h in k for h in CJK_HINTS) for k in fam)


def pick(name):
    """白名单名 → 本机第一个可用家族；全无则原样返回（由调用侧决定是否报警）。"""
    fam = _families()
    for cand in SUBSTITUTE.get(name, [name]):
        if cand.lower() in fam:
            return fam[cand.lower()]
        for k, v in fam.items():
            if k == cand.lower():
                return v
    # 模糊匹配："Noto Serif SC Light" 命中 "noto serif sc"
    for cand in SUBSTITUTE.get(name, [name]):
        for k, v in fam.items():
            if cand.lower() in k:
                return v
    return name


def report():
    fam = _families()
    mapped, missing = {}, []
    for orig in SUBSTITUTE:
        got = pick(orig)
        mapped[orig] = got
        if got.lower() != orig.lower() and orig.lower() not in fam:
            missing.append(orig)
    out = {"cjk_ok": has_cjk(), "families": len(fam), "missing": missing,
           "mapped": mapped, "bundled": [os.path.basename(p) for p in bundled()],
           "font_dir": FONT_DIR}
    if not has_cjk():
        out["hint"] = "机上没有任何中文字体：跑 python scripts/fonts.py --fetch（下载 Noto Sans/Serif SC，OFL），或在系统里装一款中文字体"
    return out


def install_qt():
    """把 assets/fonts 里的字体注册进 Qt（QGIS 进程内有效）。"""
    files = bundled()
    if not files:
        return []
    try:
        from qgis.PyQt.QtGui import QFontDatabase
    except Exception:
        try:
            from PyQt5.QtGui import QFontDatabase
        except Exception:
            return []
    ok = []
    for p in files:
        if QFontDatabase.addApplicationFont(p) >= 0:
            ok.append(os.path.basename(p))
    return ok


def fetch(timeout=180):
    """下载 Noto SC（OFL 许可，可再分发）。QGIS 自带 Python 无 ssl，故优先 curl。"""
    os.makedirs(FONT_DIR, exist_ok=True)
    got = []
    for fn, url in NOTO.items():
        dst = os.path.join(FONT_DIR, fn)
        if os.path.exists(dst) and os.path.getsize(dst) > 100000:
            got.append(fn + "(已存在)")
            continue
        ok = False
        if os.name == "nt":
            r = subprocess.run(["curl.exe", "-L", "--fail", "--max-time", str(timeout), "-o", dst, url],
                               capture_output=True)
            ok = r.returncode == 0 and os.path.exists(dst) and os.path.getsize(dst) > 100000
        if not ok:
            try:
                import urllib.request
                urllib.request.urlretrieve(url, dst)
                ok = os.path.getsize(dst) > 100000
            except Exception as ex:
                print("  下载失败：%s (%s)" % (fn, ex), file=sys.stderr)
        if ok:
            got.append(fn)
    _CACHE.clear()
    return got


def ensure(fetch_if_missing=False):
    """保证至少一款 CJK；返回 report()。"""
    rep = report()
    if rep["cjk_ok"]:
        return rep
    if bundled():
        install_qt()
        rep = report()
        if rep["cjk_ok"]:
            return rep
    if fetch_if_missing:
        fetch()
        install_qt()
        rep = report()
    if not rep["cjk_ok"]:
        raise FontError(rep["hint"])
    return rep


def patch_matplotlib():
    """设 matplotlib 全局字体与负号，返回 {白名单名: 实际家族}。"""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    ensure()
    mapped = {k: pick(k) for k in SUBSTITUTE}
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = [mapped["SimHei"], mapped["Microsoft YaHei"], "DejaVu Sans"]
    plt.rcParams["font.serif"] = [mapped["SimSun"], mapped["Noto Serif SC"], "DejaVu Serif"]
    plt.rcParams["axes.unicode_minus"] = False
    return mapped


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--fetch" in argv:
        got = fetch()
        print("已下载/已存在：", ", ".join(got) if got else "(无)")
    try:
        rep = ensure(fetch_if_missing=False)
    except FontError as ex:
        rep = report()
        rep["error"] = str(ex)
    if "--json" in argv:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0 if rep["cjk_ok"] else 3
    print("CJK   :", "可用" if rep["cjk_ok"] else "缺失")
    print("家族数:", rep["families"])
    print("内置  :", ", ".join(rep["bundled"]) or "(空，可 --fetch)")
    print("替代  :")
    for k in SUBSTITUTE:
        v = rep["mapped"][k]
        flag = "" if v.lower() == k.lower() else "  ← 替代"
        print("   %-16s → %s%s" % (k, v, flag))
    if rep.get("hint"):
        print("提示  :", rep["hint"])
    return 0 if rep["cjk_ok"] else 3


if __name__ == "__main__":
    sys.exit(main())
