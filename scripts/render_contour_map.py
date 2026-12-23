# -*- coding: utf-8 -*-
"""把 puji_contours.py 的提取结果渲染成棕色底等高线地形图（只交付 PNG）。

用法：
  python render_contour_map.py --ext <提取目录> --assign elev.json --out <输出.png> [--preview]
elev.json 格式：{"0": 2100, "3": 2150, ...}  键=路径编号，值=高程米。
  编号见提取目录 preview_ids.png；高程必须从 crop_gray.png 判读，禁止编造。
  计曲线判定：高程 % 50 == 0 或线宽 >= 2.6px；其余为首曲线。
整饰：mapkit 固定模板（compass_north 资产 / contour_brown 图例 / 推算比例尺）。
输出附带遮挡统计：整饰面板压住的等高线长度，超阈值需调整位置或换窗口。
"""
import os, sys, json, math, argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from shapely.geometry import box as sbox, Polygon as SPoly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mapkit as mk
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _gisconfig as _cfg
_CD = _cfg.defaults("contour")


def ipt(s, ss, p, q):
    return np.array([np.interp(s, ss, p), np.interp(s, ss, q)])


def rot_rect(cx, cy, ang, a, b):
    ca, sa = math.cos(ang), math.sin(ang)
    return SPoly([(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
                  for dx, dy in ((-a, -b), (a, -b), (a, b), (-a, b))])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ext", required=True)
    ap.add_argument("--assign", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default=_CD["title"])
    ap.add_argument("--interval", type=float, default=_CD["interval"], help="等高距（米），写入图例；普吉扫描实证为2.5")
    ap.add_argument("--index-every", type=float, default=_CD["index_every"], help="计曲线间隔（米）；普吉扫描实证为10")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--legend-pos", default=_CD["legend_pos"], choices=["tr", "tl", "left", "right", "right_low"],
                    help="tl 与指北针冲突慎用；left/right=侧中；right_low=右下；选压线最少者")
    ap.add_argument("--min-label-len", type=float, default=_CD["min_label_len"],
                    help="注记候选路径最短长度（米）；扫描图路径碎，可用 250")
    ap.add_argument("--tpl", default=_CD["tpl"],
                    choices=["contour_brown", "contour_purple", "contour_blue", "contour_green"],
                    help="配色模板条目（mapkit.TEMPLATES），结构固定仅换色")
    ap.add_argument("--widths", default=None,
                    help="widths.json（简化顶点EDT p50/p75），粗线判据 p50>=3.4 替代 summary width")
    ap.add_argument("--label-pids", default=None,
                    help="label_pids.json：仅这些已核实路径可出高程注记；其余只画线不注记")
    ap.add_argument("--keep-pids", default=None,
                    help="keep_pids.json：仅绘制这些路径（过滤道路/房屋等非等高线）")
    ap.add_argument("--max-dev", type=float, default=_CD["max_dev"],
                    help="注记候选低曲率阈值（米）；扫描碎路径可放宽到 8")
    ap.add_argument("--scale-pos", default=_CD["scale_pos"], choices=["br", "bl"],
                    help="比例尺角位；稀疏侧优先（红线4调位）")
    ap.add_argument("--label-hw", type=float, default=_CD["label_hw"],
                    help="注记半宽（米）；扫描碎路径可缩到 80 配合放宽曲率")
    ap.add_argument("--legend-ncols", type=int, default=_CD["legend_ncols"], choices=[1, 2])
    ap.add_argument("--detail-pids", default=None,
                    help="非等高线地物路径（道路/房屋/晕线）：淡色细线作底图细节，不计入压线统计")
    args = ap.parse_args()

    S = json.load(open(os.path.join(args.ext, "summary.json"), encoding="utf-8-sig"))
    Z = np.load(os.path.join(args.ext, "contours_raw.npz"))
    wx0, wy0, ww, wh = [int(v) for v in Z["meta"]]
    pxm = S["pixel_m"]
    km_w, km_h = ww * pxm / 1000.0, wh * pxm / 1000.0
    assign = {int(k): float(v) for k, v in json.load(open(args.assign, encoding="utf-8-sig")).items()}

    T = mk.TEMPLATES[args.tpl]
    fig, ax, ov, L = mk.new_page(args.title, km_w, km_h, dpi=_CD["dpi_preview"] if args.preview else _CD["dpi_final"])
    ax.set_facecolor(T["bg"])

    paths = {}
    keep = set(json.load(open(args.keep_pids, encoding="utf-8-sig"))) if args.keep_pids else None
    for pid, elev in assign.items():
        if keep is not None and pid not in keep: continue
        key = f"p{pid}"
        if key not in Z: continue
        p = Z[key]
        m = np.column_stack([p[:, 0] * pxm, (wh - p[:, 1]) * pxm])
        paths[pid] = (m, elev)
    idx_paths, bas_paths = [], []
    label_ok = set(json.load(open(args.label_pids, encoding="utf-8-sig"))) if args.label_pids else None
    stats = {int(s["id"]): s for s in S["stats"]}
    W = json.load(open(args.widths, encoding="utf-8-sig")) if args.widths else None
    for pid, (m, elev) in paths.items():
        if W is not None:
            wide = W.get(str(pid), [0, 0])[0] >= 3.4
        else:
            wide = stats.get(pid, {}).get("width", 0) >= 2.6
        (idx_paths if (abs(elev / args.index_every - round(elev / args.index_every)) < 1e-6 or wide) else bas_paths).append((m, elev, pid))
    for arr, c, lw, al, z in ((bas_paths, T["bas_color"], 0.66, 0.88, 3.0),
                              (idx_paths, T["idx_color"], 1.40, 0.97, 3.2)):
        if arr:
            ax.add_collection(LineCollection([m for m, _, _ in arr], colors=c, linewidths=lw,
                                             alpha=al, zorder=z, capstyle="round", joinstyle="round"))
    if args.detail_pids:
        dp = set(json.load(open(args.detail_pids, encoding="utf-8-sig")))
        dsegs = []
        for pid in dp:
            key = f"p{pid}"
            if key not in Z: continue
            p = Z[key]
            dsegs.append(np.column_stack([p[:, 0] * pxm, (wh - p[:, 1]) * pxm]))
        if dsegs:
            ax.add_collection(LineCollection(dsegs, colors=T["bas_color"], linewidths=0.42,
                                             alpha=0.50, zorder=2.6, capstyle="round"))

    # 整饰（固定模板）
    bb_comp = mk.add_compass(fig, L)
    items = [("计曲线", "line", dict(color=T["idx_color"], lw=1.65)),
             ("首曲线", "line", dict(color=T["bas_color"], lw=0.95)),
             ("高程注记", "text", dict(txt="2100", color=T["lab_color"]))]
    meta = (f"等高距　{args.interval} 米", f"图幅　{km_w:.1f} km × {km_h:.1f} km")
    bb_leg = mk.legend_panel(ov, L, args.tpl, items, meta, pos=args.legend_pos, ncols=args.legend_ncols)
    bb_scale = mk.scalebar(ov, L, km_w, pos=args.scale_pos)

    # 高程注记：只标计曲线，沿切线旋转，低曲率点，避让整饰
    avoid = [sbox(*mk.bbox_to_data(L, km_w, km_h, b)) for b in (bb_comp, bb_leg, bb_scale)]
    inner = sbox(200, 180, km_w * 1000 - 200, km_h * 1000 - 180)
    placed, masks, labels = [], [], []
    HW, HH, DEV = args.label_hw, args.label_hw * 0.54, args.max_dev
    WIN_A, WIN_D = HW * 0.625, HW * 0.5
    for m, elev, pid in sorted(idx_paths, key=lambda t: -t[1]):
        if label_ok is not None and pid not in label_ok: continue
        p, q = m[:, 0], m[:, 1]
        seg = np.hypot(np.diff(p), np.diff(q))
        ss = np.concatenate([[0.0], np.cumsum(seg)])
        Lt = ss[-1]
        if Lt < args.min_label_len: continue
        cands = []
        for s0 in np.arange(HW * 0.85, Lt - HW * 0.85, 20.0):
            p0 = ipt(s0, ss, p, q)
            cx, cy = float(p0[0]), float(p0[1])
            A = ipt(s0 - WIN_A, ss, p, q); B = ipt(s0 + WIN_A, ss, p, q)
            V = B - A; Lc = float(np.hypot(*V))
            if Lc < 40: continue
            dev = max(abs((V[0] * (ipt(s0 + d, ss, p, q)[1] - A[1]) -
                           V[1] * (ipt(s0 + d, ss, p, q)[0] - A[0])) / Lc)
                      for d in range(-int(WIN_D), int(WIN_D) + 1, 14))
            if dev > DEV: continue
            ang = math.atan2(V[1], V[0])
            if ang > math.pi / 2: ang -= math.pi
            if ang < -math.pi / 2: ang += math.pi
            deg = math.degrees(ang)
            if abs(deg) > 80: continue
            r = rot_rect(cx, cy, ang, HW, HH)
            if not inner.contains(r) or any(r.intersects(b) for b in avoid): continue
            if any(r.intersects(k) for k in masks): continue
            score = 1.05 * (1 - dev / DEV) + 0.30 * (1 - abs(deg) / 80)
            cands.append((score, cx, cy, deg, r))
        cands.sort(key=lambda t: -t[0])
        got = 0
        quota = max(1, min(2, round(Lt / 3000)))
        for score, cx, cy, deg, r in cands:
            if got >= quota: break
            if any(r.intersects(k) for k in masks): continue
            if any(math.hypot(cx - x, cy - y) < 330 for _, x, y in placed): continue
            placed.append((elev, cx, cy)); masks.append(r); labels.append((elev, cx, cy, deg))
            got += 1
    for elev, cx, cy, deg in labels:
        ax.text(cx, cy, str(int(elev)), rotation=deg, rotation_mode="anchor", ha="center",
                va="center", fontsize=9.8, color=T["lab_color"], family="Georgia",
                fontweight="bold", zorder=4.4,
                bbox=dict(boxstyle="round,pad=0.20,rounding_size=0.16", facecolor=T["bg"], edgecolor="none"))

    # 遮挡统计：整饰 bbox 内的等高线长度（米）
    from shapely.geometry import LineString
    report = {}
    for name, bb in (("compass", bb_comp), ("legend", bb_leg), ("scalebar", bb_scale)):
        r = sbox(*mk.bbox_to_data(L, km_w, km_h, bb))
        tot = 0.0
        for m, _, _ in idx_paths + bas_paths:
            ln = LineString(m).intersection(r)
            tot += ln.length
        report[name] = round(tot)
    print("occlusion_m", report, "labels", len(labels), "paths", len(paths))
    mk.save_png(fig, args.out, dpi=_CD["dpi_preview"] if args.preview else _CD["dpi_final"])
    print("saved", args.out)


if __name__ == "__main__":
    main()