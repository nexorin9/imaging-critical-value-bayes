# pytest配置和共享fixtures
import sys
from pathlib import Path

# 将src目录加入Python路径
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

import pytest
from datetime import datetime, timedelta


@pytest.fixture
def sample_lis_record():
    """样本LIS记录"""
    return {
        "exam_id": "EX123456789ABC",
        "patient_id": "P123456",
        "exam_type": "头颅CT",
        "critical_value": "颅内出血",
        "issued_at": "2026-04-10 09:30:00",
        "pushed_at": "2026-04-10 09:32:00",
        "doctor_id": "D001",
        "dept_name": "放射科",
    }


@pytest.fixture
def sample_lis_records(sample_lis_record):
    """样本LIS记录列表"""
    base_time = datetime(2026, 4, 10, 9, 30, 0)
    records = []
    for i in range(10):
        record = sample_lis_record.copy()
        record["exam_id"] = f"EX{i:012d}"
        record["issued_at"] = (base_time - timedelta(hours=i)).strftime("%Y-%m-%d %H:%M:%S")
        record["pushed_at"] = (base_time - timedelta(hours=i) + timedelta(minutes=2)).strftime("%Y-%m-%d %H:%M:%S")
        records.append(record)
    return records


@pytest.fixture
def sample_his_record(sample_lis_record):
    """样本HIS确认记录"""
    return {
        "confirm_id": "CF123456789ABC",
        "exam_id": sample_lis_record["exam_id"],
        "confirmed_at": "2026-04-10 10:30:00",
        "status": "confirmed",
        "handled_at": "",
    }


@pytest.fixture
def temp_data_dir(tmp_path):
    """临时数据目录"""
    return tmp_path / "data"


@pytest.fixture
def mock_env(monkeypatch, tmp_path):
    """设置临时环境变量"""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    monkeypatch.setenv("DATA_DIR", str(data_dir))
    return data_dir