# 配置管理模块
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()


@dataclass
class Config:
    """系统配置类"""

    # 数据目录
    DATA_DIR: Path = Path(os.getenv("DATA_DIR", "./data"))

    # API 配置
    API_PORT: int = int(os.getenv("API_PORT", "5000"))
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")

    # 告警阈值
    ALERT_THRESHOLD: float = float(os.getenv("ALERT_THRESHOLD", "0.3"))

    # 先验参数目录
    PRIORS_DIR: Path = Path(os.getenv("PRIOR_DIR", "./data/priors"))

    # 推断结果路径
    INFERENCE_RESULTS_PATH: Path = Path(os.getenv("INFERENCE_RESULTS_PATH", "./data/inference_results.json"))

    # 最小等待时间（分钟），低于此时间不触发告警
    MIN_WAIT_MINUTES: int = int(os.getenv("MIN_WAIT_MINUTES", "15"))

    # 风险等级阈值
    RISK_LEVEL_THRESHOLDS: dict = None

    def __post_init__(self):
        """初始化后处理"""
        # 确保目录存在
        self.DATA_DIR = Path(self.DATA_DIR)
        self.PRIORS_DIR = Path(self.PRIORS_DIR)
        self.INFERENCE_RESULTS_PATH = Path(self.INFERENCE_RESULTS_PATH)

        # 风险等级阈值
        self.RISK_LEVEL_THRESHOLDS = {
            "low": 0.2,
            "medium": 0.4,
            "high": 0.7,
            "critical": 1.0
        }

    @classmethod
    def from_env(cls) -> "Config":
        """从环境变量创建配置"""
        return cls()

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "DATA_DIR": str(self.DATA_DIR),
            "API_PORT": self.API_PORT,
            "API_HOST": self.API_HOST,
            "ALERT_THRESHOLD": self.ALERT_THRESHOLD,
            "PRIOR_DIR": str(self.PRIORS_DIR),
            "MIN_WAIT_MINUTES": self.MIN_WAIT_MINUTES,
        }


# 全局配置实例
config = Config.from_env()
