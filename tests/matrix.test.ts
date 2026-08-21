import { describe, it, expect } from 'vitest';
import { categorizePlatform } from '../src/analyzers/matrix.js';
import { WorkflowJob } from '../src/types/index.js';

describe('matrix platform categorizer', () => {
  it('correctly categorizes Linux, Windows, macOS, Web, and Android', () => {
    const makeJob = (name: string, labels: string[] = []): WorkflowJob => ({
      id: 1,
      run_id: 1,
      name,
      status: 'completed',
      conclusion: 'success',
      started_at: '2026-08-01T10:00:00Z',
      labels,
    });

    expect(categorizePlatform(makeJob('Linux Build & Test', ['ubuntu-latest']))).toBe('Linux');
    expect(categorizePlatform(makeJob('Windows MSVC 64-bit', ['windows-latest']))).toBe('Windows');
    expect(categorizePlatform(makeJob('macOS Editor Debug', ['macos-latest']))).toBe('macOS');
    expect(categorizePlatform(makeJob('HTML5 / Web export template', ['emscripten']))).toBe('Web');
    expect(categorizePlatform(makeJob('Android Export Template', ['android']))).toBe('Android');
    expect(categorizePlatform(makeJob('Custom Runner Task', ['custom']))).toBe('Unknown');
  });
});
