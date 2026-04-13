# 查询模块：按科室/医生/时间窗口查询，区分已确认和未确认记录
from datetime import datetime, timedelta
from typing import Optional

import pandas as pd


def query_by_department(
    df: pd.DataFrame,
    dept_name: str,
    include_unconfirmed: bool = True,
    include_confirmed: bool = True
) -> pd.DataFrame:
    """
    按科室查询记录

    Args:
        df: 合并后的DataFrame
        dept_name: 科室名称（模糊匹配）
        include_unconfirmed: 是否包含未确认记录
        include_confirmed: 是否包含已确认记录

    Returns:
        过滤后的DataFrame
    """
    # 科室名称模糊匹配
    mask = df['dept_name'].str.contains(dept_name, na=False, case=False)

    if not include_unconfirmed:
        mask &= df['status'].isin(['confirmed', 'handled'])
    if not include_confirmed:
        mask &= (df['status'].isna() | (df['status'] == 'cancelled'))

    return df[mask].copy()


def query_by_doctor(
    df: pd.DataFrame,
    doctor_id: str,
    include_unconfirmed: bool = True,
    include_confirmed: bool = True
) -> pd.DataFrame:
    """
    按医生ID查询记录

    Args:
        df: 合并后的DataFrame
        doctor_id: 医生ID
        include_unconfirmed: 是否包含未确认记录
        include_confirmed: 是否包含已确认记录

    Returns:
        过滤后的DataFrame
    """
    mask = df['doctor_id'] == doctor_id

    if not include_unconfirmed:
        mask &= df['status'].isin(['confirmed', 'handled'])
    if not include_confirmed:
        mask &= (df['status'].isna() | (df['status'] == 'cancelled'))

    return df[mask].copy()


def query_by_time_window(
    df: pd.DataFrame,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    time_column: str = 'issued_at',
    include_unconfirmed: bool = True,
    include_confirmed: bool = True
) -> pd.DataFrame:
    """
    按时间窗口查询记录

    Args:
        df: 合并后的DataFrame
        start_time: 起始时间（包含）
        end_time: 结束时间（包含）
        time_column: 时间列名，issued_at或confirmed_at
        include_unconfirmed: 是否包含未确认记录
        include_confirmed: 是否包含已确认记录

    Returns:
        过滤后的DataFrame
    """
    if time_column not in df.columns:
        raise ValueError(f"列 {time_column} 不存在")

    result = df.copy()

    if start_time is not None:
        result = result[result[time_column] >= start_time]
    if end_time is not None:
        result = result[result[time_column] <= end_time]

    if not include_unconfirmed:
        result = result[result['status'].isin(['confirmed', 'handled'])]
    if not include_confirmed:
        result = result[result['status'].isna() | (result['status'] == 'cancelled')]

    return result


def query_unconfirmed(
    df: pd.DataFrame,
    older_than_minutes: Optional[int] = None
) -> pd.DataFrame:
    """
    查询所有未确认记录

    Args:
        df: 合并后的DataFrame
        older_than_minutes: 仅返回超过指定分钟数的未确认记录

    Returns:
        未确认记录DataFrame
    """
    unconfirmed = df[
        df['status'].isna() | (df['status'] == 'cancelled')
    ].copy()

    if older_than_minutes is not None:
        now = datetime.now()
        cutoff_time = now - timedelta(minutes=older_than_minutes)
        unconfirmed = unconfirmed[unconfirmed['issued_at'] < cutoff_time]

    return unconfirmed


def query_by_exam_type(
    df: pd.DataFrame,
    exam_type: str,
    include_unconfirmed: bool = True,
    include_confirmed: bool = True
) -> pd.DataFrame:
    """
    按检查类型查询记录

    Args:
        df: 合并后的DataFrame
        exam_type: 检查类型（模糊匹配），如'CT'、'超声'、'MRI'
        include_unconfirmed: 是否包含未确认记录
        include_confirmed: 是否包含已确认记录

    Returns:
        过滤后的DataFrame
    """
    mask = df['exam_type'].str.contains(exam_type, na=False, case=False)

    if not include_unconfirmed:
        mask &= df['status'].isin(['confirmed', 'handled'])
    if not include_confirmed:
        mask &= (df['status'].isna() | (df['status'] == 'cancelled'))

    return df[mask].copy()


def get_statistics(df: pd.DataFrame) -> dict:
    """
    获取数据统计信息

    Args:
        df: 合并后的DataFrame

    Returns:
        统计信息字典
    """
    total = len(df)
    confirmed = len(df[df['status'].isin(['confirmed', 'handled'])])
    unconfirmed = len(df[df['status'].isna() | (df['status'] == 'cancelled')])
    cancelled = len(df[df['status'] == 'cancelled'])

    # 按科室统计
    dept_counts = df['dept_name'].value_counts().to_dict()

    # 按检查类型统计
    exam_type_counts = df['exam_type'].value_counts().to_dict()

    # 按危急值类型统计
    critical_value_counts = df['critical_value'].value_counts().to_dict()

    return {
        'total': total,
        'confirmed': confirmed,
        'unconfirmed': unconfirmed,
        'cancelled': cancelled,
        'confirmation_rate': confirmed / total if total > 0 else 0,
        'by_department': dept_counts,
        'by_exam_type': exam_type_counts,
        'by_critical_value': critical_value_counts,
    }
