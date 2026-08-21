#!/usr/bin/env node
import { Command } from 'commander';
import fs from 'node:fs';
import path from 'node:path';
import { DataFetcher } from './api/fetcher.js';
import { generateMetrics } from './analyzers/metrics.js';
import { createSampleMetrics } from './analyzers/sample.js';
import { MetricsSummary } from './types/index.js';

const program = new Command();

program
  .name('godot-ci-analyzer')
  .description('CLI tool to identify CI build bottlenecks, failure modes, and timeout patterns in Godot engine repositories')
  .version('1.0.0');

program
  .command('analyze')
  .description('Fetch and analyze GitHub Actions workflow runs for bottlenecks and failures')
  .option('--repo <owner/repo>', 'GitHub repository in owner/repo format', 'godotengine/godot')
  .option('--workflow <workflow_id_or_name>', 'Workflow filename or ID (e.g. runner.yml)')
  .option('--days <number>', 'Number of past days to analyze', (val) => parseInt(val, 10), 14)
  .option('--out <output_dir>', 'Output directory for metrics.json', './output')
  .option('--token <token>', 'GitHub Personal Access Token (defaults to GITHUB_TOKEN env var)')
  .action(async (options) => {
    try {
      console.log(`Analyzing repository: ${options.repo}`);
      if (options.workflow) {
        console.log(`Filtering by workflow: ${options.workflow}`);
      }
      console.log(`Time window: past ${options.days} days`);

      const fetcher = new DataFetcher({ token: options.token });
      const fetched = await fetcher.fetchAll({
        repo: options.repo,
        workflow: options.workflow,
        days: options.days,
        token: options.token,
      });

      console.log(`Fetched ${fetched.runs.length} workflow runs.`);

      const metrics = generateMetrics({
        repository: options.repo,
        workflow: options.workflow,
        periodDays: options.days,
        runs: fetched.runs,
        jobsByRunId: fetched.jobsByRunId,
        logsByJobId: fetched.logsByJobId,
      });

      const outDir = path.resolve(process.cwd(), options.out);
      if (!fs.existsSync(outDir)) {
        fs.mkdirSync(outDir, { recursive: true });
      }

      const outFile = path.join(outDir, 'metrics.json');
      fs.writeFileSync(outFile, JSON.stringify(metrics, null, 2), 'utf-8');

      console.log(`\nAnalysis complete! Metrics saved to: ${outFile}`);
      printSummaryTable(metrics);
    } catch (err: any) {
      console.error(`Error during analysis: ${err.message || err}`);
      process.exit(1);
    }
  });

program
  .command('generate-sample')
  .description('Generate realistic sample metrics without contacting GitHub API')
  .option('--out <output_dir>', 'Output directory for metrics.json', './output')
  .action((options) => {
    try {
      const metrics = createSampleMetrics();
      const outDir = path.resolve(process.cwd(), options.out);
      if (!fs.existsSync(outDir)) {
        fs.mkdirSync(outDir, { recursive: true });
      }

      const outFile = path.join(outDir, 'metrics.json');
      fs.writeFileSync(outFile, JSON.stringify(metrics, null, 2), 'utf-8');

      console.log(`Sample metrics generated successfully at: ${outFile}`);
      printSummaryTable(metrics);
    } catch (err: any) {
      console.error(`Error generating sample metrics: ${err.message || err}`);
      process.exit(1);
    }
  });

function printSummaryTable(metrics: MetricsSummary): void {
  console.log('\n================ CI METRICS SUMMARY ================');
  console.log(`Repository:            ${metrics.repository}`);
  if (metrics.workflow) {
    console.log(`Workflow:              ${metrics.workflow}`);
  }
  console.log(`Period:                Last ${metrics.periodDays} days`);
  console.log(`Total Runs:            ${metrics.totalRuns}`);
  console.log(`Success / Fail / Timeout / Cancelled: ${metrics.successfulRuns} / ${metrics.failedRuns} / ${metrics.timedOutRuns} / ${metrics.cancelledRuns}`);
  console.log(`Overall Timeout Ratio: ${(metrics.overallTimeoutRatio * 100).toFixed(2)}%`);
  console.log(`Run Duration Mean/P95: ${metrics.durations.runs.mean}s / ${metrics.durations.runs.p95}s`);
  console.log(`Job Duration Mean/P95: ${metrics.durations.jobs.mean}s / ${metrics.durations.jobs.p95}s`);

  console.log('\n--- OS Matrix Performance ---');
  for (const [platform, data] of Object.entries(metrics.platformTargetMetrics)) {
    if (data.totalJobs > 0) {
      console.log(`  ${platform.padEnd(8)}: ${data.totalJobs} jobs | Timeout Ratio: ${(data.timeoutRatio * 100).toFixed(2)}% | Mean: ${data.durations.mean}s | P95: ${data.durations.p95}s`);
    }
  }

  if (metrics.topFailingSteps.length > 0) {
    console.log('\n--- Top Failing Steps ---');
    for (const step of metrics.topFailingSteps.slice(0, 5)) {
      console.log(`  - ${step.stepName}: ${step.failureCount} failures (${(step.failureRatio * 100).toFixed(1)}%) [Platforms: ${step.associatedPlatforms.join(', ')}]`);
    }
  }

  if (metrics.hangingProcessPatterns.length > 0) {
    console.log('\n--- Identified Hanging Process Patterns ---');
    for (const h of metrics.hangingProcessPatterns) {
      console.log(`  - ${h.process}: ${h.occurrences} occurrences across ${h.affectedJobs} jobs`);
    }
  }
  console.log('=====================================================\n');
}

program.parse(process.argv);
