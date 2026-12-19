"use client";

import { FormEvent, useEffect, useState } from "react";

type Task = { id: string; name: string; status: string; created_at: string };
type Workflow = { id: string; name: string; status: string; created_at: string; steps: { id: string; name: string; status: string }[] };
type Workspace = { id: string; name: string; slug: string; role: string };
type Token = { access_token: string; tenant_id: string; role: string; expires_in: number };

const apiBase = process.env.NEXT_PUBLIC_AEGIS_API_URL ?? "http://localhost:8000";
const tokenKey = "aegis_access_token";

export default function Dashboard() {
  const [token, setToken] = useState("");
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [organization, setOrganization] = useState("");
  const [authError, setAuthError] = useState("");
  const [busy, setBusy] = useState(false);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [activeTenant, setActiveTenant] = useState("");

  useEffect(() => { const saved = sessionStorage.getItem(tokenKey); if (saved) setToken(saved); }, []);

  async function request(path: string, init: RequestInit = {}) {
    const headers = new Headers(init.headers);
    headers.set("Authorization", "Bearer " + token);
    if (init.body) headers.set("Content-Type", "application/json");
    const response = await fetch(apiBase + path, { ...init, headers, cache: "no-store" });
    if (response.status === 401) { sessionStorage.removeItem(tokenKey); setToken(""); throw new Error("Session expired. Please sign in again."); }
    if (!response.ok) throw new Error((await response.json().catch(() => ({}))).detail || "Request failed (" + response.status + ")");
    return response;
  }

  async function authenticate(event: FormEvent) {
    event.preventDefault(); setBusy(true); setAuthError("");
    try {
      const endpoint = mode === "login" ? "/api/v1/auth/login" : "/api/v1/auth/register";
      const body = mode === "login" ? { email, password } : { email, password, full_name: fullName, organization_name: organization };
      const response = await fetch(apiBase + endpoint, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Authentication failed");
      const result = data as Token;
      sessionStorage.setItem(tokenKey, result.access_token); setToken(result.access_token); setActiveTenant(result.tenant_id);
    } catch (err) { setAuthError(err instanceof Error ? err.message : "Authentication failed"); }
    finally { setBusy(false); }
  }

  useEffect(() => {
    if (!token) return;
    let cancelled = false;
    async function load() {
      setLoading(true);
      try {
        const [t, w, tenants, profile] = await Promise.all([
          request("/api/v1/tasks?page=1&page_size=50"),
          request("/api/v1/workflows?limit=50"),
          request("/api/v1/auth/tenants"),
          request("/api/v1/auth/me"),
        ]);
        const taskData = await t.json(); const workflowData = await w.json(); const tenantData = await tenants.json(); const profileData = await profile.json();
        if (!cancelled) { setTasks(taskData.items); setTotal(taskData.total); setWorkflows(workflowData); setWorkspaces(tenantData); setActiveTenant(profileData.tenant_id); setError(""); }
      } catch (err) { if (!cancelled) setError(err instanceof Error ? err.message : "Unable to load dashboard"); }
      finally { if (!cancelled) setLoading(false); }
    }
    void load(); return () => { cancelled = true; };
  }, [token]);

  async function switchWorkspace(id: string) {
    try {
      const response = await request("/api/v1/auth/tenants/" + id + "/switch", { method: "POST" });
      const data = await response.json() as Token;
      sessionStorage.setItem(tokenKey, data.access_token); setToken(data.access_token); setActiveTenant(id);
    } catch (err) { setError(err instanceof Error ? err.message : "Workspace switch failed"); }
  }

  function logout() { sessionStorage.removeItem(tokenKey); setToken(""); setTasks([]); setWorkflows([]); setWorkspaces([]); }
  if (!token) return (
    <main className="shell">
      <header className="topbar"><div><p className="eyebrow">AUTONOMOUS EXECUTION PLATFORM</p><h1>AEGIS</h1></div><span className="status"><i /> Secure workspace access</span></header>
      <section className="panel" style={{ maxWidth: 520, margin: "64px auto" }}>
        <div className="panel-heading"><div><p className="eyebrow">WORKSPACE ACCOUNT</p><h2>{mode === "login" ? "Sign in to AEGIS" : "Create your workspace"}</h2></div></div>
        <form onSubmit={authenticate} style={{ display: "grid", gap: 14 }}>
          {mode === "register" ? <><label>Full name<input required maxLength={160} value={fullName} onChange={e => setFullName(e.target.value)} /></label><label>Organization name<input required minLength={2} maxLength={160} value={organization} onChange={e => setOrganization(e.target.value)} /></label></> : null}
          <label>Email<input required type="email" autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} /></label>
          <label>Password<input required type="password" minLength={12} autoComplete={mode === "login" ? "current-password" : "new-password"} value={password} onChange={e => setPassword(e.target.value)} /></label>
          {authError ? <p className="notice" role="alert">{authError}</p> : null}
          <button disabled={busy} type="submit">{busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}</button>
        </form>
        <p style={{ marginTop: 18 }}>{mode === "login" ? "New to AEGIS?" : "Already have an account?"} <button type="button" onClick={() => { setMode(mode === "login" ? "register" : "login"); setAuthError(""); }}>{mode === "login" ? "Create a workspace" : "Sign in"}</button></p>
        <small>Access tokens are held in this browser tab session and cleared on sign out.</small>
      </section>
    </main>
  );

  const counts: Record<string, number> = {};
  for (const task of tasks) counts[task.status] = (counts[task.status] || 0) + 1;
  const metric = (value: number) => loading ? "—" : String(value);
  return (
    <main className="shell">
      <header className="topbar"><div><p className="eyebrow">AUTONOMOUS EXECUTION PLATFORM</p><h1>AEGIS</h1></div><div style={{ display: "flex", gap: 12, alignItems: "center" }}><select aria-label="Workspace" value={activeTenant || workspaces[0]?.id || ""} onChange={e => void switchWorkspace(e.target.value)}>{workspaces.map(w => <option key={w.id} value={w.id}>{w.name} · {w.role}</option>)}</select><button type="button" onClick={logout}>Sign out</button></div></header>
      <section className="intro"><div><p className="eyebrow">CONTROL CENTER</p><h2>Execution overview</h2><p>Monitor task activity and multi-step workflow execution.</p></div><a href={apiBase + "/docs"} target="_blank" rel="noreferrer">API documentation ↗</a></section>
      {error ? <div className="notice" role="alert">{error}</div> : null}
      <section className="metrics" aria-label="Task metrics">
        <article><span>Total tasks</span><strong>{metric(total)}</strong></article><article><span>Completed tasks</span><strong>{metric(counts.COMPLETED || 0)}</strong></article><article><span>Running tasks</span><strong>{metric(counts.RUNNING || 0)}</strong></article><article><span>Failed tasks</span><strong>{metric(counts.FAILED || 0)}</strong></article>
      </section>
      <section className="panel"><div className="panel-heading"><div><p className="eyebrow">ORCHESTRATION</p><h2>Recent workflows</h2></div><span>{loading ? "Loading…" : workflows.length + " shown"}</span></div><div className="table-wrap"><table><thead><tr><th>Workflow</th><th>Status</th><th>Steps</th><th>Created</th><th>Identifier</th></tr></thead><tbody>{workflows.map(w => <tr key={w.id}><td>{w.name}</td><td><span className={"pill " + w.status.toLowerCase()}>{w.status}</span></td><td>{w.steps.length}</td><td>{new Date(w.created_at).toLocaleString()}</td><td className="mono">{w.id.slice(0,8)}</td></tr>)}{!loading && workflows.length === 0 ? <tr><td colSpan={5} className="empty">No workflows created yet.</td></tr> : null}</tbody></table></div></section>
      <section className="panel" style={{ marginTop: 20 }}><div className="panel-heading"><div><p className="eyebrow">ACTIVITY</p><h2>Recent tasks</h2></div><span>{loading ? "Loading…" : tasks.length + " shown"}</span></div><div className="table-wrap"><table><thead><tr><th>Task</th><th>Status</th><th>Created</th><th>Identifier</th></tr></thead><tbody>{tasks.map(t => <tr key={t.id}><td>{t.name}</td><td><span className={"pill " + t.status.toLowerCase()}>{t.status}</span></td><td>{new Date(t.created_at).toLocaleString()}</td><td className="mono">{t.id.slice(0,8)}</td></tr>)}{!loading && tasks.length === 0 ? <tr><td colSpan={4} className="empty">No tasks found.</td></tr> : null}</tbody></table></div></section>
      <footer>AEGIS · Authenticated multi-tenant dashboard · API: {apiBase}</footer>
    </main>
  );
}
