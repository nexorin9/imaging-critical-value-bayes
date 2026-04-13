/**
 * export command - Export alerts to CSV or JSON file
 */

import { Command } from "commander";
import * as fs from "fs";
import * as path from "path";
import { ApiClient, Alert } from "../api-client";
import chalk from "chalk";

function alertsToCSV(alerts: Alert[]): string {
  const header = [
    "exam_id",
    "patient_id",
    "exam_type",
    "dept_name",
    "doctor_id",
    "doctor_name",
    "posterior_prob",
    "risk_level",
    "severity_score",
    "issued_at",
    "elapsed_minutes",
    "message",
    "alert_time",
    "critical_value",
    "dept_priority",
    "exam_severity",
    "distribution",
    "confirmed_at",
  ];

  const rows = alerts.map((a) =>
    [
      a.exam_id,
      a.patient_id,
      a.exam_type,
      a.dept_name,
      a.doctor_id,
      a.doctor_name || "",
      a.posterior_prob.toString(),
      a.risk_level,
      a.severity_score.toString(),
      a.issued_at,
      a.elapsed_minutes.toString(),
      `"${a.message.replace(/"/g, '""')}"`,
      a.alert_time,
      a.critical_value,
      a.dept_priority.toString(),
      a.exam_severity.toString(),
      a.distribution,
      a.confirmed_at || "",
    ].join(",")
  );

  return [header.join(","), ...rows].join("\n");
}

export function registerExportCommand(program: Command): void {
  const exportCmd = new Command("export")
    .description("导出告警数据到 CSV 或 JSON 文件")
    .requiredOption("-f, --format <format>", "导出格式（csv 或 json）")
    .option("-o, --output <path>", "输出文件路径（不指定则输出到标准输出）")
    .option("-t, --threshold <number>", "后验概率阈值")
    .option("-d, --dept <name>", "按科室名称过滤")
    .option("-r, --risk <level>", "按风险等级过滤")
    .option("-w, --window <minutes>", "时间窗口（分钟）", parseInt)
    .action(async (options) => {
      const client = new ApiClient();
      const format = options.format.toLowerCase();

      if (format !== "csv" && format !== "json") {
        console.error(chalk.red("错误: 格式必须是 csv 或 json"));
        process.exit(1);
      }

      try {
        const health = await client.getHealth();
        console.log(chalk.gray(`API: ${health.status} | v${health.version}\n`));

        const params: Parameters<typeof client.getAlerts>[0] = {};
        if (options.threshold !== undefined) {
          params.threshold = parseFloat(options.threshold);
        }
        if (options.dept) {
          params.dept = options.dept;
        }
        if (options.risk) {
          params.riskLevel = options.risk;
        }
        if (options.window !== undefined) {
          params.windowMinutes = options.window;
        }

        const response = await client.getAlerts(params);

        if (response.alerts.length === 0) {
          console.log(chalk.yellow("无数据可导出"));
          return;
        }

        let content: string;
        let outputPath: string | undefined;

        if (format === "csv") {
          content = alertsToCSV(response.alerts);
        } else {
          content = JSON.stringify(response, null, 2);
        }

        if (options.output) {
          outputPath = path.resolve(options.output);
          const dir = path.dirname(outputPath);
          if (!fs.existsSync(dir)) {
            fs.mkdirSync(dir, { recursive: true });
          }
          fs.writeFileSync(outputPath, content, "utf-8");
          console.log(
            chalk.green(`✓ 导出成功`)
          );
          console.log(
            chalk.gray(`  文件: ${outputPath}`)
          );
          console.log(
            chalk.gray(`  记录数: ${response.alerts.length}`)
          );
        } else {
          console.log(content);
        }

        console.log();
      } catch (error: unknown) {
        const message = error instanceof Error ? error.message : String(error);
        console.error(chalk.red(`\n错误: ${message}`));
        process.exit(1);
      }
    });

  program.addCommand(exportCmd);
}
