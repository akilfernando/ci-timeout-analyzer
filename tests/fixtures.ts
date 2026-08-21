import { WorkflowRun, WorkflowJob } from '../src/types/index.js';

export const mockWorkflowRuns: WorkflowRun[] = [
  {
    id: 101,
    name: 'CI Runner',
    workflow_id: 1,
    head_branch: 'master',
    head_sha: 'abc1234',
    run_number: 1,
    event: 'push',
    status: 'completed',
    conclusion: 'success',
    created_at: '2026-08-01T10:00:00Z',
    updated_at: '2026-08-01T10:20:00Z', // 1200 seconds
    html_url: 'https://github.com/godotengine/godot/actions/runs/101',
  },
  {
    id: 102,
    name: 'CI Runner',
    workflow_id: 1,
    head_branch: 'master',
    head_sha: 'def5678',
    run_number: 2,
    event: 'push',
    status: 'completed',
    conclusion: 'timed_out',
    created_at: '2026-08-02T10:00:00Z',
    updated_at: '2026-08-02T11:00:00Z', // 3600 seconds
    html_url: 'https://github.com/godotengine/godot/actions/runs/102',
  },
  {
    id: 103,
    name: 'CI Runner',
    workflow_id: 1,
    head_branch: 'master',
    head_sha: 'ghi9012',
    run_number: 3,
    event: 'pull_request',
    status: 'completed',
    conclusion: 'failure',
    created_at: '2026-08-03T10:00:00Z',
    updated_at: '2026-08-03T10:15:00Z', // 900 seconds
    html_url: 'https://github.com/godotengine/godot/actions/runs/103',
  },
];

export const mockJobsForRun101: WorkflowJob[] = [
  {
    id: 201,
    run_id: 101,
    name: 'Linux Build & Test (editor)',
    status: 'completed',
    conclusion: 'success',
    started_at: '2026-08-01T10:00:00Z',
    completed_at: '2026-08-01T10:10:00Z', // 600s
    labels: ['ubuntu-latest'],
    steps: [
      { name: 'Set up SCons', status: 'completed', conclusion: 'success', number: 1 },
      { name: 'Compile SCons target', status: 'completed', conclusion: 'success', number: 2 },
    ],
  },
  {
    id: 202,
    run_id: 101,
    name: 'Windows Build (msvc)',
    status: 'completed',
    conclusion: 'success',
    started_at: '2026-08-01T10:00:00Z',
    completed_at: '2026-08-01T10:18:00Z', // 1080s
    labels: ['windows-latest'],
    steps: [
      { name: 'Compile SCons target', status: 'completed', conclusion: 'success', number: 1 },
    ],
  },
];

export const mockJobsForRun102: WorkflowJob[] = [
  {
    id: 203,
    run_id: 102,
    name: 'macOS Build (editor/debug)',
    status: 'completed',
    conclusion: 'timed_out',
    started_at: '2026-08-02T10:00:00Z',
    completed_at: '2026-08-02T11:00:00Z', // 3600s
    labels: ['macos-latest'],
    steps: [
      { name: 'Compile SCons target', status: 'completed', conclusion: 'timed_out', number: 1 },
    ],
  },
  {
    id: 204,
    run_id: 102,
    name: 'Android Export Template Build',
    status: 'completed',
    conclusion: 'failure',
    started_at: '2026-08-02T10:00:00Z',
    completed_at: '2026-08-02T10:12:00Z', // 720s
    labels: ['ubuntu-latest', 'android'],
    steps: [
      { name: 'Validate Documentation (doctool)', status: 'completed', conclusion: 'failure', number: 1 },
    ],
  },
];

export const mockJobsForRun103: WorkflowJob[] = [
  {
    id: 205,
    run_id: 103,
    name: 'Web / HTML5 Build (emscripten)',
    status: 'completed',
    conclusion: 'failure',
    started_at: '2026-08-03T10:00:00Z',
    completed_at: '2026-08-03T10:15:00Z', // 900s
    labels: ['ubuntu-latest', 'javascript'],
    steps: [
      { name: 'Run Unit Tests (godot --test)', status: 'completed', conclusion: 'failure', number: 1 },
    ],
  },
];

export const mockLogJob203 = `
[00:15:20] scons: building target editor/godot.macos.editor.x86_64
[00:45:00] compiling main/main.cpp
[01:00:00] Error: continuous execution halted after 3600 seconds.
scons: building terminated because of errors. g++: fatal error: Killed signal terminated program cc1plus
`;

export const mockLogJob204 = `
[00:02:00] Running doctool validation...
[00:05:00] godot --doctool doc/classes
[00:12:00] Error: doctool validation failed for class Node3D.
`;

export const mockLogJob205 = `
[00:01:00] Initializing test framework...
[00:05:00] godot --test
[00:15:00] [DOCTEST] running tests... waiting on thread lock in test_main.cpp
`;
