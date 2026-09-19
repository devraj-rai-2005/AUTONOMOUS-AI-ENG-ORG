import React from 'react';
import { 
  Search, 
  FileCode, 
  CheckCircle, 
  AlertTriangle, 
  ShieldCheck, 
  GitPullRequest, 
  Wrench,
  Clock
} from 'lucide-react';
import { WorkflowStatus } from '@/types';

interface StepDefinition {
  id: string;
  name: string;
  icon: React.ComponentType<{ className?: string }>;
}

const PIPELINE_STEPS: StepDefinition[] = [
  { id: 'analyze_requirements', name: 'Analysis', icon: Search },
  { id: 'repository_intelligence', name: 'Discovery', icon: FileCode },
  { id: 'architecture', name: 'Architecture', icon: CheckCircle },
  { id: 'implement', name: 'Dev Implementation', icon: Wrench },
  { id: 'test_execution', name: 'Sandbox Testing', icon: AlertTriangle },
  { id: 'security_review', name: 'Security Audit', icon: ShieldCheck },
  { id: 'code_review', name: 'Code Review', icon: CheckCircle },
  { id: 'git_release', name: 'Release & PR', icon: GitPullRequest },
];

interface Props {
  activeNode: string;
  workflowStatus: WorkflowStatus;
}

export const PipelineVisualizer: React.FC<Props> = ({ activeNode, workflowStatus }) => {
  const isInterrupted = workflowStatus.startsWith('waiting_');
  const isFailed = workflowStatus === 'failed';
  const isComplete = workflowStatus === 'completed';

  const getStepStatus = (index: number, stepId: string) => {
    const currentIndex = PIPELINE_STEPS.findIndex((s) => s.id === activeNode);
    if (isComplete) return 'completed';
    if (isFailed && stepId === activeNode) return 'failed';
    if (stepId === activeNode && isInterrupted) return 'interrupted';
    if (stepId === activeNode) return 'active';
    if (currentIndex > index) return 'completed';
    return 'pending';
  };

  return (
    <div className="w-full bg-slate-900 border border-slate-800 rounded-lg p-5 shadow-xl">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-semibold tracking-wider uppercase text-slate-400">
          Autonomous Orchestration Graph
        </h3>
        <span className="flex items-center gap-2 text-xs font-mono px-2.5 py-1 rounded-full bg-slate-800 border border-slate-700 text-slate-300">
          <span className={`w-2 h-2 rounded-full ${isInterrupted ? 'bg-amber-400 animate-ping' : 'bg-emerald-400'}`} />
          {workflowStatus}
        </span>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-3">
        {PIPELINE_STEPS.map((step, idx) => {
          const status = getStepStatus(idx, step.id);
          const Icon = step.icon;

          return (
            <div
              key={step.id}
              className={`flex flex-col items-center justify-center p-3 rounded-md border text-center transition-all ${
                status === 'active'
                  ? 'bg-blue-950/50 border-blue-500 text-blue-300 ring-2 ring-blue-500/20 shadow-lg'
                  : status === 'interrupted'
                  ? 'bg-amber-950/50 border-amber-500 text-amber-300 animate-pulse'
                  : status === 'completed'
                  ? 'bg-emerald-950/20 border-emerald-800 text-emerald-400'
                  : status === 'failed'
                  ? 'bg-rose-950/40 border-rose-600 text-rose-400'
                  : 'bg-slate-950/40 border-slate-800/80 text-slate-500'
              }`}
            >
              <div className="p-2 rounded-full mb-1.5 bg-slate-900/60 border border-current">
                <Icon className="w-4 h-4" />
              </div>
              <span className="text-xs font-medium leading-tight">{step.name}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
};