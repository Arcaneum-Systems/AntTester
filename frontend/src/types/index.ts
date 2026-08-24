export type TestStatus = 'PASS' | 'FAIL' | 'ERROR' | 'UNRESOLVED' | 'UNTESTED';

export interface TestInput {
  args: any[];
  kwargs: Record<string, any>;
}

export interface GoldenOutput {
  type: 'value' | 'exception';
  value?: any;
  exception_type?: string;
  exception_message_contains?: string;
}

export interface ActualOutput {
  type: string;
  value?: any;
  value_repr?: string;
  exception_type?: string;
  exception_message?: string;
  traceback?: string;
}

export interface TestCaseResult {
  id: string;
  description: string;
  status: TestStatus;
  input: TestInput;
  golden_output: GoldenOutput;
  actual_output?: ActualOutput;
  diff_message?: string;
  duration_ms: number;
  error_message?: string;
  tags: string[];
}

export interface FunctionResult {
  name: string;
  signature?: string;
  docstring?: string;
  line_start?: number;
  line_end?: number;
  status: TestStatus;
  tests: TestCaseResult[];
  unresolved_reason?: string;
}

export interface FileResult {
  file_path: string;
  status: TestStatus;
  functions: Record<string, FunctionResult>;
  parse_error?: string;
}

export interface SuiteSummary {
  total_tests: number;
  passed: number;
  failed: number;
  errors: number;
  unresolved: number;
  untested_functions: number;
  duration_ms: number;
}

export interface SuiteResult {
  schema_version: string;
  project_name: string;
  project_root: string;
  summary: SuiteSummary;
  files: Record<string, FileResult>;
}

export interface FunctionSourceResponse {
  file: string;
  function: string;
  signature?: string;
  docstring?: string;
  line_start?: number;
  line_end?: number;
  source_code?: string;
}

export interface HealthResponse {
  status: string;
  version: string;
  default_project?: string;
  default_tests?: string;
}
