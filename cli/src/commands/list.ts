/**
 * list command - List alerts with table output and filtering
 */

import { Command } from "commander";
import { ApiClient, Alert } from "../api-client";
import chalk from "chalk";

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function severityColor(level: string): (str: string) => string {
  switch (level) {
    case "critical":
      return chalk.red;
    case "high":
      return chalk.yellow;
    case "medium":
      return chalk.blue;
    default:
      return chalk.green;
  }
}

function riskLabel(level: string): string {
  switch (level) {
    case "critical":
      return chalk.red("极高");
    case "high":
      return chalk.yellow("高");
    case "medium":
      return chalk.blue("中");
    default:
      return chalk.green("低");
  }
}

function formatAlertTable(alerts: Alert[]): void {
  // Header
  const header =
    chalk.gray(" Exam ID    │ Patient │ Exam Type  │ Dept  │ Doctor │ P(未确认) │ Risk  │ Wait(m) │ Confirmed") +
    "\n" +
    chalk.gray("────────────┼─────────┼────────────┼───────┼────────┼───────────┼───────┼─────────┼─────────");

  console.log(header);

  for (const alert of alerts) {
    const probColor = severityColor(alert.risk_level);
    const risk = riskLabel(alert.risk_level);
    const confirmed = alert.confirmed_at
      ? chalk.green("是")
      : chalk.gray("否");

    const row =
      ` ${chalk.white(alert.exam_id.substring(0, 12))} ` +
      `│ ${chalk.white(alert.patient_id.substring(0, 7))} ` +
      `│ ${chalk.white(alert.exam_type.substring(0, 10))} ` +
      `│ ${chalk.white(alert.dept_name.substring(0, 5))} ` +
      `│ ${chalk.white((alert.doctor_name || alert.doctor_id || "N/A").substring(0, 6))} ` +
      `│ ${probColor(alert.posterior_prob.toFixed(3).padStart(7))} ` +
      `│ ${risk} ` +
      `│ ${chalk.white(alert.elapsed_minutes.toString().padStart(7))} ` +
      `│ ${confirmed}`;

    console.log(row);
  }

  console.log(chalk.gray("────────────┴─────────┴────────────┴───────┴────────┴───────────┴───────┴─────────┴─────────"));
}

export function registerListCommand(program: Command): void {
  const list = new Command("list")
    .description("列出告警列表（支持按科室、风险等级过滤，表格输出）")
    .option("-d, --dept <name>", "按科室名称过滤")
    .option("-r, --risk <level>", "按风险等级过滤（low/medium/high/critical）")
    .option("-f, --format <format>", "输出格式（table/json）", "table")
    .option("-t, --threshold <number>", "后验概率阈值")
    .option("-w, --window <minutes>", "时间窗口（分钟）", parseInt)
    .action(async (options) => {
      const client = new ApiClient();

      try {
        const health = await client.getHealth();
        console.log(chalk.gray(`API: ${health.status} | v${health.version}\n`));

        const params: Parameters<typeof client.getAlerts>[0] = {};
        if (options.dept) {
          params.dept = options.dept;
        }
        if (options.risk) {
          params.riskLevel = options.risk;
        }
        if (options.threshold !== undefined) {
          params.threshold = parseFloat(options.threshold);
        }
        if (options.window !== undefined) {
          params.windowMinutes = options.window;
        }

        const response = await client.getAlerts(params);

        if (response.alerts.length === 0) {
          console.log(chalk.yellow("未发现告警数据"));
          return;
        }

        if (options.format === "json") {
          console.log(JSON.stringify(response, null, 2));
          return;
        }

        console.log(chalk.bold(`\n告警列表（共 ${response.total} 条）\n`));
        formatAlertTable(response.alerts);
        console.log();
      } catch (error: unknown) {
        const message = error instanceof Error ? error.message : String(error);
        console.error(chalk.red(`\n错误: ${message}`));
        process.exit(1);
      }
    });

  program.addCommand(list);
}
