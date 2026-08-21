export interface RequestWithRetryOptions {
  maxRetries?: number;
  initialDelayMs?: number;
}

export async function withRetry<T>(
  fn: () => Promise<T>,
  options: RequestWithRetryOptions = {}
): Promise<T> {
  const maxRetries = options.maxRetries ?? 3;
  let delay = options.initialDelayMs ?? 1000;

  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    try {
      return await fn();
    } catch (error: any) {
      const status = error?.status || error?.response?.status;
      const isRateLimited = status === 429 || (status === 403 && error?.message?.includes('rate limit'));
      const isServerError = status >= 500 && status < 600;

      if ((isRateLimited || isServerError) && attempt < maxRetries) {
        // Check standard GitHub rate limit reset header if available
        const resetHeader = error?.response?.headers?.['x-ratelimit-reset'];
        let waitMs = delay;

        if (isRateLimited && resetHeader) {
          const resetTimeMs = parseInt(resetHeader, 10) * 1000;
          const timeToWait = resetTimeMs - Date.now();
          if (timeToWait > 0 && timeToWait < 60000) {
            waitMs = timeToWait + 500;
          }
        }

        await new Promise((resolve) => setTimeout(resolve, waitMs));
        delay *= 2; // exponential backoff
      } else {
        throw error;
      }
    }
  }

  throw new Error('Max retries reached');
}
