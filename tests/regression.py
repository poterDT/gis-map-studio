# -*- coding: utf-8 -*-
"""回归用例 1–5（v10 可移植化）：证明「洗了没洗坏、换机没换坏」。

运行：<QGIS python> tests/regression.py
用例：
  T1 配置等价 + 无硬编码：config/*.json 与口径一致；全库源码不含 D:\\QGIS 之类绝对路径
  T2 参数接入：argparse 默认值经 AST 检查均来自 config；旧脚本带 DEPRECATED
  T3 地形成图：三张 v2 PNG 存在、3507×2480（**缺本机数据时自动 SKIP**）
  T4 mapkit：TEMPLATES 键齐全；nice_bar_km 算术 + 条长占比在 0.15–0.25
  T5 数据体检：data_lint.py 只读 PASS、sha256 与现盘一致（**缺数据时自动 SKIP**）

换机说明：T3/T5 依赖本机业务数据（DEM、路网 pkl），新机器上必然 SKIP 而不是 FAIL；
只用本地脚本能力时跑 T1/T2/T4 + tests/smoke.py 即可。
"""
import ast, hashlib, io, json, os, subprocess, sys, time

SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(SK, "scripts")
CFG = os.path.join(SK, "config")
WORK1 = os.environ.get("QGIS_TERRAIN_WORK") or os.path.expanduser("~/gis_work")
sys.path.insert(0, SCRIPTS)
import qgis_env  # noqa: E402

ENV = qgis_env.info()
PY = (ENV.get("python") if ENV.get("ok") else None) or sys.executable
RESULTS, SKIPPED = [], []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    if not cond:
        print("   FAIL:", name, "|", detail)


def skip(name, reason):
    SKIPPED.append((name, reason))
    print("   SKIP:", name, "|", reason)


def load_cfg(fn):
    return json.load(io.open(os.path.join(CFG, fn), encoding="utf-8"))


