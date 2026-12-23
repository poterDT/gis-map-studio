# -*- coding: utf-8 -*-
"""mapkit —— 专题地图共享的排版/整饰模块（固定模板，禁止现场自创样式）。

提供：
  setup_fonts()                 本机已验证字体
  new_page(title, km_w, km_h)   A4 横向白页 + 居中标题 + 精确比例图框（阴影 zorder=-5）
  add_compass(fig, L)           统一 QGIS 指北针资产（assets/compass_north.png），左上角落位
  legend_panel(ov, L, tpl, items, meta)  按固定模板绘制图例（右上默认），返回页面坐标 bbox
  scalebar(ov, L, km_w)         按图幅公里数推算的比例尺（右下默认），返回 bbox
  bbox_to_data(L, km_w, km_h, bbox)      整饰 bbox -> 数据坐标矩形（遮挡检测用）
  save_png(fig, path)           300dpi PNG 交付（只交付 PNG）

固定图例模板（版本内锁死，不得改动边框/线型/底色）：
  contour_brown   米棕底 #F4ECDD，米白面板双线框（外1.2/内0.42），仿宋条目
  traffic_green   浅绿底 #EDF6DE，米白面板双线框，华文中宋标题+仿宋条目
  admin_green     浅绿底，米白面板双线框，色块唯一值图例（两列）
"""
import os
import math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image

import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fonts as _fonts   # 字体缺失 → 自动替代（见 scripts/fonts.py）

FONTS = {}
def _f(name):
    """白名单字体名 → 本机可用家族；未初始化时直接查。"""
    return FONTS.get(name) or _fonts.pick(name)


ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
COMPASS = os.path.normpath(os.path.join(ASSETS, "compass_north.png"))

TEMPLATES = {
    "contour_brown": dict(bg="#F4ECDD", panel="#FBF7EE", ink="#2B2118", frame="#1A1410",
                          rule="#7A5A3E", outer_lw=1.2, inner_lw=0.42, inner_off=0.0034,
                          title_font="SimSun", item_font="FangSong", num_font="Georgia",
                          idx_color="#653A1B", bas_color="#A27652", lab_color="#5A2E12"),
    "traffic_green": dict(bg="#EDF6DE", panel="#FBF8EE", ink="#263129", frame="#1A1410",
                          rule="#64735F", outer_lw=1.2, inner_lw=0.45, inner_off=0.006,
                          title_font="STZhongsong", item_font="FangSong", num_font="Georgia",
                          water="#B0DDEA", park="#CBE6A2", trunk="#C96850", primary="#D9A45A",
                          second="#C4CCB8", rail="#4B4842"),
    "admin_green": dict(bg="#EAF3DC", panel="#FBF8EE", ink="#263129", frame="#1A1410",
                        rule="#64735F", outer_lw=1.2, inner_lw=0.45, inner_off=0.005,
                        title_font="SimSun", item_font="FangSong", num_font="Georgia"),
    # ---- 浅紫底版本（结构同 green/brown，仅换色）----
    "contour_purple": dict(bg="#EFE7F5", panel="#FBF7F2", ink="#2B2130", frame="#1A1410",
                           rule="#6E5A7E", outer_lw=1.2, inner_lw=0.42, inner_off=0.0034,
                           title_font="SimSun", item_font="FangSong", num_font="Georgia",
                           idx_color="#5B3A78", bas_color="#A98BBF", lab_color="#4A2E66"),
    "contour_green": dict(bg="#E9F2E4", panel="#FBF8F2", ink="#26332A", frame="#1A1410",
                          rule="#5A7260", outer_lw=1.2, inner_lw=0.42, inner_off=0.0034,
                          title_font="SimSun", item_font="FangSong", num_font="Georgia",
                          idx_color="#2F6B3A", bas_color="#8FBF94", lab_color="#24522E"),
    "traffic_purple": dict(bg="#EFE7F5", panel="#FBF7F2", ink="#2B2130", frame="#1A1410",
                           rule="#6E5A7E", outer_lw=1.2, inner_lw=0.45, inner_off=0.006,
                           title_font="STZhongsong", item_font="FangSong", num_font="Georgia",
                           water="#B0DDEA", park="#CBE6A2", trunk="#C96850", primary="#D9A45A",
                           second="#C7BCCF", rail="#4B4842"),
    "admin_purple": dict(bg="#EFE7F5", panel="#FBF7F2", ink="#2B2130", frame="#1A1410",
                         rule="#6E5A7E", outer_lw=1.2, inner_lw=0.45, inner_off=0.005,
                         title_font="SimSun", item_font="FangSong", num_font="Georgia"),
    # ---- 浅蓝底版本（结构同 green/brown，仅换色）----
    "contour_blue": dict(bg="#E4EEF6", panel="#FBF8F2", ink="#22303B", frame="#1A1410",
                         rule="#5A7286", outer_lw=1.2, inner_lw=0.42, inner_off=0.0034,
                         title_font="SimSun", item_font="FangSong", num_font="Georgia",
                         idx_color="#1F4E79", bas_color="#82A6C4", lab_color="#1F3D5C"),
    "traffic_blue": dict(bg="#E4EEF6", panel="#FBF8F2", ink="#22303B", frame="#1A1410",
                         rule="#5A7286", outer_lw=1.2, inner_lw=0.45, inner_off=0.006,
                         title_font="STZhongsong", item_font="FangSong", num_font="Georgia",
                         water="#A9D4E8", park="#CBE6A2", trunk="#C96850", primary="#D9A45A",
                         second="#BCC9D2", rail="#4B4842"),
    "admin_blue": dict(bg="#E4EEF6", panel="#FBF8F2", ink="#22303B", frame="#1A1410",
                       rule="#5A7286", outer_lw=1.2, inner_lw=0.45, inner_off=0.005,
                       title_font="SimSun", item_font="FangSong", num_font="Georgia"),
    # ---- 浅黄底版本（v10，2026-12-22 湖南三图；结构同 green/brown，仅换色）----
    "contour_yellow": dict(bg="#FBF3D5", panel="#FFFCF0", ink="#2B2118", frame="#1A1410",
                           rule="#8A7440", outer_lw=1.2, inner_lw=0.42, inner_off=0.0034,
                           title_font="SimSun", item_font="FangSong", num_font="Georgia",
                           idx_color="#653A1B", bas_color="#A27652", lab_color="#5A2E12"),
    "traffic_yellow": dict(bg="#FBF3D5", panel="#FFFCF0", ink="#2B2416", frame="#1A1410",
                           rule="#8A7440", outer_lw=1.2, inner_lw=0.45, inner_off=0.006,
                           title_font="STZhongsong", item_font="FangSong", num_font="Georgia",
                           water="#B0DDEA", park="#CBE6A2", trunk="#C96850", primary="#D9A45A",
                           second="#CDBB8A", rail="#4B4842"),
    "admin_yellow": dict(bg="#FBF3D5", panel="#FFFCF0", ink="#2B2416", frame="#1A1410",
                         rule="#8A7440", outer_lw=1.2, inner_lw=0.45, inner_off=0.005,
                         title_font="SimSun", item_font="FangSong", num_font="Georgia"),
}

