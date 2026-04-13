# 数据连接模块：按exam_id内连接LIS和HIS
from typing import Literal

import pandas as pd


def join_lis_his(
    lis_df: pd.DataFrame,
    his_df: pd.DataFrame,
    how: Literal["inner", "left", "right"] = "inner"
) -> pd.DataFrame:
    """
    按exam_id连接LIS和HIS数据

    Args:
        lis_df: LIS DataFrame
        his_df: HIS DataFrame
        how: 连接方式，inner/left/right，默认inner

    Returns:
        合并后的DataFrame，包含LIS和HIS所有列
        - confirmed_at: 确认时间（仅已确认记录有值）
        - status: 确认状态（confirmed/handled/cancelled/null）
        - handled_at: 处理时间（仅handled状态有值）
    """
    # 去重：同一exam_id可能有多条HIS记录，取最新一条
    his_latest = his_df.sort_values('confirmed_at').groupby('exam_id').last().reset_index()

    # 执行连接
    merged = lis_df.merge(his_latest, on='exam_id', how=how, suffixes=('', '_his'))

    return merged


def get_unconfirmed_records(merged_df: pd.DataFrame) -> pd.DataFrame:
    """
    获取未确认的危急值记录

    未确认定义：exam_id在HIS中没有对应记录，或status为null/cancelled

    Args:
        merged_df: join_lis_his返回的合并DataFrame

    Returns:
        仅包含未确认记录的DataFrame
    """
    # status为null表示从未确认（left join后无匹配）
    # cancelled明确表示已取消确认
    unconfirmed = merged_df[
        merged_df['status'].isna() | (merged_df['status'] == 'cancelled')
    ].copy()

    return unconfirmed


def get_confirmed_records(merged_df: pd.DataFrame) -> pd.DataFrame:
    """
    获取已确认的危急值记录

    已确认定义：status为confirmed或handled

    Args:
        merged_df: join_lis_his返回的合并DataFrame

    Returns:
        仅包含已确认记录的DataFrame
    """
    confirmed = merged_df[
        merged_df['status'].isin(['confirmed', 'handled'])
    ].copy()

    return confirmed


def calculate_confirmation_delay(merged_df: pd.DataFrame) -> pd.DataFrame:
    """
    计算每条记录的确认延迟（分钟）

    Args:
        merged_df: join_lis_his返回的合并DataFrame

    Returns:
        添加了confirmation_delay_minutes列的DataFrame
    """
    df = merged_df.copy()

    # 只对已确认的记录计算延迟
    confirmed_mask = df['status'].isin(['confirmed', 'handled'])
    df['confirmation_delay_minutes'] = None

    if confirmed_mask.any():
        df.loc[confirmed_mask, 'confirmation_delay_minutes'] = (
            df.loc[confirmed_mask, 'confirmed_at'] - df.loc[confirmed_mask, 'issued_at']
        ).dt.total_seconds() / 60

    return df
