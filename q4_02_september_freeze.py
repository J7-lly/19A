#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Q4 图表 02 — 九月冻结四表日度交叉验证 (核心方法论演示)
========================================================
分析问题：September ActivityLogs冻结是真实城市停摆还是数据注入异常？
方法：放大8-10月日度数据，四表并列对比——
若全城真实停摆，四表应同时停止；但除ActivityLogs外其余三表每日波动正常，
证明这是数据注入伪影(artificial data injection artifact)，而非真实城市事件。
"""

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from chart_utils import COLORS, OUT_DIR, annotation_box, save_chart, connect_db


def generate():
    db = connect_db()

    # 8-10月四表日度数据
    df_al_sep = pd.read_sql_query("""
        SELECT substr(timestamp,1,10) day, COUNT(*) records FROM ActivityLogs
        WHERE substr(timestamp,1,7) BETWEEN '2022-08' AND '2022-10' GROUP BY day ORDER BY day
    """, db)
    df_fj_sep = pd.read_sql_query("""
        SELECT substr(timestamp,1,10) day, COUNT(*) txns FROM FinancialJournal
        WHERE substr(timestamp,1,7) BETWEEN '2022-08' AND '2022-10' GROUP BY day ORDER BY day
    """, db)
    df_tj_sep = pd.read_sql_query("""
        SELECT substr(travelStartTime,1,10) day, COUNT(*) trips FROM TravelJournal
        WHERE substr(travelStartTime,1,7) BETWEEN '2022-08' AND '2022-10' GROUP BY day ORDER BY day
    """, db)
    df_ck_sep = pd.read_sql_query("""
        SELECT substr(timestamp,1,10) day, COUNT(*) checkins FROM CheckinJournal
        WHERE substr(timestamp,1,7) BETWEEN '2022-08' AND '2022-10' GROUP BY day ORDER BY day
    """, db)

    fig, axes = plt.subplots(2, 2, figsize=(19, 11))
    sep_start = pd.Timestamp('2022-09-01')
    sep_end = pd.Timestamp('2022-09-30')

    sep_panels = [
        (axes[0, 0], pd.to_datetime(df_al_sep['day']), df_al_sep['records'], COLORS['red'],
         'ActivityLogs', 'Daily Records', 'FROZEN\n253,440/day\nIdentical!'),
        (axes[0, 1], pd.to_datetime(df_fj_sep['day']), df_fj_sep['txns'], COLORS['green'],
         'FinancialJournal', 'Daily Transactions', 'NORMAL\n3,614-5,267\nvarying daily'),
        (axes[1, 0], pd.to_datetime(df_tj_sep['day']), df_tj_sep['trips'], COLORS['blue'],
         'TravelJournal', 'Daily Trips', 'NORMAL\n4,270-4,891\nvarying daily'),
        (axes[1, 1], pd.to_datetime(df_ck_sep['day']), df_ck_sep['checkins'], COLORS['purple'],
         'CheckinJournal', 'Daily Check-ins', 'NORMAL\nvarying daily'),
    ]

    for ax, dt, vals, color, src, ylabel, status in sep_panels:
        ax.plot(dt, vals, color=color, lw=1.2, alpha=0.85)
        ax.axvspan(sep_start, sep_end, alpha=0.18, color=color)
        ax.set_title(f'{src}: {ylabel}', fontweight='bold', fontsize=12, color=COLORS['dark'])
        ax.set_xlim(pd.Timestamp('2022-08-15'), pd.Timestamp('2022-10-15'))
        ax.annotate(status, xy=(pd.Timestamp('2022-09-15'), vals.max() * 0.42),
                    fontsize=10, fontweight='bold', color=color, ha='center',
                    bbox=annotation_box(color))
        ax.grid(True, alpha=0.15, linestyle='--')

    fig.suptitle('Q4 Core Methodology: September ActivityLogs Freeze — 4-Table Cross-Validation\n'
                 'Only ActivityLogs frozen — Artificial data injection anomaly, not real city shutdown\n'
                 'If city truly stopped, ALL 4 tables would stop simultaneously — They did NOT',
                 fontsize=15, fontweight='bold', y=1.01, color=COLORS['dark'])
    plt.tight_layout()
    save_chart('Q4_02_September_Freeze_CrossValidation.png')

    db.close()
    print('Q4_02 done: 九月冻结四表交叉验证')


if __name__ == '__main__':
    generate()
