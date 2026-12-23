# -*- coding: utf-8 -*-
"""云南省行政区划图 —— 依据 实习数据/ex4/云南县界.shp 制作
ArcMap 布局要素：标题、图例（所属州 唯一值 + 云南省县界 <其他所有值>）、指北针、比例尺、图框。
注：县名标注用 仿宋(FangSong)，SimSun 在 200dpi 小字号下因内嵌点阵会掉字。
"""
import os, math
# --- 环境引导：探测 QGIS（不写死 D:\QGIS），注入 PATH / PYTHONPATH / QT_* ---
import sys as _sys
_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.dirname(_HERE)):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import qgis_env as _qenv
QENV = _qenv.apply()
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon as MplPolygon
from osgeo import ogr, osr
from shapely.geometry import shape
from shapely.ops import unary_union
ogr.UseExceptions()

plt.rcParams["font.family"] = "SimHei"
plt.rcParams["axes.unicode_minus"] = False

SHP = r"D:\arcmapzuoye\实习数据\ex4\云南县界.shp"
OUTDIR = r"D:\arcmapzuoye\制图成果"
os.makedirs(OUTDIR, exist_ok=True)

# ---------- 读取 + 投影（经纬度 -> UTM 47N，单位米，比例尺准确） ----------
src = ogr.Open(SHP); lyr = src.GetLayer()
srs_src = osr.SpatialReference(); srs_src.ImportFromEPSG(4326)
srs_src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
srs_dst = osr.SpatialReference(); srs_dst.ImportFromEPSG(32647)
srs_dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
ct = osr.CoordinateTransformation(srs_src, srs_dst)

feats = []
for f in lyr:
    g = f.GetGeometryRef().Clone()
    g.Transform(ct)
    feats.append((f.GetField("所属州"), f.GetField("CHINESE"), shape(eval(g.ExportToJson()))))

union_all = unary_union([g for _, _, g in feats])
xmin, ymin, xmax, ymax = union_all.bounds
span_x, span_y = xmax - xmin, ymax - ymin

PALETTE = {
    "临沧": "#C9B79C", "丽江": "#C9A7B8", "保山": "#9DB8C4", "大理": "#D9A47E",
    "德宏": "#A8C3A0", "怒江": "#A9A3C2", "思茅": "#D8B4A6", "文山": "#8FB8A8",
    "昆明": "#E0B98F", "昭通": "#9AA6C4", "曲靖": "#C6C98F", "楚雄": "#C98F6B",
    "玉溪": "#C48EA6", "红河": "#A7B98A", "西双版纳": "#86B5B8", "迪庆": "#B8A3C9",
}
# 图例顺序重排（非原顺序）：按地理方位分组——滇中(昆明/曲靖/玉溪/楚雄) → 滇东北(昭通) → 滇东南(红河/文山)
# → 滇南(西双版纳/思茅) → 滇西南(临沧) → 滇西(大理/保山/德宏) → 滇西北(丽江/迪庆/怒江)
LEGEND_ORDER = ["昆明", "曲靖", "玉溪", "楚雄", "昭通", "红河", "文山", "西双版纳",
                "思茅", "临沧", "大理", "保山", "德宏", "丽江", "迪庆", "怒江"]

# ---------- 画布 A4 横向 ----------
FIG_W, FIG_H = 11.69, 8.27
fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=200, facecolor="white")

fig.text(0.5, 0.952, "云南省行政区划图", ha="center", va="center", fontsize=32, color="black", family="SimSun")

X0 = xmin - span_x * 0.44
X1 = xmax + span_x * 0.025
Y0 = ymin - span_y * 0.03
Y1 = ymax + span_y * 0.035
data_w, data_h = X1 - X0, Y1 - Y0

FH = 0.845
FW = FH * FIG_H * (data_w / data_h) / FIG_W
FX = (1 - FW) / 2
FY = 0.072

