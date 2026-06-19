#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Q3-03: 典型一天 — P21 vs P528 同一周三24小时活动堆叠面积图对比

分析问题：在同一个周三(Mar 16)，两位人口统计学相同的参与者，其24小时
活动节奏有何差异？用堆叠面积图展示每小时活动类型的百分比构成，
直观对比社交蝴蝶vs工作狂的日常节律差异。
"""
import sqlite3, pandas as pd, numpy as np, os, warnings
warnings.filterwarnings('ignore')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from chart_utils import COLORS, save_chart, connect_db

P21, P528 = 21, 528


def generate():
    """生成P21 vs P528同一天24h活动堆叠面积图"""
    db = connect_db()
    C = COLORS  # 本地简写

    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    for ax, pid, label, pcolor in [(axes[0], P21, 'P21 Social Butterfly', C['green']),
                                    (axes[1], P528, 'P528 Workaholic', C['red'])]:
        df_day = pd.read_sql_query(f"""
            SELECT CAST(substr(timestamp,12,2) AS INT) hour, currentMode, COUNT(*) n
            FROM ActivityLogs WHERE participantId={pid} AND substr(timestamp,1,10)='2022-03-16'
            GROUP BY hour, currentMode ORDER BY hour
        """, db)
        pivot = df_day.pivot_table(index='hour', columns='currentMode', values='n', fill_value=0)
        all_modes = ['AtHome', 'AtWork', 'Transport', 'AtRecreation', 'AtRestaurant']
        for m in all_modes:
            if m not in pivot.columns:
                pivot[m] = 0
        pivot = pivot[all_modes]
        pivot_pct = pivot.div(pivot.sum(axis=1), axis=0).fillna(0) * 100
        colors_stack = [C['home'], C['work'], C['transport'], C['recreation'], C['restaurant_mode']]
        ax.stackplot(range(24),
                     *[pivot_pct[m].reindex(range(24), fill_value=0).values for m in all_modes],
                     labels=['Home', 'Work', 'Transport', 'Recreation', 'Restaurant'],
                     colors=colors_stack, alpha=0.88)
        ax.set_title(f'{label}  |  Mar 16 (Wed)', fontweight='bold', fontsize=13, color=pcolor)
        ax.set_xlabel('Hour')
        ax.set_xticks([0, 4, 8, 12, 16, 20])
        ax.set_ylabel('% Time')
        ax.set_ylim(0, 100)
        ax.legend(loc='upper right', fontsize=8, frameon=True, facecolor='white')
        ax.grid(True, alpha=0.15, linestyle='--')

    fig.suptitle('Q3: One Day, Two Lives — 24h Activity Composition\n'
                 'Same Wednesday, same city, same demographic group — completely different daily rhythms',
                 fontsize=15, fontweight='bold', y=1.02, color=C['dark'])
    plt.tight_layout()
    save_chart('Q3_03_Daily_Rhythm_Comparison.png')

    db.close()
    print('Q3-03 典型一天完成: 1 chart')


if __name__ == '__main__':
    generate()
