# LIS数据生成器测试
import csv
import pytest
from pathlib import Path
from datetime import datetime

from src.data_adapter.lis_generator import (
    generate_lis_record,
    generate_lis_data,
    generate_patient_id,
    generate_exam_id,
    DEPARTMENTS,
    CRITICAL_VALUES,
)


class TestGenerateFunctions:
    """测试生成函数"""

    def test_generate_patient_id_format(self):
        """测试患者ID格式"""
        pid = generate_patient_id()
        assert pid.startswith("P")
        assert len(pid) == 7
        assert pid[1:].isdigit()

    def test_generate_exam_id_format(self):
        """测试检查ID格式"""
        eid = generate_exam_id()
        assert eid.startswith("EX")
        assert len(eid) == 14

    def test_generate_lis_record_has_required_fields(self):
        """测试生成的记录包含所有必要字段"""
        record = generate_lis_record()
        required_fields = [
            "exam_id", "patient_id", "exam_type", "critical_value",
            "issued_at", "pushed_at", "doctor_id", "dept_name"
        ]
        for field in required_fields:
            assert field in record
            assert record[field] is not None
            assert record[field] != ""

    def test_generate_lis_record_critical_value_valid(self):
        """测试生成的危急值在允许列表中"""
        for _ in range(50):
            record = generate_lis_record()
            assert record["critical_value"] in CRITICAL_VALUES

    def test_generate_lis_record_dept_valid(self):
        """测试生成的科室在允许列表中"""
        dept_names = [d[1] for d in DEPARTMENTS]
        for _ in range(50):
            record = generate_lis_record()
            assert record["dept_name"] in dept_names

    def test_generate_lis_record_issued_before_pushed(self):
        """测试issued_at早于pushed_at"""
        record = generate_lis_record()
        issued = datetime.strptime(record["issued_at"], "%Y-%m-%d %H:%M:%S")
        pushed = datetime.strptime(record["pushed_at"], "%Y-%m-%d %H:%M:%S")
        assert issued <= pushed
        # 时间差不超过5分钟
        delta = pushed - issued
        assert delta.total_seconds() <= 5 * 60


class TestGenerateLisData:
    """测试generate_lis_data函数"""

    def test_generate_lis_data_returns_list(self, mock_env):
        """测试返回记录列表"""
        records = generate_lis_data(n_records=10, output_dir=mock_env)
        assert isinstance(records, list)
        assert len(records) == 10

    def test_generate_lis_data_creates_csv(self, mock_env):
        """测试生成CSV文件"""
        generate_lis_data(n_records=10, output_dir=mock_env)
        csv_path = Path(mock_env) / "lis_critical_values.csv"
        assert csv_path.exists()

    def test_generate_lis_data_csv_content(self, mock_env):
        """测试CSV内容正确"""
        n = 15
        generate_lis_data(n_records=n, output_dir=mock_env)
        csv_path = Path(mock_env) / "lis_critical_values.csv"

        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == n
        # 检查列名
        expected_fields = [
            "exam_id", "patient_id", "exam_type", "critical_value",
            "issued_at", "pushed_at", "doctor_id", "dept_name"
        ]
        assert list(rows[0].keys()) == expected_fields

    def test_generate_lis_data_sorted_by_time(self, mock_env):
        """测试记录按时间排序"""
        generate_lis_data(n_records=20, output_dir=mock_env)
        csv_path = Path(mock_env) / "lis_critical_values.csv"

        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        times = [datetime.strptime(row["issued_at"], "%Y-%m-%d %H:%M:%S") for row in rows]
        assert times == sorted(times)

    def test_generate_lis_data_unique_exam_ids(self, mock_env):
        """测试exam_id唯一"""
        generate_lis_data(n_records=50, output_dir=mock_env)
        csv_path = Path(mock_env) / "lis_critical_values.csv"

        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        exam_ids = [row["exam_id"] for row in rows]
        assert len(exam_ids) == len(set(exam_ids))