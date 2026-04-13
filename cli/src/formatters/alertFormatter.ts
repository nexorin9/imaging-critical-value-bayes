/**
 * CLI Color Output Formatters
 * Provides colorful CLI output for alerts, statistics, and visualizations
 */

import chalk from "chalk";
import { Alert, Stats, InferCurvePoint } from "../api-client";

/**
 * Get chalk color based on alert severity level
 */
export function severityColor(level: string): typeof chalk.green {
  switch (level.toLowerCase()) {
    case "critical":
      return chalk.bold.red;
    case "high":
      return chalk.red;
    case "medium":
      return chalk.yellow;
    case "low":
      return chalk.green;
    default:
      return chalk.gray;
  }
}

/**
 * Get risk level display text with color
 */
export function riskLevelText(level: string): string {
  const color = severityColor(level);
  const labels: Record<string, string> = {
    critical: "⚡ 极危",
    high: "🔴 高危",
    medium: "🟡 中危",
    low: "🟢 低危",
  };
  return color(labels[level] || level);
}

/**
 * Pad string to fixed width (right-aligned for numbers, left-aligned for text)
 */
function pad(str: string, width: number, align: "left" | "right" = "left"): string {
  const s = String(str);
  if (s.length >= width) return s.substring(0, width);
  const padding = " ".repeat(width - s.length);
  return align === "right" ? padding + s : s + padding;
}

/**
 * Format elapsed minutes to human readable string
 */
function formatElapsed(minutes: number): string {
  if (minutes < 60) return `${Math.round(minutes)}分钟`;
  const hours = Math.floor(minutes / 60);
  const mins = Math.round(minutes % 60);
  if (hours < 24) return `${hours}小时${mins > 0 ? `${mins}分钟` : ""}`;
  const days = Math.floor(hours / 24);
  const remainingHours = hours % 24;
  return `${days}天${remainingHours > 0 ? `${remainingHours}小时` : ""}`;
}

/**
 * Format posterior probability as percentage string
 */
function formatProb(prob: number): string {
  return `${(prob * 100).toFixed(1)}%`;
}

/**
 * Format a single alert as a table row
 */
export function formatAlertRow(alert: Alert): string {
  const color = severityColor(alert.risk_level);
  const probStr = formatProb(alert.posterior_prob);
  const elapsedStr = formatElapsed(alert.elapsed_minutes);

  return [
    color(pad(alert.exam_id, 12)),
    pad(alert.patient_id, 10),
    pad(alert.exam_type, 10),
    pad(alert.dept_name, 8),
    pad(alert.doctor_name || alert.doctor_id, 8),
    color(pad(probStr, 7)),
    riskLevelText(alert.risk_level),
    pad(elapsedStr, 10),
  ].join(" │ ");
}

/**
 * Format alerts as an aligned ASCII table
 */
export function formatAlertTable(alerts: Alert[]): string {
  if (alerts.length === 0) {
    return chalk.gray("  (无告警记录)") + "\n";
  }

  // Header
  const headerColor = chalk.bold.cyan;
  const headers = [
    headerColor(pad("检查ID", 12)),
    headerColor(pad("患者ID", 10)),
    headerColor(pad("检查类型", 10)),
    headerColor(pad("科室", 8)),
    headerColor(pad("医生", 8)),
    headerColor(pad("后验概率", 9)),
    headerColor(pad("风险等级", 10)),
    headerColor(pad("等待时间", 10)),
  ];

  const separator = "═".repeat(12 + 1) + "╪" +
    "═".repeat(10 + 1) + "╪" +
    "═".repeat(10 + 1) + "╪" +
    "═".repeat(8 + 1) + "╪" +
    "═".repeat(8 + 1) + "╪" +
    "═".repeat(9 + 1) + "╪" +
    "═".repeat(10 + 1) + "╪" +
    "═".repeat(10 + 1);

  const topBorder = chalk.cyan("╔" + separator + "╗");
  const headerRow = chalk.cyan("║") + headers.join(chalk.cyan("║")) + chalk.cyan("║");
  const middleBorder = chalk.cyan("╠" + separator + "╣");
  const bottomBorder = chalk.cyan("╚" + separator + "╝");

  const rows = alerts.map((alert) => {
    const color = severityColor(alert.risk_level);
    const probStr = formatProb(alert.posterior_prob);
    const elapsedStr = formatElapsed(alert.elapsed_minutes);

    return [
      color(pad(alert.exam_id, 12)),
      pad(alert.patient_id, 10),
      pad(alert.exam_type, 10),
      pad(alert.dept_name, 8),
      pad(alert.doctor_name || alert.doctor_id, 8),
      color(pad(probStr, 9)),
      riskLevelText(alert.risk_level),
      pad(elapsedStr, 10),
    ].join(chalk.cyan(" │ "));
  });

  return [
    topBorder,
    headerRow,
    middleBorder,
    ...rows.map((row) => chalk.cyan("║") + row + chalk.cyan("║")),
    bottomBorder,
  ].join("\n");
}

