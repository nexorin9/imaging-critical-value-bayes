# Repository模式封装查询接口
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import pandas as pd

from .csv_reader import read_lis_from_dir, read_his_from_dir
from .joiner import join_lis_his, get_unconfirmed_records, get_confirmed_records, calculate_confirmation_delay
from .query import (
    query_by_department,
    query_by_doctor,
    query_by_time_window,
    query_unconfirmed,
    query_by_exam_type,
    get_statistics,
)


class CriticalValueRepository:
    """
    影像危急值Repository封装类

    提供统一的数据访问接口，支持：
    - 加载LIS/HIS数据
    - 查询未确认/已确认记录
    - 按科室/医生/时间窗口筛选
    - 统计信息
    """

    def __init__(self, data_dir: str | Path = "./data"):
        """
        初始化Repository

        Args:
            data_dir: 数据目录路径
        """
        self.data_dir = Path(data_dir)
        self._lis_df: Optional[pd.DataFrame] = None
        self._his_df: Optional[pd.DataFrame] = None
        self._merged_df: Optional[pd.DataFrame] = None

    def load_data(self) -> "CriticalValueRepository":
        """
        加载LIS和HIS数据并执行合并

        Returns:
            self，支持链式调用
        """
        self._lis_df = read_lis_from_dir(self.data_dir)
        self._his_df = read_his_from_dir(self.data_dir)
        self._merged_df = join_lis_his(self._lis_df, self._his_df, how="left")
        self._merged_df = calculate_confirmation_delay(self._merged_df)
        return self

    def reload_data(self) -> "CriticalValueRepository":
        """重新加载数据"""
        return self.load_data()

    @property
    def lis_df(self) -> pd.DataFrame:
        """获取LIS原始数据"""
        if self._lis_df is None:
            self.load_data()
        return self._lis_df

    @property
    def his_df(self) -> pd.DataFrame:
        """获取HIS原始数据"""
        if self._his_df is None:
            self.load_data()
        return self._his_df

    @property
    def merged_df(self) -> pd.DataFrame:
        """获取合并后的数据"""
        if self._merged_df is None:
            self.load_data()
        return self._merged_df

    def get_all_unconfirmed(self) -> pd.DataFrame:
        """获取所有未确认记录"""
        return get_unconfirmed_records(self.merged_df)

    def get_all_confirmed(self) -> pd.DataFrame:
        """获取所有已确认记录"""
        return get_confirmed_records(self.merged_df)

    def get_unconfirmed_older_than(self, minutes: int) -> pd.DataFrame:
        """
        获取超过指定时间的未确认记录

        Args:
            minutes: 分钟数

        Returns:
            未确认记录DataFrame
        """
        unconfirmed = self.get_all_unconfirmed()
        now = datetime.now()
        cutoff_time = now - timedelta(minutes=minutes)
        return unconfirmed[unconfirmed['issued_at'] < cutoff_time]

    def get_by_department(
        self,
        dept_name: str,
        include_unconfirmed: bool = True,
        include_confirmed: bool = True
    ) -> pd.DataFrame:
        """按科室查询"""
        return query_by_department(
            self.merged_df,
            dept_name,
            include_unconfirmed,
            include_confirmed
        )

    def get_by_doctor(
        self,
        doctor_id: str,
        include_unconfirmed: bool = True,
        include_confirmed: bool = True
    ) -> pd.DataFrame:
        """按医生ID查询"""
        return query_by_doctor(
            self.merged_df,
            doctor_id,
            include_unconfirmed,
            include_confirmed
        )

    def get_by_time_window(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        time_column: str = 'issued_at'
    ) -> pd.DataFrame:
        """按时间窗口查询"""
        return query_by_time_window(
            self.merged_df,
            start_time,
            end_time,
            time_column
        )

    def get_by_exam_type(
        self,
        exam_type: str,
        include_unconfirmed: bool = True,
        include_confirmed: bool = True
    ) -> pd.DataFrame:
        """按检查类型查询"""
        return query_by_exam_type(
            self.merged_df,
            exam_type,
            include_unconfirmed,
            include_confirmed
        )

    def get_statistics(self) -> dict:
        """获取统计信息"""
        return get_statistics(self.merged_df)

    def get_record_by_exam_id(self, exam_id: str) -> Optional[pd.Series]:
        """
        根据exam_id获取单条记录

        Args:
            exam_id: 检查ID

        Returns:
            匹配的记录Series，若不存在返回None
        """
        matches = self.merged_df[self.merged_df['exam_id'] == exam_id]
        if len(matches) == 0:
            return None
        return matches.iloc[0]

    def get_records_by_patient_id(self, patient_id: str) -> pd.DataFrame:
        """
        根据patient_id获取该患者所有记录

        Args:
            patient_id: 患者ID

        Returns:
            匹配的记录DataFrame
        """
        return self.merged_df[self.merged_df['patient_id'] == patient_id].copy()