fig.add_artist(Rectangle((FX + 0.008, FY - 0.010), FW, FH, transform=fig.transFigure,
                         facecolor="#9a9a9a", edgecolor="none", zorder=1))
ax = fig.add_axes([FX, FY, FW, FH], zorder=2)
ax.set_facecolor("#F3EFE6")
for sp in ax.spines.values():
    sp.set_linewidth(1.8); sp.set_color("black")
ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1)
ax.set_aspect("equal", adjustable="box")
ax.set_xticks([]); ax.set_yticks([])

def add_poly(geom, fc, ec, lw, z):
    if geom.is_empty:
        return
    geoms = [geom] if geom.geom_type == "Polygon" else list(getattr(geom, "geoms", []))
    for p in geoms:
        ax.add_patch(MplPolygon(np.asarray(p.exterior.coords), closed=True, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=z))
        for hole in p.interiors:
            ax.add_patch(MplPolygon(np.asarray(hole.coords), closed=True, facecolor="#F3EFE6", edgecolor=ec, linewidth=lw * 0.9, zorder=z + 0.01))

for zhou, name, geom in feats:
    add_poly(geom, PALETTE.get(zhou, "#DDDDDD"), "#6b6b6b", 0.45, 3)

# 省界加粗
prov = union_all.simplify(40)
provs = [prov] if prov.geom_type == "Polygon" else list(prov.geoms)
for p in provs:
    xs, ys = p.exterior.xy
    ax.plot(xs, ys, color="#4d4d4d", linewidth=1.35, zorder=4, solid_joinstyle="round")

# 县名标注
for zhou, name, geom in feats:
    pt = geom.representative_point()
    ax.text(pt.x, pt.y, name, fontsize=6.6, color="#2f2f2f", ha="center", va="center", zorder=5, family="FangSong")

# ---------- 叠加层（0~1 坐标）：指北针 / 比例尺 / 图例 ----------
ov = fig.add_axes([FX, FY, FW, FH], zorder=6, frameon=False)
ov.set_xlim(0, 1); ov.set_ylim(0, 1); ov.set_xticks([]); ov.set_yticks([])
ov.patch.set_visible(False)

W_in, H_in = FW * FIG_W, FH * FIG_H

def north_arrow(cx, cy, r, color="#1F4E79"):
    rr0 = r / H_in   # 以版面高度英寸为单位换算
    for k in range(8):
        a = math.pi / 2 - k * math.pi / 4
        rr = rr0 if k % 2 == 0 else rr0 * 0.52
        a2, a3 = a - math.pi / 8, a + math.pi / 8
        pts = [(cx + rr * math.cos(a) * (H_in / W_in), cy + rr * math.sin(a)),
               (cx + rr * 0.22 * math.cos(a2) * (H_in / W_in), cy + rr * 0.22 * math.sin(a2)),
               (cx, cy),
               (cx + rr * 0.22 * math.cos(a3) * (H_in / W_in), cy + rr * 0.22 * math.sin(a3))]
        ov.add_patch(MplPolygon(pts, closed=True, facecolor=color, edgecolor=color, linewidth=0.5, zorder=8))
    ov.text(cx, cy + rr0 * 1.32, "N", ha="center", va="center", fontsize=10.5, color=color, zorder=8, family="SimSun")

north_arrow(0.93, 0.895, 0.40, "#1F4E79")

# 比例尺
km_per_in = (data_w / 1000.0) / W_in
def scale_bar(x0f, y0f, total_km, nseg):
    seg_in = total_km / nseg / km_per_in
    bar_h = 0.014
    for i in range(nseg):
        ov.add_patch(Rectangle((x0f + i * seg_in / W_in, y0f), seg_in / W_in, bar_h,
                               facecolor="black" if i % 2 == 0 else "white", edgecolor="black", linewidth=0.8, zorder=8))
    for i in range(nseg + 1):
        ov.text(x0f + i * seg_in / W_in, y0f + bar_h + 0.006, str(int(i * total_km / nseg)), ha="center", va="bottom",
                fontsize=9.5, color="black", zorder=8, family="SimSun")
    ov.text(x0f + nseg * seg_in / W_in + 0.010, y0f + bar_h + 0.006, "千米", ha="left", va="bottom",
            fontsize=9.5, color="black", zorder=8, family="SimSun")

