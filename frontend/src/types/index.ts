export type WorkflowStatus =
  | 'pending'
  | 'analyzing'
  | 'architecting'
  | 'waiting_plan_approval'
  | 'implementing'
  | 'testing'
  | 'healing'
  | 'security_review'
  | 'code_review'
  | 'waiting_release_approval'
  | 'completed'
  | 'failed';

export type HumanDecision = 'approved' | 'rejected' | 'changes_requested';

export interface TaskItem {
  id: string;
  title: string;
  description: string;
  target_files: string[];
  completed: boolean;
}

export interface StreamLogEvent {
  stage: string;
  agent: string;
  message: string;
  timestamp: number;
  data?: Record<string, any>;
}

export interface TestRunResult {
  passed: boolean;
  total_tests: number;
  passed_tests: number;
  failed_tests: number;
  runtime_seconds: number;
  stdout: string;
  stderr: string;
  failure_classification?: string;
}

export interface TaskDetails {
  id: string;
  project_id: string;
  status: WorkflowStatus;
  user_request: string;
  branch_name?: string;
  architecture_plan?: string;
  uncommitted_diff?: string;
  pull_request_url?: string;
  failure_reason?: string;
  retry_count: number;
}