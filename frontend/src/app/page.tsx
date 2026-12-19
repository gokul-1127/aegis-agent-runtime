"use client";

import { useEffect, useState } from "react";

type Task = {
  id: string;
  name: string;
  status: string;
  created_at: string;
};
type TaskList = { items: Task[]; total: number };
type Workflow = {
  id: string;
  name: string;
  status: string;
  created_at: string;
  steps: { id: string; name: string; status: string }[];
};

const apiBase = process.env.NEXT_PUBLIC_AEGIS_API_URL ?? "http://localhost:8000";

export default function Dashboard() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const controller = new AbortController();
    async function loadDashboard() {
      try {
        const [taskResponse, workflowResponse] = await Promise.all([
          fetch(apiBase + "/api/v1/tasks?page=1&page_size=50", {
            signal: controller.signal, cache: "no-store",
          }),
          fetch(apiBase + "/api/v1/workflows?limit=50", {
            signal: controller.signal, cache: "no-store",
          }),
        ]);
        if (!taskResponse.ok) throw new Error("Tasks API returned " + taskResponse.status);
        if (!workflowResponse.ok) throw new Error("Workflows API returned " + workflowResponse.status);
        const taskData = (await taskResponse.json()) as TaskList;
        const workflowData = (await workflowResponse.json()) as Workflow[];
        setTasks(taskData.items);
        setTotal(taskData.total);
        setWorkflows(workflowData);
        setError("");
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(err instanceof Error ? err.message : "Unable to load dashboard");
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }
    void loadDashboard();
    return () => controller.abort();
  }, []);

  const counts: Record<string, number> = {};
  for (const task of tasks) counts[task.status] = (counts[task.status] || 0) + 1;
  const workflowCounts: Record<string, number> = {};
  for (const workflow of workflows) {
    workflowCounts[workflow.status] = (workflowCounts[workflow.status] || 0) + 1;
  }
  const metric = (value: number) => loading ? "—" : String(value);

  return (
    <main className="shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">AUTONOMOUS EXECUTION PLATFORM</p>
          <h1>AEGIS</h1>
        </div>
        <span className="status"><i /> Runtime dashboard</span>
      </header>

      <section className="intro">
        <div>
          <p className="eyebrow">CONTROL CENTER</p>
          <h2>Execution overview</h2>
          <p>Monitor task activity and multi-step workflow execution.</p>
        </div>
        <a href={apiBase + "/docs"} target="_blank" rel="noreferrer">
          API documentation ↗
        </a>
      </section>

      {error ? (
        <div className="notice" role="alert">
          Backend connection unavailable: {error}. Start the FastAPI service and
          configure NEXT_PUBLIC_AEGIS_API_URL if it runs elsewhere.
        </div>
      ) : null}

      <section className="metrics" aria-label="Task metrics">
        <article><span>Total tasks</span><strong>{metric(total)}</strong></article>
        <article><span>Completed tasks</span><strong>{metric(counts["COMPLETED"] || 0)}</strong></article>
        <article><span>Running tasks</span><strong>{metric(counts["RUNNING"] || 0)}</strong></article>
        <article><span>Failed tasks</span><strong>{metric(counts["FAILED"] || 0)}</strong></article>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div><p className="eyebrow">ORCHESTRATION</p><h2>Recent workflows</h2></div>
          <span>{loading ? "Loading…" : workflows.length + " shown"}</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Workflow</th><th>Status</th><th>Steps</th><th>Created</th><th>Identifier</th></tr></thead>
            <tbody>
              {workflows.map((workflow) => (
                <tr key={workflow.id}>
                  <td>{workflow.name}</td>
                  <td><span className={"pill " + workflow.status.toLowerCase()}>{workflow.status}</span></td>
                  <td>{workflow.steps.length}</td>
                  <td>{new Date(workflow.created_at).toLocaleString()}</td>
                  <td className="mono">{workflow.id.slice(0, 8)}</td>
                </tr>
              ))}
              {!loading && workflows.length === 0 ? (
                <tr><td colSpan={5} className="empty">No workflows created yet.</td></tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel" style={{ marginTop: 20 }}>
        <div className="panel-heading">
          <div><p className="eyebrow">ACTIVITY</p><h2>Recent tasks</h2></div>
          <span>{loading ? "Loading…" : tasks.length + " shown"}</span>
        </div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Task</th><th>Status</th><th>Created</th><th>Identifier</th></tr></thead>
            <tbody>
              {tasks.map((task) => (
                <tr key={task.id}>
                  <td>{task.name}</td>
                  <td><span className={"pill " + task.status.toLowerCase()}>{task.status}</span></td>
                  <td>{new Date(task.created_at).toLocaleString()}</td>
                  <td className="mono">{task.id.slice(0, 8)}</td>
                </tr>
              ))}
              {!loading && tasks.length === 0 ? (
                <tr><td colSpan={4} className="empty">No tasks found.</td></tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </section>
      <footer>AEGIS · Development dashboard · API: {apiBase}</footer>
    </main>
  );
}
