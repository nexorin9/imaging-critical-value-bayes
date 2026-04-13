#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Flask API 启动脚本
支持通过命令行参数指定端口号

Usage:
    python api/run.py
    python api/run.py --port 8080
    python api/run.py --port 8080 --host 127.0.0.1
"""

import argparse
import sys
import os

# 确保项目根目录在 path 中
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
if project_root not in sys.path:
    sys.path.insert(0, project_root)


def main():
    parser = argparse.ArgumentParser(
        description="影像危急值贝叶斯推断系统 - Flask API 服务"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=5000,
        help="API服务端口号（默认：5000）"
    )
    parser.add_argument(
        "--host",
        type=str,
        default="0.0.0.0",
        help="API服务监听地址（默认：0.0.0.0）"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="启用调试模式"
    )

    args = parser.parse_args()

    # 导入app
    from api.main import app

    print(f"=" * 60)
    print(f"影像危急值贝叶斯推断系统 - Flask API")
    print(f"=" * 60)
    print(f"服务地址: http://{args.host}:{args.port}")
    print(f"API端点:")
    print(f"  - GET  /api/health              健康检查")
    print(f"  - GET  /api/alerts              获取告警列表")
    print(f"  - GET  /api/infer/<exam_id>      获取推断结果")
    print(f"  - GET  /api/patient/<patient_id>/alerts  获取患者告警")
    print(f"  - GET  /api/stats/overview       获取统计摘要")
    print(f"  - POST /api/confirm/<exam_id>    确认告警")
    print(f"  - GET  /api/infer/<exam_id>/curve  获取后验概率曲线")
    print(f"  - GET  /api/departments/<dept>/stats  科室统计")
    print(f"  - GET  /api/exam-types/<type>/stats   检查类型统计")
    print(f"  - GET  /api/prior-distributions      先验分布参数")
    print(f"=" * 60)
    print(f"按 Ctrl+C 停止服务")
    print(f"=" * 60)

    app.run(
        host=args.host,
        port=args.port,
        debug=args.debug
    )


if __name__ == "__main__":
    main()
