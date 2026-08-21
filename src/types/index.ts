export type PlatformTarget = 'Linux' | 'Windows' | 'macOS' | 'Web' | 'Android' | 'Unknown';

export interface WorkflowStep {
  name: string;
  status: 'queued' | 'in_progress' | 'completed';
  conclusion: 'success' | 'failure' | 'neutral' | 'cancelled' | 'timed_out' | 'action_required' | 'skipped' | null;
  number: number;
  started_at?: string | null;
  completed_at?: string | null;
}

export interface WorkflowJob {
  id: number;
  run_id: number;
  name: string;
  status: 'queued' | 'in_progress' | 'completed';
  conclusion: 'success' | 'failure' | 'neutral' | 'cancelled' | 'timed_out' | 'action_required' | 'skipped' | null;
  started_at: string;
  completed_at?: string | null;
  steps?: WorkflowStep[];
  runner_name?: string | null;
  runner_group_name?: string | null;
  labels?: string[];
  html_url?: string;
}

export interface WorkflowRun {
  id: number;
  name: string;
  workflow_id: number;
  head_branch: string;
  head_sha: string;
  run_number: number;
  event: string;
  status: 'queued' | 'in_progress' | 'completed' | 'waiting' | 'requested' | 'pending';
  conclusion: 'success' | 'failure' | 'neutral' | 'cancelled' | 'timed_out' | 'action_required' | 'stale' | 'skipped' | null;
  created_at: string;
  updated_at: string;
  html_url: string;
  path?: string;
  jobs_url?: string;
  logs_url?: string;
}

export interface DurationDistribution {
  mean: number; // in seconds
  p95: number;  // 95th percentile in seconds
  median: number; // in seconds
  min: number;  // in seconds
  max: number;  // in seconds
  count: number;
}

export interface PlatformMetricSummary {
  target: PlatformTarget;
  totalJobs: number;
  successfulJobs: number;
  failedJobs: number;
  timedOutJobs: number;
  cancelledJobs: number;
  timeoutRatio: number; // between 0.0 and 1.0
  durations: DurationDistribution;
}

export interface FailingStepSummary {
  stepName: string;
  failureCount: number;
  failureRatio: number;
  associatedPlatforms: PlatformTarget[];
}

export interface HangingProcessSummary {
  process: string; // e.g. "SCons compilation", "doctool validation", "unit tests"
  occurrences: number;
  affectedJobs: number;
  sampleLogExcerpt: string;
}

export interface MetricsSummary {
  repository: string;
  workflow?: string;
  analyzedAt: string;
  periodDays: number;
  totalRuns: number;
  successfulRuns: number;
  failedRuns: number;
  timedOutRuns: number;
  cancelledRuns: number;
  overallTimeoutRatio: number;
  durations: {
    runs: DurationDistribution;
    jobs: DurationDistribution;
  };
  platformTargetMetrics: Record<PlatformTarget, PlatformMetricSummary>;
  topFailingSteps: FailingStepSummary[];
  hangingProcessPatterns: HangingProcessSummary[];
}

export interface FetchOptions {
  repo: string; // "owner/repo"
  workflow?: string; // e.g. "runner.yml" or ID
  days?: number; // look back N days
  token?: string;
  cacheDir?: string;
  forceRefresh?: boolean;
}

export interface AnalyzeOptions extends FetchOptions {
  outDir: string;
}
