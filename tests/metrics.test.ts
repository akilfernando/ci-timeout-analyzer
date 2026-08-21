import { describe, it, expect } from 'vitest';
import { generateMetrics } from '../src/analyzers/metrics.js';
import {
  mockWorkflowRuns,
  mockJobsForRun101,
  mockJobsForRun102,
  mockJobsForRun103,
  mockLogJob203,
  mockLogJob204,
  mockLogJob205,
} from './fixtures.js';
import { WorkflowJob } from '../src/types/index.js';

describe('metrics aggregator', () => {
  it('generates metrics summary correctly from runs, jobs, and logs', () => {
    const jobsByRunId = new Map<number, WorkflowJob[]>();
    jobsByRunId.set(101, mockJobsForRun101);
    jobsByRunId.set(102, mockJobsForRun102);
    jobsByRunId.set(103, mockJobsForRun103);

    const logsByJobId = new Map<number, string>();
    logsByJobId.set(203, mockLogJob203);
    logsByJobId.set(204, mockLogJob204);
    logsByJobId.set(205, mockLogJob205);

    const metrics = generateMetrics({
      repository: 'godotengine/godot',
      workflow: 'runner.yml',
      periodDays: 14,
      runs: mockWorkflowRuns,
      jobsByRunId,
      logsByJobId,
    });

    expect(metrics.repository).toBe('godotengine/godot');
    expect(metrics.totalRuns).toBe(3);
    expect(metrics.successfulRuns).toBe(1);
    expect(metrics.timedOutRuns).toBe(1);
    expect(metrics.failedRuns).toBe(1);
    expect(metrics.overallTimeoutRatio).toBeCloseTo(0.3333, 2);

    expect(metrics.platformTargetMetrics.Linux.totalJobs).toBe(1);
    expect(metrics.platformTargetMetrics.Windows.totalJobs).toBe(1);
    expect(metrics.platformTargetMetrics.macOS.totalJobs).toBe(1);

    expect(metrics.topFailingSteps.length).toBeGreaterThan(0);
    expect(metrics.hangingProcessPatterns.length).toBeGreaterThan(0);
  });
});
