import { useEffect, useState, type FormEvent } from 'react';
import { apiUrl } from '../lib/api';

interface Automation {
  id: string;
  name: string;
  prompt: string;
  interval_minutes: number;
  enabled: boolean;
  last_run_at?: string;
  last_status?: string;
  last_output?: string;
}

export default function Automations() {
  const [tasks, setTasks] = useState<Automation[]>([]);
  const [name, setName] = useState('');
  const [prompt, setPrompt] = useState('');
  const [intervalMinutes, setIntervalMinutes] = useState(60);

  const load = () => {
    fetch(apiUrl('/api/automations')).then((r) => r.json()).then(setTasks).catch(() => null);
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !prompt.trim()) return;
    await fetch(apiUrl('/api/automations'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: name.trim(), prompt: prompt.trim(), interval_minutes: intervalMinutes }),
    });
    setName('');
    setPrompt('');
    load();
  };

  const handleRunNow = async (id: string) => {
    await fetch(apiUrl(`/api/automations/${id}/run`), { method: 'POST' });
    load();
  };

  const handleToggle = async (id: string) => {
    await fetch(apiUrl(`/api/automations/${id}/toggle`), { method: 'POST' });
    load();
  };

  return (
    <div className="p-8 max-w-[1100px] mx-auto animate-[fadeIn_0.3s_ease-out] flex flex-col gap-6">
      <header>
        <h1 className="text-3xl font-bold mb-1">Automations</h1>
        <p className="text-sm text-md-sys-color-secondary">
          Scheduled recurring local workflows backed by SQLite.
        </p>
      </header>

      <form onSubmit={handleCreate} className="p-5 rounded-xl bg-md-sys-color-surface border border-md-sys-color-outline-variant flex flex-col gap-3">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Automation name (e.g. Daily Summary)"
            className="bg-md-sys-color-surface-variant border border-md-sys-color-outline-variant rounded-lg px-3 py-2 text-sm"
          />
          <input
            type="number"
            min={1}
            value={intervalMinutes}
            onChange={(e) => setIntervalMinutes(Number(e.target.value))}
            placeholder="Interval (min)"
            className="bg-md-sys-color-surface-variant border border-md-sys-color-outline-variant rounded-lg px-3 py-2 text-sm"
          />
          <button type="submit" className="bg-md-sys-color-primary text-md-sys-color-on-primary rounded-lg font-bold text-sm px-4 py-2">
            Create Automation
          </button>
        </div>
        <input
          type="text"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Instruction prompt to execute..."
          className="bg-md-sys-color-surface-variant border border-md-sys-color-outline-variant rounded-lg px-3 py-2 text-sm"
        />
      </form>

      <div className="flex flex-col gap-3">
        {tasks.map((t) => (
          <div key={t.id} className="p-5 rounded-xl bg-md-sys-color-surface border border-md-sys-color-outline-variant flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <div>
                <div className="font-bold">{t.name}</div>
                <div className="text-xs text-md-sys-color-secondary">Every {t.interval_minutes} min · Status: {t.last_status}</div>
              </div>
              <div className="flex gap-2">
                <button
                  onClick={() => handleToggle(t.id)}
                  className="px-3 py-1.5 rounded-lg border border-md-sys-color-outline-variant text-xs font-bold"
                >
                  {t.enabled ? 'Disable' : 'Enable'}
                </button>
                <button
                  onClick={() => handleRunNow(t.id)}
                  className="px-3 py-1.5 rounded-lg bg-md-sys-color-primary text-md-sys-color-on-primary text-xs font-bold"
                >
                  Run Now
                </button>
              </div>
            </div>
            <div className="text-xs font-mono text-md-sys-color-secondary">{t.prompt}</div>
            {t.last_output && (
              <div className="mt-2 p-3 rounded bg-md-sys-color-surface-variant text-xs whitespace-pre-wrap">
                {t.last_output}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
