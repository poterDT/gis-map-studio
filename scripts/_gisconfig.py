# -*- coding: utf-8 -*-
"""规则层配置加载（v8 清洗）：config/*.json；环境变量 GIS_MAPS_CFG_DIR 可覆盖目录。
脚本里的主题、pad、near_stop 半径、dev 阈值等一律从这里读，改口径改 JSON 不改代码。"""
import json
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
CFG_DIR = os.environ.get("GIS_MAPS_CFG_DIR", os.path.normpath(os.path.join(_HERE, "..", "config")))
_cache = {}


def load(name):
    if name not in _cache:
        with open(os.path.join(CFG_DIR, name), encoding="utf-8") as f:
            _cache[name] = json.load(f)
    return _cache[name]


def defaults(section):
    return load("graphics_defaults.json")[section]


def themes():
    return load("traffic_themes.json")