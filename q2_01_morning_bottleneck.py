#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Q2-01: 早高峰拥堵瓶颈矢量拓扑图
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
分析问题：早高峰(7:00-9:00)最严重的拥堵出现在哪些路段？通勤车流从何处
        涌向何处？这张图用拥堵指数(CI=耗时/距离)量化每条OD路线的拥堵
        程度，截取Top 5%瓶颈，以深红向心放射箭头揭示"郊区居住→商业
        中心"的极端通勤压力。

整合原始 step1(坐标提取)+step2(CI计算)+step3(底图重绘)。
技术要点：裁断色板(砍掉浅色段)、动态alpha(0.65-0.95)、对数线宽、
         FancyArrowPatch矢量箭头、起点灰蓝小点/终点深红大点的差异化、
         底图叠加半透明城市影像。
输出：Q2_True_Bottleneck_Morning_Final_V2.png
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
import pandas as pd
import numpy as np
import warnings
import re

warnings.filterwarnings('ignore')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as patches

from chart_utils import (
    save_chart, connect_db, add_basemap, set_map_bounds
)



def generate():
    print("=== Q2-01: 早高峰拥堵瓶颈矢量拓扑 ===")

    # ── 1. 提取建筑坐标 ──────────────────────────────────────────
    # 整合 step1: 从 Buildings & Apartments 提取 POINT/POLYGON 质心
    conn = connect_db()
    query_coords = """
        SELECT buildingId AS locationId, location
        FROM Buildings
        UNION
        SELECT apartmentId AS locationId, location
        FROM Apartments
    """
    print("  提取建筑坐标...")
    locations_df = pd.read_sql_query(query_coords, conn)

    def extract_coords(loc_str):
        if pd.isna(loc_str):
            return None, None
        coords = re.findall(r'([-\d.]+)\s+([-\d.]+)', str(loc_str))
        if coords:
            x = sum(float(c[0]) for c in coords) / len(coords)
            y = sum(float(c[1]) for c in coords) / len(coords)
            return x, y
        return None, None

    locations_df[['X', 'Y']] = locations_df.apply(
        lambda row: pd.Series(extract_coords(row['location'])), axis=1
    )
    locations_df = locations_df.dropna(subset=['X', 'Y'])
    locations_df = locations_df.drop_duplicates(subset=['locationId'])
    coords_dict = locations_df.set_index('locationId')[['X', 'Y']].to_dict('index')
    print(f"    成功提取 {len(locations_df)} 个地点的物理坐标")

    # ── 2. 计算早高峰拥堵指数 (CI) ─────────────────────────────────
    # 整合 step2: julianday动态计算耗时，OD聚合，CI=平均耗时/欧氏距离
    query_trips = """
        SELECT
            travelStartLocationId,
            travelEndLocationId,
            (julianday(travelEndTime) - julianday(travelStartTime)) * 24 * 60 AS travel_duration_mins,
            purpose
        FROM TravelJournal
        WHERE travelStartLocationId IS NOT NULL
          AND travelEndLocationId IS NOT NULL
          AND strftime('%H', travelStartTime) IN ('07', '08')
    """
    print("  读取早高峰(7:00-9:00)轨迹数据...")
    trips_df = pd.read_sql_query(query_trips, conn)
    conn.close()

    print("  聚合OD矩阵...")
    od_matrix = trips_df.groupby(['travelStartLocationId', 'travelEndLocationId']).agg(
        total_trips=('travel_duration_mins', 'count'),
        avg_duration=('travel_duration_mins', 'mean'),
        dominant_purpose=('purpose', lambda x: x.mode()[0] if not x.empty else 'Unknown')
    ).reset_index()
    # 过滤偶发流量 (少于20次路线降噪)
    od_matrix = od_matrix[od_matrix['total_trips'] > 20].copy()

    def calc_distance_and_ci(row):
        start = coords_dict.get(row['travelStartLocationId'])
        end = coords_dict.get(row['travelEndLocationId'])
        if start and end:
            dist = np.sqrt((end['X'] - start['X'])**2 + (end['Y'] - start['Y'])**2) + 1e-5
            ci = row['avg_duration'] / dist
            return pd.Series([start['X'], start['Y'], end['X'], end['Y'], dist, ci])
        return pd.Series([np.nan, np.nan, np.nan, np.nan, np.nan, np.nan])

    print("  计算每条路线的拥堵指数...")
    od_matrix[['start_X', 'start_Y', 'end_X', 'end_Y', 'distance', 'congestion_index']] = \
        od_matrix.apply(calc_distance_and_ci, axis=1)
    od_matrix = od_matrix.dropna()

    # ── 3. 绘图 ────────────────────────────────────────────────────
    # 整合 step3: 极度过滤Top 5%，裁断色板，FancyArrowPatch矢量箭头
    threshold = od_matrix['congestion_index'].quantile(0.95)
    od_bottlenecks = od_matrix[od_matrix['congestion_index'] >= threshold].copy()
    od_bottlenecks = od_bottlenecks.sort_values(by='congestion_index', ascending=True)

    fig, ax = plt.subplots(figsize=(18, 14), dpi=300)
    add_basemap(ax, alpha=0.4)  # 底图透明度保持，让出视觉焦点

    # 截断色板：提取Reds色板40%-100%部分，砍掉太浅的粉色/白色
    colors = plt.cm.Reds(np.linspace(0.4, 1.0, 256))
    custom_reds = mcolors.LinearSegmentedColormap.from_list('TruncatedReds', colors)

    vmax_val = od_bottlenecks['congestion_index'].quantile(0.90)
    vmin_val = od_bottlenecks['congestion_index'].min()
    norm = mcolors.Normalize(vmin=vmin_val, vmax=vmax_val)

    print("  绘制高对比度箭头...")
    for _, row in od_bottlenecks.iterrows():
        # 动态alpha：最低0.65，最高0.95，按CI线性映射
        alpha_val = 0.65 + 0.35 * ((row['congestion_index'] - vmin_val) / (vmax_val - vmin_val + 1e-5))
        alpha_val = min(max(alpha_val, 0.65), 0.95)

        # 对数线宽：避免大流量路线完全压倒小流量路线
        linewidth = np.log1p(row['total_trips']) * 0.9
        color = custom_reds(norm(row['congestion_index']))

        # FancyArrowPatch矢量箭头：彩色粗线+箭头头部
        arrow = patches.FancyArrowPatch(
            (row['start_X'], row['start_Y']),
            (row['end_X'], row['end_Y']),
            arrowstyle='-|>',
            mutation_scale=22,
            color=color,
            linewidth=linewidth,
            alpha=alpha_val,
            zorder=4
        )
        ax.add_patch(arrow)

        # 起点(郊区居住点)：低调灰蓝小点
        ax.scatter(row['start_X'], row['start_Y'], color='#34495e', s=20, alpha=0.8, zorder=5)
        # 终点(拥堵汇聚区)：带白边深红大点高亮
        ax.scatter(row['end_X'], row['end_Y'], color='#8b0000', s=45,
                   edgecolor='white', linewidth=0.8, alpha=1.0, zorder=6)

    # 业务逻辑标注框
    bbox_props = dict(boxstyle="round,pad=0.6", fc="#ffffff", ec="#8b0000", lw=1.5, alpha=0.9)
    ax.text(-2500, 3200,
            "Major Bottleneck:\nSuburban Residential -> Commercial Center\n(High Traffic & Low Speed)",
            fontsize=13, fontweight='bold', color='#8b0000', bbox=bbox_props, zorder=10)

    plt.title("Engagement City Morning Peak (7:00-9:00) Severe Bottlenecks\n"
              "Arrows show Commute Direction | Highlighted nodes are congestion sinks",
              fontsize=20, fontweight='bold', pad=20)
    set_map_bounds(ax)
    plt.axis('off')
    plt.tight_layout()

    save_chart('Q2_True_Bottleneck_Morning_Final_V2.png')
    print("早高峰瓶颈图完成！")


if __name__ == '__main__':
    generate()
