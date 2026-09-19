"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

export default function HomePage() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    user_request: "",
    repo_url: "",
    branch_name: "feature/autonomous-task",
    technical_constraints: "Use FastAPI, Pydantic v2",
    acceptance_criteria: "All unit tests passing, Swagger docs updated",
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);

    try {
      const payload = {
        user_request: formData.user_request,
        repo_url: formData.repo_url,
        branch_name: formData.branch_name,
        technical_constraints: formData.technical_constraints.split(",").map((s) => s.trim()).filter(Boolean),
        acceptance_criteria: formData.acceptance_criteria.split(",").map((s) => s.trim()).filter(Boolean),
      };

      const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const res = await fetch(`${apiUrl}/api/v1/tasks`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        throw new Error(`Failed to create task: ${res.statusText}`);
      }

      const data = await res.json();
      const taskId = data.task_id || data.id;
      if (taskId) {
        router.push(`/tasks/${taskId}`);
      }
    } catch (err) {
      console.error(err);
      alert("Error initiating autonomous task. Check console.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="max-w-4xl mx-auto py-12 px-6">
      <div className="border-b border-slate-800 pb-6 mb-8">
        <h1 className="text-3xl font-bold tracking-tight text-white">
          AI Engineering Organization
        </h1>
        <p className="text-slate-400 mt-2">
          Autonomous multi-agent lifecycle: Product Analysis → Architecture → Implementation → Test & Repair → Security Review → PR Release.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6 bg-slate-900 border border-slate-800 p-8 rounded-xl shadow-xl">
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">User Request / Objective</label>
          <textarea
            required
            rows={3}
            value={formData.user_request}
            onChange={(e) => setFormData({ ...formData, user_request: e.target.value })}
            placeholder="e.g. Implement OAuth2 token validation utility with unit tests"
            className="w-full bg-slate-950 border border-slate-700 rounded-lg p-3 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-2">Target Git Repository URL</label>
            <input
              type="text"
              required
              value={formData.repo_url}
              onChange={(e) => setFormData({ ...formData, repo_url: e.target.value })}
              placeholder="https://github.com/org/repo"
              className="w-full bg-slate-950 border border-slate-700 rounded-lg p-3 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-2">Feature Branch Name</label>
            <input
              type="text"
              required
              value={formData.branch_name}
              onChange={(e) => setFormData({ ...formData, branch_name: e.target.value })}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg p-3 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">Technical Constraints (comma-separated)</label>
          <input
            type="text"
            value={formData.technical_constraints}
            onChange={(e) => setFormData({ ...formData, technical_constraints: e.target.value })}
            className="w-full bg-slate-950 border border-slate-700 rounded-lg p-3 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">Acceptance Criteria (comma-separated)</label>
          <input
            type="text"
            value={formData.acceptance_criteria}
            onChange={(e) => setFormData({ ...formData, acceptance_criteria: e.target.value })}
            className="w-full bg-slate-950 border border-slate-700 rounded-lg p-3 text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="w-full py-3 px-4 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white font-medium rounded-lg transition-colors"
        >
          {loading ? "Deploying Engineering Workflow..." : "Dispatch Autonomous Task"}
        </button>
      </form>
    </main>
  );
}