# ---------------- T1 配置等价 + 无硬编码 ----------------
def t1():
    g = load_cfg("graphics_defaults.json"); th = load_cfg("traffic_themes.json")
    t = g["traffic"]
    check("T1.pad_m", t["pad_m"] == 1300.0)
    check("T1.near_stop_m", t["near_stop_m"] == 300.0)
    check("T1.near_stop_label_m", t["near_stop_label_m"] == 350.0)
    check("T1.crowd", t["crowd_radius_m"] == 1600.0)
    check("T1.leader_pt", t["leader_pt"] == 14.0)
    check("T1.occ_grid", t["occ_grid"] == [520, 340])
    check("T1.occ_weights", t["occ_weight_heavy"] == 40.0 and t["occ_weight_light"] == 1.0)
    check("T1.occ_pad", t["occ_safety_pad"] == 0.004)
    check("T1.bar", t["bar_target_frac"] == 0.20 and t["bar_candidates_km"] == [1, 2, 3, 4, 8])
    check("T1.strip_fw", t["strip_frame_w"] == 0.70)
    check("T1.dpi", (t["dpi_preview"], t["dpi_final"]) == (110, 300))
    check("T1.bg.green", (t["bg"]["green"]["land"], t["bg"]["green"]["panel"]) == ("#EFF6EC", "#F6FBF3"))
    check("T1.bg.purple", (t["bg"]["purple"]["land"], t["bg"]["purple"]["panel"]) == ("#F3EEF9", "#FAF6EC"))
    check("T1.bg.blue", (t["bg"]["blue"]["land"], t["bg"]["blue"]["panel"]) == ("#EDF3FA", "#F7FAFD"))
    check("T1.bg.brown", (t["bg"]["brown"]["land"], t["bg"]["brown"]["panel"]) == ("#F4ECDD", "#F4FAFC"))
    exp = {"scenic": ("昆明旅游景区线路规划图", "景区", "#1F6FB2"),
           "greenway": ("昆明城市绿道骑行线路规划图", "绿道驿站", "#1E7F4B")}
    for k, (ti, pl, st) in exp.items():
        check("T1.theme." + k, th[k]["title"] == ti and th[k]["pt_label"] == pl and th[k]["stop"] == st)
    check("T1.greenway.route_label", th["greenway"].get("route_label") == "骑行线路")
    c = g["contour"]
    check("T1.contour", (c["title"], c["interval"], c["index_every"], c["legend_pos"], c["min_label_len"], c["tpl"], c["max_dev"], c["scale_pos"], c["label_hw"], c["legend_ncols"]) ==
          ("云南普洱局部地形图", 2.5, 10.0, "tr", 150.0, "contour_brown", 4.6, "br", 112.0, 1))
    r = g["route_prep"]
    check("T1.route_prep", r["snap_warn_m"] == 700.0 and r["leg_straight_factor"] == 2.5 and r["gcj_iterations"] == 6 and len(r["drive_classes"]) == 13 and "residential" in r["drive_classes"])
    te = g["terrain"]
    check("T1.terrain", te["label_grid_mm"] == 0.0 and te["label_repeat_mm"] == 55.0 and te["sheet_font"].lower().endswith("simsun.ttc"))
    dl = g["data_lint"]
    check("T1.data_lint", "gis_work" in dl["base_dir"].replace("\\", "/") and "km_layers.pkl" in dl["files"] and len(dl["files"]) == 7)
    # 源码不再残留旧硬编码字面量
    for fn, banned in [("render_route_global.py", ["1300.0", "520, 340", "FW = 0.70", "1600]", "r=300.0", "r=350.0", "14 * PT", "THEMES = {"]),
                       ("render_traffic_route_map.py", ["1300.0", "520, 340", "FW = 0.70", "1600]", "r=300.0", "r=350.0", "14 * PT", "THEMES = {"]),
                       ("render_contour_map.py", ['default="云南普吉局部地形图"', "default=10,", "default=50,", "default=4.6,", "default=112.0"]),
                       ("route_prep.py", ["range(6)", "dev > 700"]),
                       ("route_prep_local.py", ["dev > 700", "straight * 2.5"]),
                       ("qgis_terrain.py", ["simsun.ttc\", 30", 'cfg.get("label_grid_mm", 0)', 'cfg.get("label_repeat_mm", 55.0)'])]:
        src = io.open(os.path.join(SCRIPTS, fn), encoding="utf-8").read()
        bad = [b for b in banned if b in src]
        check("T1.nohardcode." + fn, not bad, "残留=" + str(bad))
    # v10：可移植性 —— 全库不得再出现写死的 QGIS 绝对路径 / 用户名目录
    # （qgis_env.py 自身除外：它的职责就是列出候选安装位置并解释用法）
    # 待查字面量放这里，避免本文件被自己的扫描规则命中
    BAD_PATHS = ("D:" + "\\QGIS", "D:" + "/QGIS", "C:" + "\\tools\\", "C:" + "/tools/")
    offenders = []
    for root, _dirs, files in os.walk(SK):
        if any(x in root for x in (".git", "__pycache__", "archive", "assets", "install")):
            continue
        for f in files:
            if not f.endswith((".py", ".json", ".ps1")):
                continue
            if f == "qgis_env.py":
                continue
            p = os.path.join(root, f)
            if os.path.abspath(p) == os.path.abspath(__file__):
                continue  # 本文件自带待查字面量，排除自身
            for i, line in enumerate(io.open(p, encoding="utf-8-sig", errors="replace").read().splitlines(), 1):
                s = line.strip()
                if s.startswith("#") or s.startswith("//"):
                    continue
                if any(bad in line for bad in BAD_PATHS):
                    offenders.append("%s:%d" % (os.path.relpath(p, SK), i))
    check("T1.portable.no_abs_path", not offenders, "写死路径=" + str(offenders[:6]))
    return True


# ---------------- T2 参数接入（AST） ----------------
def _arg_defaults(fn):
    src = io.open(os.path.join(SCRIPTS, fn), encoding="utf-8").read()
    tree = ast.parse(src)
    out = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "add_argument" and n.args and isinstance(n.args[0], ast.Constant):
            for kw in n.keywords:
                if kw.arg == "default":
                    d = kw.value
                    if isinstance(d, ast.Subscript) and isinstance(d.value, ast.Name) and isinstance(d.slice, ast.Constant):
                        out[n.args[0].value] = (d.value.id, d.slice.value)
                    elif isinstance(d, ast.Constant):
                        out[n.args[0].value] = ("const", d.value)
    return out


