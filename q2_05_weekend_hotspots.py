#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Q2-05: 周末夜间社交热点投影图
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
分析问题：周末夜间的社交/用餐活动在空间上如何分布？哪些地点是真正
        的"夜生活磁铁"？这张图以气泡散点图的形式，将TravelJournal
        中周末夜间(18:00-22:00)Recreation+Eating出行的目的地聚合，
        气泡大小正比于到访次数，投影在底图上——揭示周末夜经济的地理
        热点。

整合原始 step9(数据库终点聚合+底图气泡)。
技术要点：TravelJournal终点聚合(避开了step1的坐标CSV依赖)、
         气泡大小∝visit_count、Reds色板映射访问量、白色描边提高
         辨识度、底图半透明叠加。
输出：Q2_Direction1_Weekend_Hotspots_Fixed.png
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
import pandas as pd
import re
import warnings

warnings.filterwarnings('ignore')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from chart_utils import (
    save_chart, connect_db, add_basemap, set_map_bounds
)



def generate():
    print("=== Q2-05: 周末夜间社交热点散点图 ===")

    # ── 1. 从TravelJournal提取周末夜间终点聚合 ────────────────────
    conn = connect_db()

    # 直接用TravelJournal统计周末夜间去往娱乐/就餐场所的终点数量
    query = """
        SELECT
            travelEndLocationId AS locationId,
            COUNT(*) AS visit_count
        FROM TravelJournal
        WHERE strftime('%w', travelStartTime) IN ('0', '6')
          AND strftime('%H', travelStartTime) IN ('18', '19', '20', '21', '22')
          AND purpose IN ('Recreation (Social Gathering)', 'Eating')
        GROUP BY travelEndLocationId
    """
    print("  聚合周末夜间社交/用餐终点...")
    hotspot_df = pd.read_sql_query(query, conn)

    # ── 2. 提取坐标 ──────────────────────────────────────────────
    # 从Buildings和Apartments提取坐标，与TravelJournal终点匹配
    query_coords = """
        SELECT buildingId AS locationId, location
        FROM Buildings
        UNION
        SELECT apartmentId AS locationId, location
        FROM Apartments
    """
    coords_df = pd.read_sql_query(query_coords, conn)
    conn.close()

    def extract_wkt_centroid(wkt_str):
        """从WKT提取多边形/点的中心坐标"""
        nums = re.findall(r'[-]?\d+\.?\d*', str(wkt_str))
        if len(nums) < 2:
            return None, None
        if len(nums) >= 4:  # 多边形 → 取平均质心
            xs, ys = [], []
            for i in range(0, len(nums) - 1, 2):
                xs.append(float(nums[i]))
                ys.append(float(nums[i + 1]))
            return sum(xs) / len(xs), sum(ys) / len(ys)
        else:  # 点
            return float(nums[0]), float(nums[1])

    coords_df[['X', 'Y']] = coords_df.apply(
        lambda row: pd.Series(extract_wkt_centroid(row['location'])), axis=1
    )
    coords_df = coords_df.dropna(subset=['X', 'Y'])
    coords_df = coords_df.drop_duplicates(subset=['locationId'])

    # 强转字符串进行安全合并(避免类型不匹配)
    hotspot_df['locationId'] = hotspot_df['locationId'].astype(str)
    coords_df['locationId'] = coords_df['locationId'].astype(str)
    merged_df = pd.merge(hotspot_df, coords_df, on='locationId')

    print(f"  成功匹配到 {len(merged_df)} 个热点区域")

    # ── 3. 绘图 ────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(16, 12), dpi=300)
    add_basemap(ax, alpha=0.3)

    # 气泡大小映射访问人数(系数0.1调整视觉比例)
    # 颜色映射访问量，白色描边提高辨识度
    scatter = ax.scatter(
        merged_df['X'], merged_df['Y'],
        s=merged_df['visit_count'] * 0.1,
        c=merged_df['visit_count'],
        cmap='Reds',
        alpha=0.85,
        edgecolors='white',
        linewidth=0.5,
        zorder=5
    )

    cbar = plt.colorbar(scatter, ax=ax, shrink=0.7, pad=0.02)
    cbar.set_label('Total Weekend Night Visits', fontsize=11)

    plt.title("Weekend Nightlife Hotspots: Where do people go?",
              fontsize=18, fontweight='bold', pad=15)
    set_map_bounds(ax)
    plt.axis('off')
    plt.tight_layout()

    save_chart('Q2_Direction1_Weekend_Hotspots_Fixed.png')
    print("周末热点散点图完成！")


if __name__ == '__main__':
    generate()
