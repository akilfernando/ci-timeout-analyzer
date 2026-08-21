import {
  WorkflowRun,
  WorkflowJob,
  MetricsSummary,
  PlatformTarget,
  PlatformMetricSummary,
  FailingStepSummary,
  HangingProcessSummary
} from '../types/index.js';
import { calculateDurationDistribution, computeDurationSeconds } from './duration.js';
import { categorizePlatform } from './matrix.js';
import { analyzeLogsForHangingProcess } from './logs.js';

export interface GenerateMetricsInput {
  repository: string;
  workflow?: string;
  periodDays: number;
  runs: WorkflowRun[];
  jobsByRunId: Map<number, WorkflowJob[]>;
  logsByJobId: Map<number, string>;
}

export function generateMetrics(input: GenerateMetricsInput): MetricsSummary {
  const { repository, workflow, periodDays, runs, jobsByRunId, logsByJobId } = input;

  let successfulRuns = 0;
  let failedRuns = 0;
  let timedOutRuns = 0;
  let cancelledRuns = 0;

  const runDurations: number[] = [];
  const allJobDurations: number[] = [];

  for (const run of runs) {
    if (run.conclusion === 'success') successfulRuns++;
    else if (run.conclusion === 'failure') failedRuns++;
    else if (run.conclusion === 'timed_out') timedOutRuns++;
    else if (run.conclusion === 'cancelled') cancelledRuns++;

    const runSecs = computeDurationSeconds(run.created_at, run.updated_at);
    if (runSecs !== null) {
      runDurations.push(runSecs);
    }
  }

  const totalRuns = runs.length;
  const overallTimeoutRatio = totalRuns > 0 ? Math.round((timedOutRuns / totalRuns) * 10000) / 10000 : 0;

  // Platform targets init
  const platforms: PlatformTarget[] = ['Linux', 'Windows', 'macOS', 'Web', 'Android', 'Unknown'];
  const platformData: Record<PlatformTarget, {
    total: number;
    success: number;
    failure: number;
    timedOut: number;
    cancelled: number;
    durations: number[];
  }> = {
    Linux: { total: 0, success: 0, failure: 0, timedOut: 0, cancelled: 0, durations: [] },
    Windows: { total: 0, success: 0, failure: 0, timedOut: 0, cancelled: 0, durations: [] },
    macOS: { total: 0, success: 0, failure: 0, timedOut: 0, cancelled: 0, durations: [] },
    Web: { total: 0, success: 0, failure: 0, timedOut: 0, cancelled: 0, durations: [] },
    Android: { total: 0, success: 0, failure: 0, timedOut: 0, cancelled: 0, durations: [] },
    Unknown: { total: 0, success: 0, failure: 0, timedOut: 0, cancelled: 0, durations: [] },
  };

  const stepFailureTracker: Map<string, { count: number; platforms: Set<PlatformTarget> }> = new Map();
  let totalFailedStepsCount = 0;

  for (const jobs of jobsByRunId.values()) {
    for (const job of jobs) {
      const platform = categorizePlatform(job);
      const pStats = platformData[platform];
      pStats.total++;

      if (job.conclusion === 'success') pStats.success++;
      else if (job.conclusion === 'failure') pStats.failure++;
      else if (job.conclusion === 'timed_out') pStats.timedOut++;
      else if (job.conclusion === 'cancelled') pStats.cancelled++;

      const jobSecs = computeDurationSeconds(job.started_at, job.completed_at);
      if (jobSecs !== null) {
        pStats.durations.push(jobSecs);
        allJobDurations.push(jobSecs);
      }

      // Track step level failures
      if (job.steps) {
        for (const step of job.steps) {
          if (step.conclusion === 'failure' || step.conclusion === 'timed_out') {
            totalFailedStepsCount++;
            const existing = stepFailureTracker.get(step.name) || { count: 0, platforms: new Set<PlatformTarget>() };
            existing.count++;
            existing.platforms.add(platform);
            stepFailureTracker.set(step.name, existing);
          }
        }
      }
    }
  }

  const platformTargetMetrics: Record<PlatformTarget, PlatformMetricSummary> = {} as any;
  for (const p of platforms) {
    const data = platformData[p];
    const timeoutRatio = data.total > 0 ? Math.round((data.timedOut / data.total) * 10000) / 10000 : 0;
    platformTargetMetrics[p] = {
      target: p,
      totalJobs: data.total,
      successfulJobs: data.success,
      failedJobs: data.failure,
      timedOutJobs: data.timedOut,
      cancelledJobs: data.cancelled,
      timeoutRatio,
      durations: calculateDurationDistribution(data.durations),
    };
  }

  // Top failing steps
  const topFailingSteps: FailingStepSummary[] = Array.from(stepFailureTracker.entries())
    .map(([stepName, val]) => ({
      stepName,
      failureCount: val.count,
      failureRatio: totalFailedStepsCount > 0 ? Math.round((val.count / totalFailedStepsCount) * 10000) / 10000 : 0,
      associatedPlatforms: Array.from(val.platforms),
    }))
    .sort((a, b) => b.failureCount - a.failureCount);

  // Hanging process patterns from logs
  const hangingProcessPatterns: HangingProcessSummary[] = analyzeLogsForHangingProcess(logsByJobId);

  return {
    repository,
    workflow,
    analyzedAt: new Date().toISOString(),
    periodDays,
    totalRuns,
    successfulRuns,
    failedRuns,
    timedOutRuns,
    cancelledRuns,
    overallTimeoutRatio,
    durations: {
      runs: calculateDurationDistribution(runDurations),
      jobs: calculateDurationDistribution(allJobDurations),
    },
    platformTargetMetrics,
    topFailingSteps,
    hangingProcessPatterns,
  };
}
