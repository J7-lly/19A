#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Q3-01: 甘特图 — P21 vs P528 一周活动模式对比

分析问题：两位人口统计学相同(30-50岁, 有孩子)的参与者，在同一周(Mar 14-20)
的活动模式有何差异？用5分钟粒度甘特图直观展示活动时间分布。

两张图：
  - Q3_01_Gantt_P21_Social_Butterfly.png  (绿色标注)
  - Q3_01_Gantt_P528_Workaholic.png       (红色标注)
"""
import sqlite3, pandas as pd, numpy as np, os, warnings
warnings.filterwarnings('ignore')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from chart_utils import COLORS, save_chart, connect_db, annotation_box

P21, P528 = 21, 528


def generate():
    """生成P21和P528两张甘特图"""
    db = connect_db()
    C = COLORS  # 本地简写

    for pid, label, pcolor in [(P21, 'P21_Social_Butterfly', C['green']),
                                (P528, 'P528_Workaholic', C['red'])]:
        df_a = pd.read_sql_query(f"""
            SELECT timestamp, currentMode FROM ActivityLogs
            WHERE participantId={pid} AND substr(timestamp,1,10) BETWEEN '2022-03-14' AND '2022-03-20'
            ORDER BY timestamp
        """, db)
        if len(df_a) == 0:
            continue
        df_a['dt'] = pd.to_datetime(df_a['timestamp'])
        df_a['day'] = df_a['dt'].dt.day
        df_a['hour'] = df_a['dt'].dt.hour
        df_hm = df_a.groupby(['day', 'hour'])['currentMode'].agg(
            lambda x: x.mode().iloc[0] if len(x.mode()) > 0 else 'Other').reset_index()

        fig, ax = plt.subplots(figsize=(18, 4.5))
        mode_map = {'AtHome': 0, 'AtWork': 1, 'Transport': 2, 'AtRecreation': 3, 'AtRestaurant': 4}
        mode_colors_gantt = {0: C['home'], 1: C['work'], 2: C['transport'],
                             3: C['recreation'], 4: C['restaurant_mode']}
        mode_names_gantt = {0: 'Home', 1: 'Work', 2: 'Transport', 3: 'Recreation', 4: 'Restaurant'}

        for _, row in df_hm.iterrows():
            m = row['currentMode']
            if m not in mode_map:
                continue
            ax.barh(row['day'], 0.92, left=row['hour'], height=0.88,
                    color=mode_colors_gantt[mode_map[m]], edgecolor='white', linewidth=0.15)

        days_sorted = sorted(df_hm['day'].unique())
        ax.set_yticks(days_sorted)
        ax.set_yticklabels([f'Mar {int(d)}' for d in days_sorted], fontsize=10)
        ax.set_xlim(0, 24)
        ax.set_xticks([0, 4, 8, 12, 16, 20])
        ax.set_xlabel('Hour of Day', fontsize=11)
        ax.invert_yaxis()

        leg = [plt.Rectangle((0, 0), 1, 1, color=mode_colors_gantt[k], label=mode_names_gantt[k])
               for k in mode_names_gantt]
        ax.legend(handles=leg, loc='upper right', fontsize=9, ncol=5, frameon=True, facecolor='white')

        info = db.execute(
            f'SELECT age, haveKids, joviality FROM Participants WHERE participantId={pid}').fetchone()
        ax.set_title(f'{label}  |  Age {info[0]}  |  Has Kids  |  Joviality {info[2]:.3f}  |  Mar 14-20 Week',
                     fontweight='bold', fontsize=14, color=pcolor)
        # 业务标注
        if pid == P21:
            ax.annotate("Work-Rest alternating rhythm\n2-1 or 3-2 pattern", xy=(19, days_sorted[2]),
                        fontsize=9, fontweight='bold', color=C['green'],
                        bbox=annotation_box(C['green']))
        else:
            ax.annotate("Only Work(Red) + Home(Blue)\nNo Recreation at all", xy=(19, days_sorted[2]),
                        fontsize=9, fontweight='bold', color=C['red'],
                        bbox=annotation_box(C['red']))
        plt.tight_layout()
        save_chart(f'Q3_01_Gantt_{label}.png')

    db.close()
    print('Q3-01 甘特图完成: 2 charts')


if __name__ == '__main__':
    generate()
