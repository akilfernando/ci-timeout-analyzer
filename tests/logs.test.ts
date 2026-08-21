import { describe, it, expect } from 'vitest';
import { analyzeLogsForHangingProcess } from '../src/analyzers/logs.js';
import { mockLogJob203, mockLogJob204, mockLogJob205 } from './fixtures.js';

describe('logs analyzer', () => {
  it('detects hanging processes from job logs', () => {
    const logs = new Map<number, string>();
    logs.set(203, mockLogJob203);
    logs.set(204, mockLogJob204);
    logs.set(205, mockLogJob205);

    const patterns = analyzeLogsForHangingProcess(logs);

    expect(patterns.length).toBeGreaterThan(0);
    const sconsPattern = patterns.find((p) => p.process === 'SCons compilation');
    expect(sconsPattern).toBeDefined();
    expect(sconsPattern?.occurrences).toBe(1);

    const doctoolPattern = patterns.find((p) => p.process === 'doctool validation');
    expect(doctoolPattern).toBeDefined();
    expect(doctoolPattern?.occurrences).toBe(1);

    const testPattern = patterns.find((p) => p.process === 'unit tests');
    expect(testPattern).toBeDefined();
    expect(testPattern?.occurrences).toBe(1);
  });
});
