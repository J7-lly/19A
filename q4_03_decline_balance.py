#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Q4 图表 03 — 双轴图：Pub签到衰退 + 余额被动储蓄
==================================================
分析问题：城市社交活动衰退的幅度有多大？居民财务行为如何响应？
双轴图同时展示：(1) Pub月度签到-66%结构性衰退 (2) 平均余额×13.8被动储蓄
结论：工资不变但消费崩溃→余额暴涨——"被动储蓄"效应(Passive Saving)。
"""

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from chart_utils import COLORS, OUT_DIR, annotation_box, save_chart, connect_db


def generate():
    db = connect_db()

    # Pub月度签到
    df_pub_m = pd.read_sql_query("""
        SELECT substr(timestamp,1,7) month, COUNT(*) pub FROM CheckinJournal WHERE venueType='Pub' GROUP BY month ORDER BY month
    """, db)
    # Recreation月度支出
    df_rec_m = pd.read_sql_query("""
        SELECT substr(timestamp,1,7) month, SUM(ABS(amount)) rec FROM FinancialJournal WHERE category='Recreation' GROUP BY month ORDER BY month
    """, db)
    # TravelJournal平均余额
    df_bal_m = pd.read_sql_query("""
        SELECT substr(travelStartTime,1,7) month, AVG(endingBalance) bal FROM TravelJournal GROUP BY month ORDER BY month
    """, db)

    fig, ax1 = plt.subplots(figsize=(17, 7))
    x = range(len(df_pub_m))

    ax1.bar(x, df_pub_m['pub'] / 1000, color=COLORS['purple'], alpha=0.55,
            label='Pub Visits (x1000)', edgecolor='white', linewidth=0.3)

    rec_vals = [float(df_rec_m[df_rec_m['month'] == m]['rec'].values[0])
                if len(df_rec_m[df_rec_m['month'] == m]) > 0 else 0
                for m in df_pub_m['month']]
    ax1.plot(x, [v / 1e6 for v in rec_vals], '-o', color=COLORS['red'], lw=2.8, markersize=8,
             label='Recreation Spend (M¥)', markeredgecolor='white')
    ax1.set_ylabel('Pub Visits (K) / Recreation Spend (M¥)', fontsize=11)
    ax1.set_xticks(x)
    ax1.set_xticklabels(df_pub_m['month'], rotation=45, fontsize=7)

    ax2 = ax1.twinx()
    bal_vals = [float(df_bal_m[df_bal_m['month'] == m]['bal'].values[0])
                if len(df_bal_m[df_bal_m['month'] == m]) > 0 else 0
                for m in df_pub_m['month']]
    ax2.plot(x, [v / 1000 for v in bal_vals], '-s', color=COLORS['blue'], lw=2.8, markersize=8,
             label='Avg Balance (K¥)', markeredgecolor='white')
    ax2.set_ylabel('Average Balance (K¥)', color=COLORS['blue'], fontsize=11)
    ax2.tick_params(axis='y', labelcolor=COLORS['blue'])

    decline_pct = (1 - df_pub_m['pub'].iloc[-1] / df_pub_m['pub'].iloc[0]) * 100
    bal_gain = bal_vals[-1] / bal_vals[0] if bal_vals[0] > 0 else 1
    ax1.set_title(f'Q4: Pub Visits -{decline_pct:.0f}% | Balance x{bal_gain:.1f} | 15-Month Structural Decline\n'
                  '"Passive Saving" — wages unchanged, spending collapsed -> balance skyrocketed',
                  fontweight='bold', fontsize=15, color=COLORS['dark'], pad=15)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper right', fontsize=10,
               frameon=True, facecolor='white')
    ax1.grid(True, alpha=0.15, linestyle='--')
    plt.tight_layout()
    save_chart('Q4_03_Decline_and_Balance.png')

    db.close()
    print('Q4_03 done: 衰退+余额双轴图')


if __name__ == '__main__':
    generate()
