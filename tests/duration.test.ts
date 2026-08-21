import { describe, it, expect } from 'vitest';
import { calculateDurationDistribution, computeDurationSeconds } from '../src/analyzers/duration.js';

describe('duration analyzer', () => {
  it('computes duration seconds correctly', () => {
    const start = '2026-08-01T10:00:00Z';
    const end = '2026-08-01T10:10:00Z';
    expect(computeDurationSeconds(start, end)).toBe(600);
    expect(computeDurationSeconds(null, end)).toBeNull();
    expect(computeDurationSeconds(start, null)).toBeNull();
    expect(computeDurationSeconds('invalid', end)).toBeNull();
  });

  it('calculates duration distribution statistics correctly', () => {
    const durations = [100, 200, 300, 400, 500, 600, 700, 800, 900, 1000];
    const dist = calculateDurationDistribution(durations);

    expect(dist.count).toBe(10);
    expect(dist.min).toBe(100);
    expect(dist.max).toBe(1000);
    expect(dist.mean).toBe(550);
    expect(dist.median).toBe(550);
    expect(dist.p95).toBe(1000);
  });

  it('handles empty duration arrays gracefully', () => {
    const dist = calculateDurationDistribution([]);
    expect(dist.count).toBe(0);
    expect(dist.mean).toBe(0);
    expect(dist.p95).toBe(0);
    expect(dist.median).toBe(0);
    expect(dist.min).toBe(0);
    expect(dist.max).toBe(0);
  });
});
