#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Q4 图表 04 — "蜜月月"与人口骤降
=================================
分析问题：March 2022发生了什么？为何是451天中最特殊的一个月？
左图：3月每日Recreation支出，3月5日达峰值¥53,706(全时段最高单日)
右图：月度活跃用户从1,011骤降至880(-131人/-13%)，8个场馆同时关闭
两图并列展示"蜜月消费狂欢"与"人口永久移除"的时间耦合。
"""

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from chart_utils import COLORS, OUT_DIR, annotation_box, save_chart, connect_db


def generate():
    db = connect_db()

    # 3月每日Recreation支出
    df_rec_d = pd.read_sql_query("""
        SELECT substr(timestamp,1,10) day, SUM(ABS(amount)) spend FROM FinancialJournal
        WHERE category='Recreation' AND substr(timestamp,1,7)='2022-03' GROUP BY day ORDER BY day
    """, db)
    # 月度去重用户数
    df_al_users = pd.read_sql_query("""
        SELECT substr(timestamp,1,7) month, COUNT(DISTINCT participantId) users FROM ActivityLogs GROUP BY month ORDER BY month
    """, db)

    fig, axes = plt.subplots(1, 2, figsize=(18, 6.5))

    # 左图: 3月每日Recreation支出
    ax = axes[0]
    bars = ax.bar(range(len(df_rec_d)), df_rec_d['spend'] / 1000,
                  color=COLORS['red'], alpha=0.65, edgecolor='white', linewidth=0.3)
    peak_idx = df_rec_d['spend'].idxmax()
    ma14 = df_rec_d['spend'].rolling(14).mean()
    ax.plot(range(len(df_rec_d)), ma14 / 1000, color=COLORS['dark'], lw=2.5,
            linestyle='-', alpha=0.7, label='14-day MA')
    ax.annotate(f'Mar 5 (Sat)\n= {df_rec_d.loc[peak_idx,"spend"]:,.0f}\nHIGHEST in 451 days',
                xy=(peak_idx, df_rec_d.loc[peak_idx, 'spend'] / 1000),
                fontsize=10, fontweight='bold', color='darkred', ha='center',
                bbox=annotation_box(COLORS['red']))
    ax.set_title('March 2022: Daily Recreation Spending (x1000 ¥)',
                 fontweight='bold', fontsize=13, color=COLORS['dark'])
    ax.set_xticks([0, 6, 13, 20, 27])
    ax.set_xticklabels(['Mar 1', 'Mar 7', 'Mar 14', 'Mar 21', 'Mar 28'])
    ax.set_ylabel('Spending (x1000 ¥)')
    ax.legend(fontsize=9)

    # 右图: 月度活跃用户
    ax = axes[1]
    users_vals = df_al_users['users'].tolist()
    users_months = df_al_users['month'].tolist()
    bar_colors = [COLORS['red'] if v == 1011 else COLORS['blue'] for v in users_vals]
    ax.bar(range(len(users_vals)), users_vals, color=bar_colors, edgecolor='white',
           alpha=0.8, linewidth=0.3)
    ax.set_ylim(800, 1060)
    ax.axhline(880, color='gray', linestyle=':', alpha=0.4, lw=1.5)
    ax.annotate('1,011 -> 880\n-131 people (-13%)\n8 Venues closed\nMar 4-5, 2022',
                xy=(0, 1011), fontsize=11, fontweight='bold', color=COLORS['red'],
                ha='center', bbox=annotation_box(COLORS['red']))
    ax.set_title('Monthly Active Participants', fontweight='bold', fontsize=13, color=COLORS['dark'])
    ax.set_xticks(range(0, len(users_vals), 2))
    ax.set_xticklabels([users_months[i] for i in range(0, len(users_vals), 2)],
                       rotation=45, fontsize=7)

    fig.suptitle('Q4: March 2022 — The "Honeymoon Month"\n'
                 'Left: Spending frenzy peaks at highest single day in 451 days | '
                 'Right: 131 people permanently removed simultaneously',
                 fontsize=15, fontweight='bold', y=1.02, color=COLORS['dark'])
    plt.tight_layout()
    save_chart('Q4_04_Honeymoon_and_Population.png')

    db.close()
    print('Q4_04 done: 蜜月+人口')


if __name__ == '__main__':
    generate()
