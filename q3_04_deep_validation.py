#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Q3-04: 四维深度验证 — P21 vs P528 多维度长期行为对比

分析问题：P21和P528的行为差异是短期波动还是长期模式？
从四个独立维度进行深度验证：
  (1) 月度总支出趋势 — 消费能力与习惯
  (2) 月度社交互动次数 — 社交活跃度
  (3) 签到场所类型分布 — 活动空间广度
  (4) 出行目的分布(%) — 移动动机差异
四维交叉验证，四个独立数据源是否指向同一结论。
"""
import sqlite3, pandas as pd, numpy as np, os, warnings
warnings.filterwarnings('ignore')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from chart_utils import COLORS, save_chart, connect_db

P21, P528 = 21, 528


def generate():
    """生成四维深度验证2x2面板图"""
    db = connect_db()
    C = COLORS  # 本地简写

    fig, axes = plt.subplots(2, 2, figsize=(18, 11))

    # Panel 1: 月度财务
    ax = axes[0, 0]
    for pid, color, label in [(P21, C['green'], 'P21'), (P528, C['red'], 'P528')]:
        df = pd.read_sql_query(f"""
            SELECT substr(timestamp,1,7) month, SUM(ABS(amount)) total
            FROM FinancialJournal WHERE participantId={pid}
            GROUP BY month ORDER BY month
        """, db)
        monthly = df.groupby('month')['total'].sum()
        ax.plot(range(len(monthly)), monthly.values / 1000, '-o', color=color, lw=2.5, markersize=7,
                label=label, markeredgecolor='white')
    ax.set_title('Monthly Total Spending (×1000 ¥)', fontweight='bold', fontsize=12, color=C['dark'])
    ax.legend(fontsize=10, frameon=True)
    ax.set_xlabel('Month Index')

    # Panel 2: 月度社交
    ax = axes[0, 1]
    for pid, color, label in [(P21, C['green'], 'P21'), (P528, C['red'], 'P528')]:
        df = pd.read_sql_query(f"""
            SELECT substr(timestamp,1,7) month, COUNT(*) n FROM SocialNetwork
            WHERE participantIdFrom={pid} GROUP BY month ORDER BY month
        """, db)
        ax.plot(range(len(df)), df['n'].values, '-o', color=color, lw=2.5, markersize=7,
                label=f'{label} (total={df["n"].sum()})', markeredgecolor='white')
    ax.set_title('Monthly Social Interactions', fontweight='bold', fontsize=12, color=C['dark'])
    ax.legend(fontsize=9, frameon=True)
    ax.set_xlabel('Month Index')

    # Panel 3: 签到场所
    ax = axes[1, 0]
    vtypes = ['Apartment', 'Employer', 'Restaurant', 'Pub']
    for pid, color, label in [(P21, C['green'], 'P21'), (P528, C['red'], 'P528')]:
        df = pd.read_sql_query(f"""
            SELECT venueType, COUNT(*) n FROM CheckinJournal
            WHERE participantId={pid} GROUP BY venueType
        """, db)
        vals = [int(df[df['venueType'] == v]['n'].values[0])
                if len(df[df['venueType'] == v]) > 0 else 0 for v in vtypes]
        ax.plot(vtypes, vals, '-o', color=color, lw=2.5, markersize=9,
                label=f'{label} (total={sum(vals)})', markeredgecolor='white')
    ax.set_title('Total Venue Check-ins', fontweight='bold', fontsize=12, color=C['dark'])
    ax.legend(fontsize=9, frameon=True)
    ax.tick_params(axis='x', rotation=15, labelsize=9)

    # Panel 4: 出行目的
    ax = axes[1, 1]
    purposes = ['Work/Home Commute', 'Recreation (Social Gathering)', 'Eating',
                'Going Back to Home', 'Coming Back From Restaurant']
    for pid, color, label, offset in [(P21, C['green'], 'P21', -0.2),
                                       (P528, C['red'], 'P528', 0.2)]:
        df = pd.read_sql_query(f"""
            SELECT purpose, COUNT(*) n FROM TravelJournal
            WHERE participantId={pid} GROUP BY purpose
        """, db)
        vals = [int(df[df['purpose'] == p]['n'].values[0])
                if len(df[df['purpose'] == p]) > 0 else 0 for p in purposes]
        total = sum(vals) or 1
        pct = [v / total * 100 for v in vals]
        ax.bar(np.arange(5) + offset, pct, 0.35, color=color, alpha=0.85, label=label,
               edgecolor='white')
    ax.set_xticks(range(5))
    ax.set_xticklabels(['Commute', 'Social', 'Eating', 'Home', 'BackRest'], fontsize=8, rotation=20)
    ax.set_title('Trip Purpose Distribution (%)', fontweight='bold', fontsize=12, color=C['dark'])
    ax.legend(fontsize=10, frameon=True)

    fig.suptitle('Q3 Deep Validation: Financial + Social + Checkin + Travel — 4 Independent Sources\n'
                 'All converge: P21 = high engagement across all dimensions  |  P528 = minimal engagement',
                 fontsize=16, fontweight='bold', y=1.01, color=C['dark'])
    plt.tight_layout()
    save_chart('Q3_04_Deep_Validation.png')

    db.close()
    print('Q3-04 深度验证完成: 1 chart')


if __name__ == '__main__':
    generate()
