import { HangingProcessSummary } from '../types/index.js';

interface HangingPattern {
  name: string;
  regexes: RegExp[];
}

const KNOWN_PATTERNS: HangingPattern[] = [
  {
    name: 'SCons compilation',
    regexes: [
      /scons/i,
      /compiling/i,
      /g\+\+/i,
      /clang\+\+/i,
      /msvc/i,
      /building object/i,
      /linking static library/i
    ]
  },
  {
    name: 'doctool validation',
    regexes: [
      /doctool/i,
      /doc_data/i,
      /validating doc/i,
      /dump-extension-api/i,
      /godot --doctool/i
    ]
  },
  {
    name: 'unit tests',
    regexes: [
      /unit tests/i,
      /run_tests/i,
      /godot --test/i,
      /doctest/i,
      /test_main/i,
      /gdscript test/i
    ]
  },
  {
    name: 'binding generator',
    regexes: [
      /binding_generator/i,
      /gdextension_interface/i,
      /generating bindings/i
    ]
  },
  {
    name: 'asset extraction / download',
    regexes: [
      /downloading/i,
      /extracting/i,
      /apt-get/i,
      /chocolatey/i,
      /brew install/i
    ]
  }
];

export function analyzeLogsForHangingProcess(logs: Map<number, string>): HangingProcessSummary[] {
  const patternStats: Map<string, { occurrences: number; affectedJobs: Set<number>; lastExcerpt: string }> = new Map();

  for (const pattern of KNOWN_PATTERNS) {
    patternStats.set(pattern.name, {
      occurrences: 0,
      affectedJobs: new Set(),
      lastExcerpt: ''
    });
  }

  for (const [jobId, logText] of logs.entries()) {
    if (!logText || logText.trim().length === 0) continue;

    const lines = logText.split('\n');
    // Take tail lines (last 50) as hanging processes usually stall near the end of the log before timeout
    const tailLines = lines.slice(-50);

    for (const pattern of KNOWN_PATTERNS) {
      let matchedInJob = false;
      let matchedLine = '';

      for (const line of tailLines) {
        for (const regex of pattern.regexes) {
          if (regex.test(line)) {
            matchedInJob = true;
            matchedLine = line.trim();
            break;
          }
        }
        if (matchedInJob) break;
      }

      if (matchedInJob) {
        const stats = patternStats.get(pattern.name)!;
        stats.occurrences += 1;
        stats.affectedJobs.add(jobId);
        stats.lastExcerpt = matchedLine.substring(0, 200);
      }
    }
  }

  const results: HangingProcessSummary[] = [];
  for (const [processName, stats] of patternStats.entries()) {
    if (stats.occurrences > 0) {
      results.push({
        process: processName,
        occurrences: stats.occurrences,
        affectedJobs: stats.affectedJobs.size,
        sampleLogExcerpt: stats.lastExcerpt
      });
    }
  }

  return results.sort((a, b) => b.occurrences - a.occurrences);
}
