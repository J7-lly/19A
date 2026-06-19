#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Q2-04: 周末夜间拥堵拓扑漂移图
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
分析问题：周末夜间(18:00-22:00)的交通拥堵模式与工作日有何不同？
        这张图揭示了一个关键的"拓扑漂移"——拥堵从工作日集中在商业
        中心R1的模式，碎片化为分散在酒吧/餐厅周边的多个"娱乐黑洞"。
        线条更细、节点更多、方向更分散，体现周末夜经济的去中心化。

整合原始 step7(周末夜间CI计算+绘图)。
技术要点：截断Purples色板(砍掉0-60%浅紫)、更高基础alpha(0.75)、
         缩小线宽系数(0.45)以展示散落感、mutation_scale降至15让箭头
         更精致、Top 15%数据(而非5%)以展示更多路径。
输出：Q2_Direction1_Weekend_Shift_V2.png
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
    print("=== Q2-04: 周末夜间拥堵拓扑漂移 ===")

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

    # ── 2. 计算周末夜间拥堵指数 ──────────────────────────────────
    # 周六(6) + 周日(0), 18:00-22:00
    query_trips = """
        SELECT travelStartLocationId, travelEndLocationId,
               (julianday(travelEndTime) - julianday(travelStartTime)) * 24 * 60 AS travel_duration_mins
        FROM TravelJournal
        WHERE travelStartLocationId IS NOT NULL AND travelEndLocationId IS NOT NULL
          AND strftime('%w', travelStartTime) IN ('0', '6')
          AND strftime('%H', travelStartTime) IN ('18', '19', '20', '21', '22')
    """
    print("  读取周末夜间(18:00-22:00)轨迹数据...")
    trips_df = pd.read_sql_query(query_trips, conn)
    conn.close()

    # 周末数据稀疏，降低过滤阈值至10次
    od_matrix = trips_df.groupby(['travelStartLocationId', 'travelEndLocationId']).agg(
        total_trips=('travel_duration_mins', 'count'),
        avg_duration=('travel_duration_mins', 'mean')
    ).reset_index()
    od_matrix = od_matrix[od_matrix['total_trips'] > 10].copy()

    def calc_ci(row):
        start = coords_dict.get(row['travelStartLocationId'])
        end = coords_dict.get(row['travelEndLocationId'])
        if start and end:
            dist = np.sqrt((end['X'] - start['X'])**2 + (end['Y'] - start['Y'])**2) + 1e-5
            return pd.Series([start['X'], start['Y'], end['X'], end['Y'], row['avg_duration'] / dist])
        return pd.Series([np.nan, np.nan, np.nan, np.nan, np.nan])

    print("  计算周末夜间拥堵指数...")
    od_matrix[['start_X', 'start_Y', 'end_X', 'end_Y', 'congestion_index']] = \
        od_matrix.apply(calc_ci, axis=1)
    od_matrix = od_matrix.dropna().sort_values(by='congestion_index', ascending=True)

    # ── 3. 绘图 ────────────────────────────────────────────────────
    # 数据量增加至Top 15%，展示散落感
    threshold = od_matrix['congestion_index'].quantile(0.85)
    od_bottlenecks = od_matrix[od_matrix['congestion_index'] >= threshold]

    fig, ax = plt.subplots(figsize=(18, 14), dpi=300)
    add_basemap(ax, alpha=0.35)

    # 截断色板：只用深紫色(砍掉0-60%的浅紫段)，拒绝发白
    colors = plt.cm.Purples(np.linspace(0.6, 1.0, 256))
    custom_purples = mcolors.LinearSegmentedColormap.from_list('TruncatedPurples', colors)

    vmax_val = od_bottlenecks['congestion_index'].quantile(0.95)
    vmin_val = od_bottlenecks['congestion_index'].min()
    norm = mcolors.Normalize(vmin=vmin_val, vmax=vmax_val)

    print("  绘制周末夜间拥堵漂移...")
    for _, row in od_bottlenecks.iterrows():
        # 更高基础alpha(0.75)以应对深色色板
        alpha_val = 0.75 + 0.25 * ((row['congestion_index'] - vmin_val) / (vmax_val - vmin_val + 1e-5))
        alpha_val = min(max(alpha_val, 0.75), 0.95)

        # 大幅缩减线条粗细，体现碎片化
        linewidth = np.log1p(row['total_trips']) * 0.45

        arrow = patches.FancyArrowPatch(
            (row['start_X'], row['start_Y']),
            (row['end_X'], row['end_Y']),
            arrowstyle='-|>',
            mutation_scale=15,  # 更小的箭头头部，精致感
            color=custom_purples(norm(row['congestion_index'])),
            linewidth=linewidth,
            alpha=alpha_val,
            zorder=4
        )
        ax.add_patch(arrow)

        # 更小的节点
        ax.scatter(row['start_X'], row['start_Y'], color='#2c3e50', s=10, alpha=0.5, zorder=5)
        ax.scatter(row['end_X'], row['end_Y'], color='#4b0082', s=25, edgecolor='white', alpha=0.9, zorder=6)

    # 拓扑漂移标注
    bbox_props = dict(boxstyle="round,pad=0.6", fc="#ffffff", ec="#4b0082", lw=1.5, alpha=0.9)
    ax.text(1000, -1000,
            "Topology Shift:\n"
            "Scattered Congestion around Pubs/Restaurants\n"
            "(Decentralized from Commercial R1)",
            fontsize=13, fontweight='bold', color='#4b0082', bbox=bbox_props, zorder=10)

    plt.title("Engagement City Weekend Night (18:00-22:00) Congestion Shift\n"
              "Traffic Topology fragments into decentralized 'Entertainment Blackholes'",
              fontsize=20, fontweight='bold', pad=20)
    set_map_bounds(ax)
    plt.axis('off')
    plt.tight_layout()

    save_chart('Q2_Direction1_Weekend_Shift_V2.png')
    print("周末拓扑漂移图完成！")


if __name__ == '__main__':
    generate()
