# HIS数据生成器测试
import csv
import pytest
from pathlib import Path
from datetime import datetime

from src.data_adapter.his_generator import (
    generate_confirm_id,
    generate_his_record,
    generate_his_data,
    STATUS_VALUES,
)


class TestGenerateHisFunctions:
    """测试生成函数"""

    def test_generate_confirm_id_format(self):
        """测试确认ID格式"""
        cid = generate_confirm_id()
        assert cid.startswith("CF")
        assert len(cid) == 14  # CF + 12 hex chars

    def test_generate_his_record_confirmed(self, sample_lis_record):
        """测试生成确认记录"""
        record = generate_his_record(sample_lis_record, confirm_rate=1.0)
        assert record is not None
        assert "confirm_id" in record
        assert record["exam_id"] == sample_lis_record["exam_id"]
        assert record["status"] in STATUS_VALUES

    def test_generate_his_record_unconfirmed(self, sample_lis_record):
        """测试confirm_rate=0时不生成记录"""
        record = generate_his_record(sample_lis_record, confirm_rate=0.0)
        assert record is None

    def test_generate_his_record_confirmed_after_issued(self, sample_lis_record):
        """测试确认时间在检查时间之后"""
        record = generate_his_record(sample_lis_record, confirm_rate=1.0)
        issued = datetime.strptime(sample_lis_record["issued_at"], "%Y-%m-%d %H:%M:%S")
        confirmed = datetime.strptime(record["confirmed_at"], "%Y-%m-%d %H:%M:%S")
        assert confirmed > issued

    def test_generate_his_record_status_distribution(self, sample_lis_record):
        """测试状态分布（统计）"""
        # 生成多条记录，检查状态分布是否合理
        statuses = []
        for _ in range(100):
            record = generate_his_record(sample_lis_record, confirm_rate=0.7)
            if record:
                statuses.append(record["status"])

        if statuses:
            # 确认为主，handled次之，cancelled最少
            confirmed_count = statuses.count("confirmed")
            handled_count = statuses.count("handled")
            cancelled_count = statuses.count("cancelled")
            # confirmed应该最多
            assert confirmed_count >= handled_count
            assert confirmed_count >= cancelled_count


class TestGenerateHisData:
    """测试generate_his_data函数"""

    def test_generate_his_data_returns_list(self, sample_lis_records, mock_env):
        """测试返回记录列表"""
        records = generate_his_data(sample_lis_records, confirm_rate=0.7, output_dir=mock_env)
        assert isinstance(records, list)

    def test_generate_his_data_creates_csv(self, sample_lis_records, mock_env):
        """测试生成CSV文件"""
        generate_his_data(sample_lis_records, confirm_rate=0.7, output_dir=mock_env)
        csv_path = Path(mock_env) / "his_confirmations.csv"
        assert csv_path.exists()

    def test_generate_his_data_csv_content(self, sample_lis_records, mock_env):
        """测试CSV内容正确"""
        generate_his_data(sample_lis_records, confirm_rate=1.0, output_dir=mock_env)
        csv_path = Path(mock_env) / "his_confirmations.csv"

        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        # confirm_rate=1.0时应该有10条记录
        assert len(rows) == 10

        # 检查列名
        expected_fields = ["confirm_id", "exam_id", "confirmed_at", "status", "handled_at"]
        assert list(rows[0].keys()) == expected_fields

    def test_generate_his_data_exam_id_matches_lis(self, sample_lis_records, mock_env):
        """测试HIS记录的exam_id来自LIS"""
        generate_his_data(sample_lis_records, confirm_rate=1.0, output_dir=mock_env)
        csv_path = Path(mock_env) / "his_confirmations.csv"

        lis_exam_ids = set(r["exam_id"] for r in sample_lis_records)
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        his_exam_ids = set(row["exam_id"] for row in rows)
        # 所有HIS的exam_id都应该在LIS中存在
        assert his_exam_ids.issubset(lis_exam_ids)

    def test_generate_his_data_sorted_by_time(self, sample_lis_records, mock_env):
        """测试记录按确认时间排序"""
        generate_his_data(sample_lis_records, confirm_rate=1.0, output_dir=mock_env)
        csv_path = Path(mock_env) / "his_confirmations.csv"

        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        times = [datetime.strptime(row["confirmed_at"], "%Y-%m-%d %H:%M:%S") for row in rows]
        assert times == sorted(times)

    def test_generate_his_data_respects_confirm_rate(self, sample_lis_records, mock_env):
        """测试确认率"""
        confirm_rate = 0.5
        records = generate_his_data(sample_lis_records, confirm_rate=confirm_rate, output_dir=mock_env)
        # 允许一定统计误差
        expected_count = len(sample_lis_records) * confirm_rate
        actual_count = len(records)
        # 实际数量应该在期望值的±30%范围内
        assert abs(actual_count - expected_count) / expected_count < 0.3