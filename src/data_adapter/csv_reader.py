# CSV读取模块：读取LIS和HIS CSV，返回pandas DataFrame
from pathlib import Path
from typing import Optional

import pandas as pd


def read_lis_csv(filepath: str | Path) -> pd.DataFrame:
    """
    读取LIS危急值CSV文件

    Args:
        filepath: LIS CSV文件路径

    Returns:
        pandas DataFrame，列：exam_id, patient_id, exam_type, critical_value,
        issued_at, pushed_at, doctor_id, dept_name

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 文件格式错误
    """
    df = pd.read_csv(filepath)

    # 转换时间列
    df['issued_at'] = pd.to_datetime(df['issued_at'], errors='coerce')
    df['pushed_at'] = pd.to_datetime(df['pushed_at'], errors='coerce')

    # 验证必要列
    required_cols = ['exam_id', 'patient_id', 'exam_type', 'critical_value',
                     'issued_at', 'pushed_at', 'doctor_id', 'dept_name']
    missing = set(required_cols) - set(df.columns)
    if missing:
        raise ValueError(f"LIS CSV缺少必要列: {missing}")

    return df


def read_his_csv(filepath: str | Path) -> pd.DataFrame:
    """
    读取HIS确认记录CSV文件

    Args:
        filepath: HIS CSV文件路径

    Returns:
        pandas DataFrame，列：confirm_id, exam_id, confirmed_at, status, handled_at

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 文件格式错误
    """
    df = pd.read_csv(filepath)

    # 转换时间列
    df['confirmed_at'] = pd.to_datetime(df['confirmed_at'], errors='coerce')
    df['handled_at'] = pd.to_datetime(df['handled_at'], errors='coerce')

    # 验证必要列
    required_cols = ['confirm_id', 'exam_id', 'confirmed_at', 'status']
    missing = set(required_cols) - set(df.columns)
    if missing:
        raise ValueError(f"HIS CSV缺少必要列: {missing}")

    return df


def read_lis_from_dir(data_dir: str | Path, filename: str = "lis_critical_values.csv") -> pd.DataFrame:
    """从数据目录读取LIS CSV"""
    filepath = Path(data_dir) / filename
    return read_lis_csv(filepath)


def read_his_from_dir(data_dir: str | Path, filename: str = "his_confirmations.csv") -> pd.DataFrame:
    """从数据目录读取HIS CSV"""
    filepath = Path(data_dir) / filename
    return read_his_csv(filepath)
