# LIS/HIS数据连接模块单元测试
import sys
from pathlib import Path

# 将src目录加入Python路径
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

import pytest
import pandas as pd
from datetime import datetime, timedelta

from src.data_adapter.joiner import (
    join_lis_his,
    get_unconfirmed_records,
    get_confirmed_records,
    calculate_confirmation_delay,
)


class TestJoinLisHis:
    """测试 join_lis_his 函数"""

    def test_inner_join_basic(self):
        """测试基本inner join"""
        lis_data = {
            'exam_id': ['EX001', 'EX002', 'EX003'],
            'patient_id': ['P001', 'P002', 'P003'],
            'exam_type': ['CT', 'MRI', '超声'],
            'critical_value': ['出血', '肿瘤', '结石'],
            'issued_at': ['2026-04-10 09:00:00', '2026-04-10 10:00:00', '2026-04-10 11:00:00'],
            'doctor_id': ['D001', 'D002', 'D003'],
            'dept_name': ['放射科', '放射科', '超声科'],
        }
        lis_df = pd.DataFrame(lis_data)
        lis_df['issued_at'] = pd.to_datetime(lis_df['issued_at'])

        his_data = {
            'confirm_id': ['CF001', 'CF002'],
            'exam_id': ['EX001', 'EX002'],
            'confirmed_at': ['2026-04-10 09:30:00', '2026-04-10 10:30:00'],
            'status': ['confirmed', 'confirmed'],
            'handled_at': ['', ''],
        }
        his_df = pd.DataFrame(his_data)
        his_df['confirmed_at'] = pd.to_datetime(his_df['confirmed_at'])

        result = join_lis_his(lis_df, his_df, how='inner')

        assert len(result) == 2
        assert 'EX001' in result['exam_id'].values
        assert 'EX002' in result['exam_id'].values
        assert 'EX003' not in result['exam_id'].values

    def test_left_join_includes_all_lis(self):
        """测试left join包含所有LIS记录"""
        lis_data = {
            'exam_id': ['EX001', 'EX002', 'EX003'],
            'patient_id': ['P001', 'P002', 'P003'],
            'exam_type': ['CT', 'MRI', '超声'],
            'critical_value': ['出血', '肿瘤', '结石'],
            'issued_at': ['2026-04-10 09:00:00', '2026-04-10 10:00:00', '2026-04-10 11:00:00'],
            'doctor_id': ['D001', 'D002', 'D003'],
            'dept_name': ['放射科', '放射科', '超声科'],
        }
        lis_df = pd.DataFrame(lis_data)
        lis_df['issued_at'] = pd.to_datetime(lis_df['issued_at'])

        his_data = {
            'confirm_id': ['CF001'],
            'exam_id': ['EX001'],
            'confirmed_at': ['2026-04-10 09:30:00'],
            'status': ['confirmed'],
            'handled_at': [''],
        }
        his_df = pd.DataFrame(his_data)
        his_df['confirmed_at'] = pd.to_datetime(his_df['confirmed_at'])

        result = join_lis_his(lis_df, his_df, how='left')

        assert len(result) == 3
        assert 'EX003' in result['exam_id'].values

    def test_join_merges_columns(self):
        """测试连接后包含LIS和HIS的所有列"""
        lis_data = {
            'exam_id': ['EX001'],
            'patient_id': ['P001'],
            'exam_type': ['CT'],
            'critical_value': ['出血'],
            'issued_at': ['2026-04-10 09:00:00'],
            'doctor_id': ['D001'],
            'dept_name': ['放射科'],
        }
        lis_df = pd.DataFrame(lis_data)
        lis_df['issued_at'] = pd.to_datetime(lis_df['issued_at'])

        his_data = {
            'confirm_id': ['CF001'],
            'exam_id': ['EX001'],
            'confirmed_at': ['2026-04-10 09:30:00'],
            'status': ['confirmed'],
            'handled_at': [''],
        }
        his_df = pd.DataFrame(his_data)
        his_df['confirmed_at'] = pd.to_datetime(his_df['confirmed_at'])

        result = join_lis_his(lis_df, his_df, how='inner')

        # 验证LIS列存在
        assert 'patient_id' in result.columns
        assert 'exam_type' in result.columns
        # 验证HIS列存在
        assert 'status' in result.columns
        assert 'confirmed_at' in result.columns

    def test_join_takes_latest_his_record(self):
        """测试同一exam_id有多条HIS记录时取最新"""
        lis_data = {
            'exam_id': ['EX001'],
            'patient_id': ['P001'],
            'exam_type': ['CT'],
            'critical_value': ['出血'],
            'issued_at': ['2026-04-10 09:00:00'],
            'doctor_id': ['D001'],
            'dept_name': ['放射科'],
        }
        lis_df = pd.DataFrame(lis_data)
        lis_df['issued_at'] = pd.to_datetime(lis_df['issued_at'])

        # 同一exam_id有两条HIS记录
        his_data = {
            'confirm_id': ['CF001', 'CF002'],
            'exam_id': ['EX001', 'EX001'],
            'confirmed_at': ['2026-04-10 09:30:00', '2026-04-10 10:00:00'],
            'status': ['confirmed', 'handled'],
            'handled_at': ['', '2026-04-10 10:05:00'],
        }
        his_df = pd.DataFrame(his_data)
        his_df['confirmed_at'] = pd.to_datetime(his_df['confirmed_at'])

        result = join_lis_his(lis_df, his_df, how='inner')

        # 只有一条记录，且status为handled（最新）
        assert len(result) == 1
        assert result.iloc[0]['status'] == 'handled'

    def test_right_join_includes_all_his(self):
        """测试right join包含所有HIS记录"""
        lis_data = {
            'exam_id': ['EX001'],
            'patient_id': ['P001'],
            'exam_type': ['CT'],
            'critical_value': ['出血'],
            'issued_at': ['2026-04-10 09:00:00'],
            'doctor_id': ['D001'],
            'dept_name': ['放射科'],
        }
        lis_df = pd.DataFrame(lis_data)
        lis_df['issued_at'] = pd.to_datetime(lis_df['issued_at'])

        his_data = {
            'confirm_id': ['CF001', 'CF002'],
            'exam_id': ['EX001', 'EX999'],
            'confirmed_at': ['2026-04-10 09:30:00', '2026-04-10 10:30:00'],
            'status': ['confirmed', 'confirmed'],
            'handled_at': ['', ''],
        }
        his_df = pd.DataFrame(his_data)
        his_df['confirmed_at'] = pd.to_datetime(his_df['confirmed_at'])

        result = join_lis_his(lis_df, his_df, how='right')

        assert len(result) == 2


