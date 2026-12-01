import { useEffect, useState, type FormEvent } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { apiUrl } from '../lib/api';
import { useAppStore } from '../store';

interface Project {
  id: string;
  name: string;
  description: string;
  status: string;
}

type TabKey = 'overview' | 'conversations' | 'files' | 'tasks' | 'memory';

export default function Projects() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const activeProjectId = useAppStore((s) => s.activeProjectId);
  const setActiveProjectId = useAppStore((s) => s.setActiveProjectId);

  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(searchParams.get('id') || activeProjectId);
  const [detail, setDetail] = useState<any>(null);
  const [tab, setTab] = useState<TabKey>('overview');

  const [newProjName, setNewProjName] = useState('');
  const [newProjDesc, setNewProjDesc] = useState('');
  const [folderPath, setFolderPath] = useState('');
  const [folderPerm, setFolderPerm] = useState<'read' | 'read_write'>('read');
  const [mountError, setMountError] = useState<string | null>(null);

  const loadProjects = () => {
    fetch(apiUrl('/api/projects')).then((r) => r.json()).then(setProjects).catch(() => null);
  };

  const loadDetail = (id: string) => {
    fetch(apiUrl(`/api/projects/${id}`))
      .then((r) => (r.ok ? r.json() : null))
      .then(setDetail)
      .catch(() => null);
  };

  useEffect(() => {
    loadProjects();
  }, []);

  useEffect(() => {
    if (selectedId) {
      loadDetail(selectedId);
    } else {
      setDetail(null);
    }
  }, [selectedId]);

  const handleCreateProject = async (e: FormEvent) => {
    e.preventDefault();
    if (!newProjName.trim()) return;
    const res = await fetch(apiUrl('/api/projects'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: newProjName.trim(), description: newProjDesc.trim() }),
    });
    if (res.ok) {
      const created = await res.json();
      setProjects((prev) => [...prev, created]);
      setNewProjName('');
      setNewProjDesc('');
      setSelectedId(created.id);
      setActiveProjectId(created.id);
      setSearchParams({ id: created.id });
    }
  };

  const handleMountFolder = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedId || !folderPath.trim()) return;
    setMountError(null);
    const res = await fetch(apiUrl(`/api/projects/${selectedId}/folders`), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ folder_path: folderPath.trim(), permission: folderPerm }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Failed to mount folder' }));
      setMountError(err.detail || 'Failed to mount folder');
      return;
    }
    setFolderPath('');
    loadDetail(selectedId);
  };

  return (
    <div className="p-8 max-w-[1200px] mx-auto animate-[fadeIn_0.3s_ease-out] flex flex-col gap-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold mb-1">Project Workspaces</h1>
          <p className="text-sm text-md-sys-color-secondary">
            Isolated workspaces with project-scoped conversations, local Windows folders, tasks, and memory.
          </p>
        </div>
      </header>

      {/* Create Project Bar */}
      <form onSubmit={handleCreateProject} className="p-4 rounded-xl bg-md-sys-color-surface border border-md-sys-color-outline-variant flex flex-wrap gap-3">
        <input
          type="text"
          value={newProjName}
          onChange={(e) => setNewProjName(e.target.value)}
          placeholder="New project name..."
          className="flex-1 min-w-[200px] bg-md-sys-color-surface-variant border border-md-sys-color-outline-variant rounded-lg px-3 py-2 text-sm"
        />
        <input
          type="text"
          value={newProjDesc}
          onChange={(e) => setNewProjDesc(e.target.value)}
          placeholder="Short description..."
          className="flex-1 min-w-[220px] bg-md-sys-color-surface-variant border border-md-sys-color-outline-variant rounded-lg px-3 py-2 text-sm"
        />
        <button type="submit" className="px-5 py-2 rounded-lg bg-md-sys-color-primary text-md-sys-color-on-primary text-sm font-bold">
          Create Project
        </button>
      </form>

      {/* Project Selector */}
      <div className="flex flex-wrap gap-2">
        {projects.map((p) => (
          <button
            key={p.id}
            onClick={() => {
              setSelectedId(p.id);
              setActiveProjectId(p.id);
              setSearchParams({ id: p.id });
            }}
            className={`px-4 py-2 rounded-lg text-sm font-bold border transition-colors ${
              selectedId === p.id
                ? 'border-md-sys-color-primary bg-md-sys-color-primary-container text-md-sys-color-primary'
                : 'border-md-sys-color-outline-variant bg-md-sys-color-surface'
            }`}
          >
            {p.name}
          </button>
        ))}
      </div>

      {/* Unified Project Hub */}
      {detail?.project && (
        <div className="bg-md-sys-color-surface border border-md-sys-color-outline-variant rounded-xl p-6 flex flex-col gap-5">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-md-sys-color-outline-variant pb-4">
            <div>
              <h2 className="text-xl font-bold">{detail.project.name}</h2>
              <p className="text-xs text-md-sys-color-secondary">{detail.project.description || detail.project.id}</p>
            </div>
            <div className="flex gap-2">
              {(['overview', 'conversations', 'files', 'tasks', 'memory'] as TabKey[]).map((t) => (
                <button
                  key={t}
                  onClick={() => setTab(t)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-bold capitalize ${
                    tab === t
                      ? 'bg-md-sys-color-primary text-md-sys-color-on-primary'
                      : 'bg-md-sys-color-surface-variant text-md-sys-color-secondary'
                  }`}
                >
                  {t === 'files' ? 'Files & Folders' : t}
                </button>
              ))}
            </div>
          </div>

          {tab === 'overview' && (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="p-4 rounded-lg bg-md-sys-color-surface-variant">
                <div className="text-xs text-md-sys-color-secondary">Conversations</div>
                <div className="text-2xl font-bold mt-1">{detail.conversations?.length || 0}</div>
              </div>
              <div className="p-4 rounded-lg bg-md-sys-color-surface-variant">
                <div className="text-xs text-md-sys-color-secondary">Mounted Folders</div>
                <div className="text-2xl font-bold mt-1">{detail.mounted_folders?.length || 0}</div>
              </div>
              <div className="p-4 rounded-lg bg-md-sys-color-surface-variant">
                <div className="text-xs text-md-sys-color-secondary">Indexed Files</div>
                <div className="text-2xl font-bold mt-1">{detail.documents?.length || 0}</div>
              </div>
              <div className="p-4 rounded-lg bg-md-sys-color-surface-variant">
                <div className="text-xs text-md-sys-color-secondary">Tasks & Memory</div>
                <div className="text-2xl font-bold mt-1">
                  {(detail.goals?.length || 0) + (detail.memories?.length || 0)}
                </div>
              </div>
            </div>
          )}

          {tab === 'conversations' && (
            <div className="flex flex-col gap-2">
              {detail.conversations?.map((c: any) => (
                <button
                  key={c.id}
                  onClick={() => navigate(`/chat?conversation_id=${c.id}`)}
                  className="text-left p-3 rounded-lg bg-md-sys-color-surface-variant hover:border-md-sys-color-primary border border-transparent text-sm"
                >
                  {c.title}
                </button>
              ))}
              {!detail.conversations?.length && (
                <div className="text-sm text-md-sys-color-secondary">No conversations in this project yet.</div>
              )}
            </div>
          )}

          {tab === 'files' && (
            <div className="flex flex-col gap-4">
              <form onSubmit={handleMountFolder} className="flex flex-wrap gap-2">
                <input
                  type="text"
                  value={folderPath}
                  onChange={(e) => setFolderPath(e.target.value)}
                  placeholder="Windows folder path (e.g. C:\Users\you\Documents\notes)"
                  className="flex-1 min-w-[260px] bg-md-sys-color-surface-variant border border-md-sys-color-outline-variant rounded-lg px-3 py-2 text-sm"
                />
                <select
                  value={folderPerm}
                  onChange={(e) => setFolderPerm(e.target.value as any)}
                  className="bg-md-sys-color-surface-variant border border-md-sys-color-outline-variant rounded-lg px-3 py-2 text-sm"
                >
                  <option value="read">Read Only</option>
                  <option value="read_write">Read & Write</option>
                </select>
                <button type="submit" className="px-4 py-2 rounded-lg bg-md-sys-color-primary text-md-sys-color-on-primary text-sm font-bold">
                  Mount & Index Folder
                </button>
              </form>
              {mountError && <div className="text-xs text-md-sys-color-error">{mountError}</div>}

              <div className="flex flex-col gap-2">
                {detail.mounted_folders?.map((f: any) => (
                  <div key={f.id} className="p-3 rounded-lg bg-md-sys-color-surface-variant flex items-center justify-between text-xs">
                    <span className="font-mono">{f.folder_path}</span>
                    <span className="px-2 py-0.5 rounded bg-md-sys-color-surface text-md-sys-color-primary font-bold">
                      {f.permission} · {f.indexed_files_count} files
                    </span>
                  </div>
                ))}
                {detail.documents?.slice(0, 12).map((d: any) => (
                  <div key={d.id} className="p-2.5 rounded bg-md-sys-color-surface border border-md-sys-color-outline-variant text-xs font-mono truncate">
                    {d.title}
                  </div>
                ))}
              </div>
            </div>
          )}

          {tab === 'tasks' && (
            <div className="flex flex-col gap-2">
              {detail.goals?.map((g: any) => (
                <div key={g.id} className="p-3 rounded-lg bg-md-sys-color-surface-variant flex items-center justify-between text-sm">
                  <span>{g.title}</span>
                  <span className="text-xs font-bold">{g.status} ({g.progress}%)</span>
                </div>
              ))}
              {!detail.goals?.length && <div className="text-sm text-md-sys-color-secondary">No tasks yet.</div>}
            </div>
          )}

          {tab === 'memory' && (
            <div className="flex flex-col gap-2">
              {detail.memories?.map((m: any) => (
                <div key={m.id} className="p-3 rounded-lg bg-md-sys-color-surface-variant text-xs">
                  <span className="font-bold text-md-sys-color-primary">[{m.tier}]</span> {m.content}
                </div>
              ))}
              {!detail.memories?.length && <div className="text-sm text-md-sys-color-secondary">No project memories yet.</div>}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
