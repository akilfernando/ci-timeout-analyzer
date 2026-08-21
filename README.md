# Godot CI Analyzer

A TypeScript Node.js CLI tool and analysis library that queries the GitHub Actions API to identify CI build bottlenecks, failure modes, and timeout patterns in open-source Godot engine repositories (such as `godotengine/godot`).

## Core Features
- **Workflow Fetcher**: Retrieves workflow runs for target repositories (default: `godotengine/godot`) with pagination and date range filtering (`--days`) or workflow filename filtering (`--workflow`, e.g. `runner.yml`).
- **Disk Caching & Rate Limit Management**: Uses a disk-based cache (`.cache/godot-ci-analyzer`) for GitHub API responses and job log files, respecting `x-ratelimit-*` headers with exponential backoff and retry logic.
- **Log Analyzer**: Parses tail logs for runs marked as `timed_out`, `failure`, or `cancelled` to detect hanging processes (e.g. SCons compilation, doctool validation, unit tests, GDExtension binding generation).
- **Metric Generator**: Exports aggregated statistical summaries (`metrics.json`) including mean and P95 durations, timeout frequency per OS platform target (Linux, Windows, macOS, Web, Android), and top failing steps.

---

## Mathematical Definitions of Metrics

1. **Mean Duration ($\mu$)**:
   $$\mu = \frac{1}{N} \sum_{i=1}^{N} d_i$$
   where $d_i$ represents the duration (in seconds) of run or job $i$, and $N$ is the total count of valid completed runs/jobs.

2. **95th Percentile Duration ($P_{95}$)**:
   For an ordered sequence of durations $d_{(1)} \le d_{(2)} \le \dots \le d_{(N)}$, $P_{95}$ is defined as the value at rank:
   $$k = \lceil 0.95 \times N \rceil - 1$$
   $$P_{95} = d_{(k)}$$

3. **Overall Timeout Ratio ($R_{\text{timeout}}$)**:
   $$R_{\text{timeout}} = \frac{N_{\text{timed\_out}}}{N_{\text{total}}}$$
   where $N_{\text{timed\_out}}$ is the number of workflow runs with conclusion `timed_out`, and $N_{\text{total}}$ is the total number of runs in the analysis period.

4. **Platform Target Timeout Ratio ($R_{\text{timeout, platform}}$)**:
   $$R_{\text{timeout, platform}} = \frac{J_{\text{timed\_out, platform}}}{J_{\text{total, platform}}}$$
   where $J_{\text{timed\_out, platform}}$ is the number of jobs assigned to platform $P \in \{\text{Linux, Windows, macOS, Web, Android}\}$ that timed out.

---

## API Rate-Limit Management & Caching

The Octokit wrapper (`src/api/client.ts`) handles API limits transparently:
- **Disk-Based Cache**: API responses (workflow runs, jobs) and downloaded job logs are stored on disk in `.cache/godot-ci-analyzer/` hashed by parameters. Duplicate calls read directly from disk.
- **Rate-Limit Awareness & Retries**: Inspects `x-ratelimit-remaining` and `x-ratelimit-reset` headers on HTTP 429/403 rate-limit errors and retries with exponential backoff.

---

## Installation & CLI Usage

### Prerequisites
- Node.js v20 or higher
- pnpm

### Installation & Build
```bash
pnpm install
pnpm build
```

### Commands

#### 1. Analyze GitHub Repository (`analyze`)
```bash
# Analyze past 14 days of godotengine/godot runner.yml workflow
npx godot-ci-analyzer analyze --repo godotengine/godot --workflow runner.yml --days 14 --out ./output

# Provide explicit GITHUB_TOKEN if needed
npx godot-ci-analyzer analyze --repo godotengine/godot --days 7 --out ./output --token <YOUR_TOKEN>
```

#### 2. Generate Sample Metrics (`generate-sample`)
Generates realistic sample metrics for Godot CI without requiring a `GITHUB_TOKEN` or active network connection.
```bash
npx godot-ci-analyzer generate-sample --out ./output
```

---

## Sample Output (`metrics.json`)

```json
{
  "repository": "godotengine/godot",
  "workflow": "runner.yml",
  "analyzedAt": "2026-08-21T07:41:19.968Z",
  "periodDays": 14,
  "totalRuns": 150,
  "successfulRuns": 112,
  "failedRuns": 23,
  "timedOutRuns": 12,
  "cancelledRuns": 3,
  "overallTimeoutRatio": 0.08,
  "durations": {
    "runs": {
      "mean": 2150.4,
      "p95": 3580,
      "median": 1980,
      "min": 620,
      "max": 3600,
      "count": 150
    },
    "jobs": {
      "mean": 840.2,
      "p95": 1720.5,
      "median": 720,
      "min": 45,
      "max": 3590,
      "count": 1200
    }
  },
  "platformTargetMetrics": {
    "Linux": {
      "target": "Linux",
      "totalJobs": 450,
      "successfulJobs": 390,
      "failedJobs": 42,
      "timedOutJobs": 12,
      "cancelledJobs": 6,
      "timeoutRatio": 0.0267,
      "durations": {
        "mean": 620.5,
        "p95": 1120,
        "median": 580,
        "min": 45,
        "max": 2100,
        "count": 450
      }
    },
    "Windows": {
      "target": "Windows",
      "totalJobs": 300,
      "successfulJobs": 220,
      "failedJobs": 50,
      "timedOutJobs": 22,
      "cancelledJobs": 8,
      "timeoutRatio": 0.0733,
      "durations": {
        "mean": 1150,
        "p95": 2400,
        "median": 980,
        "min": 120,
        "max": 3590,
        "count": 300
      }
    }
  },
  "topFailingSteps": [
    {
      "stepName": "Compile SCons target (editor/debug)",
      "failureCount": 38,
      "failureRatio": 0.3551,
      "associatedPlatforms": ["Linux", "Windows", "macOS"]
    }
  ],
  "hangingProcessPatterns": [
    {
      "process": "SCons compilation",
      "occurrences": 24,
      "affectedJobs": 22,
      "sampleLogExcerpt": "scons: building terminated because of errors. g++: fatal error: Killed signal terminated program cc1plus"
    }
  ]
}
```

---

## License

This project is licensed under the terms of the [MIT License](LICENSE).
