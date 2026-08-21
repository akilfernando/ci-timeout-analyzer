import { describe, it, expect, beforeEach, afterEach } from 'vitest';
import fs from 'node:fs';
import path from 'node:path';
import { DiskCache } from '../src/api/cache.js';
import { withRetry } from '../src/api/retry.js';

describe('API Cache & Retry', () => {
  const testCacheDir = path.join(process.cwd(), '.cache-test');

  beforeEach(() => {
    if (fs.existsSync(testCacheDir)) {
      fs.rmSync(testCacheDir, { recursive: true, force: true });
    }
  });

  afterEach(() => {
    if (fs.existsSync(testCacheDir)) {
      fs.rmSync(testCacheDir, { recursive: true, force: true });
    }
  });

  it('stores and retrieves JSON objects in DiskCache', () => {
    const cache = new DiskCache(testCacheDir);
    const data = { hello: 'world', items: [1, 2, 3] };

    expect(cache.get('testKey')).toBeNull();
    cache.set('testKey', data);
    expect(cache.get('testKey')).toEqual(data);
  });

  it('stores and retrieves plain text logs in DiskCache', () => {
    const cache = new DiskCache(testCacheDir);
    const logText = 'line 1\nline 2\nline 3';

    expect(cache.getText('logKey')).toBeNull();
    cache.setText('logKey', logText);
    expect(cache.getText('logKey')).toBe(logText);
  });

  it('withRetry resolves immediately on success', async () => {
    let callCount = 0;
    const res = await withRetry(async () => {
      callCount++;
      return 'ok';
    });
    expect(res).toBe('ok');
    expect(callCount).toBe(1);
  });

  it('withRetry retries on 429 error and succeeds', async () => {
    let callCount = 0;
    const res = await withRetry(
      async () => {
        callCount++;
        if (callCount === 1) {
          const err: any = new Error('Rate limit exceeded');
          err.status = 429;
          throw err;
        }
        return 'success on retry';
      },
      { maxRetries: 2, initialDelayMs: 10 }
    );

    expect(res).toBe('success on retry');
    expect(callCount).toBe(2);
  });
});
