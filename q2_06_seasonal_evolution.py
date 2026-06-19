#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Q2-06: 15个月宏观出行趋势演化图
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
分析问题：城市出行的宏观趋势在15个月内如何演变？不同出行类型的韧
        性有何差异？这张图将月度出行量按三类核心目的(通勤、社交、
        用餐)分解为三条时序曲线——揭示通勤出行的刚性(灰色粗线始终
        稳定)与社交娱乐出行的脆弱性(红色线在3-4月断崖下跌)，指向
        城市经济衰退的预警信号。

整合原始 step8(月度聚合+趋势线+关键事件高亮)。
技术要点：按年-月时间序列透视三类目的出行量，自定义颜色/线型/线宽
         区分三类、axvspan高亮3-5月断崖区间、高阶业务标题直接讲述
         数据故事。
输出：Q2_Macro_Evolution_15Months.png
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
import pandas as pd
import warnings

warnings.filterwarnings('ignore')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from chart_utils import save_chart, connect_db



def generate():
    print("=== Q2-06: 15个月宏观出行趋势 ===")

    # ── 1. 数据提取：按月+目的聚合 ───────────────────────────────
    conn = connect_db()
    query = """
        SELECT
            substr(travelStartTime, 1, 7) AS year_month,
            CASE
                WHEN purpose = 'Work/Home Commute' THEN 'Work/Home Commute'
                WHEN purpose = 'Recreation (Social Gathering)' THEN 'Recreation (Social Gathering)'
                WHEN purpose = 'Eating' THEN 'Eating'
                ELSE 'Other'
            END AS purpose_category,
            COUNT(*) AS trip_count
        FROM TravelJournal
        WHERE purpose IS NOT NULL
        GROUP BY year_month, purpose_category
        ORDER BY year_month
    """
    print("  提取月度出行数据...")
    df_monthly = pd.read_sql_query(query, conn)
    conn.close()

    # 透视：行=月份，列=目的类别
    pivot_trend = df_monthly.pivot(
        index='year_month', columns='purpose_category', values='trip_count'
    ).fillna(0)

    # 确保包含所需的三列
    for col in ['Work/Home Commute', 'Recreation (Social Gathering)', 'Eating']:
        if col not in pivot_trend.columns:
            pivot_trend[col] = 0

    # 只保留核心三列
    pivot_trend = pivot_trend[['Work/Home Commute', 'Recreation (Social Gathering)', 'Eating']]

    # 将索引转为datetime便于matplotlib处理
    pivot_trend.index = pd.to_datetime(pivot_trend.index + '-01')

    print(f"    数据覆盖 {len(pivot_trend)} 个月 ({pivot_trend.index[0].strftime('%Y-%m')} ~ {pivot_trend.index[-1].strftime('%Y-%m')})")

    # ── 2. 绘图 ────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(14, 6), dpi=200)

    # 定义颜色和线型 — 同学风格：通勤刚性用深灰粗线，社交用红旗帜线，用餐用橙色虚线
    styles = {
        'Work/Home Commute': {
            'color': '#2c3e50', 'linestyle': '-', 'linewidth': 3,
            'label': 'Work/Home Commute (Rigid)'
        },
        'Recreation (Social Gathering)': {
            'color': '#e74c3c', 'linestyle': '-', 'linewidth': 3,
            'label': 'Recreation / Social Gathering (Elastic)'
        },
        'Eating': {
            'color': '#f39c12', 'linestyle': '--', 'linewidth': 2,
            'label': 'Eating'
        },
    }

    for col in pivot_trend.columns:
        style = styles[col]
        ax.plot(pivot_trend.index, pivot_trend[col],
                label=style.get('label', col),
                color=style['color'],
                linestyle=style['linestyle'],
                linewidth=style['linewidth'])

    # 高亮3月-4月的断崖下跌区间 — 揭示社交消费崩塌
    ax.axvspan(pd.to_datetime('2022-03-01'), pd.to_datetime('2022-05-01'),
               color='#e74c3c', alpha=0.15, label='Sudden Crash in Recreation')

    # 高阶标题直接讲述数据故事
    plt.title("15-Month Macro Evolution: Warning Signs of Urban Contraction\n"
              "(Rigid Commute vs. The Collapse of Discretionary 'Recreation' Spending)",
              fontsize=16, fontweight='bold', pad=15)
    plt.xlabel("Timeline (Months)", fontsize=12)
    plt.ylabel("Total Trip Volume", fontsize=12)

    # 格式化x轴日期
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
    plt.xticks(rotation=45, ha='right')

    ax.legend(fontsize=10, loc='upper right', frameon=True)
    ax.grid(True, linestyle='--', alpha=0.3)

    plt.tight_layout()

    save_chart('Q2_Macro_Evolution_15Months.png')
    print("15月宏观趋势图完成！")


if __name__ == '__main__':
    generate()
