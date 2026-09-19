import React from 'react';
import { GitCommit, FileDiff } from 'lucide-react';

interface Props {
  diff?: string | null;
}

export const DiffViewer: React.FC<Props> = ({ diff }) => {
  if (!diff || !diff.trim() || diff === '(no changes)') {
    return (
      <div className="flex flex-col items-center justify-center h-64 border border-dashed border-slate-800 rounded-lg p-6 bg-slate-900/40 text-slate-500">
        <FileDiff className="w-8 h-8 mb-2 opacity-50" />
        <p className="text-sm">Working tree is clean. No uncommitted modifications.</p>
      </div>
    );
  }

  const lines = diff.split('\n');

  return (
    <div className="border border-slate-800 rounded-lg overflow-hidden bg-slate-950 font-mono text-xs shadow-xl">
      <div className="flex items-center justify-between px-4 py-2.5 bg-slate-900 border-b border-slate-800 text-slate-400">
        <div className="flex items-center gap-2">
          <GitCommit className="w-4 h-4 text-emerald-400" />
          <span className="font-semibold text-slate-200">Pending Changes (Working Tree)</span>
        </div>
        <span className="text-[11px] text-slate-500">{lines.length} lines</span>
      </div>

      <div className="overflow-x-auto max-h-[500px] p-2 select-text">
        {lines.map((line, idx) => {
          let rowStyle = 'text-slate-400';
          if (line.startsWith('+') && !line.startsWith('+++')) {
            rowStyle = 'bg-emerald-950/40 text-emerald-300 font-medium';
          } else if (line.startsWith('-') && !line.startsWith('---')) {
            rowStyle = 'bg-rose-950/40 text-rose-400 line-through';
          } else if (line.startsWith('@@')) {
            rowStyle = 'bg-blue-950/30 text-blue-400 border-y border-blue-900/40 my-1 py-0.5';
          }

          return (
            <div key={idx} className={`px-2 py-0.5 whitespace-pre ${rowStyle}`}>
              {line || ' '}
            </div>
          );
        })}
      </div>
    </div>
  );
};