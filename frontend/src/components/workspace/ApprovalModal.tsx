'use client';

import React, { useState } from 'react';
import { AlertCircle, CheckCircle2, XCircle, Edit3 } from 'lucide-react';
import { HumanDecision } from '@/types';

interface Props {
  taskId: string;
  nodeName: string;
  payload: any;
  onDecisionSubmitted: () => void;
}

export const ApprovalModal: React.FC<Props> = ({ taskId, nodeName, payload, onDecisionSubmitted }) => {
  const [feedback, setFeedback] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (decision: HumanDecision) => {
    setSubmitting(true);
    const apiBase = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

    try {
      const res = await fetch(`${apiBase}/api/v1/tasks/${taskId}/approval`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ decision, feedback }),
      });

      if (res.ok) {
        onDecisionSubmitted();
      }
    } catch (err) {
      console.error('Failed to submit approval decision:', err);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
      <div className="w-full max-w-2xl bg-slate-900 border border-slate-700 rounded-xl shadow-2xl p-6 space-y-4 text-slate-200">
        <div className="flex items-center gap-3 border-b border-slate-800 pb-3">
          <AlertCircle className="w-6 h-6 text-amber-400 shrink-0" />
          <div>
            <h3 className="font-bold text-base text-slate-100">Human-in-the-Loop Interruption Gate</h3>
            <p className="text-xs text-slate-400">Execution paused at: <span className="font-mono text-cyan-400">{nodeName}</span></p>
          </div>
        </div>

        {payload?.plan && (
          <div className="max-h-56 overflow-y-auto p-3 rounded bg-slate-950 border border-slate-800 font-mono text-xs whitespace-pre-wrap text-slate-300">
            {payload.plan}
          </div>
        )}

        <div className="space-y-1.5">
          <label className="text-xs font-semibold text-slate-400">Feedback or Modification Directives</label>
          <textarea
            className="w-full h-20 p-2.5 rounded bg-slate-950 border border-slate-800 text-xs font-mono text-slate-200 focus:outline-none focus:border-cyan-500"
            placeholder="Add adjustments (required if requesting changes or rejecting)..."
            value={feedback}
            onChange={(e) => setFeedback(e.target.value)}
          />
        </div>

        <div className="flex items-center justify-end gap-3 pt-2">
          <button
            disabled={submitting}
            onClick={() => handleSubmit('rejected')}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded bg-rose-950/80 hover:bg-rose-900 border border-rose-800 text-rose-200 text-xs font-semibold transition-colors disabled:opacity-50"
          >
            <XCircle className="w-4 h-4" /> Reject & Abort
          </button>
          <button
            disabled={submitting || !feedback.trim()}
            onClick={() => handleSubmit('changes_requested')}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded bg-amber-950/80 hover:bg-amber-900 border border-amber-800 text-amber-200 text-xs font-semibold transition-colors disabled:opacity-50"
          >
            <Edit3 className="w-4 h-4" /> Request Adjustments
          </button>
          <button
            disabled={submitting}
            onClick={() => handleSubmit('approved')}
            className="flex items-center gap-1.5 px-4 py-2 rounded bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold shadow-lg shadow-emerald-900/40 transition-colors disabled:opacity-50"
          >
            <CheckCircle2 className="w-4 h-4" /> Approve Execution
          </button>
        </div>
      </div>
    </div>
  );
};