class TestGetUnconfirmedRecords:
    """测试 get_unconfirmed_records 函数"""

    def test_returns_records_with_null_status(self):
        """测试返回status为null的记录"""
        data = {
            'exam_id': ['EX001', 'EX002', 'EX003'],
            'status': [None, 'confirmed', None],
        }
        df = pd.DataFrame(data)

        result = get_unconfirmed_records(df)

        assert len(result) == 2
        assert 'EX001' in result['exam_id'].values
        assert 'EX003' in result['exam_id'].values
        assert 'EX002' not in result['exam_id'].values

    def test_returns_records_with_cancelled_status(self):
        """测试返回status为cancelled的记录"""
        data = {
            'exam_id': ['EX001', 'EX002', 'EX003'],
            'status': ['cancelled', 'confirmed', 'cancelled'],
        }
        df = pd.DataFrame(data)

        result = get_unconfirmed_records(df)

        assert len(result) == 2
        assert 'EX001' in result['exam_id'].values
        assert 'EX003' in result['exam_id'].values

    def test_returns_empty_for_all_confirmed(self):
        """测试全部已确认时返回空DataFrame"""
        data = {
            'exam_id': ['EX001', 'EX002'],
            'status': ['confirmed', 'handled'],
        }
        df = pd.DataFrame(data)

        result = get_unconfirmed_records(df)

        assert len(result) == 0

    def test_mixed_statuses(self):
        """测试混合状态"""
        data = {
            'exam_id': ['EX001', 'EX002', 'EX003', 'EX004', 'EX005'],
            'status': [None, 'confirmed', 'cancelled', 'handled', None],
        }
        df = pd.DataFrame(data)

        result = get_unconfirmed_records(df)

        assert len(result) == 3
        assert 'EX001' in result['exam_id'].values
        assert 'EX003' in result['exam_id'].values
        assert 'EX005' in result['exam_id'].values


class TestGetConfirmedRecords:
    """测试 get_confirmed_records 函数"""

    def test_returns_confirmed_and_handled(self):
        """测试返回status为confirmed或handled的记录"""
        data = {
            'exam_id': ['EX001', 'EX002', 'EX003', 'EX004'],
            'status': ['confirmed', 'handled', None, 'cancelled'],
        }
        df = pd.DataFrame(data)

        result = get_confirmed_records(df)

        assert len(result) == 2
        assert 'EX001' in result['exam_id'].values
        assert 'EX002' in result['exam_id'].values

    def test_returns_empty_for_all_unconfirmed(self):
        """测试全部未确认时返回空DataFrame"""
        data = {
            'exam_id': ['EX001', 'EX002'],
            'status': [None, 'cancelled'],
        }
        df = pd.DataFrame(data)

        result = get_confirmed_records(df)

        assert len(result) == 0

    def test_mixed_statuses(self):
        """测试混合状态"""
        data = {
            'exam_id': ['EX001', 'EX002', 'EX003', 'EX004'],
            'status': ['confirmed', None, 'handled', 'cancelled'],
        }
        df = pd.DataFrame(data)

        result = get_confirmed_records(df)

        assert len(result) == 2


