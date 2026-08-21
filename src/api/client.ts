import { Octokit } from 'octokit';
import { DiskCache } from './cache.js';
import { withRetry } from './retry.js';
import { WorkflowRun, WorkflowJob } from '../types/index.js';

export interface GitHubApiClientOptions {
  token?: string;
  cacheDir?: string;
}

export class GitHubApiClient {
  private octokit: Octokit;
  private cache: DiskCache;

  constructor(options: GitHubApiClientOptions = {}) {
    const token = options.token || process.env.GITHUB_TOKEN;
    this.octokit = new Octokit({ auth: token });
    this.cache = new DiskCache(options.cacheDir);
  }

  public async getWorkflowRuns(
    owner: string,
    repo: string,
    workflowIdOrFilename?: string,
    createdFilter?: string
  ): Promise<WorkflowRun[]> {
    const cacheKey = `runs:${owner}/${repo}:${workflowIdOrFilename || 'all'}:${createdFilter || 'all'}`;
    const cached = this.cache.get<WorkflowRun[]>(cacheKey);
    if (cached) {
      return cached;
    }

    const runs: WorkflowRun[] = [];
    let page = 1;
    const per_page = 100;

    while (true) {
      const pageRuns = await withRetry(async () => {
        let response;
        if (workflowIdOrFilename) {
          response = await this.octokit.rest.actions.listWorkflowRuns({
            owner,
            repo,
            workflow_id: workflowIdOrFilename,
            per_page,
            page,
            ...(createdFilter ? { created: createdFilter } : {}),
          });
        } else {
          response = await this.octokit.rest.actions.listWorkflowRunsForRepo({
            owner,
            repo,
            per_page,
            page,
            ...(createdFilter ? { created: createdFilter } : {}),
          });
        }
        return response.data.workflow_runs;
      });

      if (!pageRuns || pageRuns.length === 0) {
        break;
      }

      for (const run of pageRuns) {
        runs.push({
          id: run.id,
          name: run.name || '',
          workflow_id: run.workflow_id,
          head_branch: run.head_branch || '',
          head_sha: run.head_sha,
          run_number: run.run_number,
          event: run.event,
          status: run.status as any,
          conclusion: run.conclusion as any,
          created_at: run.created_at,
          updated_at: run.updated_at,
          html_url: run.html_url,
          path: run.path,
          jobs_url: run.jobs_url,
          logs_url: run.logs_url,
        });
      }

      if (pageRuns.length < per_page) {
        break;
      }
      page++;
    }

    this.cache.set(cacheKey, runs);
    return runs;
  }

  public async getRunJobs(
    owner: string,
    repo: string,
    runId: number
  ): Promise<WorkflowJob[]> {
    const cacheKey = `jobs:${owner}/${repo}:${runId}`;
    const cached = this.cache.get<WorkflowJob[]>(cacheKey);
    if (cached) {
      return cached;
    }

    const jobs: WorkflowJob[] = [];
    let page = 1;
    const per_page = 100;

    while (true) {
      const pageJobs = await withRetry(async () => {
        const response = await this.octokit.rest.actions.listJobsForWorkflowRun({
          owner,
          repo,
          run_id: runId,
          per_page,
          page,
        });
        return response.data.jobs;
      });

      if (!pageJobs || pageJobs.length === 0) {
        break;
      }

      for (const job of pageJobs) {
        jobs.push({
          id: job.id,
          run_id: job.run_id,
          name: job.name,
          status: job.status as any,
          conclusion: job.conclusion as any,
          started_at: job.started_at,
          completed_at: job.completed_at,
          steps: job.steps?.map((s) => ({
            name: s.name,
            status: s.status as any,
            conclusion: s.conclusion as any,
            number: s.number,
            started_at: s.started_at,
            completed_at: s.completed_at,
          })),
          runner_name: job.runner_name || null,
          runner_group_name: job.runner_group_name || null,
          labels: job.labels,
          html_url: job.html_url ?? undefined,
        });
      }

      if (pageJobs.length < per_page) {
        break;
      }
      page++;
    }

    this.cache.set(cacheKey, jobs);
    return jobs;
  }

  public async getJobLogs(
    owner: string,
    repo: string,
    jobId: number
  ): Promise<string> {
    const cacheKey = `log:${owner}/${repo}:job:${jobId}`;
    const cached = this.cache.getText(cacheKey);
    if (cached !== null) {
      return cached;
    }

    const logText = await withRetry(async () => {
      try {
        const response = await this.octokit.rest.actions.downloadJobLogsForWorkflowRun({
          owner,
          repo,
          job_id: jobId,
        });
        return typeof response.data === 'string' ? response.data : String(response.data);
      } catch (err) {
        return '';
      }
    });

    this.cache.setText(cacheKey, logText);
    return logText;
  }
}