def t2():
    m = {"--title": "title", "--interval": "interval", "--index-every": "index_every", "--legend-pos": "legend_pos", "--min-label-len": "min_label_len",
         "--tpl": "tpl", "--max-dev": "max_dev", "--scale-pos": "scale_pos", "--label-hw": "label_hw", "--legend-ncols": "legend_ncols"}
    d = _arg_defaults("render_contour_map.py")
    for flag, key in m.items():
        check("T2.contour" + flag, d.get(flag) == ("_CD", key), str(d.get(flag)))
    for fn in ("render_traffic_route_map.py", "render_route_global.py"):
        d = _arg_defaults(fn)
        check("T2." + fn + ".pad", d.get("--pad") == ("_TD", "pad_m"), str(d.get("--pad")))
    for fn in ("puji_contours.py", "render_route_map.py"):
        head = "".join(io.open(os.path.join(SCRIPTS, fn), encoding="utf-8-sig").readlines()[:3])
        check("T2.deprecated." + fn, "DEPRECATED(v8)" in head)
    for fn in ("render_traffic_route_map.py", "render_route_global.py", "render_contour_map.py", "route_prep.py", "route_prep_local.py", "qgis_terrain.py", "data_lint.py"):
        src = io.open(os.path.join(SCRIPTS, fn), encoding="utf-8").read()
        check("T2.uses_config." + fn, "import _gisconfig" in src)
    # v10：需要 QGIS 的脚本都要走 qgis_env 引导
    for fn in ("qgis_terrain.py", "render_traffic_route_map.py", "render_route_global.py", "puji_contours.py"):
        src = io.open(os.path.join(SCRIPTS, fn), encoding="utf-8").read()
        check("T2.uses_qgis_env." + fn, "import qgis_env" in src)
    return True


# ---------------- T3 地形成图 ----------------
def t3():
    from PIL import Image
    exp = [("cfg_TERR1.json", "地形绘制1_浅紫_普洱西北幅_v2.png", "云南普洱地形图（西北幅）"),
           ("cfg_TERR2.json", "地形绘制2_浅绿_普洱西南幅_v2.png", "云南普洱地形图（西南幅）"),
           ("cfg_TERR3.json", "地形绘制3_浅蓝_普洱东北幅_v2.png", "云南普洱地形图（东北幅）")]
    if not all(os.path.exists(os.path.join(WORK1, c)) for c, _p, _t in exp):
        skip("T3", "本机无地形用例数据（%s 下缺 cfg_TERR1~3.json）—— 属预期，见文档「换机说明」" % WORK1)
        return True
    for cfg, png, title in exp:
        c = json.load(io.open(os.path.join(WORK1, cfg), encoding="utf-8-sig"))
        check("T3.title." + cfg, c.get("title") == title, str(c.get("title")))
        check("T3.out." + cfg, os.path.basename(c.get("out", "")) == png, str(c.get("out")))
        p = os.path.join(WORK1, "out", png)
        ok = os.path.exists(p)
        check("T3.exist." + png, ok)
        if ok:
            im = Image.open(p)
            check("T3.size." + png, im.size == (3507, 2480), str(im.size))
            check("T3.dpi." + png, round(im.info.get("dpi", (0, 0))[0]) in (299, 300), str(im.info.get("dpi")))
        check("T3.no_puji_in_title." + cfg, "普吉" not in (c.get("title") or ""))
    return True


