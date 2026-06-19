#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Q2-02: 晚高峰拥堵瓶颈矢量拓扑图
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
分析问题：晚高峰(16:00-18:00)的拥堵模式是否与早高峰对称(出城)？
        这张图揭示了一个反直觉发现——晚高峰车流仍然向心涌入商业/
        娱乐区，而非向外辐射。拥堵并非由"下班回家"驱动，而是由夜
        经济社交活动驱动——这就是Q2的核心洞见之一。

整合原始 step4(晚高峰CI计算)+step5(底图重绘)。
技术要点：与早高峰相同的裁断色板/动态alpha/对数线宽/FancyArrowPatch
         技术栈，但起点(中心区)与终点(边缘区)的角色在标注中区分。
输出：Q2_True_Bottleneck_Evening_Corrected.png
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
import pandas as pd
import numpy as np
import re
import warnings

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
    print("=== Q2-02: 晚高峰拥堵瓶颈矢量拓扑 ===")

    # ── 1. 提取建筑坐标 ──────────────────────────────────────────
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

    # ── 2. 计算晚高峰拥堵指数 ─────────────────────────────────────
    query_trips = """
        SELECT
            travelStartLocationId,
            travelEndLocationId,
            (julianday(travelEndTime) - julianday(travelStartTime)) * 24 * 60 AS travel_duration_mins
        FROM TravelJournal
        WHERE travelStartLocationId IS NOT NULL
          AND travelEndLocationId IS NOT NULL
          AND strftime('%H', travelStartTime) IN ('16', '17', '18')
    """
    print("  读取晚高峰(16:00-18:00)轨迹数据...")
    trips_df = pd.read_sql_query(query_trips, conn)
    conn.close()

    print("  聚合OD矩阵...")
    od_matrix = trips_df.groupby(['travelStartLocationId', 'travelEndLocationId']).agg(
        total_trips=('travel_duration_mins', 'count'),
        avg_duration=('travel_duration_mins', 'mean')
    ).reset_index()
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
    threshold = od_matrix['congestion_index'].quantile(0.95)
    od_bottlenecks = od_matrix[od_matrix['congestion_index'] >= threshold].copy()
    od_bottlenecks = od_bottlenecks.sort_values(by='congestion_index', ascending=True)

    fig, ax = plt.subplots(figsize=(18, 14), dpi=300)
    add_basemap(ax, alpha=0.35)

    # 截断色板：砍掉浅色段
    colors = plt.cm.Reds(np.linspace(0.4, 1.0, 256))
    custom_reds = mcolors.LinearSegmentedColormap.from_list('TruncatedReds', colors)

    vmax_val = od_bottlenecks['congestion_index'].quantile(0.90)
    vmin_val = od_bottlenecks['congestion_index'].min()
    norm = mcolors.Normalize(vmin=vmin_val, vmax=vmax_val)

    print("  绘制晚高峰流向网络...")
    for _, row in od_bottlenecks.iterrows():
        # 动态alpha：最低0.65，最高0.95
        alpha_val = 0.65 + 0.35 * ((row['congestion_index'] - vmin_val) / (vmax_val - vmin_val + 1e-5))
        alpha_val = min(max(alpha_val, 0.65), 0.95)

        linewidth = np.log1p(row['total_trips']) * 0.9
        color = custom_reds(norm(row['congestion_index']))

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

        # 注意晚高峰：起点在中心区，终点在边缘区
        ax.scatter(row['start_X'], row['start_Y'], color='#34495e', s=20, alpha=0.8, zorder=5)
        ax.scatter(row['end_X'], row['end_Y'], color='#8b0000', s=45,
                   edgecolor='white', linewidth=0.8, alpha=1.0, zorder=6)

    # 晚高峰专属业务标注 — 揭示反直觉发现
    bbox_props = dict(boxstyle="round,pad=0.6", fc="#ffffff", ec="#8b0000", lw=1.5, alpha=0.9)
    ax.text(-3500, 3200,
            "Counter-Intuitive Bottleneck:\n"
            "Suburbs -> Commercial/Recreation Center\n"
            "(Driven by Night Economy & Social Gatherings)",
            fontsize=13, fontweight='bold', color='#8b0000', bbox=bbox_props, zorder=10)

    plt.title("Engagement City Evening Peak (16:00-18:00) Severe Bottlenecks\n"
              "Counter-Tide: Sustained Inbound Flow to Nightlife Centers",
              fontsize=20, fontweight='bold', pad=20)
    set_map_bounds(ax)
    plt.axis('off')
    plt.tight_layout()

    save_chart('Q2_True_Bottleneck_Evening_Corrected.png')
    print("晚高峰瓶颈图完成！")


if __name__ == '__main__':
    generate()
