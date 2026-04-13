# 影像危急值贝叶斯推断系统 - CLI

TypeScript/Node.js 命令行工具，用于查询和管理影像危急值告警。

## 安装

```bash
cd cli
npm install
npm link  # 链接本地命令
```

## 配置

创建 `.env` 文件（参考 `.env.example`）：

```
API_BASE_URL=http://localhost:5000
```

## 命令

### `check` - 检查告警状态

```bash
imaging-cv-alert check [options]
```

**选项：**
- `--threshold <value>` - 告警阈值（默认 0.3）
- `--dept <name>` - 科室名称筛选
- `--window <minutes>` - 时间窗口（分钟，默认 60）

### `list` - 列出告警

```bash
imaging-cv-alert list [options]
```

**选项：**
- `--dept <name>` - 科室名称筛选
- `--risk <level>` - 风险等级筛选（low/medium/high/critical）
- `--format <type>` - 输出格式（table/json，默认 table）

### `stats` - 统计概览

```bash
imaging-cv-alert stats
```

显示全局告警统计：未确认总数、各风险等级分布、科室分布等。

### `confirm` - 确认告警

```bash
imaging-cv-alert confirm --exam-id <exam_id>
```

**选项：**
- `--exam-id <id>` - 检查ID（必填）

标记某条危急值已确认处理。

### `export` - 导出告警

```bash
imaging-cv-alert export [options]
```

**选项：**
- `--format <type>` - 导出格式（csv/json，默认 csv）
- `--output <path>` - 输出文件路径（默认 ./alerts_export.csv）

## 示例

```bash
# 查看所有告警
imaging-cv-alert list

# 查看统计
imaging-cv-alert stats

# 按科室筛选（放射科）
imaging-cv-alert list --dept 放射科

# 查看高风险告警
imaging-cv-alert list --risk high

# 确认某条告警
imaging-cv-alert confirm --exam-id EX4E3D229CCA7D

# 导出为 JSON
imaging-cv-alert export --format json --output ./alerts.json
```

## 依赖

- Node.js 16+
- axios - HTTP 客户端
- commander - CLI 框架
- chalk - 彩色输出
- dotenv - 环境变量
