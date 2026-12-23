# -*- coding: utf-8 -*-
"""冒烟测试：不依赖任何业务数据，验证「QGIS 渲染链路 + 字体 + 环境」通不通。

跑法：<QGIS python> tests/smoke.py [--out 目录]
通过标准：QgsApplication 起来、打印布局导出 PNG 非空、中文字形宽度 > 0。
这是「装完能不能出图」的最小判据，换机后先跑它。
"""
import os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SKILL, "scripts"))
import qgis_env  # noqa: E402

ENV = qgis_env.apply(headless=True)
import fonts as F  # noqa: E402
from qgis.core import (QgsApplication, QgsProject, QgsLayout, QgsLayoutItemLabel,  # noqa: E402
                       QgsLayoutExporter, QgsLayoutPoint, QgsLayoutSize, QgsUnitTypes)
from qgis.PyQt.QtGui import QFont, QFontMetrics  # noqa: E402


def main():
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(tempfile.gettempdir(), "gms_smoke")
    os.makedirs(out, exist_ok=True)
    print("QGIS      :", ENV["prefix"], "| app:", ENV["app_dir"])
    rep = F.report()
    print("字体      :", "CJK 可用" if rep["cjk_ok"] else "CJK 缺失", "| 内置:", rep["bundled"] or "(无)")

    app = QgsApplication([], False)
    app.setPrefixPath(ENV["app_dir"].replace("\\", "/"), True)
    app.initQgis()
    try:
        lay = QgsLayout(QgsProject.instance())
        lay.initializeDefaults()

        fam = F.pick("SimSun")
        f = QFont(fam)
        f.setPointSize(18)
        lab = QgsLayoutItemLabel(lay)
        lab.setText("地图整饰冒烟 · 图例 比例尺 指北针")
        lab.setFont(f)
        lab.attemptMove(QgsLayoutPoint(20, 20, QgsUnitTypes.LayoutMillimeters))
        lab.attemptResize(QgsLayoutSize(160, 20, QgsUnitTypes.LayoutMillimeters))
        lay.addLayoutItem(lab)

        w = QFontMetrics(f).horizontalAdvance("地图")
        print("字宽测量  :", fam, "→", w, "px（0 = 取不到字形，字体没注册成功）")

        png = os.path.join(out, "smoke.png")
        st = QgsLayoutExporter(lay).exportToImage(png, QgsLayoutExporter.ImageExportSettings())
        size = os.path.getsize(png) if os.path.exists(png) else 0
        print("导出      :", png, size, "bytes | status", st)
        ok = size > 2000 and w > 0
        print("结果      :", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    finally:
        app.exitQgis()


if __name__ == "__main__":
    sys.exit(main())
