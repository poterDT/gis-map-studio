# -*- coding: utf-8 -*-
"""模板法地形图（学习云南普洱地形图.png 方法论）：QGIS 原生布局。
prep：水域=岸线闭合纸面域+水平虚线签名；居民区=左下45°晕线链固化块+矩形度；
build：按 cfg 出图。等高线=扫描提取矢量（仅核实计曲线注记，沿曲线排布）；
整饰全部置图幅外留白 => 压盖 0。扫描二值口径：0=墨 1=纸。
"""
import os, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _gisconfig as _cfg
_TER = _cfg.defaults("terrain")
# --- 环境引导：探测 QGIS（不写死 D:\QGIS），注入 PATH / PYTHONPATH / QT_* ---
import sys as _sys
_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.dirname(_HERE)):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import qgis_env as _qenv
QENV = _qenv.apply()
import fonts as _fonts
try:
    _fonts.install_qt()
    _fonts.ensure()
except Exception as _fe:
    print("WARN 字体:", _fe, file=sys.stderr)
import numpy as np
from osgeo import gdal
from shapely.geometry import Polygon, LineString
from shapely import contains_xy
from scipy import ndimage
from qgis.core import (QgsApplication, QgsProject, QgsLayout, QgsLayoutItemMap,
    QgsLayoutItemLabel, QgsLayoutItemPicture, QgsLayoutItemScaleBar,
    QgsLayoutItemShape, QgsLayoutExporter, QgsVectorLayer, QgsFeature, QgsGeometry,
    QgsField, QgsFields, QgsCoordinateReferenceSystem, QgsPalLayerSettings,
    QgsTextFormat, QgsTextBufferSettings, QgsLineSymbol, QgsSingleSymbolRenderer,
    QgsCategorizedSymbolRenderer, QgsRendererCategory, QgsFillSymbol, QgsMarkerSymbol, QgsUnitTypes,
    QgsLayoutPoint, QgsLayoutSize, QgsScaleBarSettings, QgsRectangle, QgsPointXY,
    QgsVectorLayerSimpleLabeling, QgsLayoutMeasurement)
from qgis.PyQt.QtCore import QVariant
from qgis.PyQt.QtGui import QColor, QFont

W = os.environ.get("QGIS_TERRAIN_WORK", os.path.expanduser("~/gis_work"))
IMG = os.environ.get("QGIS_TERRAIN_IMG", r"F:\ARCGIS数据\实习数据\ex3\70011-12.img")
CRS = QgsCoordinateReferenceSystem("EPSG:2343")
MPP = 0.84732
WX, WY = 3759, 2724
SVG = QENV["svg_arrows"]
PAGE_W, PAGE_H = 297.0, 210.0
MAP_RECT = (78.0, 32.0, 160.0, 116.0)   # 图幅居中偏右，左/右/下留白放三要素
PX_PER_MM = WX / MAP_RECT[2]
Qt_AlignHCenter = 4

def gt():
    return gdal.Open(IMG).GetGeoTransform()

def px2map(x, y, g):
    return g[0] + x * g[1], g[3] + y * g[5]

def gray_win(wx0, wy0):
    gdal.UseExceptions()
    ds = gdal.Open(IMG)
    return ds.GetRasterBand(1).ReadAsArray(wx0, wy0, WX, WY)

def load_ext(ext):
    Z = np.load(os.path.join(ext, "contours_raw.npz"))
    keep = json.load(open(os.path.join(ext, "keep_pids.json"), encoding="utf-8-sig"))
    wid = json.load(open(os.path.join(ext, "widths.json"), encoding="utf-8-sig"))
    ver = json.load(open(os.path.join(ext, "verified.json"), encoding="utf-8-sig"))
    det = json.load(open(os.path.join(ext, "detail_pids.json"), encoding="utf-8-sig"))
    return Z, keep, wid, ver, det

def smooth(p, it=1):
    for _ in range(it):
        q = [p[0]]
        for i in range(len(p) - 1):
            a, b = p[i], p[i + 1]
            q.append(a * 0.75 + b * 0.25)
            q.append(a * 0.25 + b * 0.75)
        q.append(p[-1])
        p = np.array(q)
    return p

def contour_coords(m):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cs = plt.contour(m.astype(float), levels=[0.5])
    segs = cs.allsegs[0]
    plt.close("all")
    if not segs:
        return None
    return [[float(a), float(b)] for a, b in max(segs, key=len)]

