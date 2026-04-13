# Repository模块单元测试
import sys
from pathlib import Path
from datetime import datetime, timedelta

# 将src目录加入Python路径
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

import pytest
import pandas as pd
from src.data_adapter.repository import CriticalValueRepository
from src.data_adapter.csv_reader import read_lis_csv, read_his_csv
from src.data_adapter.joiner import join_lis_his, get_unconfirmed_records, get_confirmed_records


@pytest.fixture
def sample_lis_data():
    """样本LIS数据DataFrame"""
    data = {
        "exam_id": ["EX001", "EX002", "EX003", "EX004", "EX005"],
        "patient_id": ["P001", "P002", "P003", "P004", "P005"],
        "exam_type": ["头颅CT", "胸部CT", "血管超声", "腹部超声", "MRI"],
        "critical_value": ["颅内出血", "肺栓塞", "主动脉夹层", "心脏骤停", "脑疝"],
        "issued_at": [
            "2026-04-10 09:00:00",
            "2026-04-10 10:00:00",
            "2026-04-10 11:00:00",
            "2026-04-10 12:00:00",
            "2026-04-10 13:00:00",
        ],
        "pushed_at": [
            "2026-04-10 09:02:00",
            "2026-04-10 10:02:00",
            "2026-04-10 11:02:00",
            "2026-04-10 12:02:00",
            "2026-04-10 13:02:00",
        ],
        "doctor_id": ["D001", "D002", "D003", "D004", "D005"],
        "dept_name": ["放射科", "CT室", "超声科", "超声科", "MRI室"],
    }
    df = pd.DataFrame(data)
    df['issued_at'] = pd.to_datetime(df['issued_at'])
    df['pushed_at'] = pd.to_datetime(df['pushed_at'])
    return df


@pytest.fixture
def sample_his_data():
    """样本HIS数据DataFrame"""
    data = {
        "confirm_id": ["CF001", "CF002", "CF003"],
        "exam_id": ["EX001", "EX002", "EX003"],
        "confirmed_at": [
            "2026-04-10 09:30:00",
            "2026-04-10 10:30:00",
            "2026-04-10 11:30:00",
        ],
        "status": ["confirmed", "confirmed", "handled"],
        "handled_at": ["", "", "2026-04-10 11:35:00"],
    }
    df = pd.DataFrame(data)
    df['confirmed_at'] = pd.to_datetime(df['confirmed_at'])
    df['handled_at'] = pd.to_datetime(df['handled_at'])
    return df


