# 影像危急值贝叶斯推断系统 - 数据适配层
# 负责 LIS/HIS 数据读取、对齐、查询

from .lis_generator import generate_lis_data
from .his_generator import generate_his_data
from .csv_reader import read_lis_csv, read_his_csv, read_lis_from_dir, read_his_from_dir
from .joiner import join_lis_his, get_unconfirmed_records, get_confirmed_records, calculate_confirmation_delay
from .query import (
    query_by_department,
    query_by_doctor,
    query_by_time_window,
    query_unconfirmed,
    query_by_exam_type,
    get_statistics,
)
from .repository import CriticalValueRepository

__all__ = [
    'generate_lis_data',
    'generate_his_data',
    'read_lis_csv',
    'read_his_csv',
    'read_lis_from_dir',
    'read_his_from_dir',
    'join_lis_his',
    'get_unconfirmed_records',
    'get_confirmed_records',
    'calculate_confirmation_delay',
    'query_by_department',
    'query_by_doctor',
    'query_by_time_window',
    'query_unconfirmed',
    'query_by_exam_type',
    'get_statistics',
    'CriticalValueRepository',
]