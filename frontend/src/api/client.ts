import {
  FunctionSourceResponse,
  HealthResponse,
  SuiteResult,
} from '../types';

const API_BASE = '/api';

export async function checkHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error('API server is unreachable');
  return res.json();
}

export async function loadProject(rootPath: string): Promise<SuiteResult> {
  const res = await fetch(`${API_BASE}/project/load`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ root_path: rootPath }),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errorData.detail || 'Failed to load project');
  }
  return res.json();
}

export async function uploadTestsFile(file: File): Promise<any> {
  const formData = new FormData();
  formData.append('file', file);
  const res = await fetch(`${API_BASE}/tests/upload`, {
    method: 'POST',
    body: formData,
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errorData.detail || 'Failed to upload test JSON');
  }
  return res.json();
}

export async function loadTests(testsPath?: string, testsJson?: string): Promise<any> {
  const res = await fetch(`${API_BASE}/tests/load`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ tests_path: testsPath, tests_json: testsJson }),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errorData.detail || 'Failed to load test JSON');
  }
  return res.json();
}

export async function runTests(params: {
  project_path?: string;
  tests_path?: string;
  tests_json?: string;
  filter_file?: string;
  filter_function?: string;
  filter_test_id?: string;
}): Promise<SuiteResult> {
  const res = await fetch(`${API_BASE}/run`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errorData.detail || 'Failed to execute tests');
  }
  return res.json();
}

export async function getLatestResults(): Promise<SuiteResult> {
  const res = await fetch(`${API_BASE}/results`);
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errorData.detail || 'No results available');
  }
  return res.json();
}

export async function fetchFunctionSource(
  file: string,
  functionName: string,
  projectRoot?: string
): Promise<FunctionSourceResponse> {
  const params = new URLSearchParams({
    file,
    function: functionName,
  });
  if (projectRoot) {
    params.append('project_root', projectRoot);
  }

  const res = await fetch(`${API_BASE}/function/source?${params.toString()}`);
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errorData.detail || 'Failed to fetch function source');
  }
  return res.json();
}
