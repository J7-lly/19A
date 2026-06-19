#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Q1-03: 签到时间DNA — 交叉验证第二层

回答：不同venue类型(Pub/Restaurant/Employer/Apartment/School)的签到曲线是否呈现
独特的24小时节律"时间指纹"？通过绝对量(×1000)和归一化[0,1]双面板对比，
验证：Employer→9-17办公峰 / Pub→夜间单峰 / Restaurant→午餐+晚餐双峰 / Apartment→夜间高峰。
时间DNA独立于建筑分类，是区分功能区的强证据。

技术要点：双面板(绝对量+归一化) · 业务标注框标注峰值 · 5条曲线不同线型 · 300DPI
"""
import sqlite3, pandas as pd, numpy as np, os, warnings
warnings.filterwarnings('ignore')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from chart_utils import COLORS, annotation_box, save_chart, connect_db


def generate():
    """加载签到数据并绘制24h时间DNA双面板"""
    C = COLORS  # 本地简写
    db = connect_db()

    df_ck = pd.read_sql_query("""
        SELECT venueType, CAST(substr(timestamp,12,2) AS INT) as h, COUNT(*) as cnt
        FROM CheckinJournal
        WHERE venueType IN ('Pub','Restaurant','Employer','Apartment','School')
        GROUP BY venueType, h ORDER BY venueType, h
    """, db)
    db.close()

    fig, axes = plt.subplots(1, 2, figsize=(18, 6.5))

    v_info = [
        ('Apartment', C['residential'], 'Apartment\n(Residential)', '-'),
        ('Employer', C['employer'], 'Employer\n(Workplace)', '-'),
        ('Restaurant', C['restaurant'], 'Restaurant\n(Dining)', '--'),
        ('Pub', C['pub'], 'Pub\n(Nightlife)', '-.'),
        ('School', C['school'], 'School\n(Education)', ':'),
    ]

    for vt, color, label, ls in v_info:
        sub = df_ck[df_ck['venueType'] == vt].set_index('h')['cnt'].reindex(range(24), fill_value=0)
        # 学习同学: 线宽3, markersize大
        axes[0].plot(range(24), sub.values / 1000, color=color, lw=2.8, ls=ls,
                     label=label, marker='.', markersize=6, markeredgecolor='white')
        norm = (sub - sub.min()) / (sub.max() - sub.min() + 1)
        axes[1].plot(range(24), norm.values, color=color, lw=2.8, ls=ls,
                     label=label, marker='.', markersize=6, markeredgecolor='white')

    axes[0].set_title('Check-in Volume (×1000)', fontweight='bold', fontsize=13, color=C['dark'])
    axes[0].set_ylabel('Check-ins (×1000)')
    axes[0].legend(loc='upper left', fontsize=9, frameon=True, facecolor='white', edgecolor='#DDD')
    axes[1].set_title('Normalized Rhythm [0,1] — The "Time Fingerprint"', fontweight='bold', fontsize=13, color=C['dark'])
    axes[1].legend(loc='upper left', fontsize=9, frameon=True, facecolor='white', edgecolor='#DDD')

    for ax in axes:
        ax.set_xlabel('Hour of Day', fontsize=11)
        ax.set_xticks([0, 3, 6, 9, 12, 15, 18, 21, 23])
        ax.set_xlim(0, 23)
        ax.grid(True, alpha=0.2, linestyle='--')

    # 同学风格: 在右图上加业务标注
    axes[1].annotate('Pub: Night single peak\n→ Nightlife district marker',
                     xy=(18, 0.95), fontsize=8, fontweight='bold', color=C['pub'],
                     bbox=annotation_box(C['pub']))
    axes[1].annotate('Employer: 9-17 office peak\n→ Business district marker',
                     xy=(9, 0.6), fontsize=8, fontweight='bold', color=C['employer'],
                     bbox=annotation_box(C['employer']))
    axes[1].annotate('Restaurant: Lunch+Dinner\n→ Mixed-use area marker',
                     xy=(12, 0.5), fontsize=8, fontweight='bold', color=C['restaurant'],
                     bbox=annotation_box(C['restaurant']))

    fig.suptitle('Q1 Cross-Validation #2: Venue Check-in Temporal Signatures\n'
                 'Each venue type has a unique 24h rhythm — the "DNA" that cannot be faked by static building classification',
                 fontsize=16, fontweight='bold', y=1.02, color=C['dark'])
    plt.tight_layout()
    save_chart('Q1_03_Checkin_Temporal_DNA.png')
    print('Q1-03 签到时间DNA完成: 1 chart')


if __name__ == '__main__':
    generate()