scale_bar(0.045, 0.052, 400, 4)

# 图例 v2：精细化（双线框 + 标题分隔线 + 两列对齐排布），仅占左侧空白区，不压云南省地图
LX, LY_TOP, LW = 0.036, 0.930, 0.238
LH = 0.418
# 柔和投影 + 面板 + 外框 + 内衬细线
ov.add_patch(Rectangle((LX + 0.0040, LY_TOP - LH - 0.0040), LW, LH, facecolor="#000000", alpha=0.16, edgecolor="none", zorder=6.0))
ov.add_patch(Rectangle((LX, LY_TOP - LH), LW, LH, facecolor="#F7FAF9", edgecolor="#1b1b1b", linewidth=1.15, zorder=6.2))
ov.add_patch(Rectangle((LX + 0.0040, LY_TOP - LH + 0.0040), LW - 0.0080, LH - 0.0080, facecolor="none", edgecolor="#1b1b1b", linewidth=0.45, alpha=0.75, zorder=6.3))
def ty(v): return LY_TOP - v
# 标题 + 分隔线
ov.text(LX + LW / 2, ty(0.030), "图\u3000例", fontsize=13, ha="center", va="center", zorder=7, family="SimHei", color="#111111")
ov.plot([LX + 0.014, LX + LW - 0.014], [ty(0.054), ty(0.054)], color="#1b1b1b", linewidth=0.6, alpha=0.85, zorder=6.6)
# 云南省县界（其他所有值）
sw, sh = 0.032, 0.018
ov.text(LX + 0.014, ty(0.080), "云南省县界", fontsize=10.6, ha="left", va="center", zorder=7, family="SimHei", color="#1b1b1b")
ov.add_patch(Rectangle((LX + 0.014, ty(0.112) - sh / 2), sw, sh, facecolor="#E8E3D8", edgecolor="#9a9488", linewidth=0.7, zorder=7))
ov.text(LX + 0.014 + sw + 0.008, ty(0.112), "<其他所有值>", fontsize=9.2, ha="left", va="center", zorder=7, family="SimSun", color="#333333")
ov.plot([LX + 0.014, LX + LW - 0.014], [ty(0.136), ty(0.136)], color="#1b1b1b", linewidth=0.4, alpha=0.45, zorder=6.6)
# 所属州：两列排布（左列 1–8，右列 9–16），每行：色块 + 名称，列内左对齐
ov.text(LX + 0.014, ty(0.162), "所属州", fontsize=10.6, ha="left", va="center", zorder=7, family="SimHei", color="#1b1b1b")
row_h = 0.0298
y0 = 0.190
col_w = (LW - 0.028) / 2.0
for i, zhou in enumerate(LEGEND_ORDER):
    col, r_i = i // 8, i % 8
    cx = LX + 0.014 + col * col_w
    yy = ty(y0 + r_i * row_h)
    ov.add_patch(Rectangle((cx, yy - sh / 2), sw, sh, facecolor=PALETTE[zhou], edgecolor="#6f6f6f", linewidth=0.55, zorder=7))
    ov.text(cx + sw + 0.008, yy, zhou, fontsize=9.4, ha="left", va="center", zorder=7, family="SimSun", color="#1b1b1b")

for ext in ("png", "pdf"):
    fig.savefig(os.path.join(OUTDIR, "云南省行政区划图_新配色." + ext), dpi=200, facecolor="white")
plt.close(fig)
print("saved", OUTDIR, "FW", round(FW, 3), "FH", FH, "km/in", round(km_per_in, 1), "LH", round(LH, 3))