class TestCriticalValueRepository:
    """CriticalValueRepository测试类"""

    def test_init(self, tmp_path):
        """测试初始化"""
        repo = CriticalValueRepository(data_dir=tmp_path)
        assert repo.data_dir == tmp_path
        assert repo._lis_df is None
        assert repo._his_df is None
        assert repo._merged_df is None

    def test_load_data(self, tmp_path, sample_lis_data, sample_his_data):
        """测试数据加载和合并"""
        # 创建临时CSV文件
        lis_path = tmp_path / "lis_critical_values.csv"
        his_path = tmp_path / "his_confirmations.csv"

        sample_lis_data.to_csv(lis_path, index=False)
        sample_his_data.to_csv(his_path, index=False)

        # 加载数据
        repo = CriticalValueRepository(data_dir=tmp_path)
        repo.load_data()

        assert repo._lis_df is not None
        assert repo._his_df is not None
        assert repo._merged_df is not None
        assert len(repo.merged_df) == 5  # left join保留所有LIS记录

    def test_get_all_unconfirmed(self, tmp_path, sample_lis_data, sample_his_data):
        """测试获取未确认记录"""
        lis_path = tmp_path / "lis_critical_values.csv"
        his_path = tmp_path / "his_confirmations.csv"

        sample_lis_data.to_csv(lis_path, index=False)
        sample_his_data.to_csv(his_path, index=False)

        repo = CriticalValueRepository(data_dir=tmp_path)
        repo.load_data()

        unconfirmed = repo.get_all_unconfirmed()
        assert len(unconfirmed) == 2  # EX004, EX005未确认
        assert "EX004" in unconfirmed['exam_id'].values
        assert "EX005" in unconfirmed['exam_id'].values

    def test_get_all_confirmed(self, tmp_path, sample_lis_data, sample_his_data):
        """测试获取已确认记录"""
        lis_path = tmp_path / "lis_critical_values.csv"
        his_path = tmp_path / "his_confirmations.csv"

        sample_lis_data.to_csv(lis_path, index=False)
        sample_his_data.to_csv(his_path, index=False)

        repo = CriticalValueRepository(data_dir=tmp_path)
        repo.load_data()

        confirmed = repo.get_all_confirmed()
        assert len(confirmed) == 3  # EX001, EX002, EX003已确认
        assert "EX001" in confirmed['exam_id'].values
        assert "EX002" in confirmed['exam_id'].values
        assert "EX003" in confirmed['exam_id'].values

    def test_get_by_department(self, tmp_path, sample_lis_data, sample_his_data):
        """测试按科室查询"""
        lis_path = tmp_path / "lis_critical_values.csv"
        his_path = tmp_path / "his_confirmations.csv"

        sample_lis_data.to_csv(lis_path, index=False)
        sample_his_data.to_csv(his_path, index=False)

        repo = CriticalValueRepository(data_dir=tmp_path)
        repo.load_data()

        # 模糊匹配"超声"
        ultrasound = repo.get_by_department("超声")
        assert len(ultrasound) == 2
        assert set(ultrasound['dept_name'].values) == {"超声科"}

    def test_get_by_doctor(self, tmp_path, sample_lis_data, sample_his_data):
        """测试按医生ID查询"""
        lis_path = tmp_path / "lis_critical_values.csv"
        his_path = tmp_path / "his_confirmations.csv"

        sample_lis_data.to_csv(lis_path, index=False)
        sample_his_data.to_csv(his_path, index=False)

        repo = CriticalValueRepository(data_dir=tmp_path)
        repo.load_data()

        doctor_records = repo.get_by_doctor("D001")
        assert len(doctor_records) == 1
        assert doctor_records.iloc[0]['exam_id'] == "EX001"

    def test_get_by_exam_type(self, tmp_path, sample_lis_data, sample_his_data):
        """测试按检查类型查询"""
        lis_path = tmp_path / "lis_critical_values.csv"
        his_path = tmp_path / "his_confirmations.csv"

        sample_lis_data.to_csv(lis_path, index=False)
        sample_his_data.to_csv(his_path, index=False)

        repo = CriticalValueRepository(data_dir=tmp_path)
        repo.load_data()

        # 模糊匹配"CT"
        ct_records = repo.get_by_exam_type("CT")
        assert len(ct_records) == 2

    def test_get_statistics(self, tmp_path, sample_lis_data, sample_his_data):
        """测试统计信息"""
        lis_path = tmp_path / "lis_critical_values.csv"
        his_path = tmp_path / "his_confirmations.csv"

        sample_lis_data.to_csv(lis_path, index=False)
        sample_his_data.to_csv(his_path, index=False)

        repo = CriticalValueRepository(data_dir=tmp_path)
        repo.load_data()

        stats = repo.get_statistics()
        assert stats['total'] == 5
        assert stats['confirmed'] == 3
        assert stats['unconfirmed'] == 2
        assert stats['cancelled'] == 0
        assert stats['confirmation_rate'] == 0.6

    def test_get_record_by_exam_id(self, tmp_path, sample_lis_data, sample_his_data):
        """测试根据exam_id获取单条记录"""
        lis_path = tmp_path / "lis_critical_values.csv"
        his_path = tmp_path / "his_confirmations.csv"

        sample_lis_data.to_csv(lis_path, index=False)
        sample_his_data.to_csv(his_path, index=False)

        repo = CriticalValueRepository(data_dir=tmp_path)
        repo.load_data()

        record = repo.get_record_by_exam_id("EX001")
        assert record is not None
        assert record['patient_id'] == "P001"
        assert record['status'] == "confirmed"

        # 不存在的exam_id
        missing = repo.get_record_by_exam_id("NOTEXIST")
        assert missing is None

    def test_get_records_by_patient_id(self, tmp_path, sample_lis_data, sample_his_data):
        """测试根据patient_id获取记录"""
        lis_path = tmp_path / "lis_critical_values.csv"
        his_path = tmp_path / "his_confirmations.csv"

        sample_lis_data.to_csv(lis_path, index=False)
        sample_his_data.to_csv(his_path, index=False)

        repo = CriticalValueRepository(data_dir=tmp_path)
        repo.load_data()

        records = repo.get_records_by_patient_id("P001")
        assert len(records) == 1
        assert records.iloc[0]['exam_id'] == "EX001"

    def test_property_accessors_load_if_needed(self, tmp_path, sample_lis_data, sample_his_data):
        """测试属性访问器会在数据为None时自动加载"""
        lis_path = tmp_path / "lis_critical_values.csv"
        his_path = tmp_path / "his_confirmations.csv"

        sample_lis_data.to_csv(lis_path, index=False)
        sample_his_data.to_csv(his_path, index=False)

        repo = CriticalValueRepository(data_dir=tmp_path)

        # 访问属性时会自动加载
        assert len(repo.lis_df) == 5
        assert repo._lis_df is not None

        assert len(repo.his_df) == 3
        assert repo._his_df is not None

        assert len(repo.merged_df) == 5
        assert repo._merged_df is not None


