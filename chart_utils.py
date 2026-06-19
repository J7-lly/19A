#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VAST 2022 MC2 — 共享图表工具模块

所有图表脚本共用的配置、配色、工具函数。来自同学Q2的制图技术：
  裁断色板 · 底图叠加 · 动态alpha · 对数线宽 · 标注框 · 300DPI · zorder分层
"""
import sqlite3, pandas as pd, numpy as np, os, sys, warnings, re, gc
from datetime import datetime
warnings.filterwarnings('ignore')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as patches
import matplotlib.ticker as ticker
import matplotlib.dates as mdates
from matplotlib.image import imread as mpimg_read
from matplotlib.lines import Line2D
from scipy import stats

# ═══════════════════════════════════════
# 全局视觉规范
# ═══════════════════════════════════════
plt.rcParams.update({
    'font.sans-serif': ['Microsoft YaHei', 'SimHei', 'DejaVu Sans'],
    'axes.unicode_minus': False,
    'figure.dpi': 300, 'savefig.dpi': 300,
    'savefig.bbox': 'tight', 'savefig.pad_inches': 0.15,
    'figure.facecolor': 'white', 'axes.facecolor': '#FAFAFA',
    'axes.grid': True, 'grid.alpha': 0.2, 'grid.color': '#CCCCCC',
    'axes.spines.top': False, 'axes.spines.right': False,
    'font.size': 10, 'axes.titlesize': 14, 'legend.fontsize': 8,
})

# ═══════════════════════════════════════
# 全局配色
# ═══════════════════════════════════════
COLORS = {
    'residential': '#457B9D', 'commercial': '#E63946', 'school': '#F4A261',
    'pub': '#9B5DE5', 'restaurant': '#E9C46A', 'employer': '#E76F51',
    'home': '#457B9D', 'work': '#E63946', 'transport': '#F4A261',
    'recreation': '#2A9D8F', 'restaurant_mode': '#E9C46A',
    'dark': '#2B2D42', 'red': '#E63946', 'blue': '#457B9D',
    'green': '#2A9D8F', 'orange': '#F4A261', 'purple': '#9B5DE5',
    'gray': '#8D99AE',
}

# ═══════════════════════════════════════
# 路径配置
# ═══════════════════════════════════════
DB_PATH = r"C:\Users\林利元\Desktop\2022\vast_challenge_2022_full.db"
BASEMAP_PATH = r"C:\Users\林利元\Desktop\2022\VAST-Challenge-2022-main\VAST-Challenge-2022-main\Misc\BaseMap.png"
OUT_DIR = r"C:\Users\林利元\Desktop\VAST2022_MC2_提交版\图表输出"
os.makedirs(OUT_DIR, exist_ok=True)

HAS_BASEMAP = os.path.exists(BASEMAP_PATH)
if HAS_BASEMAP:
    BASEMAP_IMG = mpimg_read(BASEMAP_PATH)
    MAP_EXTENT = [-5000, 3000, 0, 8000]
else:
    BASEMAP_IMG = None
    MAP_EXTENT = None

# ═══════════════════════════════════════
# 工具函数
# ═══════════════════════════════════════

def annotation_box(color):
    """同学风格: 白色圆角框+彩色边框"""
    return dict(boxstyle="round,pad=0.6", fc="#ffffff", ec=color, lw=1.8, alpha=0.92)

def save_chart(fname):
    """保存图表到输出目录"""
    plt.savefig(os.path.join(OUT_DIR, fname), dpi=300, bbox_inches='tight', facecolor='white')
    print(f'  [OK] {fname}')
    plt.close('all')

def connect_db():
    """连接SQLite数据库"""
    return sqlite3.connect(DB_PATH)

def extract_polygon_centroid(wkt_str):
    """从WKT多边形中提取质心坐标"""
    nums = re.findall(r'[-]?\d+\.?\d*', str(wkt_str))
    if len(nums) < 4:
        return None
    xs, ys = [], []
    for i in range(0, len(nums) - 1, 2):
        xs.append(float(nums[i]))
        ys.append(float(nums[i + 1]))
    return (sum(xs)/len(xs), sum(ys)/len(ys)) if xs else None

def extract_point(wkt_str):
    """从WKT点字符串中提取坐标"""
    nums = re.findall(r'[-]?\d+\.?\d*', str(wkt_str))
    return (float(nums[0]), float(nums[1])) if len(nums) >= 2 else None

def add_basemap(ax, alpha=0.28):
    """在空间图上叠加半透明城市底图"""
    if HAS_BASEMAP:
        ax.imshow(BASEMAP_IMG, extent=MAP_EXTENT, alpha=alpha)

def set_map_bounds(ax):
    """设置空间图的标准坐标范围"""
    ax.set_xlim(MAP_EXTENT[0], MAP_EXTENT[1])
    ax.set_ylim(MAP_EXTENT[2], MAP_EXTENT[3])

def truncated_cmap(base_cmap, start=0.0, end=1.0, n=256):
    """裁断色板 — 砍掉浅色段，只取中深色"""
    return mcolors.LinearSegmentedColormap.from_list(
        'truncated', base_cmap(np.linspace(start, end, n)))

def build_zones(df):
    """为建筑物数据框添加区域标签"""
    def _zone(r):
        if r['y'] > 4000:
            return 'NE Residential'
        elif r['y'] < 3000:
            return 'SW Residential'
        else:
            return 'Central Commercial'
    return df.assign(zone=df.apply(_zone, axis=1))
