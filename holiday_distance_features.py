#!/usr/bin/env python3
"""
中国节假日时间距离特征计算工具

功能：
1. 获取中国法定节假日日期（2015-2025年）
2. 计算任意日期距离最近节假日的天数
3. 计算节前效应、节后效应特征
4. 包含电商促销日期（618、双十一等）
5. 生成节假日特征向量，用于机器学习模型
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
import os

# 中国法定节假日数据（国务院发布）
# 格式：节假日名称 -> [(年份, 开始日期, 结束日期)]
HOLIDAYS_DATA = {
    '元旦': [
        (2015, '2015-01-01', '2015-01-03'),
        (2016, '2016-01-01', '2016-01-03'),
        (2017, '2017-01-01', '2017-01-02'),
        (2018, '2018-01-01', '2018-01-01'),
        (2019, '2019-01-01', '2019-01-01'),
        (2020, '2020-01-01', '2020-01-01'),
        (2021, '2021-01-01', '2021-01-03'),
        (2022, '2022-01-01', '2022-01-03'),
        (2023, '2023-01-01', '2023-01-02'),
        (2024, '2024-01-01', '2024-01-01'),
        (2025, '2025-01-01', '2025-01-01'),
        (2026, '2026-01-01', '2026-01-01'),  # 预测
    ],
    '春节': [
        (2015, '2015-02-18', '2015-02-24'),  # 7天
        (2016, '2016-02-07', '2016-02-13'),
        (2017, '2017-01-27', '2017-02-02'),
        (2018, '2018-02-15', '2018-02-21'),
        (2019, '2019-02-04', '2019-02-10'),
        (2020, '2020-01-24', '2020-02-02'),  # 延长至10天（疫情）
        (2021, '2021-02-11', '2021-02-17'),
        (2022, '2022-01-31', '2022-02-06'),
        (2023, '2023-01-21', '2023-01-27'),
        (2024, '2024-02-10', '2024-02-17'),
        (2025, '2025-01-28', '2025-02-04'),
        (2026, '2026-02-17', '2026-02-23'),  # 预测
    ],
    '清明节': [
        (2015, '2015-04-04', '2015-04-06'),
        (2016, '2016-04-02', '2016-04-04'),
        (2017, '2017-04-02', '2017-04-04'),
        (2018, '2018-04-05', '2018-04-07'),
        (2019, '2019-04-05', '2019-04-07'),
        (2020, '2020-04-04', '2020-04-06'),
        (2021, '2021-04-03', '2021-04-05'),
        (2022, '2022-04-03', '2022-04-05'),
        (2023, '2023-04-05', '2023-04-05'),
        (2024, '2024-04-04', '2024-04-06'),
        (2025, '2025-04-04', '2025-04-06'),
        (2026, '2026-04-05', '2026-04-07'),  # 预测
    ],
    '劳动节': [
        (2015, '2015-05-01', '2015-05-03'),
        (2016, '2016-05-01', '2016-05-02'),
        (2017, '2017-05-01', '2017-05-01'),
        (2018, '2018-05-01', '2018-05-01'),
        (2019, '2019-05-01', '2019-05-04'),  # 4天
        (2020, '2020-05-01', '2020-05-05'),  # 5天
        (2021, '2021-05-01', '2021-05-05'),
        (2022, '2022-05-01', '2022-05-04'),
        (2023, '2023-05-01', '2023-05-03'),
        (2024, '2024-05-01', '2024-05-05'),
        (2025, '2025-05-01', '2025-05-05'),
        (2026, '2026-05-01', '2026-05-05'),  # 预测
    ],
    '端午节': [
        (2015, '2015-06-20', '2015-06-22'),
        (2016, '2016-06-09', '2016-06-11'),
        (2017, '2017-05-28', '2017-05-30'),
        (2018, '2018-06-16', '2018-06-18'),
        (2019, '2019-06-07', '2019-06-09'),
        (2020, '2020-06-25', '2020-06-27'),
        (2021, '2021-06-12', '2021-06-14'),
        (2022, '2022-06-03', '2022-06-05'),
        (2023, '2023-06-22', '2023-06-24'),
        (2024, '2024-06-08', '2024-06-10'),
        (2025, '2025-05-31', '2025-06-02'),
        (2026, '2026-06-19', '2026-06-21'),  # 预测
    ],
    '中秋节': [
        (2015, '2015-09-26', '2015-09-27'),
        (2016, '2016-09-15', '2016-09-17'),
        (2017, '2017-10-04', '2017-10-04'),  # 与国庆合并
        (2018, '2018-09-22', '2018-09-24'),
        (2019, '2019-09-13', '2019-09-15'),
        (2020, '2020-10-01', '2020-10-01'),  # 与国庆合并
        (2021, '2021-09-19', '2021-09-21'),
        (2022, '2022-09-10', '2022-09-12'),
        (2023, '2023-09-29', '2023-09-29'),  # 与国庆合并
        (2024, '2024-09-15', '2024-09-17'),
        (2025, '2025-10-06', '2025-10-06'),  # 与国庆合并预测
        (2026, '2026-09-25', '2026-09-27'),  # 预测
    ],
    '国庆节': [
        (2015, '2015-10-01', '2015-10-07'),
        (2016, '2016-10-01', '2016-10-07'),
        (2017, '2017-10-01', '2017-10-08'),  # 8天（含中秋）
        (2018, '2018-10-01', '2018-10-07'),
        (2019, '2019-10-01', '2019-10-07'),
        (2020, '2020-10-01', '2020-10-08'),  # 8天（含中秋）
        (2021, '2021-10-01', '2021-10-07'),
        (2022, '2022-10-01', '2022-10-07'),
        (2023, '2023-10-01', '2023-10-06'),  # 实际是8天（含中秋）
        (2024, '2024-10-01', '2024-10-07'),
        (2025, '2025-10-01', '2025-10-08'),  # 预测（含中秋）
        (2026, '2026-10-01', '2026-10-07'),  # 预测
    ],
}

# ==================== 电商促销日期 ====================
# 格式：促销名称 -> [(年份, 开始日期, 结束日期)]
COMMERCIAL_PROMOTIONS = {
    '年货节': [
        # 通常在春节前15-30天，各平台略有不同
        (2015, '2015-01-15', '2015-02-03'),
        (2016, '2016-01-17', '2016-02-03'),
        (2017, '2017-01-04', '2017-01-20'),
        (2018, '2018-01-23', '2018-02-08'),
        (2019, '2019-01-06', '2019-01-31'),
        (2020, '2020-01-10', '2020-02-08'),
        (2021, '2021-01-07', '2021-02-04'),
        (2022, '2022-01-09', '2022-02-07'),
        (2023, '2023-01-02', '2023-01-20'),
        (2024, '2024-01-17', '2024-02-03'),
        (2025, '2025-01-12', '2025-01-28'),
        (2026, '2026-01-20', '2026-02-10'),
    ],
    '618购物节': [
        # 京东618，通常6月1日-6月18日，预热期更早
        (2015, '2015-06-01', '2015-06-18'),
        (2016, '2016-06-01', '2016-06-18'),
        (2017, '2017-06-01', '2017-06-20'),
        (2018, '2018-06-01', '2018-06-20'),
        (2019, '2019-06-01', '2019-06-18'),
        (2020, '2020-06-01', '2020-06-18'),
        (2021, '2021-06-01', '2021-06-20'),
        (2022, '2022-06-01', '2022-06-20'),
        (2023, '2023-05-31', '2023-06-20'),
        (2024, '2024-05-31', '2024-06-18'),
        (2025, '2025-05-31', '2025-06-18'),
        (2026, '2026-05-31', '2026-06-18'),
    ],
    '双十一': [
        # 淘宝天猫双十一，通常10月下旬开始预热，11月11日高峰
        (2015, '2015-11-01', '2015-11-12'),
        (2016, '2016-11-01', '2016-11-12'),
        (2017, '2017-10-20', '2017-11-12'),  # 预热期延长
        (2018, '2018-10-20', '2018-11-12'),
        (2019, '2019-10-21', '2019-11-12'),
        (2020, '2020-10-21', '2020-11-12'),
        (2021, '2021-10-20', '2021-11-12'),
        (2022, '2022-10-24', '2022-11-12'),
        (2023, '2023-10-24', '2023-11-12'),
        (2024, '2024-10-14', '2024-11-12'),
        (2025, '2025-10-14', '2025-11-12'),
        (2026, '2026-10-14', '2026-11-12'),
    ],
    '双十二': [
        # 淘宝双十二，12月12日
        (2015, '2015-12-10', '2015-12-13'),
        (2016, '2016-12-10', '2016-12-13'),
        (2017, '2017-12-10', '2017-12-13'),
        (2018, '2018-12-10', '2018-12-13'),
        (2019, '2019-12-10', '2019-12-13'),
        (2020, '2020-12-10', '2020-12-13'),
        (2021, '2021-12-10', '2021-12-13'),
        (2022, '2022-12-10', '2022-12-13'),
        (2023, '2023-12-10', '2023-12-13'),
        (2024, '2024-12-10', '2024-12-13'),
        (2025, '2025-12-10', '2025-12-13'),
        (2026, '2026-12-10', '2026-12-13'),
    ],
    '情人节': [
        # 2月14日西方情人节
        (2015, '2015-02-12', '2015-02-15'),
        (2016, '2016-02-12', '2016-02-15'),
        (2017, '2017-02-12', '2017-02-15'),
        (2018, '2018-02-12', '2018-02-15'),
        (2019, '2019-02-12', '2019-02-15'),
        (2020, '2020-02-12', '2020-02-15'),
        (2021, '2021-02-12', '2021-02-15'),
        (2022, '2022-02-12', '2022-02-15'),
        (2023, '2023-02-12', '2023-02-15'),
        (2024, '2024-02-12', '2024-02-15'),
        (2025, '2025-02-12', '2025-02-15'),
        (2026, '2026-02-12', '2026-02-15'),
    ],
    '七夕节': [
        # 中国情人节，农历七月初七
        (2015, '2015-08-18', '2015-08-21'),
        (2016, '2016-08-07', '2016-08-10'),
        (2017, '2017-08-26', '2017-08-29'),
        (2018, '2018-08-15', '2018-08-18'),
        (2019, '2019-08-05', '2019-08-08'),
        (2020, '2020-08-23', '2020-08-26'),
        (2021, '2021-08-12', '2021-08-15'),
        (2022, '2022-08-02', '2022-08-05'),
        (2023, '2023-08-20', '2023-08-23'),
        (2024, '2024-08-08', '2024-08-11'),
        (2025, '2025-08-28', '2025-08-31'),
        (2026, '2026-08-17', '2026-08-20'),
    ],
    '母亲节': [
        # 5月第二个周日
        (2015, '2015-05-08', '2015-05-11'),
        (2016, '2016-05-06', '2016-05-09'),
        (2017, '2017-05-12', '2017-05-15'),
        (2018, '2018-05-11', '2018-05-14'),
        (2019, '2019-05-10', '2019-05-13'),
        (2020, '2020-05-08', '2020-05-11'),
        (2021, '2021-05-07', '2021-05-10'),
        (2022, '2022-05-06', '2022-05-09'),
        (2023, '2023-05-12', '2023-05-15'),
        (2024, '2024-05-10', '2024-05-13'),
        (2025, '2025-05-09', '2025-05-12'),
        (2026, '2026-05-08', '2026-05-11'),
    ],
    '父亲节': [
        # 6月第三个周日
        (2015, '2015-06-19', '2015-06-22'),
        (2016, '2016-06-17', '2016-06-20'),
        (2017, '2017-06-16', '2017-06-19'),
        (2018, '2018-06-15', '2018-06-18'),
        (2019, '2019-06-14', '2019-06-17'),
        (2020, '2020-06-19', '2020-06-22'),
        (2021, '2021-06-18', '2021-06-21'),
        (2022, '2022-06-17', '2022-06-20'),
        (2023, '2023-06-16', '2023-06-19'),
        (2024, '2024-06-14', '2024-06-17'),
        (2025, '2025-06-13', '2025-06-16'),
        (2026, '2026-06-12', '2026-06-15'),
    ],
    '520': [
        # 5月20日网络情人节
        (2015, '2015-05-18', '2015-05-22'),
        (2016, '2016-05-18', '2016-05-22'),
        (2017, '2017-05-18', '2017-05-22'),
        (2018, '2018-05-18', '2018-05-22'),
        (2019, '2019-05-18', '2019-05-22'),
        (2020, '2020-05-18', '2020-05-22'),
        (2021, '2021-05-18', '2021-05-22'),
        (2022, '2022-05-18', '2022-05-22'),
        (2023, '2023-05-18', '2023-05-22'),
        (2024, '2024-05-18', '2024-05-22'),
        (2025, '2025-05-18', '2025-05-22'),
        (2026, '2026-05-18', '2026-05-22'),
    ],
    '开学季': [
        # 9月开学季
        (2015, '2015-08-25', '2015-09-10'),
        (2016, '2016-08-25', '2016-09-10'),
        (2017, '2017-08-25', '2017-09-10'),
        (2018, '2018-08-25', '2018-09-10'),
        (2019, '2019-08-25', '2019-09-10'),
        (2020, '2020-08-25', '2020-09-15'),  # 疫情延迟
        (2021, '2021-08-25', '2021-09-10'),
        (2022, '2022-08-25', '2022-09-10'),
        (2023, '2023-08-25', '2023-09-10'),
        (2024, '2024-08-25', '2024-09-10'),
        (2025, '2025-08-25', '2025-09-10'),
        (2026, '2026-08-25', '2026-09-10'),
    ],
}

# 促销类型分类
MAJOR_PROMOTIONS = ['双十一', '618购物节', '年货节']  # 大型促销
MINOR_PROMOTIONS = ['双十二', '情人节', '七夕节', '520', '母亲节', '父亲节', '开学季']

# 促销前效应天数（促销前几天开始有流量增长）
PRE_PROMOTION_EFFECT_DAYS = {
    '双十一': 20,      # 预热期很长
    '618购物节': 15,
    '年货节': 10,
    '双十二': 5,
    '情人节': 3,
    '七夕节': 3,
    '520': 3,
    '母亲节': 3,
    '父亲节': 3,
    '开学季': 7,
}

# 促销后效应天数
POST_PROMOTION_EFFECT_DAYS = {
    '双十一': 3,
    '618购物节': 3,
    '年货节': 2,
    '双十二': 2,
    '情人节': 1,
    '七夕节': 1,
    '520': 1,
    '母亲节': 1,
    '父亲节': 1,
    '开学季': 5,
}

# 节假日类型分类
LONG_HOLIDAYS = ['春节', '国庆节']  # 长假（7天以上）
SHORT_HOLIDAYS = ['元旦', '清明节', '劳动节', '端午节', '中秋节']  # 短假（3天左右）

# 节前效应天数（节假日前多少天开始有影响）
PRE_HOLIDAY_EFFECT_DAYS = {
    '春节': 14,      # 春运提前14天开始
    '国庆节': 7,     # 国庆提前7天
    '元旦': 3,
    '清明节': 3,
    '劳动节': 5,
    '端午节': 2,
    '中秋节': 2,
}

# 节后效应天数
POST_HOLIDAY_EFFECT_DAYS = {
    '春节': 7,       # 春节后7天返程高峰
    '国庆节': 3,
    '元旦': 1,
    '清明节': 1,
    '劳动节': 2,
    '端午节': 1,
    '中秋节': 1,
}


class HolidayFeatureCalculator:
    """节假日时间距离特征计算器（含电商促销）"""

    def __init__(self, years_range=(2015, 2026)):
        """
        初始化计算器

        参数:
            years_range: 年份范围
        """
        self.years_range = years_range
        self.holidays_df = self._build_holidays_dataframe()
        self.promotions_df = self._build_promotions_dataframe()
        self.all_holiday_dates = self._get_all_holiday_dates()
        self.all_promotion_dates = self._get_all_promotion_dates()

    def _build_holidays_dataframe(self):
        """构建节假日DataFrame"""
        records = []
        for holiday_name, dates_list in HOLIDAYS_DATA.items():
            for year, start, end in dates_list:
                if year >= self.years_range[0] and year <= self.years_range[1]:
                    start_date = pd.to_datetime(start)
                    end_date = pd.to_datetime(end)
                    duration = (end_date - start_date).days + 1

                    # 判断是否为长假
                    is_long_holiday = holiday_name in LONG_HOLIDAYS

                    records.append({
                        'event_name': holiday_name,
                        'event_type': 'holiday',
                        'year': year,
                        'start_date': start_date,
                        'end_date': end_date,
                        'duration': duration,
                        'is_long_holiday': is_long_holiday,
                        'pre_effect_days': PRE_HOLIDAY_EFFECT_DAYS.get(holiday_name, 3),
                        'post_effect_days': POST_HOLIDAY_EFFECT_DAYS.get(holiday_name, 1),
                    })

        df = pd.DataFrame(records)
        return df.sort_values('start_date')

    def _build_promotions_dataframe(self):
        """构建电商促销DataFrame"""
        records = []
        for promo_name, dates_list in COMMERCIAL_PROMOTIONS.items():
            for year, start, end in dates_list:
                if year >= self.years_range[0] and year <= self.years_range[1]:
                    start_date = pd.to_datetime(start)
                    end_date = pd.to_datetime(end)
                    duration = (end_date - start_date).days + 1

                    # 判断是否为大促
                    is_major_promotion = promo_name in MAJOR_PROMOTIONS

                    records.append({
                        'event_name': promo_name,
                        'event_type': 'promotion',
                        'year': year,
                        'start_date': start_date,
                        'end_date': end_date,
                        'duration': duration,
                        'is_major_promotion': is_major_promotion,
                        'pre_effect_days': PRE_PROMOTION_EFFECT_DAYS.get(promo_name, 3),
                        'post_effect_days': POST_PROMOTION_EFFECT_DAYS.get(promo_name, 1),
                    })

        df = pd.DataFrame(records)
        return df.sort_values('start_date')

    def _get_all_holiday_dates(self):
        """获取所有节假日日期集合"""
        all_dates = set()
        for _, row in self.holidays_df.iterrows():
            for d in pd.date_range(row['start_date'], row['end_date']):
                all_dates.add(d.date())
        return all_dates

    def _get_all_promotion_dates(self):
        """获取所有促销日期集合"""
        all_dates = set()
        for _, row in self.promotions_df.iterrows():
            for d in pd.date_range(row['start_date'], row['end_date']):
                all_dates.add(d.date())
        return all_dates

    def get_holidays_list(self, year=None):
        """
        获取节假日列表

        参数:
            year: 指定年份，None则返回所有年份

        返回:
            DataFrame
        """
        if year:
            return self.holidays_df[self.holidays_df['year'] == year]
        return self.holidays_df

    def get_promotions_list(self, year=None):
        """
        获取促销列表

        参数:
            year: 指定年份，None则返回所有年份

        返回:
            DataFrame
        """
        if year:
            return self.promotions_df[self.promotions_df['year'] == year]
        return self.promotions_df

    def is_holiday(self, date):
        """
        判断某日期是否为节假日

        参数:
            date: 日期（datetime, str, 或 pandas Timestamp）

        返回:
            bool
        """
        if isinstance(date, str):
            date = pd.to_datetime(date)
        return date.date() in self.all_holiday_dates

    def is_promotion(self, date):
        """
        判断某日期是否为促销期

        参数:
            date: 日期

        返回:
            bool
        """
        if isinstance(date, str):
            date = pd.to_datetime(date)
        return date.date() in self.all_promotion_dates

    def get_holiday_info(self, date):
        """
        获取某日期的节假日信息

        参数:
            date: 日期

        返回:
            dict 或 None
        """
        if isinstance(date, str):
            date = pd.to_datetime(date)

        for _, row in self.holidays_df.iterrows():
            if date >= row['start_date'] and date <= row['end_date']:
                return {
                    'holiday_name': row['event_name'],
                    'is_long_holiday': row['is_long_holiday'],
                    'duration': row['duration'],
                    'day_of_holiday': (date - row['start_date']).days + 1,
                }
        return None

    def get_promotion_info(self, date):
        """
        获取某日期的促销信息

        参数:
            date: 日期

        返回:
            dict 或 None
        """
        if isinstance(date, str):
            date = pd.to_datetime(date)

        for _, row in self.promotions_df.iterrows():
            if date >= row['start_date'] and date <= row['end_date']:
                return {
                    'promotion_name': row['event_name'],
                    'is_major_promotion': row['is_major_promotion'],
                    'duration': row['duration'],
                    'day_of_promotion': (date - row['start_date']).days + 1,
                }
        return None

    def get_next_holiday(self, date):
        """
        获取下一个节假日

        参数:
            date: 日期

        返回:
            dict: 包含节假日信息和距离天数
        """
        if isinstance(date, str):
            date = pd.to_datetime(date)

        future_holidays = self.holidays_df[self.holidays_df['start_date'] > date]

        if future_holidays.empty:
            return None

        next_holiday = future_holidays.iloc[0]
        days_until = (next_holiday['start_date'] - date).days

        return {
            'holiday_name': next_holiday['event_name'],
            'start_date': next_holiday['start_date'],
            'end_date': next_holiday['end_date'],
            'is_long_holiday': next_holiday['is_long_holiday'],
            'days_until': days_until,
            'duration': next_holiday['duration'],
        }

    def get_next_promotion(self, date):
        """
        获取下一个促销

        参数:
            date: 日期

        返回:
            dict: 包含促销信息和距离天数
        """
        if isinstance(date, str):
            date = pd.to_datetime(date)

        future_promos = self.promotions_df[self.promotions_df['start_date'] > date]

        if future_promos.empty:
            return None

        next_promo = future_promos.iloc[0]
        days_until = (next_promo['start_date'] - date).days

        return {
            'promotion_name': next_promo['event_name'],
            'start_date': next_promo['start_date'],
            'end_date': next_promo['end_date'],
            'is_major_promotion': next_promo['is_major_promotion'],
            'days_until': days_until,
            'duration': next_promo['duration'],
        }

    def get_prev_holiday(self, date):
        """
        获取上一个节假日

        参数:
            date: 日期

        返回:
            dict
        """
        if isinstance(date, str):
            date = pd.to_datetime(date)

        past_holidays = self.holidays_df[self.holidays_df['end_date'] < date]

        if past_holidays.empty:
            return None

        prev_holiday = past_holidays.iloc[-1]
        days_since = (date - prev_holiday['end_date']).days

        return {
            'holiday_name': prev_holiday['event_name'],
            'start_date': prev_holiday['start_date'],
            'end_date': prev_holiday['end_date'],
            'is_long_holiday': prev_holiday['is_long_holiday'],
            'days_since': days_since,
            'duration': prev_holiday['duration'],
        }

    def get_prev_promotion(self, date):
        """
        获取上一个促销

        参数:
            date: 日期

        返回:
            dict
        """
        if isinstance(date, str):
            date = pd.to_datetime(date)

        past_promos = self.promotions_df[self.promotions_df['end_date'] < date]

        if past_promos.empty:
            return None

        prev_promo = past_promos.iloc[-1]
        days_since = (date - prev_promo['end_date']).days

        return {
            'promotion_name': prev_promo['event_name'],
            'start_date': prev_promo['start_date'],
            'end_date': prev_promo['end_date'],
            'is_major_promotion': prev_promo['is_major_promotion'],
            'days_since': days_since,
            'duration': prev_promo['duration'],
        }

    def calculate_distance_features(self, date):
        """
        计算某日期的节假日和促销距离特征

        参数:
            date: 日期

        返回:
            dict: 节假日和促销特征字典
        """
        if isinstance(date, str):
            date = pd.to_datetime(date)

        features = {
            'date': date.strftime('%Y-%m-%d'),
            'is_holiday': self.is_holiday(date),
            'is_promotion': self.is_promotion(date),
            'is_weekend': date.weekday() >= 5,
        }

        # ========== 节假日特征 ==========
        # 当前节假日信息
        holiday_info = self.get_holiday_info(date)
        if holiday_info:
            features['current_holiday'] = holiday_info['holiday_name']
            features['holiday_day_number'] = holiday_info['day_of_holiday']
            features['is_long_holiday'] = holiday_info['is_long_holiday']
        else:
            features['current_holiday'] = None
            features['holiday_day_number'] = 0
            features['is_long_holiday'] = False

        # 下一个节假日
        next_hol = self.get_next_holiday(date)
        if next_hol:
            features['next_holiday'] = next_hol['holiday_name']
            features['days_to_next_holiday'] = next_hol['days_until']
            features['next_is_long_holiday'] = next_hol['is_long_holiday']
        else:
            features['next_holiday'] = None
            features['days_to_next_holiday'] = -1
            features['next_is_long_holiday'] = False

        # 上一个节假日
        prev_hol = self.get_prev_holiday(date)
        if prev_hol:
            features['prev_holiday'] = prev_hol['holiday_name']
            features['days_since_prev_holiday'] = prev_hol['days_since']
            features['prev_is_long_holiday'] = prev_hol['is_long_holiday']
        else:
            features['prev_holiday'] = None
            features['days_since_prev_holiday'] = -1
            features['prev_is_long_holiday'] = False

        # 节前效应（是否处于节前影响期）
        features['is_pre_holiday_effect'] = False
        features['pre_holiday_name'] = None
        features['pre_holiday_days_left'] = 0

        if not features['is_holiday'] and next_hol:
            pre_effect_days = PRE_HOLIDAY_EFFECT_DAYS.get(next_hol['holiday_name'], 3)
            if next_hol['days_until'] <= pre_effect_days and next_hol['days_until'] > 0:
                features['is_pre_holiday_effect'] = True
                features['pre_holiday_name'] = next_hol['holiday_name']
                features['pre_holiday_days_left'] = next_hol['days_until']

        # 节后效应
        features['is_post_holiday_effect'] = False
        features['post_holiday_name'] = None
        features['post_holiday_days_since'] = 0

        if not features['is_holiday'] and prev_hol:
            post_effect_days = POST_HOLIDAY_EFFECT_DAYS.get(prev_hol['holiday_name'], 1)
            if prev_hol['days_since'] <= post_effect_days and prev_hol['days_since'] > 0:
                features['is_post_holiday_effect'] = True
                features['post_holiday_name'] = prev_hol['holiday_name']
                features['post_holiday_days_since'] = prev_hol['days_since']

        # 距离最近长假（春节或国庆）
        features['days_to_long_holiday'] = self._days_to_next_long_holiday(date)
        features['days_since_long_holiday'] = self._days_since_prev_long_holiday(date)

        # ========== 促销特征 ==========
        # 当前促销信息
        promo_info = self.get_promotion_info(date)
        if promo_info:
            features['current_promotion'] = promo_info['promotion_name']
            features['promotion_day_number'] = promo_info['day_of_promotion']
            features['is_major_promotion'] = promo_info['is_major_promotion']
        else:
            features['current_promotion'] = None
            features['promotion_day_number'] = 0
            features['is_major_promotion'] = False

        # 下一个促销
        next_promo = self.get_next_promotion(date)
        if next_promo:
            features['next_promotion'] = next_promo['promotion_name']
            features['days_to_next_promotion'] = next_promo['days_until']
            features['next_is_major_promotion'] = next_promo['is_major_promotion']
        else:
            features['next_promotion'] = None
            features['days_to_next_promotion'] = -1
            features['next_is_major_promotion'] = False

        # 上一个促销
        prev_promo = self.get_prev_promotion(date)
        if prev_promo:
            features['prev_promotion'] = prev_promo['promotion_name']
            features['days_since_prev_promotion'] = prev_promo['days_since']
            features['prev_is_major_promotion'] = prev_promo['is_major_promotion']
        else:
            features['prev_promotion'] = None
            features['days_since_prev_promotion'] = -1
            features['prev_is_major_promotion'] = False

        # 促销前效应
        features['is_pre_promotion_effect'] = False
        features['pre_promotion_name'] = None
        features['pre_promotion_days_left'] = 0

        if not features['is_promotion'] and next_promo:
            pre_effect_days = PRE_PROMOTION_EFFECT_DAYS.get(next_promo['promotion_name'], 3)
            if next_promo['days_until'] <= pre_effect_days and next_promo['days_until'] > 0:
                features['is_pre_promotion_effect'] = True
                features['pre_promotion_name'] = next_promo['promotion_name']
                features['pre_promotion_days_left'] = next_promo['days_until']

        # 促销后效应
        features['is_post_promotion_effect'] = False
        features['post_promotion_name'] = None
        features['post_promotion_days_since'] = 0

        if not features['is_promotion'] and prev_promo:
            post_effect_days = POST_PROMOTION_EFFECT_DAYS.get(prev_promo['promotion_name'], 1)
            if prev_promo['days_since'] <= post_effect_days and prev_promo['days_since'] > 0:
                features['is_post_promotion_effect'] = True
                features['post_promotion_name'] = prev_promo['promotion_name']
                features['post_promotion_days_since'] = prev_promo['days_since']

        # 距离大促（双十一、618）
        features['days_to_major_promotion'] = self._days_to_next_major_promotion(date)
        features['days_since_major_promotion'] = self._days_since_prev_major_promotion(date)

        # 特殊日期标记
        features['is_618_peak'] = (date.month == 6 and date.day == 18)
        features['is_1111_peak'] = (date.month == 11 and date.day == 11)
        features['is_1212_peak'] = (date.month == 12 and date.day == 12)
        features['is_520'] = (date.month == 5 and date.day == 20)

        return features

    def _days_to_next_long_holiday(self, date):
        """计算距离下一个长假的天数"""
        if isinstance(date, str):
            date = pd.to_datetime(date)

        long_holidays = self.holidays_df[
            (self.holidays_df['is_long_holiday']) &
            (self.holidays_df['start_date'] > date)
        ]

        if long_holidays.empty:
            return -1

        return (long_holidays.iloc[0]['start_date'] - date).days

    def _days_since_prev_long_holiday(self, date):
        """计算距离上一个长假的天数"""
        if isinstance(date, str):
            date = pd.to_datetime(date)

        long_holidays = self.holidays_df[
            (self.holidays_df['is_long_holiday']) &
            (self.holidays_df['end_date'] < date)
        ]

        if long_holidays.empty:
            return -1

        return (date - long_holidays.iloc[-1]['end_date']).days

    def _days_to_next_major_promotion(self, date):
        """计算距离下一个大促的天数"""
        if isinstance(date, str):
            date = pd.to_datetime(date)

        major_promos = self.promotions_df[
            (self.promotions_df['is_major_promotion']) &
            (self.promotions_df['start_date'] > date)
        ]

        if major_promos.empty:
            return -1

        return (major_promos.iloc[0]['start_date'] - date).days

    def _days_since_prev_major_promotion(self, date):
        """计算距离上一个大促的天数"""
        if isinstance(date, str):
            date = pd.to_datetime(date)

        major_promos = self.promotions_df[
            (self.promotions_df['is_major_promotion']) &
            (self.promotions_df['end_date'] < date)
        ]

        if major_promos.empty:
            return -1

        return (date - major_promos.iloc[-1]['end_date']).days

    def generate_features_dataframe(self, start_date, end_date):
        """
        生成一段时间范围内的节假日特征DataFrame

        参数:
            start_date: 开始日期
            end_date: 结束日期

        返回:
            DataFrame
        """
        if isinstance(start_date, str):
            start_date = pd.to_datetime(start_date)
        if isinstance(end_date, str):
            end_date = pd.to_datetime(end_date)

        dates = pd.date_range(start_date, end_date)
        features_list = [self.calculate_distance_features(d) for d in dates]

        df = pd.DataFrame(features_list)
        df['date'] = pd.to_datetime(df['date'])

        return df

    def save_holidays_data(self, filepath='holidays_data.json'):
        """保存节假日数据到JSON文件"""
        output = {
            'holidays': [],
            'promotions': [],
            'metadata': {
                'source': '国务院办公厅 + 电商平台',
                'years_range': list(self.years_range),
                'note': '部分未来年份为预测数据',
            }
        }

        for _, row in self.holidays_df.iterrows():
            output['holidays'].append({
                'name': row['event_name'],
                'year': int(row['year']),
                'start_date': row['start_date'].strftime('%Y-%m-%d'),
                'end_date': row['end_date'].strftime('%Y-%m-%d'),
                'duration': int(row['duration']),
                'is_long_holiday': bool(row['is_long_holiday']),
            })

        for _, row in self.promotions_df.iterrows():
            output['promotions'].append({
                'name': row['event_name'],
                'year': int(row['year']),
                'start_date': row['start_date'].strftime('%Y-%m-%d'),
                'end_date': row['end_date'].strftime('%Y-%m-%d'),
                'duration': int(row['duration']),
                'is_major_promotion': bool(row['is_major_promotion']),
            })

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)

        print(f"节假日和促销数据已保存到: {filepath}")
        return filepath


def quick_holiday_features(date):
    """
    快捷函数：获取某日期的节假日特征

    示例:
        features = quick_holiday_features('2024-02-10')
        print(features)
    """
    calc = HolidayFeatureCalculator()
    return calc.calculate_distance_features(date)


def main():
    """示例演示"""
    print("=" * 70)
    print("中国节假日与电商促销时间距离特征计算工具")
    print("=" * 70)

    calc = HolidayFeatureCalculator()

    # 显示2024年节假日列表
    print("\n2024年节假日列表:")
    print(calc.get_holidays_list(2024).to_string(index=False))

    # 显示2024年促销列表
    print("\n2024年电商促销列表:")
    print(calc.get_promotions_list(2024).to_string(index=False))

    # 示例：计算几个关键日期的特征（包含节假日和促销）
    test_dates = [
        '2024-02-01',  # 春节前
        '2024-02-10',  # 春节当天
        '2024-02-20',  # 春节后
        '2024-05-20',  # 520情人节
        '2024-06-01',  # 618开始
        '2024-06-18',  # 618高峰
        '2024-10-20',  # 双十一预热期
        '2024-11-11',  # 双十一高峰
        '2024-12-12',  # 双十二
        '2024-05-15',  # 平日
    ]

    print("\n\n示例日期的节假日和促销特征:")
    print("-" * 70)

    for d in test_dates:
        features = calc.calculate_distance_features(d)
        print(f"\n日期: {features['date']}")
        print(f"  是否节假日: {features['is_holiday']}")
        if features['current_holiday']:
            print(f"  当前节假日: {features['current_holiday']} (第{features['holiday_day_number']}天)")
        print(f"  是否促销期: {features['is_promotion']}")
        if features['current_promotion']:
            print(f"  当前促销: {features['current_promotion']} (第{features['promotion_day_number']}天)")
        print(f"  下一个节假日: {features['next_holiday']} (距离{features['days_to_next_holiday']}天)")
        print(f"  下一个促销: {features['next_promotion']} (距离{features['days_to_next_promotion']}天)")
        print(f"  节前效应: {features['is_pre_holiday_effect']}, 促销前效应: {features['is_pre_promotion_effect']}")
        print(f"  特殊日期: 618高峰={features['is_618_peak']}, 双11高峰={features['is_1111_peak']}, 520={features['is_520']}")

    # 生成特征DataFrame示例
    print("\n\n生成2024年全年节假日和促销特征:")
    features_df = calc.generate_features_dataframe('2024-01-01', '2024-12-31')
    print(f"共 {len(features_df)} 条记录, {len(features_df.columns)} 个特征")
    print("\n特征列:")
    print(features_df.columns.tolist())

    # 保存到文件
    print("\n\n保存数据...")
    calc.save_holidays_data('holidays_and_promotions_data.json')
    features_df.to_csv('holiday_promotion_features_2024.csv', index=False, encoding='utf-8-sig')
    print("特征数据已保存到: holiday_promotion_features_2024.csv")


if __name__ == "__main__":
    main()