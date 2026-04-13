# 影像危急值贝叶斯推断系统

用贝叶斯更新推断影像危急值（颅内出血、主动脉夹层等）「已出具但未确认处理」的概率，当后验概率超过阈值时主动提醒开单医生。

## 背景与问题

在影像科工作中，危急值（如颅内出血、主动脉夹层）从出具到临床确认之间往往存在延迟。若医生未能及时关注，可能延误患者救治。本系统通过贝叶斯推断，量化每个未确认危急值的「被遗忘风险」，在概率超过阈值时主动推送提醒。

## 技术架构

```
┌─────────────────────────────────────────────────────────────┐
│                        CLI (TypeScript)                      │
│   check / list / stats / confirm / export                   │
└─────────────────────────┬───────────────────────────────────┘
                          │ HTTP
┌─────────────────────────▼───────────────────────────────────┐
│                    Flask REST API                            │
│  /api/alerts  /api/infer/<id>  /api/stats/overview           │
└─────────────────────────┬───────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────┐
│                   Python 推断引擎                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐           │
│  │ 数据适配层   │  │ 贝叶斯引擎   │  │ 告警引擎     │           │
│  │ LIS/HIS    │  │ 先验/后验   │  │ 规则/触发   │           │
│  └─────────────┘  └─────────────┘  └─────────────┘           │
└─────────────────────────────────────────────────────────────┘
```

## 核心模块

| 模块 | 技术栈 | 说明 |
|------|--------|------|
| 数据适配层 | Python / pandas | LIS/HIS 数据读取、对齐、查询 |
| 贝叶斯推断引擎 | Python / scipy | 先验拟合、后验概率计算 |
| 告警规则引擎 | Python / YAML | 阈值配置、告警生成 |
| Flask REST API | Python / Flask | 供 CLI 和 Web 调用 |
| TypeScript CLI | Node.js / TypeScript | 命令行交互工具 |
| Web 可视化看板 | HTML / JS / Chart.js | 实时监控面板 |

## 技术栈

- **Python**: 3.9+, scipy, numpy, pandas, flask, flask-cors, pyyaml, python-dotenv
- **TypeScript/Node.js**: ES2020, TypeScript, commander.js, axios, chalk
- **前端**: HTML5, Chart.js, 暗色医疗风格

## 快速开始

### 1. 安装 Python 依赖

```bash
cd imaging-critical-value-bayes
pip install -r requirements.txt
```

### 2. 安装 Node.js CLI 依赖

```bash
cd cli
npm install
npm link  # 链接本地命令
```

### 3. 生成模拟数据

```bash
python -m src.data_adapter.lis_generator --n 100 --output data
python -m src.data_adapter.his_generator --confirm-rate 0.7 --output data
```

### 4. 运行贝叶斯推断

```bash
python -m src.bayes_engine.inferencer
```

### 5. 启动 Flask API

```bash
python api/run.py --port 5000
```

### 6. 使用 CLI

```bash
# 查看所有告警
imaging-cv-alert list

# 查看统计概览
imaging-cv-alert stats

# 按科室筛选
imaging-cv-alert list --dept radiology

# 确认某条告警
imaging-cv-alert confirm --exam-id EXAM001
```

### 7. 访问 Web 看板

打开浏览器访问 http://localhost:5000/

## CLI 命令参考

| 命令 | 说明 |
|------|------|
| `check` | 检查当前告警状态 |
| `list` | 列出所有告警（支持科室/风险等级筛选） |
| `stats` | 显示统计概览 |
| `confirm` | 确认某条告警 |
| `export` | 导出告警为 CSV/JSON |

## API 接口文档

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/health` | GET | 健康检查 |
| `/api/alerts` | GET | 获取告警列表 |
| `/api/infer/<exam_id>` | GET | 获取推断结果 |
| `/api/patient/<patient_id>/alerts` | GET | 获取患者告警 |
| `/api/stats/overview` | GET | 全局统计 |
| `/api/confirm/<exam_id>` | POST | 确认告警 |

## 配置说明

环境变量（详见 `.env.example`）：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `DATA_DIR` | `./data` | 数据目录 |
| `API_PORT` | `5000` | API 端口 |
| `ALERT_THRESHOLD` | `0.3` | 告警阈值 |
| `PRIOR_DIR` | `./data/priors` | 先验参数目录 |

告警规则配置：`src/alert_engine/rules.yaml`

## 算法说明

### 贝叶斯推断

1. **先验分布**：用历史已确认数据拟合每类检查的确认延迟分布（指数或对数正态）
2. **似然**：确认延迟的分布概率密度
3. **后验**：P(未确认|t) ∝ P(t|未确认) × P(未确认)
4. **风险等级**：低(<0.2) / 中(0.2-0.4) / 高(0.4-0.7) / 极高(>0.7)

### 告警触发

- 后验概率 > 科室阈值
- 已等待时间 > 最小等待时间（默认 15 分钟）

## 项目结构

```
imaging-critical-value-bayes/
├── README.md
├── .gitignore
├── buymeacoffee.png
├── requirements.txt
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── data_adapter/
│   │   ├── lis_generator.py
│   │   ├── his_generator.py
│   │   ├── csv_reader.py
│   │   ├── joiner.py
│   │   ├── query.py
│   │   └── repository.py
│   ├── bayes_engine/
│   │   ├── prior.py
│   │   ├── posterior.py
│   │   └── inferencer.py
│   └── alert_engine/
│       ├── rules.yaml
│       ├── rule_loader.py
│       ├── alert.py
│       ├── trigger.py
│       └── formatter.py
├── api/
│   ├── __init__.py
│   ├── main.py
│   └── run.py
├── cli/
│   ├── package.json
│   ├── tsconfig.json
│   └── src/
│       ├── index.ts
│       ├── api-client.ts
│       ├── commands/
│       └── formatters/
├── templates/
│   ├── index.html
│   └── static/
│       ├── css/dashboard.css
│       └── js/dashboard.js
└── data/
    ├── README.md
    └── priors/
```

## 适用场景

- 影像科危急值管理
- 医院信息科集成监控
- 医务处质量控制追踪

## License

MIT

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
