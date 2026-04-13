# LIS危急值数据生成器
"""
生成模拟LIS（检验/影像信息系统）危急值记录。
字段：exam_id, patient_id, exam_type, critical_value, issued_at, pushed_at, doctor_id, dept_name
"""
import csv
import random
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from ..config import config


# 科室列表
DEPARTMENTS = [
    ("radiology", "放射科"),
    ("ultrasound", "超声科"),
    ("ecg", "心电图室"),
    ("ct", "CT室"),
    ("mri", "MRI室"),
    ("emergency", "急诊科"),
]

# 检查类型映射
EXAM_TYPES = {
    "radiology": ["X光", "CT", "MRI"],
    "ultrasound": ["腹部超声", "心脏超声", "血管超声"],
    "ecg": ["常规心电图", "动态心电图"],
    "ct": ["头颅CT", "胸部CT", "腹部CT"],
    "mri": ["头颅MRI", "脊柱MRI", "关节MRI"],
    "emergency": ["急诊X光", "急诊CT"],
}

# 危急值类型
CRITICAL_VALUES = [
    "颅内出血",
    "主动脉夹层",
    "肺栓塞",
    "心肌梗死",
    "张力性气胸",
    "消化道穿孔",
    "急性肺水肿",
    "脑疝",
    "大量出血",
    "心脏骤停",
]

# 医生ID列表（每个科室2-3名医生）
DOCTOR_IDS = [
    f"D{r:03d}" for r in range(1, 21)
]


def generate_patient_id() -> str:
    """生成患者ID"""
    return f"P{random.randint(100000, 999999)}"


def generate_exam_id() -> str:
    """生成检查ID"""
    return f"EX{uuid.uuid4().hex[:12].upper()}"


def generate_exam_type(dept: str) -> str:
    """根据科室生成检查类型"""
    return random.choice(EXAM_TYPES.get(dept, ["常规检查"]))


def generate_critical_value() -> str:
    """生成危急值类型"""
    return random.choice(CRITICAL_VALUES)


def random_timestamp(base_time: datetime, spread_days: int = 14) -> datetime:
    """在指定时间范围内生成随机时间戳"""
    delta = timedelta(
        days=random.randint(0, spread_days),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
        seconds=random.randint(0, 59)
    )
    return base_time - delta


def generate_lis_record(base_time: Optional[datetime] = None) -> dict:
    """生成单条LIS危急值记录"""
    if base_time is None:
        base_time = datetime.now()

    dept_code, dept_name = random.choice(DEPARTMENTS)
    issued_at = random_timestamp(base_time)
    # pushed_at 在 issued_at 之后的0-5分钟内
    pushed_at = issued_at + timedelta(minutes=random.randint(0, 5))

    return {
        "exam_id": generate_exam_id(),
        "patient_id": generate_patient_id(),
        "exam_type": generate_exam_type(dept_code),
        "critical_value": generate_critical_value(),
        "issued_at": issued_at.strftime("%Y-%m-%d %H:%M:%S"),
        "pushed_at": pushed_at.strftime("%Y-%m-%d %H:%M:%S"),
        "doctor_id": random.choice(DOCTOR_IDS),
        "dept_name": dept_name,
    }


def generate_lis_data(
    n_records: int = 100,
    output_dir: str = None,
    spread_days: int = 14
) -> list[dict]:
    """
    生成LIS危急值数据集

    Args:
        n_records: 生成记录数量
        output_dir: 输出目录，默认使用config.DATA_DIR
        spread_days: 时间跨度（天）

    Returns:
        生成的记录列表
    """
    if output_dir is None:
        output_dir = config.DATA_DIR
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    base_time = datetime.now()
    records = [generate_lis_record(base_time) for _ in range(n_records)]

    # 按issued_at排序
    records.sort(key=lambda x: x["issued_at"])

    # 写入CSV
    csv_path = output_path / "lis_critical_values.csv"
    fieldnames = ["exam_id", "patient_id", "exam_type", "critical_value",
                  "issued_at", "pushed_at", "doctor_id", "dept_name"]

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    return records


if __name__ == "__main__":
    # 直接运行生成样本数据
    records = generate_lis_data(n_records=100)
    print(f"已生成 {len(records)} 条LIS危急值记录")
    print(f"数据保存在: {config.DATA_DIR / 'lis_critical_values.csv'}")