class TestCsvReader:
    """CSV读取器测试"""

    def test_read_lis_csv(self, tmp_path, sample_lis_data):
        """测试读取LIS CSV"""
        lis_path = tmp_path / "lis.csv"
        sample_lis_data.to_csv(lis_path, index=False)

        df = read_lis_csv(lis_path)
        assert len(df) == 5
        assert 'exam_id' in df.columns
        assert pd.api.types.is_datetime64_any_dtype(df['issued_at'])

    def test_read_his_csv(self, tmp_path, sample_his_data):
        """测试读取HIS CSV"""
        his_path = tmp_path / "his.csv"
        sample_his_data.to_csv(his_path, index=False)

        df = read_his_csv(his_path)
        assert len(df) == 3
        assert 'confirm_id' in df.columns
        assert pd.api.types.is_datetime64_any_dtype(df['confirmed_at'])


class TestJoiner:
    """数据连接器测试"""

    def test_join_lis_his_inner(self, sample_lis_data, sample_his_data):
        """测试内连接"""
        merged = join_lis_his(sample_lis_data, sample_his_data, how="inner")
        assert len(merged) == 3  # 只有EX001, EX002, EX003在HIS中有记录

    def test_join_lis_his_left(self, sample_lis_data, sample_his_data):
        """测试左连接"""
        merged = join_lis_his(sample_lis_data, sample_his_data, how="left")
        assert len(merged) == 5  # 保留所有LIS记录

    def test_get_unconfirmed_records(self, sample_lis_data, sample_his_data):
        """测试筛选未确认记录"""
        merged = join_lis_his(sample_lis_data, sample_his_data, how="left")
        unconfirmed = get_unconfirmed_records(merged)
        assert len(unconfirmed) == 2
        assert "EX004" in unconfirmed['exam_id'].values
        assert "EX005" in unconfirmed['exam_id'].values

    def test_get_confirmed_records(self, sample_lis_data, sample_his_data):
        """测试筛选已确认记录"""
        merged = join_lis_his(sample_lis_data, sample_his_data, how="left")
        confirmed = get_confirmed_records(merged)
        assert len(confirmed) == 3