def prep(cfg):
    from PIL import Image, ImageDraw, ImageFont
    wx0, wy0 = cfg["window"]
    Z, keep, wid, ver, det = load_ext(os.path.join(W, cfg["ext"]))
    g = gray_win(wx0, wy0)
    ink = (g == 0)
    paper = ~ink
    # 居民区：左下45°晕线链 -> 闭运算固化成块 -> 紧凑度/矩形度
    ch = ink.copy()
    for k in (1, 2):
        ch &= np.roll(np.roll(ink, -k, axis=0), k, axis=1)
    solid = ndimage.binary_closing(ch, iterations=4)
    lab, n = ndimage.label(solid)
    sizes = ndimage.sum(solid, lab, range(1, n + 1))
    hz = ink.copy()
    for k in (1,):
        hz &= np.roll(ink, -k, axis=1)
    urb_cand = []
    for i in np.where((sizes > 800) & (sizes < 120000))[0] + 1:
        m = (lab == i)
        ys, xs = np.where(m)
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        extent = len(xs) / max(1, (x1 - x0 + 1) * (y1 - y0 + 1))
        if extent < 0.45:
            continue
        if float(ch[m].mean()) < 0.45:
            continue
        cc = contour_coords(m)
        if cc is None:
            continue
        poly = Polygon(cc)
        if not poly.is_valid:
            poly = poly.buffer(0)
        if poly.is_empty or poly.geom_type != "Polygon":
            continue
        rect = poly.area / poly.minimum_rotated_rectangle.area
        if rect < 0.55:
            continue
        urb_cand.append({"pid": int(i), "area": int(len(xs)),
                         "rect": round(rect, 2), "extent": round(extent, 2),
                         "coords": [[float(a), float(b)] for a, b in poly.exterior.coords]})
    # 水库：closing2 封岸线虚线口但不封水域内部水平虚线行；纸面连通域+签名
    closed = ndimage.binary_closing(ink, iterations=2)
    lab2, n2 = ndimage.label(~closed)
    sizes2 = ndimage.sum(~closed, lab2, range(1, n2 + 1))
    kpts = np.concatenate([Z["p%d" % pid] for pid in keep])
    res_cand = []
    for i in np.where((sizes2 > 2000) & (sizes2 < 200000))[0] + 1:
        m = (lab2 == i)
        ys, xs = np.where(m)
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        area = len(xs)
        extent = area / max(1, (x1 - x0 + 1) * (y1 - y0 + 1))
        if extent < 0.30:
            continue
        ring = ndimage.binary_dilation(m, iterations=3) & ~m
        if ring.sum() == 0 or closed[ring].mean() < 0.45:
            continue
        md = ndimage.binary_dilation(m, iterations=4)
        inkf = float(ink[md].mean())
        hzf = float(hz[md].mean())
        if hzf < 0.06 or not (0.04 < inkf < 0.35):
            continue
        # 决定性签名：核心区内部存在>=3条等距平行水平虚线行（水域符号），纸袋仅边缘切线
        core = ndimage.binary_erosion(m, iterations=2)
        if core.sum() < 200:
            continue
        cys, cxs = np.where(core)
        cy0, cy1 = cys.min(), cys.max()
        near = ndimage.binary_dilation(m, iterations=2)
        active = []
        for y in range(cy0, cy1 + 1):
            rowi = ink[y, x0:x1 + 1] & near[y, x0:x1 + 1]
            if rowi.sum() < 20:
                continue
            if hz[y, x0:x1 + 1][rowi].mean() <= 0.15:
                continue
            idx = np.flatnonzero(rowi)
            brk = np.flatnonzero(np.diff(idx) > 1)
            runs = np.diff(np.concatenate([[-1], brk, [len(idx) - 1]]))
            if len(runs) >= 4 and runs.max() <= 15:
                xi0 = int(0.25 * (x1 - x0))
                xi1 = int(0.75 * (x1 - x0))
                rin = rowi[xi0:xi1 + 1]
                ii = np.flatnonzero(rin)
                if len(ii) < 12:
                    continue
                bb = np.flatnonzero(np.diff(ii) > 1)
                rr = np.diff(np.concatenate([[-1], bb, [len(ii) - 1]]))
                if len(rr) >= 3 and rr.max() <= 15:
                    active.append(y)
        if len(active) < 4:
            continue
        gaps = np.diff(active)
        good = gaps[(gaps >= 4) & (gaps <= 40)]
        if len(good) < 3 or len(good) / max(1, len(gaps)) < 0.5:
            continue
        sel = (kpts[:, 0] >= x0) & (kpts[:, 0] <= x1) & (kpts[:, 1] >= y0) & (kpts[:, 1] <= y1)
        kp = kpts[sel]
        kin = int(m[np.clip(kp[:, 1].astype(int), 0, WY - 1), np.clip(kp[:, 0].astype(int), 0, WX - 1)].sum()) if len(kp) else 0
        if kin > cfg.get("kin_max", 5):
            continue
        cc = contour_coords(m)
        if cc is None:
            continue
        res_cand.append({"pid": int(i), "area": int(area), "extent": round(extent, 2),
                         "ring": round(float(closed[ring].mean()), 2), "kin": kin,
                         "hz": round(hzf, 2), "inkf": round(inkf, 2),
                         "bbox": [int(x0), int(y0), int(x1), int(y1)], "coords": cc})
    # 种子兜底：目视确认过的水域种子点直接取连通域（几何仍由工具计算）
    for sx, sy in cfg.get("res_seeds", []):
        i = int(lab2[sy, sx])
        if i <= 0 or any(c["pid"] == i for c in res_cand):
            continue
        m = (lab2 == i)
        ys, xs = np.where(m)
        if len(xs) < 500:
            continue
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        cc = contour_coords(m)
        if cc is None:
            continue
        res_cand.append({"pid": i, "area": int(len(xs)),
                         "extent": round(len(xs) / max(1, (x1 - x0 + 1) * (y1 - y0 + 1)), 2),
                         "ring": 0.0, "kin": 0, "hz": 0.0, "inkf": 0.0, "seed": True,
                         "bbox": [int(x0), int(y0), int(x1), int(y1)], "coords": cc})
    if cfg.get("water_mode") == "rows":
        dash = np.zeros_like(ink)
        act = np.zeros(WY, bool)
        for y in range(WY):
            row = ink[y]
            idx = np.flatnonzero(row)
            if len(idx) < 8:
                continue
            brk = np.flatnonzero(np.diff(idx) > 1)
            starts = np.concatenate([[0], brk + 1])
            ends = np.concatenate([brk, [len(idx) - 1]])
            runs = ends - starts + 1
            good = (runs >= 1) & (runs <= 15)
            if len(brk):
                gaps = np.diff(idx)[brk]
                gnext = np.concatenate([gaps, [999]])
                gprev = np.concatenate([[999], gaps])
                good &= (gnext <= 15) | (gprev <= 15)
            if good.sum() < 4:
                continue
            ms, me = [], []
            for st, en in zip(starts[good], ends[good]):
                if ch[y, idx[st]:idx[en] + 1].mean() >= 0.5:
                    continue
                if en - st + 1 > 6:
                    continue
                ms.append(st); me.append(en)
            if len(ms) >= 8:
                span = idx[me[-1]] - idx[ms[0]]
                gg = np.diff(np.array([idx[t] for t in ms]))
                if span >= 150 and len(gg) and 6 <= np.median(gg) <= 20:
                    for st, en in zip(ms, me):
                        dash[y, idx[st]:idx[en] + 1] = True
                    act[y] = True
        wb = cfg.get("water_boxes")
        if wb:
            mk = np.zeros_like(ink)
            for x0, y0, x1, y1 in wb:
                mk[y0:y1, x0:x1] = True
            dash &= mk
        solidw = ndimage.binary_closing(dash, structure=np.ones((101, 61)))
        labw, nw = ndimage.label(solidw)
        sw = ndimage.sum(solidw, labw, range(1, nw + 1))
        res_cand = []
        for i in np.where((sw > 3000) & (sw < 300000))[0] + 1:
            m = (labw == i)
            ys, xs = np.where(m)
            x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
            ext = len(xs) / max(1, (x1 - x0 + 1) * (y1 - y0 + 1))
            if ext < 0.35:
                continue
            ya = np.flatnonzero(act[y0:y1 + 1])
            if len(ya) < 4 or len(ya) / max(1, (y1 - y0 + 1)) > 0.35:
                continue
            gg = np.diff(ya)
            if len(gg) and np.median(gg) > 40:
                continue
            cc = contour_coords(m)
            if cc is None:
                continue
            res_cand.append({"pid": int(i), "area": int(len(xs)), "extent": round(ext, 2),
                             "ring": 0.0, "kin": 0, "hz": 0.0, "inkf": 0.0,
                             "bbox": [int(x0), int(y0), int(x1), int(y1)], "coords": cc})
    elif cfg.get("water_mode") == "flood":
        dot = np.zeros_like(ink)
        for y in range(4, WY - 4):
            idx = np.flatnonzero(ink[y])
            if len(idx) < 4:
                continue
            brk = np.flatnonzero(np.diff(idx) > 1)
            starts = np.concatenate([[0], brk + 1])
            ends = np.concatenate([brk, [len(idx) - 1]])
            runs = ends - starts + 1
            good = runs <= 6
            if len(brk):
                gaps = np.diff(idx)[brk]
                good &= (np.concatenate([gaps, [999]]) <= 15) | (np.concatenate([[999], gaps]) <= 15)
            for st, en in zip(starts[good], ends[good]):
                if ch[y, idx[st]:idx[en] + 1].mean() >= 0.5:
                    continue
                seg = slice(idx[st], idx[en] + 1)
                if ink[y - 4, seg].mean() > 0.2 or ink[y + 4, seg].mean() > 0.2:
                    continue
                dot[y, seg] = True
        bar = ink & ~dot
        it = int(cfg.get("flood_dil", 3))
        bar_d = ndimage.binary_dilation(bar, iterations=it)
        labp, npp = ndimage.label(~bar_d)
        res_cand = []
        for si, (sx, sy) in enumerate(cfg.get("water_seeds", [])):
            lid = int(labp[sy, sx])
            if lid <= 0:
                yy, xx = np.where(labp[max(0, sy - 15):sy + 15, max(0, sx - 15):sx + 15] > 0)
                if not len(yy):
                    continue
                lid = int(labp[max(0, sy - 15) + yy[0], max(0, sx - 15) + xx[0]])
            m = (labp == lid)
            m = ndimage.binary_dilation(m, iterations=it) & ~bar
            m = ndimage.binary_closing(m, structure=np.ones((9, 9)))
            filled = ndimage.binary_fill_holes(m)
            hl, hn = ndimage.label(filled & ~m)
            if hn:
                hs = ndimage.sum(filled & ~m, hl, range(1, hn + 1))
                for hi in np.where(hs < 2500)[0] + 1:
                    m |= (hl == hi)
            wb = cfg.get("water_boxes")
            if wb:
                mk = np.zeros_like(ink)
                for bx0, by0, bx1, by1 in wb:
                    mk[by0:by1, bx0:bx1] = True
                m &= mk
            area = int(m.sum())
            if area < 3000 or area > 300000:
                continue
            ys, xs = np.where(m)
            x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
            ext = area / max(1, (x1 - x0 + 1) * (y1 - y0 + 1))
            rings = rings_of(m)
            if rings is None:
                continue
            res_cand.append({"pid": si, "area": area, "extent": round(ext, 2),
                             "ring": 0.0, "kin": 0, "hz": 0.0, "inkf": 0.0,
                             "bbox": [int(x0), int(y0), int(x1), int(y1)],
                             "coords": rings[0], "holes": rings[1:]})
    for bs in cfg.get("res_bbox_seeds", []):
        sx, sy = bs["seed"]
        bx0, by0, bx1, by1 = bs["bbox"]
        sub = ink[by0:by1, bx0:bx1]
        cl = ndimage.binary_closing(sub, iterations=2)
        lb, nn = ndimage.label(~cl)
        i = int(lb[sy - by0, sx - bx0])
        if i <= 0:
            continue
        m = np.zeros_like(ink)
        m[by0:by1, bx0:bx1] = (lb == i)
        if m.sum() < 500:
            continue
        cc = contour_coords(m)
        if cc is None:
            continue
        ys, xs = np.where(m)
        res_cand.append({"pid": int(i), "area": int(m.sum()),
                         "extent": round(float(m.sum()) / max(1, (xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1)), 2),
                         "ring": 0.0, "kin": 0, "hz": 0.0, "inkf": 0.0, "bboxseed": True,
                         "bbox": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], "coords": cc})
    # 水库名裁切联络表（目视确认真水库并判读名称）
    sheet_items = []
    for i, c in enumerate(res_cand):
        x0, y0, x1, y1 = c["bbox"]
        m = 90
        cx0, cy0 = max(0, x0 - m), max(0, y0 - m)
        cx1, cy1 = min(WX, x1 + m), min(WY, y1 + m)
        crop = paper[cy0:cy1, cx0:cx1].astype("uint8") * 255
        im = Image.fromarray(np.stack([crop] * 3, -1)).resize(((cx1 - cx0) * 2, (cy1 - cy0) * 2))
        sheet_items.append((i, im))
    if sheet_items:
        cols = 2
        cw = max(im.width for _, im in sheet_items) + 20
        chh = max(im.height for _, im in sheet_items) + 50
        rows = math.ceil(len(sheet_items) / cols)
        sheet = Image.new("RGB", (cols * cw, rows * chh), "white")
        d = ImageDraw.Draw(sheet)
        f = ImageFont.truetype(_TER["sheet_font"], 30)
        for i, im in sheet_items:
            x = (i % cols) * cw + 10
            y = (i // cols) * chh + 40
            sheet.paste(im, (x, y))
            d.text((x, y - 36), "RES_%d" % i, font=f, fill="black")
        sheet.save(os.path.join(W, "res_sheet_%s.png" % cfg["quad"]))
    out = {"reservoirs": res_cand, "urban": urb_cand}
    json.dump(out, open(os.path.join(W, "prep_%s.json" % cfg["quad"]), "w", encoding="utf-8"), ensure_ascii=False)
    print("PREP", cfg["quad"], "res", len(res_cand), "urban", len(urb_cand),
          [(c["pid"], c["area"], c["extent"], c["hz"], c["bbox"]) for c in res_cand],
          [(c["pid"], c["area"], c["rect"]) for c in urb_cand][:25])

def rect(layout, x, y, w, h, fill=None, outline=None, ow=0.35):
    s = QgsLayoutItemShape(layout)
    s.setShapeType(QgsLayoutItemShape.Rectangle)
    s.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    s.attemptResize(QgsLayoutSize(w, h, QgsUnitTypes.LayoutMillimeters))
    pr = {"color": fill if fill else "0,0,0,0", "outline_style": "solid" if outline else "no"}
    if outline:
        pr["outline_color"] = outline
        pr["outline_width"] = str(ow)
    s.setSymbol(QgsFillSymbol.createSimple(pr))
    layout.addLayoutItem(s)
    return s

def txt(layout, x, y, w, h, s, pt=9, center=False, color="black", font="SimSun"):
    t = QgsLayoutItemLabel(layout)
    t.setText(s)
    t.setFont(QFont(font, int(pt)))
    t.setFontColor(QColor(color))
    if center:
        t.setHAlign(Qt_AlignHCenter)
    t.attemptMove(QgsLayoutPoint(x, y, QgsUnitTypes.LayoutMillimeters))
    t.attemptResize(QgsLayoutSize(w, h, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(t)
    return t

def poly_layer(name, coords_list, g, wx0, wy0, fill, outline, ow=0.2):
    lyr = QgsVectorLayer("Polygon?crs=EPSG:2343", name, "memory")
    flds = QgsFields()
    flds.append(QgsField("id", QVariant.Int))
    lyr.dataProvider().addAttributes(flds)
    lyr.updateFields()
    fs = []
    for i, cc in enumerate(coords_list):
        f = QgsFeature(flds)
        if cc and isinstance(cc[0], (list, tuple)) and cc[0] and isinstance(cc[0][0], (list, tuple)):
            rings = [[QgsPointXY(x, y) for x, y in [px2map(wx0 + u, wy0 + v, g) for u, v in ring]] for ring in cc]
        else:
            mp = [px2map(wx0 + u, wy0 + v, g) for u, v in cc]
            rings = [[QgsPointXY(x, y) for x, y in mp]]
        f.setGeometry(QgsGeometry.fromPolygonXY(rings))
        f.setAttributes([i])
        fs.append(f)
    lyr.dataProvider().addFeatures(fs)
    lyr.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple(
        {"color": fill, "outline_color": outline, "outline_width": str(ow)})))
    return lyr

def rings_of(m):
    import matplotlib.pyplot as plt
    fig = plt.figure(); ax = fig.add_subplot(111)
    cs = ax.contour(m.astype(float), levels=[0.5])
    segs = cs.allsegs[0]
    plt.close(fig)
    if not segs:
        return None
    segs = sorted(segs, key=len, reverse=True)
    out = []
    for sg in segs:
        if len(sg) < 40:
            continue
        out.append([(float(u), float(v)) for u, v in sg])
    return out or None

def chaikin(cc, it=2):
    p = np.array(cc)
    for _ in range(it):
        q = [p[0]]
        for i in range(len(p) - 1):
            a, b = p[i], p[i + 1]
            q.append(a * 0.75 + b * 0.25)
            q.append(a * 0.25 + b * 0.75)
        q.append(p[-1])
        p = np.array(q)
    return p.tolist()

def build(cfg):
    g = gt()
    wx0, wy0 = cfg["window"]
    Z, keep, wid, ver, det = load_ext(os.path.join(W, cfg["ext"]))
    pre = json.load(open(os.path.join(W, "prep_%s.json" % cfg["quad"]), encoding="utf-8"))
    keep_idx = cfg.get("res_keep", list(range(len(pre["reservoirs"]))))
    res_list = [c for i, c in enumerate(pre["reservoirs"]) if i in keep_idx]
    pre = dict(pre, reservoirs=res_list)
    proj = QgsProject.instance()
    proj.clear()
    proj.setCrs(CRS)
    rlyr = poly_layer("水库", [[chaikin(c["coords"], 2)] + [chaikin(h, 2) for h in c.get("holes", [])] for c in pre["reservoirs"]], g, wx0, wy0,
                      cfg["water_fill"], cfg["water_edge"])
    urb = []
    for c in pre["urban"]:
        cc = np.array(c["coords"])
        w = cc[:, 0].max() - cc[:, 0].min()
        h = cc[:, 1].max() - cc[:, 1].min()
        if w * h >= 1200:
            urb.append(chaikin(c["coords"], 1))
    ulyr = poly_layer("居民区", urb, g, wx0, wy0,
                      cfg["urban_fill"], cfg["urban_edge"])
    # 水库名注记（名称从扫描图判读，cfg.res_names 与 res_keep 顺序对应）
    names = cfg.get("res_names", [])
    nlyr = None
    if names and res_list:
        nlyr = QgsVectorLayer("Point?crs=EPSG:2343", "水库名", "memory")
        nf = QgsFields()
        nf.append(QgsField("name", QVariant.String))
        nlyr.dataProvider().addAttributes(nf)
        nlyr.updateFields()
        nfs = []
        for c, nm in zip(res_list, names):
            rp = Polygon(c["coords"]).representative_point()
            X, Y = px2map(wx0 + rp.x, wy0 + rp.y, g)
            f = QgsFeature(nf)
            f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(X, Y)))
            f.setAttributes([nm])
            nfs.append(f)
        nlyr.dataProvider().addFeatures(nfs)
        nlyr.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple(
            {"size": "0", "color": "0,0,0,0", "outline_style": "no"})))
        npal = QgsPalLayerSettings()
        npal.fieldName = "name"
        npal.placement = QgsPalLayerSettings.AroundPoint
        npal.predefinedPosition = QgsPalLayerSettings.OverPoint
        ntf = QgsTextFormat()
        ntf.setFont(QFont("SimSun", 8))
        ntf.setSize(8)
        ntf.setColor(QColor("#4A6A3A"))
        nbuf = QgsTextBufferSettings()
        nbuf.setEnabled(True)
        nbuf.setSize(0.4)
        nbuf.setSizeUnit(QgsUnitTypes.RenderMillimeters)
        nbuf.setColor(QColor(cfg["water_fill"]))
        ntf.setBuffer(nbuf)
        npal.setFormat(ntf)
        nlyr.setLabeling(QgsVectorLayerSimpleLabeling(npal))
        nlyr.setLabelsEnabled(True)
    # 等高线（计曲线/首曲线）
    flds = QgsFields()
    flds.append(QgsField("pid", QVariant.Int))
    flds.append(QgsField("elev", QVariant.Double))
    flds.append(QgsField("idx", QVariant.Int))
    lyr = QgsVectorLayer("LineString?crs=EPSG:2343", "等高线", "memory")
    lyr.dataProvider().addAttributes(flds)
    lyr.updateFields()
    feats, lab_feats, idx_bufs = [], [], []
    from scipy.spatial import cKDTree
    chains = []
    for pid in keep:
        raw = Z["p%d" % pid]
        if len(raw) < 8:
            continue
        chains.append({"p": smooth(raw, 1), "pids": [pid]})
    for _ in range(6):
        ends = []
        for ci, c in enumerate(chains):
            p = c["p"]
            for e in (0, 1):
                pt = p[0] if e == 0 else p[-1]
                d = (p[3] - p[0]) if e == 0 else (p[-1] - p[-4])
                n = np.hypot(*d) or 1
                ends.append((ci, e, pt[0], pt[1], d[0] / n, d[1] / n))
        E = np.array([[e[2], e[3]] for e in ends])
        pairs = cKDTree(E).query_pairs(45.0)
        joined = False
        used = set()
        for i, j in sorted(pairs):
            a, b = ends[i], ends[j]
            if a[0] == b[0] or a[0] in used or b[0] in used:
                continue
            gx, gy = b[2] - a[2], b[3] - a[3]
            gn = np.hypot(gx, gy) or 1
            gx, gy = gx / gn, gy / gn
            oa = (a[4], a[5]) if a[1] == 1 else (-a[4], -a[5])
            ob = (b[4], b[5]) if b[1] == 1 else (-b[4], -b[5])
            # 端点必须"面对面"：gap 与 a 外向同向、与 b 外向反向，杜绝邻线横向误接
            ok = (gx * oa[0] + gy * oa[1] >= 0.60) and (gx * ob[0] + gy * ob[1] <= -0.60)
            if not ok:
                continue
            pa, pb = chains[a[0]]["p"], chains[b[0]]["p"]
            if a[1] == 0:
                pa = pa[::-1]
            if b[1] == 1:
                pb = pb[::-1]
            chains[a[0]] = {"p": np.vstack([pa, pb]), "pids": chains[a[0]]["pids"] + chains[b[0]]["pids"]}
            used.add(a[0]); used.add(b[0])
            chains[b[0]] = None
            joined = True
        chains = [c for c in chains if c is not None]
        if not joined:
            break
    print("TERRAIN chains", len(chains))
    for c in chains:
        p = smooth(c["p"], 1)
        elev = None
        wp = []
        for pid in c["pids"]:
            if str(pid) in ver:
                elev = ver[str(pid)]
            wp.append(wid.get(str(pid), [0, 0])[0])
        idx = 1 if (elev is not None or (wp and np.median(wp) >= 3.2)) else 0
        plen = float(np.hypot(np.diff(p[:, 0]), np.diff(p[:, 1])).sum())
        if idx and plen < 45:
            continue
        if idx and plen > 80:
            d1 = np.diff(p, axis=0)
            n1 = np.hypot(d1[:, 0], d1[:, 1]) + 1e-9
            u = d1 / n1[:, None]
            cs = (u[:-1] * u[1:]).sum(axis=1)
            ut = float((cs < -0.6).sum()) / (plen / 100.0)
            if ut > 2.5:
                continue
        if idx:
            p = np.array(LineString(p).simplify(1.2).coords)
        mp = [px2map(wx0 + x, wy0 + y, g) for x, y in p]
        f = QgsFeature(flds)
        f.setGeometry(QgsGeometry.fromPolylineXY([QgsPointXY(x, y) for x, y in mp]))
        f.setAttributes([c["pids"][0], float(elev) if elev is not None else -1.0, idx])
        if not idx:
            feats.append(f)
        else:
            idx_bufs.append(LineString(mp).buffer(4.2, resolution=4))
        if elev is not None and idx:
            lab_feats.append(f)
    lyr.dataProvider().addFeatures(feats)
    from shapely.ops import unary_union
    if idx_bufs:
        iu = unary_union(idx_bufs)
        ilyr = QgsVectorLayer("Polygon?crs=EPSG:2343", "计曲线面", "memory")
        ifeat = QgsFeature()
        ifeat.setGeometry(QgsGeometry.fromWkt(iu.wkt))
        ilyr.dataProvider().addFeatures([ifeat])
        ilyr.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple(
            {"color": cfg["ink"], "outline_style": "no"})))
        QgsProject.instance().addMapLayer(ilyr)
    sym_i = QgsLineSymbol.createSimple({"color": cfg["ink"], "width": "0.42", "capstyle": "round"})
    sym_o = QgsLineSymbol.createSimple({"color": cfg["ink_light"], "width": "0.18", "capstyle": "round"})
    lyr.setRenderer(QgsCategorizedSymbolRenderer("idx", [
        QgsRendererCategory(1, sym_i, "计曲线"), QgsRendererCategory(0, sym_o, "首曲线")]))
    # 注记层：仅核实计曲线，整数、沿曲线、底图色缓冲遮断线
    llyr = QgsVectorLayer("LineString?crs=EPSG:2343", "elev_labels", "memory")
    llyr.dataProvider().addAttributes(flds)
    llyr.updateFields()
    grid_mm = cfg.get("label_grid_mm", _TER["label_grid_mm"])
    if grid_mm and lab_feats:
        mpm = WX * MPP / MAP_RECT[2]
        seen = set()
        picked = []
        for f in sorted(lab_feats, key=lambda f: -f.geometry().length()):
            c = f.geometry().centroid().asPoint()
            key = (int(c.x() / (grid_mm * mpm)), int(c.y() / (grid_mm * mpm)))
            if key in seen:
                continue
            seen.add(key)
            picked.append(f)
        lab_feats = picked
    llyr.dataProvider().addFeatures(lab_feats)
    llyr.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"color": "0,0,0,0", "width": "0.01"})))
    pal = QgsPalLayerSettings()
    pal.fieldName = 'to_int("elev")'
    pal.isExpression = True
    pal.placement = QgsPalLayerSettings.Curved
    if hasattr(pal, "upsidedownLabels") and hasattr(QgsPalLayerSettings, "Upright"):
        pal.upsidedownLabels = QgsPalLayerSettings.Upright
    pal.dist = 0.0
    pal.repeatDistance = cfg.get("label_repeat_mm", _TER["label_repeat_mm"])
    try:
        pal.repeatDistanceUnit = QgsUnitTypes.RenderMillimeters
    except Exception:
        pass
    try:
        pal.upsidedownLabels = QgsPalLayerSettings.UprightOnly
    except Exception:
        pass
    tf = QgsTextFormat()
    tf.setFont(QFont("Times New Roman", 7))
    tf.setSize(7)
    tf.setSizeUnit(QgsUnitTypes.RenderPoints)
    tf.setColor(QColor(cfg["ink"]))
    buf = QgsTextBufferSettings()
    buf.setEnabled(True)
    buf.setSize(0.55)
    buf.setSizeUnit(QgsUnitTypes.RenderMillimeters)
    buf.setColor(QColor(cfg["bg"]))
    tf.setBuffer(buf)
    pal.setFormat(tf)
    llyr.setLabeling(QgsVectorLayerSimpleLabeling(pal))
    llyr.setLabelsEnabled(True)
    for L in (rlyr, ulyr, lyr, llyr, nlyr):
        if L is not None:
            proj.addMapLayer(L)
    # 布局
    layout = QgsLayout(proj)
    layout.initializeDefaults()
    page = layout.pageCollection().pages()[0]
    page.setPageSize(QgsLayoutSize(PAGE_W, PAGE_H, QgsUnitTypes.LayoutMillimeters))
    mx, my, mw, mh = MAP_RECT
    m = QgsLayoutItemMap(layout)
    m.attemptMove(QgsLayoutPoint(mx, my, QgsUnitTypes.LayoutMillimeters))
    m.attemptResize(QgsLayoutSize(mw, mh, QgsUnitTypes.LayoutMillimeters))
    x0, y0 = px2map(wx0, wy0, g)
    x1, y1 = px2map(wx0 + WX, wy0 + WY, g)
    m.setExtent(QgsRectangle(x0, y1, x1, y0))
    m.setCrs(CRS)
    m.setBackgroundColor(QColor(cfg["bg"]))
    m.setFrameEnabled(True)
    m.setFrameStrokeColor(QColor("black"))
    m.setFrameStrokeWidth(QgsLayoutMeasurement(0.4, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(m)
    layout.refresh()
    # 外图廓（细单线）+ 图名
    rect(layout, 10, 14, 277, 184, outline="black", ow=0.5)
    txt(layout, 0, 3, PAGE_W, 10, cfg["title"], pt=24, center=True)
    # 图例（左上留白，边框族按套随机）
    LW, LH = 56.0, 36.0
    lx, ly = 16.0, 30.0
    stl = cfg["legend_style"]
    if stl == "shadow":
        rect(layout, lx + 2, ly + 2, LW, LH, fill=cfg.get("legend_shadow", "#D9C7A0"))
    if stl != "none":
        rect(layout, lx, ly, LW, LH, fill=cfg["legend_bg"], outline=cfg.get("legend_frame", "black"), ow=0.3)
    if stl == "double":
        rect(layout, lx - 1.2, ly - 1.2, LW + 2.4, LH + 2.4, outline="black", ow=0.3)
    txt(layout, lx, ly + 1.5, LW, 6, "图  例", pt=11, center=True)
    yy = ly + 9.0
    for name, col, wd in [("计曲线", cfg["ink"], 0.42), ("首曲线", cfg["ink_light"], 0.18)]:
        rect(layout, lx + 4, yy + 2.0 - wd / 2, 9, wd, fill=col)
        txt(layout, lx + 16, yy, LW - 18, 4.5, name, pt=9, font="FangSong")
        yy += 5.4
    for name, fc, ec in [("水库", cfg["water_fill"], cfg["water_edge"]), ("居民区", cfg["urban_fill"], cfg["urban_edge"])]:
        rect(layout, lx + 4, yy + 0.6, 9, 3.2, fill=fc, outline=ec, ow=0.2)
        txt(layout, lx + 16, yy, LW - 18, 4.5, name, pt=9, font="FangSong")
        yy += 5.4
    # 指北针（QGIS 符号库四芒星族）+ N，右上留白
    cx, cy = 256.0, 34.0
    na = QgsLayoutItemPicture(layout)
    na.setPicturePath(os.path.join(SVG, cfg["north_svg"]))
    na.attemptMove(QgsLayoutPoint(cx, cy, QgsUnitTypes.LayoutMillimeters))
    na.attemptResize(QgsLayoutSize(14, 14, QgsUnitTypes.LayoutMillimeters))
    na.setSvgFillColor(QColor(cfg.get("north_color", "#000000")))
    na.setSvgStrokeColor(QColor(cfg.get("north_color", "#000000")))
    layout.addLayoutItem(na)
    txt(layout, cx, cy - 8, 14, 7, "N", pt=12, center=True, font="Times New Roman",
        color=cfg.get("north_color", "#000000"))
    # 比例尺（原生 Single Box：黑白相间+左细分，数字单基线），下留白
    sc = QgsLayoutItemScaleBar(layout)
    sc.setLinkedMap(m)
    sc.setStyle("Single Box")
    sc.setUnits(QgsUnitTypes.DistanceKilometers)
    sc.setUnitsPerSegment(cfg["seg_km"])
    sc.setUnitLabel("千米")
    sc.setSegmentSizeMode(QgsScaleBarSettings.SegmentSizeFixed)
    sc.setNumberOfSegments(cfg.get("sb_n", 4))
    sc.setNumberOfSegmentsLeft(cfg.get("sb_left", 2))
    sc.setLabelVerticalPlacement(QgsScaleBarSettings.LabelBelowSegment)
    sc.setFont(QFont("Times New Roman", 9))
    sc.setFontColor(QColor("black"))
    sc.setHeight(2.2)
    sc.setFrameEnabled(False)
    sc.setBackgroundEnabled(False)
    sc.attemptMove(QgsLayoutPoint(16, 168, QgsUnitTypes.LayoutMillimeters))
    sc.attemptResize(QgsLayoutSize(110, 12, QgsUnitTypes.LayoutMillimeters))
    layout.addLayoutItem(sc)
    # 元信息（FangSong 小字，下留白右侧）
    txt(layout, 155, 168, 130, 6, cfg["meta"], pt=8, font="FangSong")
    txt(layout, 155, 175, 130, 6, cfg.get("meta2", ""), pt=8, font="FangSong")
    layout.refresh()
    exp = QgsLayoutExporter(layout)
    st = QgsLayoutExporter.ImageExportSettings()
    st.dpi = cfg.get("dpi", 300)
    r = exp.exportToImage(cfg["out"], st)
    print("TERRAIN", cfg["quad"], "export", r, "labels", len(lab_feats),
          "res", len(pre["reservoirs"]), "urban", len(pre["urban"]),
          "occl_m 0 0 0 (整饰全在图幅外留白)")

if __name__ == "__main__":
    if os.environ.get("QGIS_HEADLESS") == "1":
        _app = QgsApplication([], False)
        _app.setPrefixPath(QENV["app_dir"].replace("\\", "/"), True)
        _app.initQgis()
    cfg = json.load(open(os.environ["QGIS_TERRAIN_CFG"], encoding="utf-8"))
    if os.environ.get("QGIS_TERRAIN_MODE", "build") == "prep":
        prep(cfg)
    else:
        build(cfg)
    if os.environ.get("QGIS_HEADLESS") == "1":
        _app.exitQgis()