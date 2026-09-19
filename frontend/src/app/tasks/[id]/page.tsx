'use client';

import React, { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import { GitPullRequest, ExternalLink, RefreshCw, Cpu, Layers } from 'lucide-react';
import { useTaskStream } from '@/hooks/useTaskStream';
import { PipelineVisualizer } from '@/components/pipeline/PipelineVisualizer';
import { AgentTerminal } from '@/components/terminal/AgentTerminal';
import { DiffViewer } from '@/components/workspace/DiffViewer';
import { ApprovalModal } from '@/components/workspace/ApprovalModal';
import { TaskDetails } from '@/types';

export default function TaskWorkspacePage() {
  const params = useParams();
  const taskId = params.id as string;

  const [task, setTask] = useState<TaskDetails | null>(null);
  const stream = useTaskStream(taskId, task?.status || 'pending');

  const fetchTaskDetails = async () => {
    const apiBase = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
    try {
      const res = await fetch(`${apiBase}/api/v1/tasks/${taskId}`);
      if (res.ok) {
        const data = await res.json();
        setTask(data);
      }
    } catch (err) {
      console.error('Failed to load task metadata:', err);
    }
  };

  useEffect(() => {
    fetchTaskDetails();
  }, [taskId]);

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 p-6 space-y-6">
      {/* Top Bar Navigation */}
      <header className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
              <Cpu className="w-5 h-5 text-cyan-400" />
              Autonomous Engineering Mission
            </h1>
            <span className="font-mono text-xs text-slate-500 bg-slate-900 border border-slate-800 px-2 py-0.5 rounded">
              {taskId}
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1 max-w-2xl truncate">
            {task?.user_request || 'Loading task parameters...'}
          </p>
        </div>

        {task?.pull_request_url && (
          <a
            href={task.pull_request_url}
            target="_blank"
            rel="noreferrer"
            className="flex items-center gap-2 px-3 py-1.5 rounded-md bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white shadow-lg transition-colors"
          >
            <GitPullRequest className="w-4 h-4" /> View Pull Request <ExternalLink className="w-3.5 h-3.5 ml-0.5" />
          </a>
        )}
      </header>

      {/* Dynamic Graph State Visualizer */}
      <PipelineVisualizer
        activeNode={stream.activeNode}
        workflowStatus={stream.workflowStatus}
      />

      {/* HITL Modal Interruption */}
      {stream.interruptData && (
        <ApprovalModal
          taskId={taskId}
          nodeName={stream.activeNode}
          payload={stream.interruptData}
          onDecisionSubmitted={fetchTaskDetails}
        />
      )}

      {/* Main Grid: Code Diff Viewer and Agent Event Bus */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="space-y-3">
          <h2 className="text-sm font-semibold tracking-wide uppercase text-slate-400 flex items-center gap-2">
            <Layers className="w-4 h-4 text-cyan-400" /> Code Workspace Modifications
          </h2>
          <DiffViewer diff={task?.uncommitted_diff} />
        </div>

        <div className="space-y-3">
          <h2 className="text-sm font-semibold tracking-wide uppercase text-slate-400 flex items-center gap-2">
            <Cpu className="w-4 h-4 text-cyan-400" /> Execution Activity
          </h2>
          <AgentTerminal logs={stream.logs} />
        </div>
      </div>
    </main>
  );
}