# 模板字体名按本机可用性解析（避免机房/新机缺字直接掉字）
for _t in TEMPLATES.values():
    for _k in ("title_font", "item_font", "num_font"):
        if _k in _t:
            _t[_k] = _fonts.pick(_t[_k])


def setup_fonts():
    """按本机实际字体设置 matplotlib；缺失时用替代字体并提示（不再静默出豆腐块）。"""
    global FONTS
    FONTS = _fonts.patch_matplotlib()
    # 禁用清单：Source Han Serif SC 原版（缺 ASCII 空格/中点/全角标点，出豆腐块）


def new_page(title, km_w, km_h, dpi=110, title_size=28.0):
    """A4 横向白页；图框宽高比 = km_w/km_h，数据坐标 0..km_w*1000, 0..km_h*1000。"""
    setup_fonts()
    FIG_W, FIG_H = 11.69, 8.27
    fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=dpi, facecolor="#FFFFFF")
    fig.text(0.5, 0.951, title, ha="center", va="center", fontsize=title_size,
             color="black", family=_f("SimSun"), fontweight="bold")
    FY0, FH = 0.038, 0.856
    FW = FH * FIG_H * (km_w / km_h) / FIG_W
    if FW > 0.94:
        FW = 0.94; FH = FW * FIG_W / (FIG_H * (km_w / km_h))
    FX = (1.0 - FW) / 2.0
    L = dict(FIG_W=FIG_W, FIG_H=FIG_H, FX=FX, FY0=FY0, FW=FW, FH=FH)
    # 阴影必须 zorder=-5（高于 axes 会给整页盖灰蒙层——踩过的坑）
    fig.add_artist(Rectangle((FX + 0.0048, FY0 - 0.0068), FW, FH, transform=fig.transFigure,
                             facecolor="#7A6A5A", edgecolor="none", alpha=0.40, zorder=-5))
    ax = fig.add_axes([FX, FY0, FW, FH], zorder=2)
    ax.set_xlim(0, km_w * 1000); ax.set_ylim(0, km_h * 1000)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor("#1A1410"); sp.set_linewidth(1.45)
    ov = fig.add_axes([0, 0, 1, 1], zorder=20, frameon=False)
    ov.set_xlim(0, 1); ov.set_ylim(0, 1); ov.set_xticks([]); ov.set_yticks([])
    ov.patch.set_visible(False)
    return fig, ax, ov, L


