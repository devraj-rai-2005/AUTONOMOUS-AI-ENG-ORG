'use client';

import { useEffect, useState, useRef } from 'react';
import { StreamLogEvent, WorkflowStatus } from '@/types';

interface StreamState {
  activeNode: string;
  workflowStatus: WorkflowStatus;
  logs: StreamLogEvent[];
  interruptData: any | null;
  isConnected: boolean;
  error: string | null;
}

export function useTaskStream(taskId: string, initialStatus: WorkflowStatus = 'pending') {
  const [state, setState] = useState<StreamState>({
    activeNode: 'analyze_requirements',
    workflowStatus: initialStatus,
    logs: [],
    interruptData: null,
    isConnected: false,
    error: null,
  });

  const eventSourceRef = useRef<EventSource | null>(null);

  useEffect(() => {
    if (!taskId) return;

    const apiBase = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
    const sseUrl = `${apiBase}/api/v1/tasks/${taskId}/stream`;
    const es = new EventSource(sseUrl);
    eventSourceRef.current = es;

    es.onopen = () => {
      setState((prev) => ({ ...prev, isConnected: true, error: null }));
    };

    es.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data);

        if (payload.type === 'connected') {
          return;
        }

        if (payload.type === 'node_update') {
          setState((prev) => ({
            ...prev,
            activeNode: payload.node,
            workflowStatus: payload.status,
            logs: payload.event_logs ? [...prev.logs, ...payload.event_logs] : prev.logs,
            // Clear prior interrupts when node advances
            interruptData: null,
          }));
        }

        if (payload.type === 'interrupt') {
          setState((prev) => ({
            ...prev,
            activeNode: payload.node,
            workflowStatus:
              payload.node === 'wait_plan_approval'
                ? 'waiting_plan_approval'
                : 'waiting_release_approval',
            interruptData: payload.interrupt_payload,
          }));
        }

        if (payload.type === 'error') {
          setState((prev) => ({ ...prev, error: payload.message }));
        }
      } catch (err) {
        console.error('Failed to parse SSE payload:', err);
      }
    };

    es.onerror = () => {
      setState((prev) => ({ ...prev, isConnected: false }));
      es.close();
    };

    return () => {
      es.close();
    };
  }, [taskId]);

  return state;
}