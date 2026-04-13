# Flask REST API 主应用
# 提供影像危急值贝叶斯推断系统的REST API接口

import os
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any

from flask import Flask, jsonify, request, render_template
from flask_cors import CORS

from api.templates_setup import setup_templates_and_static

# 添加项目根目录到 path
sys_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if sys_path not in os.sys.path:
    os.sys.path.insert(0, sys_path)

from src.config import config
from src.alert_engine import (
    RuleLoader,
    AlertRecord,
    generate_alerts,
    alert_summary,
)
from src.alert_engine.trigger import calculate_alert_from_inference


# 内存中存储已确认的告警
confirmed_alerts: Dict[str, str] = {}  # exam_id -> confirmed_at


def create_app() -> Flask:
    """创建并配置Flask应用"""
    app = Flask(__name__)

    # 配置模板和静态文件路径
    setup_templates_and_static(app)

    # 启用CORS
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # 加载推断结果
    inference_results = _load_inference_results()

    # 加载规则
    rule_loader = _create_rule_loader()

    # 注册路由
    _register_routes(app, inference_results, rule_loader)

    return app


def _load_inference_results() -> Dict[str, Any]:
    """加载推断结果"""
    results_path = config.INFERENCE_RESULTS_PATH
    if not results_path.exists():
        # 尝试从data目录加载
        data_dir = Path(__file__).parent.parent / "data"
        results_path = data_dir / "inference_results.json"

    if results_path.exists():
        with open(results_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"results": [], "generated_at": None, "total_unconfirmed": 0}


def _create_rule_loader() -> RuleLoader:
    """创建规则加载器"""
    rules_path = Path(__file__).parent.parent / "src" / "alert_engine" / "rules.yaml"
    return RuleLoader(str(rules_path))


