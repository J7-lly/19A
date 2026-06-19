#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Q1-02: POI空间密度验证 — 交叉验证第一层

回答：POI(兴趣点)的独立空间分布是否与建筑推导的功能区划分一致？
用Apartments/Employers/Restaurants+Pubs三种POI的空间散点图，
以y坐标映射颜色深度(裁断色板)，在半透明底图上独立验证：
Residential POI→NE+SW集群确认 / Employer POI→Central走廊确认 / Leisure POI→沿走廊+边缘。

技术要点：裁断色板(plt.cm.Blues/Reds截断) · 底图叠加 · y坐标颜色映射 · 300DPI
"""
import sqlite3, pandas as pd, numpy as np, os, warnings
warnings.filterwarnings('ignore')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors

from chart_utils import (COLORS, HAS_BASEMAP, BASEMAP_IMG, MAP_EXTENT,
                          save_chart, connect_db, extract_point)


def generate():
    """加载POI数据并绘制1x3空间验证面板"""
    C = COLORS  # 本地简写
    db = connect_db()

    # 加载POI数据
    pois = []
    for tbl, ptype in [('Apartments', 'Apartment'), ('Restaurants', 'Restaurant'),
                        ('Pubs', 'Pub'), ('Employers', 'Employer'), ('Schools', 'School')]:
        for r in pd.read_sql_query(f"SELECT location FROM {tbl}", db).values:
            pt = extract_point(r[0])
            if pt:
                pois.append({'x': pt[0], 'y': pt[1], 'type': ptype})
    df_poi = pd.DataFrame(pois)
    db.close()

    fig, axes = plt.subplots(1, 3, figsize=(21, 7))

    poi_panels = [
        ('Apartment', C['residential'], 'Residential POI\nApartments (1,517)\n→ Confirm NE+SW clusters'),
        ('Employer', C['employer'], 'Work POI\nEmployers (253)\n→ Confirm Central Corridor'),
        ('Restaurant+Pub', C['restaurant'], 'Leisure POI\nRestaurants(20)+Pubs(12)\n→ Along corridor + edges'),
    ]

    for ax, (ptype, color, label) in zip(axes, poi_panels):
        if HAS_BASEMAP:
            ax.imshow(BASEMAP_IMG, extent=MAP_EXTENT, alpha=0.22)

        if ptype == 'Restaurant+Pub':
            sub = df_poi[df_poi['type'].isin(['Restaurant', 'Pub'])]
            # 学习同学: 裁断色板 — 只用Reds的后60%
            colors_trunc = plt.cm.Reds(np.linspace(0.3, 1.0, 256))
            custom_cmap = mcolors.LinearSegmentedColormap.from_list('TruncatedReds', colors_trunc)
            # 用y坐标映射颜色深度(越靠市中心越深)
            norm = mcolors.Normalize(vmin=1000, vmax=6000)
            ax.scatter(sub['x'], sub['y'], c=sub['y'], cmap=custom_cmap, norm=norm,
                       s=45, alpha=0.85, edgecolors='white', linewidth=0.5, zorder=5)
        else:
            sub = df_poi[df_poi['type'] == ptype]
            colors_trunc = plt.cm.Blues(np.linspace(0.35, 1.0, 256))
            custom_cmap = mcolors.LinearSegmentedColormap.from_list('TruncatedBlues', colors_trunc)
            norm = mcolors.Normalize(vmin=1000, vmax=6000)
            ax.scatter(sub['x'], sub['y'], c=sub['y'], cmap=custom_cmap, norm=norm,
                       s=40, alpha=0.85, edgecolors='white', linewidth=0.5, zorder=5)

        ax.set_title(label, fontweight='bold', fontsize=12, color=color,
                     bbox=dict(boxstyle='round', facecolor='white', edgecolor=color, alpha=0.85))
        ax.set_xlim(MAP_EXTENT[0], MAP_EXTENT[1])
        ax.set_ylim(MAP_EXTENT[2], MAP_EXTENT[3])
        ax.axis('off')

    fig.suptitle('Q1 Cross-Validation #1: POI Density Independently Confirms Building-Based Zones\n'
                 'Left→Residential clusters confirmed | Center→Commercial corridor confirmed | Right→Leisure along corridor',
                 fontsize=16, fontweight='bold', y=1.02, color=C['dark'])
    plt.tight_layout()
    save_chart('Q1_02_POI_Spatial_Validation.png')
    print('Q1-02 POI空间密度验证完成: 1 chart')


if __name__ == '__main__':
    generate()