/**
 * Format statistics as ASCII bar chart
 */
export function formatStats(stats: Stats): string {
  const lines: string[] = [];

  // Title
  lines.push(chalk.bold.cyan("\n  ═══ 统计概览 ═══\n"));

  // Total alerts
  lines.push(chalk.white("  未处理告警总数: ") + chalk.bold.yellow(String(stats.unhandled)));
  lines.push(chalk.white("  已处理告警数: ") + chalk.green(String(stats.handled)));
  lines.push(chalk.white("  全部告警数: ") + chalk.cyan(String(stats.total)));
  lines.push("");

  // Risk distribution bar
  lines.push(chalk.bold.white("  风险等级分布:"));
  const riskLevels = ["critical", "high", "medium", "low"];
  const riskLabels: Record<string, string> = {
    critical: "极危",
    high: "高危",
    medium: "中危",
    low: "低危",
  };
  const riskColors: Record<string, chalk.Chalk> = {
    critical: chalk.bold.red,
    high: chalk.red,
    medium: chalk.yellow,
    low: chalk.green,
  };

  const maxRiskCount = Math.max(...riskLevels.map((l) => stats.risk_distribution[l] || 0), 1);
  const barWidth = 30;

  for (const level of riskLevels) {
    const count = stats.risk_distribution[level] || 0;
    const barLen = Math.round((count / maxRiskCount) * barWidth);
    const bar = "█".repeat(barLen) + "░".repeat(barWidth - barLen);
    lines.push(
      `  ${riskColors[level](pad(riskLabels[level], 4))} │ ${riskColors[level](bar)} ${String(count).padStart(3)}`
    );
  }

  lines.push("");

  // Department distribution bar
  if (Object.keys(stats.dept_distribution).length > 0) {
    lines.push(chalk.bold.white("  科室分布:"));
    const depts = Object.entries(stats.dept_distribution)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 5);
    const maxDeptCount = Math.max(...depts.map(([, c]) => c), 1);

    for (const [dept, count] of depts) {
      const barLen = Math.round((count / maxDeptCount) * barWidth);
      const bar = "█".repeat(barLen) + "░".repeat(barWidth - barLen);
      lines.push(
        `  ${chalk.cyan(pad(dept, 10))} │ ${chalk.cyan(bar)} ${String(count).padStart(3)}`
      );
    }
  }

  lines.push("");

  // Score info
  if (stats.avg_score !== undefined && stats.max_score !== undefined) {
    lines.push(
      chalk.white("  平均告警分数: ") + chalk.yellow(stats.avg_score.toFixed(2))
    );
    lines.push(
      chalk.white("  最高告警分数: ") + chalk.red(stats.max_score.toFixed(2))
    );
  }

  lines.push(chalk.cyan("\n  ════════════════════\n"));

  return lines.join("\n");
}

/**
 * Format progress bar
 */
