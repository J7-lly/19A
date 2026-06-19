#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VAST 2022 MC2 — 一键生成全部图表

按 Q1 → Q2 → Q3 → Q4 顺序调用各独立图表脚本。
每个脚本自包含数据加载+制图，可单独运行，也可由此统一调度。

用法:
    python build_all.py          # 生成全部25张图
    python q1_01_building_map.py # 单独生成某张图
"""
import sys, os, time

CODE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, CODE_DIR)

SCRIPTS = [
    # Q1: 城市功能区识别 (5 charts)
    ('Q1-1', 'q1_01_building_map',       '建筑空间分布底图'),
    ('Q1-2', 'q1_02_poi_validation',     'POI空间密度交叉验证'),
    ('Q1-3', 'q1_03_checkin_dna',        '签到时间指纹'),
    ('Q1-4', 'q1_04_crossvalidation_matrix', '四源交叉验证矩阵'),
    ('Q1-5', 'q1_05_city_portrait',      '城市画像总览'),

    # Q2: 交通拥堵分析 (6 charts)
    ('Q2-1', 'q2_01_morning_bottleneck', '早高峰向心放射拥堵'),
    ('Q2-2', 'q2_02_evening_bottleneck', '晚高峰反直觉向心拥堵'),
    ('Q2-3', 'q2_03_purpose_timeline',   '24h出行目的行为分解'),
    ('Q2-4', 'q2_04_weekend_shift',      '周末碎片化拥堵'),
    ('Q2-5', 'q2_05_weekend_hotspots',   '周末夜生活热点投影'),
    ('Q2-6', 'q2_06_seasonal_evolution', '15月宏观趋势'),

    # Q3: 个体行为对比 (4 scripts → 5 PNGs)
    ('Q3-1', 'q3_01_gantt',              'P21/P528 一周甘特图 (×2)'),
    ('Q3-2', 'q3_02_fivesource_validation', '五源交叉验证矩阵'),
    ('Q3-3', 'q3_03_daily_rhythm',       '典型一天24h对比'),
    ('Q3-4', 'q3_04_deep_validation',    '财务+社交+签到+出行深度验证'),

    # Q4: 城市模式变化 (6 charts)
    ('Q4-1', 'q4_01_monthly_trends',     '四表月度趋势并排'),
    ('Q4-2', 'q4_02_september_freeze',   '九月冻结四表交叉验证'),
    ('Q4-3', 'q4_03_decline_balance',    '15月衰退+被动储蓄'),
    ('Q4-4', 'q4_04_honeymoon_population', '三月蜜月期+人口断崖'),
    ('Q4-5', 'q4_05_event_calendar',     '451天事件日历'),
    ('Q4-6', 'q4_06_findings_summary',   '10大发现交叉验证总表'),
]

def main():
    total = len(SCRIPTS)
    print('=' * 60)
    print(f'VAST 2022 MC2 — 批量图表生成 ({total} scripts, 25 charts)')
    print('=' * 60)

    t0 = time.time()
    passed, failed = 0, 0

    for label, module_name, desc in SCRIPTS:
        print(f'\n▶ {label}: {module_name}.py — {desc}')
        try:
            mod = __import__(module_name)
            if hasattr(mod, 'generate'):
                mod.generate()
            else:
                print(f'  [WARN] No generate() function')
            passed += 1
        except Exception as e:
            print(f'  [FAIL] {e}')
            import traceback; traceback.print_exc()
            failed += 1

    elapsed = time.time() - t0
    print('\n' + '=' * 60)
    print(f'Done: {passed}/{total} OK, {failed} failed  ({elapsed:.0f}s)')
    print('=' * 60)
    return failed == 0

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
