#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Q4 图表 05 — 451天9大事件时间轴日历
====================================
分析问题：城市在451天中经历了哪些重大模式变化？时间关系如何？
横轴时间线展示9大关键事件，颜色编码严重程度(Critical/Structural/Growth/Anomaly)，
星级标注影响力——全景式城市数字孪生时间线总览。
"""

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from chart_utils import COLORS, OUT_DIR, annotation_box, save_chart, connect_db


def generate():
    fig, ax = plt.subplots(figsize=(20, 5.5))

    events = [
        ('2022-03-04', '2022-03-05', '131 People Disappear\n8 Venues Closed',
         COLORS['red'], '★★★★★'),
        ('2022-03-05', '2022-03-28', 'March Spending Frenzy\n3/5: highest peak',
         COLORS['red'], '★★★★★'),
        ('2022-04-01', '2022-06-30', 'Social Network x3.2\n5,420->17,499/day',
         COLORS['green'], '★★★☆☆'),
        ('2022-07-01', '2022-09-30', 'Summer Volatility\n4 anomaly clusters',
         COLORS['orange'], '★★☆☆☆'),
        ('2022-09-01', '2022-09-30', 'ActivityLogs FROZEN\nData injection anomaly',
         COLORS['red'], '★★★★★'),
        ('2022-03-01', '2023-05-25', 'Pub Visits -66%\nEntertainment -63%',
         COLORS['blue'], '★★★★☆'),
        ('2022-03-01', '2023-05-25', 'Balance x13.8\nPassive Saving',
         COLORS['blue'], '★★★★☆'),
        ('2022-06-01', '2023-05-25', 'Trip Purpose Shift\nSocial #2->#5',
         COLORS['orange'], '★★★☆☆'),
        ('2023-05-17', '2023-05-25', 'Education Collapse\nSimulation END',
         COLORS['red'], '★★★★★'),
    ]

    for i, (s, e, label, color, stars) in enumerate(events):
        sd = mdates.date2num(pd.Timestamp(s))
        ed = mdates.date2num(pd.Timestamp(e))
        ax.barh(i, ed - sd, left=sd, height=0.7, color=color, alpha=0.75,
                edgecolor='white', linewidth=0.3)
        ax.text(sd + (ed - sd) / 2, i, label, ha='center', va='center',
                fontsize=7.5, fontweight='bold', color='white')
        ax.text(ed + 3, i, stars, fontsize=7, va='center', color=color)

    ax.set_ylim(-0.5, len(events) - 0.5)
    ax.set_xlim(pd.Timestamp('2022-02-15'), pd.Timestamp('2023-06-15'))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
    ax.set_title('Q4: 451-Day City Event Calendar — 9 Major Findings with Severity Ratings\n'
                 'Red=Critical Blue=Structural Green=Growth Orange=Anomaly',
                 fontweight='bold', fontsize=16, color=COLORS['dark'], pad=15)

    legend_elements = [
        plt.Rectangle((0, 0), 1, 1, color=COLORS['red'], alpha=0.75, label='Critical'),
        plt.Rectangle((0, 0), 1, 1, color=COLORS['blue'], alpha=0.75, label='Structural Trend'),
        plt.Rectangle((0, 0), 1, 1, color=COLORS['green'], alpha=0.75, label='Growth'),
        plt.Rectangle((0, 0), 1, 1, color=COLORS['orange'], alpha=0.75, label='Anomaly'),
    ]
    ax.legend(handles=legend_elements, loc='lower right', fontsize=9, ncol=4,
              frameon=True, facecolor='white')
    ax.grid(True, alpha=0.15, linestyle='--', axis='x')
    plt.tight_layout()
    save_chart('Q4_05_Event_Calendar.png')

    print('Q4_05 done: 事件日历')


if __name__ == '__main__':
    generate()
