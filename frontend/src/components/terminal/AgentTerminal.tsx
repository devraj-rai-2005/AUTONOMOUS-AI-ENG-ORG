import React, { useEffect, useRef } from 'react';
import { Terminal, Bot } from 'lucide-react';
import { StreamLogEvent } from '@/types';

interface Props {
  logs: StreamLogEvent[];
}

export const AgentTerminal: React.FC<Props> = ({ logs }) => {
  const terminalEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    terminalEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs]);

  return (
    <div className="flex flex-col h-[400px] border border-slate-800 rounded-lg bg-slate-950 font-mono text-xs overflow-hidden shadow-2xl">
      <div className="flex items-center justify-between px-4 py-2.5 bg-slate-900 border-b border-slate-800">
        <div className="flex items-center gap-2 text-slate-300">
          <Terminal className="w-4 h-4 text-cyan-400" />
          <span className="font-semibold">Agent Execution Bus</span>
        </div>
        <span className="flex items-center gap-1.5 text-[11px] text-slate-500">
          <span className="w-2 h-2 rounded-full bg-cyan-400 animate-pulse" />
          Live Stream
        </span>
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-2 select-text">
        {logs.length === 0 ? (
          <div className="text-slate-600 italic">Waiting for graph execution events...</div>
        ) : (
          logs.map((log, index) => (
            <div key={index} className="flex items-start gap-2.5 leading-relaxed">
              <span className="text-slate-600 shrink-0">
                {new Date(log.timestamp * 1000).toLocaleTimeString()}
              </span>
              <span className="px-1.5 py-0.2 rounded bg-slate-800 text-cyan-400 font-bold text-[10px] shrink-0 border border-slate-700">
                {log.agent}
              </span>
              <span className="text-slate-300 break-all">{log.message}</span>
            </div>
          ))
        )}
        <div ref={terminalEndRef} />
      </div>
    </div>
  );
};