#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Q1-01: 建筑空间分布底图 — 城市功能区识别第一步

回答：城市中不同功能的建筑(Residential/Commercial/School)在空间上如何分布？
从Building表提取坐标，用裁断色板+底图叠加+气泡大小编码maxOccupancy(log缩放)，
直观展示三个建筑类型的空间聚集模式，为功能区划分提供第一层证据。

技术要点：裁断色板 · 底图叠加 · 动态气泡(np.log1p) · 标注框 · 300DPI · zorder分层
"""
import sqlite3, pandas as pd, numpy as np, os, warnings
warnings.filterwarnings('ignore')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from chart_utils import (COLORS, HAS_BASEMAP, BASEMAP_IMG, MAP_EXTENT,
                          annotation_box, save_chart, connect_db,
                          extract_polygon_centroid)


def generate():
    """加载建筑数据并绘制空间分布底图"""
    C = COLORS  # 本地简写
    db = connect_db()

    # 加载建筑数据 — 提取多边形质心坐标
    df_b = pd.read_sql_query(
        "SELECT buildingId, location, buildingType, maxOccupancy FROM Buildings", db)
    buildings = []
    for _, r in df_b.iterrows():
        c = extract_polygon_centroid(r['location'])
        if c:
            buildings.append({'id': r['buildingId'], 'x': c[0], 'y': c[1],
                              'type': r['buildingType'], 'cap': float(r['maxOccupancy'] or 0)})
    df_bld = pd.DataFrame(buildings)
    db.close()

    fig, ax = plt.subplots(figsize=(20, 15))

    # 底图 (学习同学: alpha=0.3, 让出视觉焦点)
    if HAS_BASEMAP:
        ax.imshow(BASEMAP_IMG, extent=MAP_EXTENT, alpha=0.28)

    btype_info = [
        ('Residental', C['residential'], 'Residential (526)'),
        ('Commercial', C['commercial'], 'Commercial (512)'),
        ('School', C['school'], 'School (4)'),
    ]

    legend_handles = []
    for bt, color, label in btype_info:
        sub = df_bld[df_bld['type'] == bt]
        if len(sub) == 0:
            continue
        # 学习同学: 对数缩放气泡大小, np.log1p
        sizes = np.clip(sub['cap'].fillna(0).values, 1, 500)
        sizes = np.log1p(sizes) * 8  # 对数缩放，类似同学的 np.log1p(total_trips)*0.9

        ax.scatter(sub['x'], sub['y'], c=color, s=sizes,
                   alpha=0.78, edgecolors='white', linewidth=0.4, zorder=5)
        legend_handles.append(Line2D([0], [0], marker='o', color='w', markerfacecolor=color,
                                     markersize=12, label=label))

    # 业务标注框 (学习同学: bbox dict 白色圆角)
    bbox_props_res = annotation_box(C['residential'])
    bbox_props_com = annotation_box(C['commercial'])
    bbox_props_sch = annotation_box(C['school'])

    ax.annotate('', xy=(-2200, 5200), fontsize=11, fontweight='bold',
                color=C['residential'], ha='center', bbox=bbox_props_res, zorder=10)
    ax.annotate('', xy=(800, 1400), fontsize=11, fontweight='bold',
                color=C['residential'], ha='center', bbox=bbox_props_res, zorder=10)
    ax.annotate('', xy=(-800, 3700), fontsize=11, fontweight='bold',
                color=C['commercial'], ha='center', bbox=bbox_props_com, zorder=10)
    ax.annotate('', xy=(1000, 6300), fontsize=10, fontweight='bold',
                color=C['school'], ha='center', bbox=bbox_props_sch, zorder=10)

    # 标题 (学习同学: 英文技术标题 + pad)
    ax.set_title('Q1: Engagement City — Building Spatial Distribution & Functional Zones\n'
                 'Bubble size ∝ log(maxOccupancy) | Blue=Residential Red=Commercial Orange=School',
                 fontsize=18, fontweight='bold', pad=18, color=C['dark'])
    ax.legend(handles=legend_handles, loc='upper right', fontsize=11, frameon=True,
              facecolor='white', edgecolor='#DDD', framealpha=0.9)
    ax.set_xlim(MAP_EXTENT[0], MAP_EXTENT[1])
    ax.set_ylim(MAP_EXTENT[2], MAP_EXTENT[3])
    ax.axis('off')
    save_chart('Q1_01_Building_Spatial_Map.png')
    print('Q1-01 建筑空间分布底图完成: 1 chart')


if __name__ == '__main__':
    generate()
