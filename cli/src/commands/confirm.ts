/**
 * confirm command - Confirm an alert
 */

import { Command } from "commander";
import { ApiClient } from "../api-client";
import chalk from "chalk";

export function registerConfirmCommand(program: Command): void {
  const confirm = new Command("confirm")
    .description("确认某条告警（标记为已处理）")
    .requiredOption("-e, --exam-id <examId>", "检查ID（exam_id）")
    .action(async (options) => {
      const client = new ApiClient();

      try {
        const health = await client.getHealth();
        console.log(chalk.gray(`API: ${health.status} | v${health.version}\n`));

        const examId = options.examId;
        console.log(chalk.cyan(`正在确认检查ID: ${examId} ...\n`));

        const result = await client.confirmAlert(examId);

        if (result.success) {
          console.log(chalk.green("✓ 确认成功"));
          console.log(chalk.gray(`  检查ID: ${result.exam_id}`));
          console.log(chalk.gray(`  确认时间: ${result.confirmed_at}`));
          console.log(chalk.gray(`  消息: ${result.message}`));
        } else {
          console.log(chalk.yellow("确认未成功"));
          console.log(chalk.gray(`  消息: ${result.message}`));
        }

        console.log();
      } catch (error: unknown) {
        const message = error instanceof Error ? error.message : String(error);
        console.error(chalk.red(`\n错误: ${message}`));
        process.exit(1);
      }
    });

  program.addCommand(confirm);
}
