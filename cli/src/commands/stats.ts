/**
 * stats command - Display global statistics overview
 */

import { Command } from "commander";
import { ApiClient, Stats } from "../api-client";
import chalk from "chalk";

function formatStats(stats: Stats): void {
  // Summary section
  console.log(chalk.bold("\n=== 全局统计概览 ===\n"));

  // Risk distribution
  console.log(chalk.cyan("【风险分布】"));
  const riskEntries = Object.entries(stats.risk_distribution || {});
  if (riskEntries.length === 0) {
    console.log(chalk.gray("  无数据"));
  } else {
    for (const [level, count] of riskEntries) {
      const color =
        level === "critical"
          ? chalk.red
          : level === "high"
          ? chalk.yellow
          : level === "medium"
          ? chalk.blue
          : chalk.green;
      const bar = "█".repeat(Math.min(count as number, 30));
      console.log(`  ${color(level.toUpperCase().padEnd(8))} ${color(bar)} ${chalk.white(count)}`);
    }
  }

  // Department distribution
  console.log(chalk.cyan("\n【科室分布】"));
  const deptEntries = Object.entries(stats.dept_distribution || {});
  if (deptEntries.length === 0) {
    console.log(chalk.gray("  无数据"));
  } else {
    const sortedDepts = deptEntries.sort((a, b) => (b[1] as number) - (a[1] as number));
    const maxCount = Math.max(...sortedDepts.map(([, v]) => v as number), 1);
    for (const [dept, count] of sortedDepts) {
      const barLen = Math.round(((count as number) / maxCount) * 25);
      const bar = "▓".repeat(barLen);
      console.log(
        `  ${chalk.white(dept.substring(0, 10).padEnd(10))} ${chalk.blue(bar)} ${chalk.white(count)}`
      );
    }
  }

  // Processing status
  console.log(chalk.cyan("\n【处理状态】"));
  const total = stats.total || 0;
  const unhandled = stats.unhandled || 0;
  const handled = stats.handled || 0;
  const unhandledPct = total > 0 ? ((unhandled / total) * 100).toFixed(1) : "0.0";
  const handledPct = total > 0 ? ((handled / total) * 100).toFixed(1) : "0.0";

  console.log(
    `  ${chalk.red("未处理")}: ${chalk.white(unhandled.toString().padStart(4))} (${chalk.red(unhandledPct + "%")})`
  );
  console.log(
    `  ${chalk.green("已处理")}: ${chalk.white(handled.toString().padStart(4))} (${chalk.green(handledPct + "%")})`
  );
  console.log(
    `  ${chalk.gray("合计")}:   ${chalk.white(total.toString().padStart(4))}`
  );

  // Score metrics
  if (stats.avg_score !== undefined || stats.max_score !== undefined) {
    console.log(chalk.cyan("\n【告警分数】"));
    if (stats.avg_score !== undefined) {
      console.log(`  ${chalk.gray("平均分")}: ${chalk.white(stats.avg_score.toFixed(2))}`);
    }
    if (stats.max_score !== undefined) {
      console.log(`  ${chalk.gray("最高分")}: ${chalk.white(stats.max_score.toFixed(2))}`);
    }
  }

  // Inference summary
  if (stats.total_inference_records !== undefined) {
    console.log(chalk.cyan("\n【推断统计】"));
    console.log(
      `  ${chalk.gray("推断记录总数")}: ${chalk.white(stats.total_inference_records.toString())}`
    );
    if (stats.total_unconfirmed !== undefined) {
      console.log(
        `  ${chalk.gray("未确认数")}:   ${chalk.red(stats.total_unconfirmed.toString())}`
      );
    }
    if (stats.total_confirmed !== undefined) {
      console.log(
        `  ${chalk.gray("已确认数")}:   ${chalk.green(stats.total_confirmed.toString())}`
      );
    }
  }

  if (stats.generated_at) {
    console.log(chalk.gray(`\n统计生成时间: ${stats.generated_at}`));
  }

  console.log();
}

export function registerStatsCommand(program: Command): void {
  const stats = new Command("stats")
    .description("显示全局统计概览（风险分布、科室分布、处理状态）")
    .action(async () => {
      const client = new ApiClient();

      try {
        const health = await client.getHealth();
        console.log(chalk.gray(`API: ${health.status} | v${health.version}\n`));

        const statsData = await client.getOverviewStats();
        formatStats(statsData);
      } catch (error: unknown) {
        const message = error instanceof Error ? error.message : String(error);
        console.error(chalk.red(`\n错误: ${message}`));
        process.exit(1);
      }
    });

  program.addCommand(stats);
}
