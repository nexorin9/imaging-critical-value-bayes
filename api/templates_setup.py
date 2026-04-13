# -*- coding: utf-8 -*-
"""
Jinja2模板引擎和静态文件路径初始化

负责配置Flask应用的模板路径和静态文件路径
"""

import os
from pathlib import Path
from flask import Flask


def setup_templates_and_static(app: Flask) -> None:
    """
    配置Flask应用的模板和静态文件路径

    模板位于项目根目录的 templates/ 文件夹
    静态文件位于 templates/static/ 文件夹

    Args:
        app: Flask应用实例
    """
    # 获取项目根目录（api/ 的上一级）
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)

    # 模板路径：project_root/templates
    templates_path = os.path.join(project_root, 'templates')

    # 静态文件路径：project_root/templates/static
    static_path = os.path.join(project_root, 'templates', 'static')

    # 配置Flask的template和static路径
    app.template_folder = templates_path
    app.static_folder = static_path
    app.static_url_path = '/static'


def get_project_root() -> Path:
    """获取项目根目录路径"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    return Path(os.path.dirname(current_dir))