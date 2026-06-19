#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Q2-03: 24小时出行目的堆叠分解图
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
分析问题：不同出行目的在一天24小时中如何分布？早晚高峰分别由什么
        目的驱动？这张图用按小时堆叠的出行目的分解来回答——揭示早
        高峰受通勤主导，而晚高峰存在显著的社交/用餐出行叠加，从而
        为晚高峰"反向拥堵"提供行为层面的交叉验证。

整合原始 step6(数据库直接提取+堆叠柱状图)。
技术要点：IFNULL处理缺失purpose、Top 5单独展示其余合并为Rare/Other、
         tab10高对比度色板、早晚高峰阴影标注(灰色/红色半透明)。
输出：Q2_Proof_Purpose_Shift_Fixed.png
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
import pandas as pd
import warnings

warnings.filterwarnings('ignore')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from chart_utils import save_chart, connect_db



def generate():
    print("=== Q2-03: 24小时出行目的分解 ===")

    # ── 1. 数据提取 ──────────────────────────────────────────────
    conn = connect_db()
    query = """
        SELECT
            strftime('%H', travelStartTime) AS hour_of_day,
            IFNULL(purpose, 'Unknown/Missing') AS purpose,
            COUNT(*) AS trip_count
        FROM TravelJournal
        GROUP BY hour_of_day, purpose
    """
    print("  从TravelJournal提取全量出行目的数据...")
    purpose_df = pd.read_sql_query(query, conn)
    conn.close()

    # 打印真实数据分布
    print("\n  【真实数据分布 — 按总流量排序的Purpose】")
    total_counts = purpose_df.groupby('purpose')['trip_count'].sum().sort_values(ascending=False)
    print(total_counts)

    # ── 2. 数据透视与分类 ────────────────────────────────────────
    pivot_df = purpose_df.pivot(index='hour_of_day', columns='purpose',
                                values='trip_count').fillna(0)

    # 取出Top 5出行目的单独展示，其余合并为Rare/Other
    top_purposes = total_counts.head(5).index.tolist()
    pivot_df['Rare/Other'] = pivot_df[
        [col for col in pivot_df.columns if col not in top_purposes]
    ].sum(axis=1)
    plot_df = pivot_df[top_purposes + (['Rare/Other'] if 'Rare/Other' not in top_purposes else [])]

    # ── 3. 绘图 ────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(14, 7), dpi=200)

    # tab10高对比度色板
    cmap = plt.cm.get_cmap('tab10')
    plot_df.plot(kind='bar', stacked=True, ax=ax, colormap=cmap, width=0.85, alpha=0.9)

    # 美化
    plt.title("True Trip Purpose Distribution over 24 Hours\n"
              "(Cross-Validation for Traffic Tides)",
              fontsize=16, fontweight='bold', pad=15)
    plt.xlabel("Hour of Day", fontsize=12)
    plt.ylabel("Total Trip Count", fontsize=12)
    plt.xticks(rotation=0)

    # 图例放到图表外部避免遮挡
    plt.legend(title="Actual Trip Purpose", fontsize=10, title_fontsize=11,
               bbox_to_anchor=(1.02, 1), loc='upper left')
    plt.grid(axis='y', linestyle='--', alpha=0.4)

    # 早晚高峰阴影标注
    plt.axvspan(6.5, 8.5, color='gray', alpha=0.15, label='Morning Peak')
    plt.axvspan(15.5, 19.5, color='red', alpha=0.1, label='Evening Peak')

    plt.tight_layout()

    save_chart('Q2_Proof_Purpose_Shift_Fixed.png')
    print("\n24小时出行目的图完成！")


if __name__ == '__main__':
    generate()