export function formatProgress(
  label: string,
  current: number,
  total: number,
  width: number = 30
): string {
  const percentage = total > 0 ? Math.min(current / total, 1) : 0;
  const filled = Math.round(percentage * width);
  const empty = width - filled;

  const bar = "█".repeat(filled) + "░".repeat(empty);
  const percentStr = `${(percentage * 100).toFixed(0)}%`;

  const color = percentage >= 1 ? chalk.green : percentage >= 0.5 ? chalk.yellow : chalk.cyan;

  return `${chalk.white(label)} ${color(bar)} ${color(percentStr)} ${chalk.gray(`(${current}/${total})`)}`;
}

/**
 * Format posterior probability timeline as ASCII chart
 */
export function formatTimeline(curve: InferCurvePoint[]): string {
  if (curve.length === 0) {
    return chalk.gray("  (无时间序列数据)");
  }

  const lines: string[] = [];
  lines.push(chalk.bold.cyan("\n  ═══ 后验概率变化曲线 ═══\n"));

  // Chart dimensions
  const chartHeight = 10;
  const chartWidth = 50;

  // Find max values
  const maxTime = Math.max(...curve.map((p) => p.time_minutes));
  const maxProb = 1.0; // Probability is always 0-1

  // Create grid
  const grid: string[][] = Array(chartHeight)
    .fill(null)
    .map(() => Array(chartWidth).fill(" "));

  // Plot points
  for (const point of curve) {
    const x = Math.min(
      chartWidth - 1,
      Math.round((point.time_minutes / maxTime) * (chartWidth - 1))
    );
    const y = Math.min(
      chartHeight - 1,
      Math.round((1 - point.prob / maxProb) * (chartHeight - 1))
    );
    grid[y][x] = "█";
  }

  // Draw Y-axis labels
  const yLabels = ["100%", "80%", "60%", "40%", "20%", "0%"];
  const yLabelWidth = 7;

  for (let i = 0; i < chartHeight; i++) {
    const yLabelIdx = Math.round((chartHeight - 1 - i) * (yLabels.length - 1) / (chartHeight - 1));
    const yLabel = yLabels[yLabelIdx];
    const row = grid[i].join("");
    lines.push(
      chalk.cyan(pad(yLabel, yLabelWidth)) + " │ " + chalk.white(row)
    );
  }

  // Draw X-axis
  lines.push(
    chalk.cyan(pad("", yLabelWidth)) + " └──" + "─".repeat(chartWidth)
  );

  // X-axis labels
  const xLabels = ["0", formatTimeLabel(maxTime)];
  const xLabelY = chalk.cyan(pad("", yLabelWidth)) + "    ";
  const label0Pos = chalk.cyan(pad("0", 4));
  const labelMaxPos = chalk.cyan(pad(formatTimeLabel(maxTime), 4));
  lines[lines.length - 1] = xLabelY + "    " + label0Pos + " ".repeat(chartWidth - 12) + labelMaxPos;

  // Legend
  lines.push("");
  lines.push(
    `  ${chalk.cyan("█")} 后验概率  ${chalk.gray("(时间单位: 分钟)")}`
  );
  lines.push(chalk.cyan("\n  ═══════════════════════════\n"));

  return lines.join("\n");
}

/**
 * Format time label for X-axis
 */
function formatTimeLabel(minutes: number): string {
  if (minutes < 60) return `${Math.round(minutes)}m`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h`;
  const days = Math.floor(hours / 24);
  return `${days}d`;
}

/**
 * Format a compact alert summary for display
 */
export function formatAlertSummary(alert: Alert): string {
  const color = severityColor(alert.risk_level);
  const probStr = formatProb(alert.posterior_prob);
  const elapsedStr = formatElapsed(alert.elapsed_minutes);

  return [
    color("●"),
    chalk.white(`${alert.exam_type}`),
    chalk.gray("@"),
    chalk.cyan(alert.dept_name),
    "-",
    color(probStr),
    riskLevelText(alert.risk_level),
    chalk.gray(`(${elapsedStr})`),
  ].join(" ");
}
