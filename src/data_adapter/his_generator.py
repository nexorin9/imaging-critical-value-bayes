# HIS确认数据生成器
"""
生成模拟HIS（医院信息系统）确认记录。
字段：confirm_id, exam_id, confirmed_at, status, handled_at
"""
import csv
import random
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from ..config import config


# 确认状态
STATUS_VALUES = ["confirmed", "handled", "cancelled"]


def generate_confirm_id() -> str:
    """生成确认记录ID"""
    return f"CF{uuid.uuid4().hex[:12].upper()}"


def generate_his_record(exam_record: dict, confirm_rate: float = 0.7) -> Optional[dict]:
    """
    根据LIS记录生成对应的HIS确认记录

    Args:
        exam_record: LIS记录
        confirm_rate: 确认率（未确认的记录不生成HIS记录）

    Returns:
        HIS记录，如果未被确认则返回None
    """
    if random.random() > confirm_rate:
        # 未确认
        return None

    issued_at = datetime.strptime(exam_record["issued_at"], "%Y-%m-%d %H:%M:%S")

    # 确认时间：issued_at之后15分钟到4小时不等
    min_delay = timedelta(minutes=15)
    max_delay = timedelta(hours=4)
    delay = timedelta(
        minutes=random.randint(
            int(min_delay.total_seconds() / 60),
            int(max_delay.total_seconds() / 60)
        )
    )
    confirmed_at = issued_at + delay

    # 70% confirmed, 20% handled, 10% cancelled
    status_rand = random.random()
    if status_rand < 0.7:
        status = "confirmed"
        handled_at = None
    elif status_rand < 0.9:
        status = "handled"
        handled_at = confirmed_at + timedelta(minutes=random.randint(5, 30))
    else:
        status = "cancelled"
        handled_at = None

    return {
        "confirm_id": generate_confirm_id(),
        "exam_id": exam_record["exam_id"],
        "confirmed_at": confirmed_at.strftime("%Y-%m-%d %H:%M:%S"),
        "status": status,
        "handled_at": handled_at.strftime("%Y-%m-%d %H:%M:%S") if handled_at else "",
    }


def generate_his_data(
    lis_records: list[dict],
    confirm_rate: float = 0.7,
    output_dir: str = None
) -> list[dict]:
    """
    根据LIS记录生成HIS确认数据集

    Args:
        lis_records: LIS记录列表
        confirm_rate: 确认率
        output_dir: 输出目录，默认使用config.DATA_DIR

    Returns:
        生成的HIS记录列表
    """
    if output_dir is None:
        output_dir = config.DATA_DIR
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    records = []
    for exam_record in lis_records:
        his_record = generate_his_record(exam_record, confirm_rate)
        if his_record:
            records.append(his_record)

    # 按confirmed_at排序
    records.sort(key=lambda x: x["confirmed_at"])

    # 写入CSV
    csv_path = output_path / "his_confirmations.csv"
    fieldnames = ["confirm_id", "exam_id", "confirmed_at", "status", "handled_at"]

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    return records


if __name__ == "__main__":
    # 依赖lis_generator生成的数据
    from .lis_generator import generate_lis_data

    lis_records = generate_lis_data(n_records=100)
    his_records = generate_his_data(lis_records, confirm_rate=0.7)
    print(f"根据 {len(lis_records)} 条LIS记录，生成了 {len(his_records)} 条HIS确认记录")
    print(f"数据保存在: {config.DATA_DIR / 'his_confirmations.csv'}")