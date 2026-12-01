import { useEffect, useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiUrl } from '../lib/api';
import { useAppStore } from '../store';

interface Project {
  id: string;
  name: string;
  description: string;
  status: string;
}

interface Approval {
  id: string;
  goal_id: string;
  title: string;
  description: string;
  action_type: string;
  status: string;
}

export default function Home() {
  const navigate = useNavigate();
  const goals = useAppStore((s) => s.goals);
  const setGoals = useAppStore((s) => s.setGoals);
  const trace = useAppStore((s) => s.trace);
  const activeProjectId = useAppStore((s) => s.activeProjectId);
  const setActiveProjectId = useAppStore((s) => s.setActiveProjectId);

  const [projects, setProjects] = useState<Project[]>([]);
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [modelStatus, setModelStatus] = useState<any>(null);
  const [intentInput, setIntentInput] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const refreshData = () => {
    fetch(apiUrl('/api/goals')).then((r) => r.json()).then(setGoals).catch(() => null);
    fetch(apiUrl('/api/projects')).then((r) => r.json()).then(setProjects).catch(() => null);
    fetch(apiUrl('/api/approvals?status=PENDING')).then((r) => r.json()).then(setApprovals).catch(() => null);
    fetch(apiUrl('/api/models/status')).then((r) => r.json()).then(setModelStatus).catch(() => null);
  };

  useEffect(() => {
    refreshData();
  }, []);

  const handleIntentSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!intentInput.trim() || submitting) return;
    setSubmitting(true);
    try {
      const res = await fetch(apiUrl('/api/intent'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: intentInput.trim(),
          project_id: activeProjectId,
        }),
      });
      const data = await res.json();
      setIntentInput('');
      navigate(`/chat?conversation_id=${data.conversation_id || ''}`);
    } finally {
      setSubmitting(false);
    }
  };

  const handleResolveApproval = async (id: string, decision: 'APPROVED' | 'REJECTED') => {
    await fetch(apiUrl(`/api/approvals/${id}/resolve`), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ decision }),
    });
    refreshData();
  };

  const runningCount = goals.filter((g) => g.status === 'EXECUTING').length;

  return (
    <div className="p-8 max-w-[1200px] mx-auto animate-[fadeIn_0.3s_ease-out] flex flex-col gap-8">
      {/* System Status Strip */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="p-4 rounded-xl bg-md-sys-color-surface border border-md-sys-color-outline-variant">
          <div className="text-xs font-bold text-md-sys-color-secondary tracking-wider">ACTIVE MODEL</div>
          <div className="text-sm font-mono mt-1 truncate">
            {modelStatus?.local_models?.[0]
              ? `${modelStatus.local_models[0].provider}/${modelStatus.local_models[0].model}`
              : modelStatus?.active_primary || 'offline-mock'}
          </div>
        </div>
        <div className="p-4 rounded-xl bg-md-sys-color-surface border border-md-sys-color-outline-variant">
          <div className="text-xs font-bold text-md-sys-color-secondary tracking-wider">RUNNING TASKS</div>
          <div className="text-xl font-bold mt-1">{runningCount}</div>
        </div>
        <div className="p-4 rounded-xl bg-md-sys-color-surface border border-md-sys-color-outline-variant">
          <div className="text-xs font-bold text-md-sys-color-secondary tracking-wider">PENDING APPROVALS</div>
          <div className="text-xl font-bold mt-1 text-ecos-warning">{approvals.length}</div>
        </div>
      </div>

      {/* Central Command Input */}
      <section className="p-8 rounded-2xl bg-md-sys-color-surface border border-md-sys-color-outline-variant flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-2xl font-bold">What would you like to accomplish?</h1>
          <select
            value={activeProjectId || ''}
            onChange={(e) => setActiveProjectId(e.target.value || null)}
            className="bg-md-sys-color-surface-variant border border-md-sys-color-outline-variant rounded-lg px-3 py-1.5 text-xs"
          >
            <option value="">Global (No Project)</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                Project: {p.name}
              </option>
            ))}
          </select>
        </div>

        <form onSubmit={handleIntentSubmit} className="flex gap-3">
          <input
            type="text"
            value={intentInput}
            onChange={(e) => setIntentInput(e.target.value)}
            placeholder="Ask a question, or describe a multi-step task to plan and execute..."
            className="flex-1 bg-md-sys-color-surface-variant border border-md-sys-color-outline-variant rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-md-sys-color-primary"
          />
          <button
            type="submit"
            disabled={submitting}
            className="bg-md-sys-color-primary text-md-sys-color-on-primary px-6 py-3 rounded-xl font-bold hover:opacity-90 disabled:opacity-50"
          >
            {submitting ? 'Thinking...' : 'Run'}
          </button>
        </form>
      </section>

      {/* Pending Approvals */}
      {approvals.length > 0 && (
        <section>
          <h2 className="text-xs font-bold tracking-wider text-md-sys-color-secondary mb-3">PENDING APPROVALS</h2>
          <div className="flex flex-col gap-3">
            {approvals.map((apr) => (
              <div
                key={apr.id}
                className="p-4 rounded-xl bg-md-sys-color-surface border border-ecos-warning/50 flex flex-wrap items-center justify-between gap-4"
              >
                <div>
                  <div className="font-bold text-sm">{apr.title}</div>
                  <div className="text-xs text-md-sys-color-secondary">{apr.description}</div>
                </div>
                <div className="flex gap-2">
                  <button
                    onClick={() => handleResolveApproval(apr.id, 'REJECTED')}
                    className="px-3 py-1.5 rounded-lg border border-md-sys-color-outline-variant text-xs font-bold"
                  >
                    Reject
                  </button>
                  <button
                    onClick={() => handleResolveApproval(apr.id, 'APPROVED')}
                    className="px-4 py-1.5 rounded-lg bg-md-sys-color-primary text-md-sys-color-on-primary text-xs font-bold"
                  >
                    Approve & Execute
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Continue Working + Live Trace */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2">
          <h2 className="text-xs font-bold tracking-wider text-md-sys-color-secondary mb-3">CONTINUE WORKING</h2>
          {projects.length === 0 ? (
            <div
              onClick={() => navigate('/projects')}
              className="p-6 rounded-xl bg-md-sys-color-surface border border-dashed border-md-sys-color-outline-variant cursor-pointer hover:border-md-sys-color-primary text-center text-sm text-md-sys-color-secondary"
            >
              No projects yet — click to create your first Project Workspace.
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {projects.slice(0, 4).map((p) => (
                <div
                  key={p.id}
                  onClick={() => {
                    setActiveProjectId(p.id);
                    navigate(`/projects?id=${p.id}`);
                  }}
                  className="p-5 rounded-xl bg-md-sys-color-surface border border-md-sys-color-outline-variant hover:border-md-sys-color-primary cursor-pointer transition-colors"
                >
                  <div className="font-bold mb-1">{p.name}</div>
                  <div className="text-xs text-md-sys-color-secondary line-clamp-2">{p.description || 'Local workspace'}</div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div>
          <h2 className="text-xs font-bold tracking-wider text-md-sys-color-secondary mb-3">LIVE KERNEL STREAM</h2>
          <div
            onClick={() => navigate('/activity')}
            className="p-5 rounded-xl bg-md-sys-color-surface border border-md-sys-color-outline-variant cursor-pointer hover:border-md-sys-color-primary"
          >
            <div className="text-xs font-mono text-md-sys-color-primary mb-1">[{trace.module}]</div>
            <div className="text-sm font-mono text-md-sys-color-on-surface">{trace.content}</div>
          </div>
        </div>
      </div>
    </div>
  );
}
