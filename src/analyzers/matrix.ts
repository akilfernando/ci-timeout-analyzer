import { PlatformTarget, WorkflowJob } from '../types/index.js';

export function categorizePlatform(job: WorkflowJob): PlatformTarget {
  const textToSearch = [
    job.name,
    ...(job.labels || []),
    job.runner_name || '',
    job.runner_group_name || ''
  ].join(' ').toLowerCase();

  if (textToSearch.includes('android')) {
    return 'Android';
  }
  if (textToSearch.includes('web') || textToSearch.includes('html5') || textToSearch.includes('emscripten') || textToSearch.includes('javascript')) {
    return 'Web';
  }
  if (textToSearch.includes('macos') || textToSearch.includes('osx') || textToSearch.includes('apple') || textToSearch.includes('darwin')) {
    return 'macOS';
  }
  if (textToSearch.includes('win') || textToSearch.includes('windows') || textToSearch.includes('msvc') || textToSearch.includes('mingw')) {
    return 'Windows';
  }
  if (textToSearch.includes('linux') || textToSearch.includes('ubuntu') || textToSearch.includes('x11')) {
    return 'Linux';
  }

  return 'Unknown';
}