def add_compass(fig, L, size=0.075, margin=0.016):
    """统一指北针（QGIS NorthArrow_05 资产）。size 为页面高度比例。返回页面 bbox。"""
    d = size
    w = d * L["FIG_H"] / L["FIG_W"]
    x = L["FX"] + margin
    y = L["FY0"] + L["FH"] - margin - d
    axc = fig.add_axes([x, y, w, d], zorder=25)
    axc.imshow(np.asarray(Image.open(COMPASS).convert("RGBA")))
    axc.set_xticks([]); axc.set_yticks([])
    for sp in axc.spines.values(): sp.set_visible(False)
    axc.patch.set_alpha(0)
    return (x, y, x + w, y + d)


def legend_panel(ov, L, tpl, items, meta=(), pos="tr", width=0.166, row_h=0.037, ncols=1):
    """固定模板图例。items: [(label, kind, style_dict), ...]
    kind: line/patch/text/dash；style 由模板色板给出。返回页面 bbox。
    ncols=2 时条目分两列（条目多时用，样式常量不变）。"""
    T = TEMPLATES[tpl]
    n = len(items)
    n_rows = math.ceil(n / ncols)
    head = 0.075
    meta_h = 0.024 * len(meta) + (0.018 if meta else 0)
    h = head + row_h * n_rows + meta_h + 0.014
    w = width
    if pos == "tr":
        x = L["FX"] + L["FW"] - 0.018 - w; ytop = L["FY0"] + L["FH"] - 0.018
    elif pos == "tl":
        x = L["FX"] + 0.018; ytop = L["FY0"] + L["FH"] - 0.018
    elif pos == "left":
        x = L["FX"] + 0.018; ytop = L["FY0"] + L["FH"] - 0.10
    elif pos == "right":
        x = L["FX"] + L["FW"] - 0.018 - w; ytop = L["FY0"] + L["FH"] - 0.10
    elif pos == "right_low":
        x = L["FX"] + L["FW"] - 0.018 - w; ytop = L["FY0"] + L["FH"] * 0.55
    else:
        raise ValueError(pos)
    ybot = ytop - h
    ov.add_patch(Rectangle((x + 0.0032, ybot - 0.0042), w, h, facecolor="#000000",
                           alpha=0.12, edgecolor="none", zorder=6.0))
    ov.add_patch(Rectangle((x, ybot), w, h, facecolor=T["panel"], edgecolor=T["ink"],
                           linewidth=T["outer_lw"], zorder=6.2))
    o = T["inner_off"]
    ov.add_patch(Rectangle((x + o, ybot + o), w - 2 * o, h - 2 * o, facecolor="none",
                           edgecolor=T["ink"], linewidth=T["inner_lw"], zorder=6.3))
    ov.text(x + w / 2, ytop - 0.029, "图\u3000例", fontsize=13.0, ha="center", va="center",
            zorder=7, family=T["title_font"], fontweight="bold", color=T["ink"])
    ov.plot([x + 0.014, x + w - 0.014], [ytop - 0.052] * 2, color=T["rule"],
            linewidth=0.6, alpha=0.8, zorder=6.6)
    sx0, tx0 = x + 0.040, x + 0.064
    col_w = (w - 0.028) / ncols
    for i, (label, kind, st) in enumerate(items):
        col, r_i = (i // n_rows, i % n_rows) if ncols > 1 else (0, i)
        sx, tx = sx0 + col * col_w, tx0 + col * col_w
        yy = ytop - head - 0.005 - r_i * row_h
        if kind == "line":
            ov.plot([sx - 0.022, sx + 0.022], [yy, yy], color=st["color"],
                    linewidth=st.get("lw", 1.2), solid_capstyle="round", zorder=7)
        elif kind == "dash":
            ov.plot([sx - 0.022, sx + 0.022], [yy, yy], color=st["color"],
                    linewidth=st.get("lw", 1.2), linestyle=(0, (4, 2)), zorder=7)
        elif kind == "patch":
            ov.add_patch(Rectangle((sx - 0.023, yy - 0.0115), 0.046, 0.023,
                                   facecolor=st["fc"], edgecolor=st.get("ec", T["ink"]),
                                   linewidth=0.8, zorder=7))
        elif kind == "text":
            ov.text(sx, yy, st.get("txt", "1100"), fontsize=8.6, ha="center", va="center",
                    zorder=7, family=T["num_font"], fontweight="bold",
                    color=st.get("color", T["ink"]))
        elif kind == "marker":
            ov.plot([sx], [yy], marker=st.get("marker", "o"), ms=st.get("ms", 6.0),
                    mfc=st["fc"], mec=st.get("ec", "#FFF8EC"), mew=0.8, zorder=7,
                    linestyle="none")
        ov.text(tx, yy, label, fontsize=9.9, ha="left", va="center", zorder=7,
                family=T["item_font"], color=T["ink"])
    if meta:
        ysep = ytop - head - row_h * n_rows - 0.006
        ov.plot([x + 0.014, x + w - 0.014], [ysep] * 2, color=T["rule"],
                linewidth=0.45, alpha=0.55, zorder=6.6)
        for k, line in enumerate(meta):
            ov.text(x + 0.016, ysep - 0.017 - k * 0.022, line, fontsize=9.7, ha="left",
                    va="center", zorder=7, family=T["item_font"], color="#4A3728")
    return (x, ybot, x + w, ytop)


def nice_bar_km(km_w):
    """比例尺条长 ≈ 图幅宽 20%，取整到 0.1/0.2/0.5/1/2/5 系列。"""
    target = km_w * 0.16
    for v in (0.4, 0.8, 2, 4, 8, 20, 40, 80, 200, 400, 800):
        if v >= target: return v
    return 1000


def scalebar(ov, L, km_w, pos="br", bar_km=None):
    """按图幅公里数推算比例尺；返回页面 bbox。"""
    T = TEMPLATES["contour_brown"]
    if bar_km is None: bar_km = nice_bar_km(km_w)
    bar_frac = L["FW"] * (bar_km / km_w)
    w = bar_frac + 0.062
    h = 0.068
    if pos == "br":
        x = L["FX"] + L["FW"] - 0.018 - w; y = L["FY0"] + 0.018
    elif pos == "bl":
        x = L["FX"] + 0.018; y = L["FY0"] + 0.018
    else:
        raise ValueError(pos)
    ov.add_patch(Rectangle((x + 0.0025, y - 0.0035), w, h, facecolor="#000000",
                           alpha=0.10, edgecolor="none", zorder=7.0))
    ov.add_patch(Rectangle((x, y), w, h, facecolor=T["panel"], edgecolor=T["ink"],
                           linewidth=0.9, alpha=0.98, zorder=7.2))
    bx = x + 0.018; by = y + 0.022; bh = 0.016
    nseg = 4
    marks = [bar_km * i / nseg for i in range(nseg + 1)]
    for i in range(nseg):
        xa = bx + bar_frac * i / nseg; xb = bx + bar_frac * (i + 1) / nseg
        ov.add_patch(Rectangle((xa, by), xb - xa, bh,
                               facecolor=T["ink"] if i % 2 == 0 else T["panel"],
                               edgecolor=T["ink"], linewidth=0.8, zorder=8))
    ov.add_patch(Rectangle((bx, by), bar_frac, bh, facecolor="none",
                           edgecolor=T["ink"], linewidth=1.0, zorder=8.1))
    for v in marks:
        lab = ("%g" % round(v, 3))
        ov.text(bx + bar_frac * v / bar_km, by + bh + 0.006, lab, ha="center", va="bottom",
                fontsize=9.0, color=T["ink"], zorder=8, family=_f("Georgia"))
    ov.text(bx + bar_frac + 0.011, by + bh / 2, "千米", ha="left", va="center",
            fontsize=9.8, color=T["ink"], zorder=8, family=_f("FangSong"))
    return (x, y, x + w, y + h)


def bbox_to_data(L, km_w, km_h, bbox):
    """页面坐标 bbox -> 数据坐标 (x0,y0,x1,y1)，用于遮挡检测。"""
    x0, y0, x1, y1 = bbox
    dx0 = (x0 - L["FX"]) / L["FW"] * km_w * 1000
    dx1 = (x1 - L["FX"]) / L["FW"] * km_w * 1000
    dy0 = (y0 - L["FY0"]) / L["FH"] * km_h * 1000
    dy1 = (y1 - L["FY0"]) / L["FH"] * km_h * 1000
    return (dx0, dy0, dx1, dy1)


def save_png(fig, path, dpi=300):
    tmp = path + ".tmp.png"
    fig.savefig(tmp, dpi=dpi, facecolor=fig.get_facecolor())
    os.replace(tmp, path)
    plt.close(fig)
    return path