# ---------------- T4 mapkit ----------------
def t4():
    os.environ.setdefault("MPLBACKEND", "Agg")
    sys.path.insert(0, SCRIPTS)
    import mapkit as mk
    need = {"contour_brown", "traffic_green", "admin_green", "contour_purple", "contour_green", "contour_blue",
            "traffic_purple", "traffic_blue", "admin_purple", "admin_blue"}
    check("T4.templates", need <= set(mk.TEMPLATES.keys()), str(sorted(set(need) - set(mk.TEMPLATES.keys()))))
    for k in need:
        t = mk.TEMPLATES[k]
        check("T4.tpl_fields." + k, all(x in t for x in ("bg", "panel", "ink", "frame")))
    for km, v in [(1, 0.4), (7.93, 2), (10, 2), (20, 4), (30, 8), (34.38, 8)]:
        check("T4.nice_bar_km(%s)=%s" % (km, v), mk.nice_bar_km(km) == v, str(mk.nice_bar_km(km)))
    FW = 0.91
    for km in (7.93, 10.0, 15.0, 20.0, 30.0, 34.38):
        bar = mk.nice_bar_km(km)
        frac = FW * bar / km
        check("T4.bar_frac(%.2f)=%.3f" % (km, frac), 0.15 <= frac <= 0.25 and abs(frac * km - FW * bar) < 1e-9)
    # v10：模板字体名必须是本机可解析的（缺字自动替代后的结果）
    check("T4.fonts_resolved", all(mk.TEMPLATES[k]["title_font"] for k in need))
    return True


# ---------------- T5 data_lint 只读 ----------------
def t5():
    data_base = os.path.expanduser(load_cfg("graphics_defaults.json")["data_lint"]["base_dir"])
    files = load_cfg("graphics_defaults.json")["data_lint"]["files"]
    cands = [os.path.join(data_base, f.replace("/", os.sep)) for f in files]
    if not all(os.path.exists(p) for p in cands):
        skip("T5", "本机无体检数据（%s 下缺 %d 个文件之一）" % (data_base, len(files)))
        return True
    mt0 = {f: os.path.getmtime(os.path.join(data_base, f)) for f in files}
    rep = os.path.join(WORK1, "reg_data_lint_report.json")
    man = os.path.join(WORK1, "reg_data_manifest.json")
    env = dict(os.environ); env["GIS_MAPS_TRAFFIC_BASE"] = data_base
    if ENV.get("ok"):
        env["PATH"] = os.pathsep.join(ENV["bin_dirs"]) + os.pathsep + env.get("PATH", "")
    p = subprocess.run([PY, os.path.join(SCRIPTS, "data_lint.py"), "--manifest", man, "--report", rep],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    check("T5.exit0", p.returncode == 0, p.stdout[-300:] + p.stderr[-300:])
    check("T5.stdout_pass", "LINT PASS" in p.stdout, p.stdout[-200:])
    m = json.load(io.open(man, encoding="utf-8")); r = json.load(io.open(rep, encoding="utf-8"))
    check("T5.manifest_passed", m.get("passed") is True and m.get("read_only") is True and r.get("passed") is True)
    byname = {f["name"]: f for f in m.get("files", [])}
    for rel in files:
        fn = rel.replace("/", "\\")
        e = byname.get(rel) or byname.get(fn)
        ok = bool(e and e.get("exists"))
        check("T5.in_manifest." + rel, ok)
        if ok:
            h = hashlib.sha256(open(os.path.join(data_base, fn), "rb").read()).hexdigest()
            check("T5.sha_match." + rel, e.get("sha256") == h)
            check("T5.meta_fields." + rel, all(k in e for k in ("modified", "size_bytes", "crs")) and e.get("counts") is not None)
    mt1 = {f: os.path.getmtime(os.path.join(data_base, f)) for f in files}
    check("T5.data_untouched", mt0 == mt1)
    return True


if __name__ == "__main__":
    t0 = time.time()
    print("Python:", PY)
    print("QGIS  :", ENV.get("prefix") if ENV.get("ok") else "(未找到 —— 部分用例将失败)")
    for fn in (t1, t2, t3, t4, t5):
        print("==", fn.__name__)
        try:
            fn()
        except Exception as ex:
            check(fn.__name__ + ".exception", False, "%s: %s" % (type(ex).__name__, ex))
    bad = [r for r in RESULTS if not r[1]]
    print("\nREGRESSION %d/%d PASS | SKIP %d | elapsed %.1fs"
          % (len(RESULTS) - len(bad), len(RESULTS), len(SKIPPED), time.time() - t0))
    for n, r in SKIPPED:
        print("  SKIP", n, "-", r)
    for n, ok, d in bad:
        print("  FAIL", n, d)
    sys.exit(1 if bad else 0)
