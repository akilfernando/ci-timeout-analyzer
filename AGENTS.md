# AGENTS.md - Developer & Agent Guidance

This project is a TypeScript Node.js CLI tool and analysis library that queries the GitHub Actions API to identify CI build bottlenecks, failure modes, and timeout patterns in open-source Godot engine repositories (e.g., `godotengine/godot`).

## Prerequisites & Environment
- **Node.js**: v20+ required (v22 tested).
- **Package Manager**: `pnpm` (pnpm v10+).

## Repository Architecture & Layout
- `src/api/`: GitHub Octokit wrapper with rate-limiting, exponential retry logic, and disk-based caching (`.cache/godot-ci-analyzer/`) for workflow runs, job details, and job logs.
- `src/analyzers/`: Aggregator modules calculating duration distributions (mean, median, min, max, p95), platform matrix categorization (Linux, Windows, macOS, Web, Android), step-level failure tracking, and log parsing for hanging process patterns (SCons compilation, doctool validation, unit tests, binding generator).
- `src/cli.ts`: Commander-based CLI binary supporting `analyze` and `generate-sample` commands.
- `src/types/`: TypeScript interfaces for raw GitHub run/job/step payloads and processed metric summaries (`MetricsSummary`).
- `tests/`: Vitest test suite with mocked GitHub API fixture responses and unit tests for analyzers, cache, retry, and CLI commands.

## Key NPM / PNPM Scripts
- `pnpm build`: Transpiles TypeScript files using `tsup` into `./dist` (CJS & ESM formats).
- `pnpm test`: Runs the Vitest test suite (`vitest run`).
- `pnpm start`: Runs the built CLI executable (`node ./dist/cli.js`).

## Coding Guidelines
- All code must be written in strict TypeScript.
- Follow modular single-responsibility principles in `src/api` and `src/analyzers`.
- Maintain clean export surfaces through `src/index.ts`.
