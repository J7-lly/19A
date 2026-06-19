#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Q1-05: 城市画像总览 — 六面板综合肖像

回答：Engagement City的整体人地画像是什么样？通过2x3六面板展示：
建筑饼图(类型占比) / 容量柱状图(MaxOccupancy) / 年龄直方图(1011居民) /
愉悦度箱线图(6组Age×Kids) / 家庭规模分布(有/无孩子) / 教育水平饼图。
从建筑和人口两个维度全面描绘城市特征，为Q1功能区分析提供宏观背景。

技术要点：2x3 gridspec · 饼图+柱状图+直方图+箱线图+分组直方图 · 统一配色 · 300DPI
"""
import sqlite3, pandas as pd, numpy as np, os, warnings
warnings.filterwarnings('ignore')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from chart_utils import COLORS, save_chart, connect_db


def generate():
    """加载建筑与人口数据并绘制六面板城市画像"""
    C = COLORS  # 本地简写
    db = connect_db()

    # 加载建筑数据 (原始DataFrame, 用于分组聚合)
    df_b = pd.read_sql_query(
        "SELECT buildingId, location, buildingType, maxOccupancy FROM Buildings", db)

    # 加载人口数据
    df_p = pd.read_sql_query(
        "SELECT age, haveKids, joviality, householdSize FROM Participants", db)

    # 加载教育数据
    df_edu = pd.read_sql_query(
        "SELECT educationLevel, COUNT(*) n FROM Participants GROUP BY educationLevel", db)
    db.close()

    fig = plt.figure(figsize=(20, 11))
    gs = fig.add_gridspec(2, 3, hspace=0.38, wspace=0.32)

    # 建筑饼图
    ax = fig.add_subplot(gs[0, 0])
    bld_counts = df_b.groupby('buildingType').size()
    wedges, texts, autotexts = ax.pie(bld_counts.values,
        labels=['Commercial', 'Residential', 'School'],
        colors=[C['commercial'], C['residential'], C['school']],
        autopct='%1.0f%%', explode=(0, 0, 0.08), startangle=90,
        textprops={'fontsize': 10})
    for at in autotexts:
        at.set_fontweight('bold')
    ax.set_title(f'Buildings (N=1,042)', fontweight='bold', fontsize=13, color=C['dark'])

    # 容量
    ax = fig.add_subplot(gs[0, 1])
    caps = df_b.groupby('buildingType')['maxOccupancy'].sum()
    cap_vals = [caps.get('Residental', 0), caps.get('Commercial', 0), caps.get('School', 0)]
    bars = ax.bar(['Residential', 'Commercial', 'School'], cap_vals,
                   color=[C['residential'], C['commercial'], C['school']],
                   edgecolor='white', alpha=0.88)
    for bar, v in zip(bars, cap_vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 50, f'{v:,.0f}',
                ha='center', fontweight='bold', fontsize=10)
    ax.set_title('Total Max Occupancy', fontweight='bold', fontsize=13, color=C['dark'])

    # 年龄
    ax = fig.add_subplot(gs[0, 2])
    ax.hist(df_p['age'], bins=25, color=C['blue'], edgecolor='white', alpha=0.85)
    ax.axvline(df_p['age'].median(), color=C['red'], linestyle='--', lw=2.5,
               label=f'Median: {df_p["age"].median():.0f} yr')
    ax.set_title(f'Age Distribution (N={len(df_p)})', fontweight='bold', fontsize=13, color=C['dark'])
    ax.legend(fontsize=10)

    # 各组愉悦度
    ax = fig.add_subplot(gs[1, 0])
    joy_data, joy_labels = [], []
    for kids, kl in [(0, 'NoKids'), (1, 'Kids')]:
        for alo, ahi, al in [(0, 29, '<30'), (30, 50, '30-50'), (51, 100, '>50')]:
            sub = df_p[(df_p['haveKids'] == kids) & (df_p['age'].between(alo, ahi))]['joviality']
            joy_data.append(sub.values)
            joy_labels.append(f'{al}\n{kl}')
    group_colors = ['#E63946', '#F4A261', '#E9C46A', '#2A9D8F', '#457B9D', '#8D99AE']
    bp = ax.boxplot(joy_data, labels=joy_labels, patch_artist=True, showfliers=False,
                    medianprops=dict(color='white', linewidth=1.5))
    for patch, gc in zip(bp['boxes'], group_colors):
        patch.set_facecolor(gc)
        patch.set_alpha(0.85)
    ax.set_title('Joviality by Group', fontweight='bold', fontsize=13, color=C['dark'])
    ax.tick_params(axis='x', labelsize=8)

    # 家庭规模
    ax = fig.add_subplot(gs[1, 1])
    for kids, kl, color in [(0, 'No Kids', C['blue']), (1, 'Has Kids', C['red'])]:
        sub = df_p[df_p['haveKids'] == kids]['householdSize']
        ax.hist(sub, bins=range(1, 6), alpha=0.7, color=color, label=kl, edgecolor='white')
    ax.set_title('Household Size Distribution', fontweight='bold', fontsize=13, color=C['dark'])
    ax.legend(fontsize=10)
    ax.set_xlabel('Persons')

    # 教育水平
    ax = fig.add_subplot(gs[1, 2])
    colors_edu = plt.cm.Set2(np.linspace(0, 1, len(df_edu)))
    wedges, texts, autotexts = ax.pie(df_edu['n'].values, labels=df_edu['educationLevel'],
        autopct='%1.0f%%', colors=colors_edu, textprops={'fontsize': 9})
    for at in autotexts:
        at.set_fontweight('bold')
    ax.set_title('Education Level', fontweight='bold', fontsize=13, color=C['dark'])

    fig.suptitle('Q1: Engagement City — Comprehensive Portrait\n'
                 '1,042 Buildings | 1,011 Residents | 6 Demographic Groups | 5 Venue Types',
                 fontsize=18, fontweight='bold', y=1.01, color=C['dark'])
    save_chart('Q1_05_City_Portrait.png')
    print('Q1-05 城市画像总览完成: 1 chart')


if __name__ == '__main__':
    generate()
