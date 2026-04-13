/**
 * Imaging Critical Value Bayes Alert System - CLI Entry Point
 */

import { Command } from "commander";
import * as dotenv from "dotenv";
import chalk from "chalk";

// Load environment variables
dotenv.config();

// Import commands
import { registerCheckCommand } from "./commands/check";
import { registerListCommand } from "./commands/list";
import { registerStatsCommand } from "./commands/stats";
import { registerConfirmCommand } from "./commands/confirm";
import { registerExportCommand } from "./commands/export";

const program = new Command();

// Program info
program
  .name("imaging-cv-alert")
  .description(
    chalk.cyan("影像危急值贝叶斯推断告警系统 CLI\n") +
    "  用于检查放射科/超声科/心电图室等影像检查的危急值漏传情况\n" +
    "  通过贝叶斯推断计算后验概率，主动提醒开单医生确认处理"
  )
  .version("1.0.0");

// Register all commands
registerCheckCommand(program);
registerListCommand(program);
registerStatsCommand(program);
registerConfirmCommand(program);
registerExportCommand(program);

// Global error handler
process.on("unhandledRejection", (reason: unknown) => {
  const message = reason instanceof Error ? reason.message : String(reason);
  console.error(chalk.red(`\n未处理的错误: ${message}`));
  process.exit(1);
});

// Run
program.parse(process.argv);
