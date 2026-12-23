# -*- coding: utf-8 -*-
"""回归用例 1–5（v8 清洗验收）：证明「洗了没洗坏」。
运行：D:\\QGIS\\apps\\Python312\\python.exe tests/regression.py
用例：
  T1 配置等价：config/*.json 与 v7 硬编码逐项一致；脚本源码不再含旧硬编码字面量
  T2 参数接入：argparse 默认值经 AST 检查均来自 config（contour→_CD / traffic→_TD）且键名正确；旧脚本带 DEPRECATED
  T3 地形成图：三张 v2 PNG 存在、3507×2480、cfg 图名＝云南普洱地形图（X幅）、cfg out 指向成图
  T4 mapkit：TEMPLATES 键齐全；nice_bar_km 算术 + 条长占比在 0.15–0.25
  T5 数据体检：data_lint.py 只读 PASS、manifest passed、sha256 与现盘一致、运行前后数据 mtime 不变
"""
import ast, hashlib, io, json, os, subprocess, sys, time

SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(SK, "scripts")
CFG = os.path.join(SK, "config")
WORK1 = os.path.expanduser("~/gis_work")
PY = r"D:\QGIS\apps\Python312\python.exe"
RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    if not cond:
        print("   FAIL:", name, "|", detail)


def load_cfg(fn):
    return json.load(io.open(os.path.join(CFG, fn), encoding="utf-8"))


# ---------------- T1 配置等价 ----------------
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
    # contour 默认值：v8 清洗时按口径裁决 C4（扫描实证 2.5/10）、C7（署名普洱）有意更新，其余与 v7 硬编码一致
    check("T1.contour", (c["title"], c["interval"], c["index_every"], c["legend_pos"], c["min_label_len"], c["tpl"], c["max_dev"], c["scale_pos"], c["label_hw"], c["legend_ncols"]) ==
          ("云南普洱局部地形图", 2.5, 10.0, "tr", 150.0, "contour_brown", 4.6, "br", 112.0, 1))
    r = g["route_prep"]
    check("T1.route_prep", r["snap_warn_m"] == 700.0 and r["leg_straight_factor"] == 2.5 and r["gcj_iterations"] == 6 and len(r["drive_classes"]) == 13 and "residential" in r["drive_classes"])
    te = g["terrain"]
    check("T1.terrain", te["label_grid_mm"] == 0.0 and te["label_repeat_mm"] == 55.0 and te["sheet_font"].lower().endswith("simsun.ttc"))
    dl = g["data_lint"]
    check("T1.data_lint", dl["base_dir"].replace("\\", "/").endswith("new-chat/_map_work") and "km_layers.pkl" in dl["files"] and len(dl["files"]) == 7)
    # 源码不再残留旧硬编码字面量
    for fn, banned in [("render_route_global.py", ["1300.0", "520, 340", "FW = 0.70", "1600]", "r=300.0", "r=350.0", "14 * PT", "THEMES = {", "_map_work\""]),
                       ("render_traffic_route_map.py", ["1300.0", "520, 340", "FW = 0.70", "1600]", "r=300.0", "r=350.0", "14 * PT", "THEMES = {", "_map_work\""]),
                       ("render_contour_map.py", ['default="云南普吉局部地形图"', "default=10,", "default=50,", "default=4.6,", "default=112.0"]),
                       ("route_prep.py", ["range(6)", "dev > 700"]),
                       ("route_prep_local.py", ["dev > 700", "straight * 2.5", "_map_work\""]),
                       ("qgis_terrain.py", ["simsun.ttc\", 30", 'cfg.get("label_grid_mm", 0)', 'cfg.get("label_repeat_mm", 55.0)'])]:
        src = io.open(os.path.join(SCRIPTS, fn), encoding="utf-8").read()
        bad = [b for b in banned if b in src]
        check("T1.nohardcode." + fn, not bad, "残留=" + str(bad))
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
    return True


# ---------------- T3 地形成图 ----------------
def t3():
    from PIL import Image
    exp = [("cfg_TERR1.json", "地形绘制1_浅紫_普洱西北幅_v2.png", "云南普洱地形图（西北幅）"),
           ("cfg_TERR2.json", "地形绘制2_浅绿_普洱西南幅_v2.png", "云南普洱地形图（西南幅）"),
           ("cfg_TERR3.json", "地形绘制3_浅蓝_普洱东北幅_v2.png", "云南普洱地形图（东北幅）")]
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
    return True


# ---------------- T5 data_lint 只读 ----------------
def t5():
    data_base = load_cfg("graphics_defaults.json")["data_lint"]["base_dir"]
    files = load_cfg("graphics_defaults.json")["data_lint"]["files"]
    mt0 = {f: os.path.getmtime(os.path.join(data_base, f)) for f in files}
    rep = os.path.join(WORK1, "reg_data_lint_report.json")
    man = os.path.join(WORK1, "reg_data_manifest.json")
    env = dict(os.environ); env["GIS_MAPS_TRAFFIC_BASE"] = data_base
    qbin = r"D:\QGIS\apps\qgis-ltr\bin;D:\QGIS\bin;D:\QGIS\apps\qt5\bin"
    env["PATH"] = qbin + ";" + env.get("PATH", "")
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
    for fn in (t1, t2, t3, t4, t5):
        print("==", fn.__name__)
        try:
            fn()
        except Exception as ex:
            check(fn.__name__ + ".exception", False, "%s: %s" % (type(ex).__name__, ex))
    bad = [r for r in RESULTS if not r[1]]
    print("\nREGRESSION %d/%d PASS | elapsed %.1fs" % (len(RESULTS) - len(bad), len(RESULTS), time.time() - t0))
    for n, ok, d in bad:
        print("  FAIL", n, d)
    sys.exit(1 if bad else 0)