def _register_routes(
    app: Flask,
    inference_data: Dict[str, Any],
    rule_loader: RuleLoader
) -> None:
    """注册所有API路由"""

    # 主页 - 返回Web看板
    @app.route("/", methods=["GET"])
    def index():
        """渲染Web看板主页"""
        return render_template("index.html")

    # 健康检查
    @app.route("/api/health", methods=["GET"])
    def health_check():
        """健康检查接口"""
        return jsonify({
            "status": "ok",
            "version": "1.0.0",
            "timestamp": datetime.now().isoformat()
        })

    # 获取告警列表
    @app.route("/api/alerts", methods=["GET"])
    def get_alerts():
        """
        获取告警列表
        Query params:
            - threshold: float, 告警阈值（可选，默认0.3）
            - dept: str, 科室名称过滤（可选）
            - window_minutes: int, 时间窗口（分钟，可选）
            - risk_level: str, 风险等级过滤（可选）
        """
        threshold = float(request.args.get("threshold", config.ALERT_THRESHOLD))
        dept = request.args.get("dept", "")
        window_minutes = int(request.args.get("window_minutes", 0))
        risk_level = request.args.get("risk_level", "")

        # 从推断结果生成告警
        results = inference_data.get("results", [])
        all_alerts = generate_alerts(results, rule_loader)

        # 过滤已确认的
        filtered_alerts = [
            a for a in all_alerts
            if a.exam_id not in confirmed_alerts
        ]

        # 按科室过滤
        if dept:
            filtered_alerts = [
                a for a in filtered_alerts
                if dept.lower() in a.dept_name.lower()
            ]

        # 按时间窗口过滤
        if window_minutes > 0:
            filtered_alerts = [
                a for a in filtered_alerts
                if a.elapsed_minutes >= window_minutes
            ]

        # 按风险等级过滤
        if risk_level:
            filtered_alerts = [
                a for a in filtered_alerts
                if a.risk_level == risk_level
            ]

        # 按阈值过滤
        filtered_alerts = [
            a for a in filtered_alerts
            if a.posterior_prob >= threshold
        ]

        return jsonify({
            "total": len(filtered_alerts),
            "alerts": [a.to_dict() for a in filtered_alerts]
        })

    # 获取指定检查的贝叶斯推断结果
    @app.route("/api/infer/<exam_id>", methods=["GET"])
    def get_infer_result(exam_id: str):
        """获取指定检查的贝叶斯推断结果"""
        results = inference_data.get("results", [])

        for result in results:
            if result.get("exam_id") == exam_id:
                return jsonify({
                    "found": True,
                    "result": result
                })

        return jsonify({
            "found": False,
            "exam_id": exam_id,
            "message": "未找到该检查的推断结果"
        }), 404

    # 获取某患者所有告警
    @app.route("/api/patient/<patient_id>/alerts", methods=["GET"])
    def get_patient_alerts(patient_id: str):
        """获取某患者的所有告警"""
        results = inference_data.get("results", [])
        all_alerts = generate_alerts(results, rule_loader)

        # 过滤该患者的告警（排除已确认的）
        patient_alerts = [
            a for a in all_alerts
            if a.patient_id == patient_id and a.exam_id not in confirmed_alerts
        ]

        return jsonify({
            "patient_id": patient_id,
            "total": len(patient_alerts),
            "alerts": [a.to_dict() for a in patient_alerts]
        })

    # 获取全局统计摘要
    @app.route("/api/stats/overview", methods=["GET"])
    def get_stats_overview():
        """获取全局统计摘要"""
        results = inference_data.get("results", [])
        all_alerts = generate_alerts(results, rule_loader)

        # 排除已确认的
        active_alerts = [
            a for a in all_alerts
            if a.exam_id not in confirmed_alerts
        ]

        # 生成统计摘要
        stats = alert_summary(active_alerts)

        # 添加额外统计信息
        stats["total_inference_records"] = len(results)
        stats["total_unconfirmed"] = inference_data.get("total_unconfirmed", 0)
        stats["total_confirmed"] = len(confirmed_alerts)
        stats["generated_at"] = inference_data.get("generated_at")

        return jsonify(stats)

    # 确认某条告警
    @app.route("/api/confirm/<exam_id>", methods=["POST"])
    def confirm_alert(exam_id: str):
        """
        确认某条告警
        更新内存中的确认状态
        """
        confirmed_at = datetime.now().isoformat()
        confirmed_alerts[exam_id] = confirmed_at

        return jsonify({
            "success": True,
            "exam_id": exam_id,
            "confirmed_at": confirmed_at,
            "message": "告警已确认"
        })

    # 获取后验概率时间序列
    @app.route("/api/infer/<exam_id>/curve", methods=["GET"])
    def get_infer_curve(exam_id: str):
        """获取指定检查的后验概率随时间变化的时间序列数据"""
        results = inference_data.get("results", [])

        for result in results:
            if result.get("exam_id") == exam_id:
                # 生成时间序列数据
                elapsed = result.get("elapsed_minutes", 0)
                posterior = result.get("posterior_prob", 0)

                # 生成时间点（从0到当前流逝时间的10个点）
                time_points = []
                for i in range(11):
                    t = (elapsed / 10) * i
                    # 简化计算：假设后验概率随时间线性增长到当前值
                    prob = min(1.0, posterior * (i / 10)) if i > 0 else 0
                    time_points.append({
                        "time_minutes": round(t, 1),
                        "prob": round(prob, 4)
                    })

                return jsonify({
                    "found": True,
                    "exam_id": exam_id,
                    "current_elapsed": elapsed,
                    "current_prob": posterior,
                    "curve": time_points
                })

        return jsonify({
            "found": False,
            "exam_id": exam_id,
            "message": "未找到该检查的推断结果"
        }), 404

    # 获取科室详细统计
    @app.route("/api/departments/<dept_name>/stats", methods=["GET"])
    def get_dept_stats(dept_name: str):
        """获取某科室的详细统计"""
        results = inference_data.get("results", [])
        all_alerts = generate_alerts(results, rule_loader)

        # 过滤该科室的告警
        dept_alerts = [
            a for a in all_alerts
            if dept_name.lower() in a.dept_name.lower()
            and a.exam_id not in confirmed_alerts
        ]

        if not dept_alerts:
            return jsonify({
                "dept_name": dept_name,
                "total": 0,
                "message": "该科室无活跃告警"
            })

        # 生成该科室统计
        stats = alert_summary(dept_alerts)

        return jsonify({
            "dept_name": dept_name,
            **stats
        })

    # 获取检查类型统计
    @app.route("/api/exam-types/<exam_type>/stats", methods=["GET"])
    def get_exam_type_stats(exam_type: str):
        """获取某检查类型的统计"""
        results = inference_data.get("results", [])
        all_alerts = generate_alerts(results, rule_loader)

        # 过滤该检查类型的告警
        exam_alerts = [
            a for a in all_alerts
            if exam_type.lower() in a.exam_type.lower()
            and a.exam_id not in confirmed_alerts
        ]

        if not exam_alerts:
            return jsonify({
                "exam_type": exam_type,
                "total": 0,
                "message": "该检查类型无活跃告警"
            })

        # 生成该检查类型统计
        stats = alert_summary(exam_alerts)

        return jsonify({
            "exam_type": exam_type,
            **stats
        })

    # 获取当前已加载的先验分布参数
    @app.route("/api/prior-distributions", methods=["GET"])
    def get_prior_distributions():
        """获取当前已加载的先验分布参数"""
        priors = inference_data.get("priors_summary", {})

        return jsonify({
            "priors": priors
        })

    # 错误处理
    @app.errorhandler(Exception)
    def handle_error(error):
        """全局异常处理"""
        return jsonify({
            "error": str(error),
            "type": type(error).__name__
        }), 500


# 导出app供run.py使用
app = create_app()
