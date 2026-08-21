import { GitHubApiClient, GitHubApiClientOptions } from './client.js';
import { FetchOptions, WorkflowRun, WorkflowJob } from '../types/index.js';

export interface FetchedData {
  runs: WorkflowRun[];
  jobsByRunId: Map<number, WorkflowJob[]>;
  logsByJobId: Map<number, string>;
}

export class DataFetcher {
  private client: GitHubApiClient;

  constructor(options: GitHubApiClientOptions = {}) {
    this.client = new GitHubApiClient(options);
  }

  public async fetchAll(options: FetchOptions): Promise<FetchedData> {
    const parts = options.repo.split('/');
    if (parts.length !== 2) {
      throw new Error(`Invalid repo format "${options.repo}". Expected "owner/repo".`);
    }
    const [owner, repo] = parts;

    let createdFilter: string | undefined;
    if (options.days && options.days > 0) {
      const date = new Date();
      date.setDate(date.getDate() - options.days);
      const isoDate = date.toISOString().split('T')[0];
      createdFilter = `>=${isoDate}`;
    }

    const runs = await this.client.getWorkflowRuns(
      owner,
      repo,
      options.workflow,
      createdFilter
    );

    const jobsByRunId = new Map<number, WorkflowJob[]>();
    const logsByJobId = new Map<number, string>();

    for (const run of runs) {
      const jobs = await this.client.getRunJobs(owner, repo, run.id);
      jobsByRunId.set(run.id, jobs);

      // Download logs for jobs that failed, timed out, or were cancelled
      for (const job of jobs) {
        if (job.conclusion === 'timed_out' || job.conclusion === 'cancelled' || job.conclusion === 'failure') {
          const logs = await this.client.getJobLogs(owner, repo, job.id);
          if (logs) {
            logsByJobId.set(job.id, logs);
          }
        }
      }
    }

    return { runs, jobsByRunId, logsByJobId };
  }
}
