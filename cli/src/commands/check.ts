/**
 * check command - Check alerts with optional filters
 */

import { Command } from "commander";
import { ApiClient, Alert } from "../api-client";
import chalk from "chalk";

export function registerCheckCommand(program: Command): void {
  const check = new Command("check")
    .description("检查影像危急值告警（支持阈值、科室、时间窗口过滤）")
    .option("-t, --threshold <number>", "后验概率阈值（0-1），仅显示超过该阈值的告警")
    .option("-d, --dept <name>", "按科室名称过滤")
    .option("-w, --window <minutes>", "时间窗口（分钟），仅显示最近N分钟内的告警", parseInt)
    .option("--risk <level>", "按风险等级过滤（low/medium/high/critical）")
    .option("--json", "输出JSON格式", false)
    .action(async (options) => {
      const client = new ApiClient();

      try {
        // Fetch health check first
        const health = await client.getHealth();
        console.log(chalk.gray(`连接状态: ${health.status} v${health.version}`));

        // Build params
        const params: Parameters<typeof client.getAlerts>[0] = {};
        if (options.threshold !== undefined) {
          params.threshold = parseFloat(options.threshold);
        }
        if (options.dept) {
          params.dept = options.dept;
        }
        if (options.window !== undefined) {
          params.windowMinutes = options.window;
        }
        if (options.risk) {
          params.riskLevel = options.risk;
        }

        const response = await client.getAlerts(params);

        if (response.alerts.length === 0) {
          console.log(chalk.yellow("未发现符合条件的数据"));
          return;
        }

        console.log(
          chalk.bold(`\n发现 ${response.total} 条告警\n`)
        );

        if (options.json) {
          console.log(JSON.stringify(response, null, 2));
          return;
        }

        // Table header
        const header =
          chalk.gray("│ ID │ 患者 │ 检查类型 │ 科室 │ 医生 │ 后验概率 │ 风险 │ 等待(分) │") +
          "\n" +
          chalk.gray("├─────┼──────┼────────┼──────┼──────┼──────────┼──────┼──────────┤");

        console.log(header);

        for (const alert of response.alerts) {
          const probColor =
            alert.risk_level === "critical"
              ? chalk.red
              : alert.risk_level === "high"
              ? chalk.yellow
              : alert.risk_level === "medium"
              ? chalk.blue
              : chalk.green;

          const riskLabel =
            alert.risk_level === "critical"
              ? chalk.red("极高")
              : alert.risk_level === "high"
              ? chalk.yellow("高")
              : alert.risk_level === "medium"
              ? chalk.blue("中")
              : chalk.green("低");

          const row =
            `│ ${chalk.white(alert.exam_id.substring(0, 8))} ` +
            `│ ${chalk.white(alert.patient_id.substring(0, 4))} ` +
            `│ ${chalk.white(alert.exam_type.substring(0, 6))} ` +
            `│ ${chalk.white(alert.dept_name.substring(0, 4))} ` +
            `│ ${chalk.white((alert.doctor_name || alert.doctor_id).substring(0, 4))} ` +
            `│ ${probColor(alert.posterior_prob.toFixed(3))} ` +
            `│ ${riskLabel} ` +
            `│ ${chalk.white(alert.elapsed_minutes.toString().padStart(6))} │`;

          console.log(row);
        }

        console.log(chalk.gray("└─────┴──────┴────────┴──────┴──────┴──────────┴──────┴──────────┘"));
      } catch (error: unknown) {
        const message = error instanceof Error ? error.message : String(error);
        console.error(chalk.red(`\n错误: ${message}`));
        process.exit(1);
      }
    });

  program.addCommand(check);
}