class TestCalculateConfirmationDelay:
    """测试 calculate_confirmation_delay 函数"""

    def test_calculates_delay_for_confirmed_records(self):
        """测试计算已确认记录的延迟"""
        issued = datetime(2026, 4, 10, 9, 0, 0)
        confirmed = datetime(2026, 4, 10, 9, 30, 0)

        data = {
            'exam_id': ['EX001', 'EX002'],
            'status': ['confirmed', None],
            'issued_at': [issued, issued],
            'confirmed_at': [confirmed, None],
        }
        df = pd.DataFrame(data)

        result = calculate_confirmation_delay(df)

        assert result.iloc[0]['confirmation_delay_minutes'] == 30.0
        assert pd.isna(result.iloc[1]['confirmation_delay_minutes'])

    def test_delay_in_minutes(self):
        """测试延迟单位为分钟"""
        issued = datetime(2026, 4, 10, 9, 0, 0)
        confirmed = datetime(2026, 4, 10, 9, 45, 0)

        data = {
            'exam_id': ['EX001'],
            'status': ['handled'],
            'issued_at': [issued],
            'confirmed_at': [confirmed],
        }
        df = pd.DataFrame(data)

        result = calculate_confirmation_delay(df)

        assert result.iloc[0]['confirmation_delay_minutes'] == 45.0

    def test_handled_records_also_calculated(self):
        """测试handled状态的记录也计算延迟"""
        issued = datetime(2026, 4, 10, 9, 0, 0)
        confirmed = datetime(2026, 4, 10, 9, 15, 0)

        data = {
            'exam_id': ['EX001'],
            'status': ['handled'],
            'issued_at': [issued],
            'confirmed_at': [confirmed],
        }
        df = pd.DataFrame(data)

        result = calculate_confirmation_delay(df)

        assert result.iloc[0]['confirmation_delay_minutes'] == 15.0

    def test_original_dataframe_unchanged(self):
        """测试原始DataFrame不变"""
        issued = datetime(2026, 4, 10, 9, 0, 0)
        confirmed = datetime(2026, 4, 10, 9, 30, 0)

        data = {
            'exam_id': ['EX001'],
            'status': ['confirmed'],
            'issued_at': [issued],
            'confirmed_at': [confirmed],
        }
        df = pd.DataFrame(data)

        calculate_confirmation_delay(df)

        # 原始DataFrame不应有confirmation_delay_minutes列
        assert 'confirmation_delay_minutes' not in df.columns


class TestIntegration:
    """集成测试：完整的数据连接流程"""

    def test_full_workflow(self):
        """测试完整的数据连接和分析流程"""
        # 创建LIS数据
        lis_data = {
            'exam_id': ['EX001', 'EX002', 'EX003', 'EX004'],
            'patient_id': ['P001', 'P002', 'P003', 'P004'],
            'exam_type': ['CT', 'MRI', '超声', 'CT'],
            'critical_value': ['出血', '肿瘤', '结石', '骨折'],
            'issued_at': ['2026-04-10 09:00:00', '2026-04-10 09:30:00',
                         '2026-04-10 10:00:00', '2026-04-10 10:30:00'],
            'doctor_id': ['D001', 'D002', 'D003', 'D004'],
            'dept_name': ['放射科', '放射科', '超声科', '放射科'],
        }
        lis_df = pd.DataFrame(lis_data)
        lis_df['issued_at'] = pd.to_datetime(lis_df['issued_at'])

        # 创建HIS数据
        his_data = {
            'confirm_id': ['CF001', 'CF002'],
            'exam_id': ['EX001', 'EX002'],
            'confirmed_at': ['2026-04-10 09:30:00', '2026-04-10 10:00:00'],
            'status': ['confirmed', 'handled'],
            'handled_at': ['', '2026-04-10 10:05:00'],
        }
        his_df = pd.DataFrame(his_data)
        his_df['confirmed_at'] = pd.to_datetime(his_df['confirmed_at'])

        # 执行连接
        merged = join_lis_his(lis_df, his_df, how='left')

        # 分离已确认和未确认
        confirmed = get_confirmed_records(merged)
        unconfirmed = get_unconfirmed_records(merged)

        # 验证结果
        assert len(confirmed) == 2
        assert len(unconfirmed) == 2
        assert 'EX003' in unconfirmed['exam_id'].values
        assert 'EX004' in unconfirmed['exam_id'].values

        # 计算延迟
        with_delay = calculate_confirmation_delay(confirmed)
        assert 'confirmation_delay_minutes' in with_delay.columns
        assert with_delay.iloc[0]['confirmation_delay_minutes'] == 30.0
