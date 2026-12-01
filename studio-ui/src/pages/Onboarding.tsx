import { useEffect, useState } from 'react';
import { apiUrl } from '../lib/api';
import { useAppStore, type ExperienceLevel } from '../store';

interface ModelStatus {
  active_primary: string;
  local_models: Array<{ provider: string; model: string; status: string }>;
  cloud_providers: Record<string, boolean>;
}

const levels: Array<{ id: ExperienceLevel; title: string; icon: string; desc: string }> = [
  {
    id: 'simple',
    title: 'Simple',
    icon: 'auto_awesome',
    desc: 'Clean workspace for Home, Projects, Conversations, Knowledge, and Activity.',
  },
  {
    id: 'advanced',
    title: 'Advanced',
    icon: 'tune',
    desc: 'Unlocks Automations, Agents, Memory inspection, and custom Skills.',
  },
  {
    id: 'developer',
    title: 'Developer',
    icon: 'terminal',
    desc: 'Full Glass Box console: World Model, Planner, Simulation, and Benchmarks.',
  },
];

export default function Onboarding({ setPersona }: { setPersona: (p: string) => void }) {
  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [level, setLevel] = useState<ExperienceLevel>('simple');
  const [provider, setProvider] = useState<'openai' | 'anthropic' | 'gemini' | 'huggingface'>('openai');
  const [apiKey, setApiKey] = useState('');
  const [modelStatus, setModelStatus] = useState<ModelStatus | null>(null);
  const [allowRead, setAllowRead] = useState(true);
  const [allowWrite, setAllowWrite] = useState(false);
  const [allowShell, setAllowShell] = useState(false);
  const [requireApproval, setRequireApproval] = useState(true);
  const [saving, setSaving] = useState(false);

  const setExperienceLevel = useAppStore((s) => s.setExperienceLevel);

  useEffect(() => {
    fetch(apiUrl('/api/models/status'))
      .then((r) => r.json())
      .then(setModelStatus)
      .catch(() => null);
  }, []);

  const handleSaveKey = async () => {
    if (!apiKey.trim()) return;
    await fetch(apiUrl('/api/models/keys'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ provider, api_key: apiKey.trim() }),
    });
    setApiKey('');
    const updated = await fetch(apiUrl('/api/models/status')).then((r) => r.json()).catch(() => null);
    if (updated) setModelStatus(updated);
  };

  const handleFinish = async () => {
    setSaving(true);
    try {
      await fetch(apiUrl('/api/settings'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          onboarded: true,
          experience_level: level,
          allow_file_read: allowRead,
          allow_file_write: allowWrite,
          allow_shell: allowShell,
          require_approval_for_destructive: requireApproval,
        }),
      });
    } catch {
      // allow local fallback even if backend isn't up yet
    }
    setExperienceLevel(level);
    localStorage.setItem('eliza_persona', level);
    setPersona(level);
    setSaving(false);
  };

  return (
    <div className="w-full h-screen bg-md-sys-color-background text-md-sys-color-on-background flex flex-col items-center justify-center p-6 overflow-y-auto">
      <div className="max-w-[760px] w-full flex flex-col gap-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold">Welcome to E.L.I.Z.A.</h1>
            <p className="text-sm text-md-sys-color-secondary mt-1">
              On-device Personal Intelligence Environment — Step {step} of 3
            </p>
          </div>
          <div className="flex gap-2">
            {[1, 2, 3].map((n) => (
              <span
                key={n}
                className={`w-8 h-1.5 rounded-full ${
                  step >= n ? 'bg-md-sys-color-primary' : 'bg-md-sys-color-outline-variant'
                }`}
              />
            ))}
          </div>
        </div>

        {step === 1 && (
          <div className="bg-md-sys-color-surface border border-md-sys-color-outline-variant rounded-xl p-6 flex flex-col gap-5">
            <div>
              <h2 className="text-lg font-bold">1. Choose Experience Level</h2>
              <p className="text-sm text-md-sys-color-secondary">
                You can change this anytime in Settings.
              </p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {levels.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setLevel(item.id)}
                  className={`text-left p-5 rounded-xl border transition-colors flex flex-col gap-2 ${
                    level === item.id
                      ? 'border-md-sys-color-primary bg-md-sys-color-primary-container/30'
                      : 'border-md-sys-color-outline-variant bg-md-sys-color-surface-variant hover:border-md-sys-color-secondary'
                  }`}
                >
                  <span className="material-symbols-outlined text-md-sys-color-primary">{item.icon}</span>
                  <div className="font-bold">{item.title}</div>
                  <p className="text-xs text-md-sys-color-secondary">{item.desc}</p>
                </button>
              ))}
            </div>
            <div className="flex justify-end">
              <button
                onClick={() => setStep(2)}
                className="bg-md-sys-color-primary text-md-sys-color-on-primary px-6 py-2.5 rounded-lg font-bold"
              >
                Continue
              </button>
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="bg-md-sys-color-surface border border-md-sys-color-outline-variant rounded-xl p-6 flex flex-col gap-5">
            <div>
              <h2 className="text-lg font-bold">2. Connect Model</h2>
              <p className="text-sm text-md-sys-color-secondary">
                Auto-detected local engines or add a cloud API key (stored locally in AppData).
              </p>
            </div>

            <div className="p-4 rounded-lg bg-md-sys-color-surface-variant border border-md-sys-color-outline-variant text-sm">
              <div className="font-bold mb-2">Detected Local Models</div>
              {modelStatus?.local_models?.length ? (
                <div className="flex flex-wrap gap-2">
                  {modelStatus.local_models.map((m, i) => (
                    <span key={i} className="px-2.5 py-1 rounded bg-ecos-success-container text-ecos-success text-xs font-mono">
                      {m.provider}: {m.model}
                    </span>
                  ))}
                </div>
              ) : (
                <div className="text-xs text-md-sys-color-secondary">
                  No local Ollama/vLLM server detected on localhost. You can still add a cloud key below or use the built-in offline engine.
                </div>
              )}
            </div>

            <div className="flex flex-col gap-3">
              <label className="text-xs font-bold tracking-wider text-md-sys-color-secondary">
                ADD CLOUD API KEY (OPTIONAL)
              </label>
              <div className="flex gap-2">
                <select
                  value={provider}
                  onChange={(e) => setProvider(e.target.value as any)}
                  className="bg-md-sys-color-surface-variant border border-md-sys-color-outline-variant rounded-lg px-3 py-2 text-sm"
                >
                  <option value="openai">OpenAI</option>
                  <option value="anthropic">Anthropic</option>
                  <option value="gemini">Gemini</option>
                  <option value="huggingface">HuggingFace</option>
                </select>
                <input
                  type="password"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  placeholder="sk-..."
                  className="flex-1 bg-md-sys-color-surface-variant border border-md-sys-color-outline-variant rounded-lg px-3 py-2 text-sm"
                />
                <button
                  type="button"
                  onClick={handleSaveKey}
                  className="px-4 py-2 rounded-lg border border-md-sys-color-primary text-md-sys-color-primary text-sm font-bold"
                >
                  Save Key
                </button>
              </div>
            </div>

            <div className="flex justify-between">
              <button onClick={() => setStep(1)} className="px-4 py-2 text-sm text-md-sys-color-secondary">
                Back
              </button>
              <button
                onClick={() => setStep(3)}
                className="bg-md-sys-color-primary text-md-sys-color-on-primary px-6 py-2.5 rounded-lg font-bold"
              >
                Continue
              </button>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="bg-md-sys-color-surface border border-md-sys-color-outline-variant rounded-xl p-6 flex flex-col gap-5">
            <div>
              <h2 className="text-lg font-bold">3. Folder & Tool Permissions</h2>
              <p className="text-sm text-md-sys-color-secondary">
                Control what E.L.I.Z.A. can access on this Windows device.
              </p>
            </div>

            <div className="flex flex-col gap-3">
              {[
                { label: 'Allow reading mounted project folders', val: allowRead, set: setAllowRead },
                { label: 'Allow writing files inside mounted folders', val: allowWrite, set: setAllowWrite },
                { label: 'Allow local shell command execution', val: allowShell, set: setAllowShell },
                { label: 'Require human approval before destructive or multi-step actions', val: requireApproval, set: setRequireApproval },
              ].map((perm, idx) => (
                <label
                  key={idx}
                  className="flex items-center justify-between p-3.5 rounded-lg bg-md-sys-color-surface-variant border border-md-sys-color-outline-variant cursor-pointer"
                >
                  <span className="text-sm">{perm.label}</span>
                  <input
                    type="checkbox"
                    checked={perm.val}
                    onChange={(e) => perm.set(e.target.checked)}
                    className="w-4 h-4 accent-md-sys-color-primary"
                  />
                </label>
              ))}
            </div>

            <div className="flex justify-between">
              <button onClick={() => setStep(2)} className="px-4 py-2 text-sm text-md-sys-color-secondary">
                Back
              </button>
              <button
                onClick={handleFinish}
                disabled={saving}
                className="bg-md-sys-color-primary text-md-sys-color-on-primary px-6 py-2.5 rounded-lg font-bold"
              >
                {saving ? 'Launching...' : 'Launch E.L.I.Z.A.'}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
