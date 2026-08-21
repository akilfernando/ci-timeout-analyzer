import { DurationDistribution } from '../types/index.js';

export function calculateDurationDistribution(durationsInSeconds: number[]): DurationDistribution {
  if (durationsInSeconds.length === 0) {
    return {
      mean: 0,
      p95: 0,
      median: 0,
      min: 0,
      max: 0,
      count: 0,
    };
  }

  const sorted = [...durationsInSeconds].sort((a, b) => a - b);
  const count = sorted.length;
  const min = sorted[0];
  const max = sorted[count - 1];
  const sum = sorted.reduce((acc, val) => acc + val, 0);
  const mean = Math.round((sum / count) * 100) / 100;

  // Calculate median (50th percentile)
  let median = 0;
  if (count % 2 === 0) {
    median = (sorted[count / 2 - 1] + sorted[count / 2]) / 2;
  } else {
    median = sorted[Math.floor(count / 2)];
  }
  median = Math.round(median * 100) / 100;

  // Calculate 95th percentile
  // Nearest rank method or interpolation
  const p95Index = Math.max(0, Math.ceil(0.95 * count) - 1);
  const p95 = Math.round(sorted[p95Index] * 100) / 100;

  return {
    mean,
    p95,
    median,
    min: Math.round(min * 100) / 100,
    max: Math.round(max * 100) / 100,
    count,
  };
}

export function computeDurationSeconds(startedAt?: string | null, completedAt?: string | null): number | null {
  if (!startedAt || !completedAt) {
    return null;
  }
  const start = new Date(startedAt).getTime();
  const end = new Date(completedAt).getTime();
  if (isNaN(start) || isNaN(end) || end < start) {
    return null;
  }
  return (end - start) / 1000;
}
