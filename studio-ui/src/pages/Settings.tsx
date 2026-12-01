import { useEffect, useState } from 'react';
import { apiUrl } from '../lib/api';
import { useAppStore, type ExperienceLevel } from '../store';

export default function Settings() {
  const experienceLevel = useAppStore((s) => s.experienceLevel);
  const setExperienceLevel = useAppStore((s) => s.setExperienceLevel);

  const [settings, setSettings] = useState<any>(null);
  const [modelStatus, setModelStatus] = useState<any>(null);
  const [provider, setProvider] = useState('openai');
  const [apiKey, setApiKey] = useState('');
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  useEffect(() => {
    fetch(apiUrl('/api/settings')).then((r) => r.json()).then(setSettings).catch(() => null);
    fetch(apiUrl('/api/models/status')).then((r) => r.json()).then(setModelStatus).catch(() => null);
  }, []);

  const updateSetting = async (patch: Record<string, any>) => {
    const res = await fetch(apiUrl('/api/settings'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(patch),
    });
    if (res.ok) {
      const updated = await res.json();
      setSettings(updated);
      if (patch.experience_level) {
        setExperienceLevel(patch.experience_level);
      }
      setStatusMsg('Settings saved to AppData');
      setTimeout(() => setStatusMsg(null), 2000);
    }
  };

  const handleSaveKey = async () => {
    if (!apiKey.trim()) return;
    const res = await fetch(apiUrl('/api/models/keys'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ provider, api_key: apiKey.trim() }),
    });
    if (res.ok) {
      setApiKey('');
      setStatusMsg(`Saved ${provider} key locally`);
      fetch(apiUrl('/api/models/status')).then((r) => r.json()).then(setModelStatus).catch(() => null);
      setTimeout(() => setStatusMsg(null), 2000);
    }
  };

  return (
    <div className="p-8 max-w-[900px] mx-auto animate-[fadeIn_0.3s_ease-out] flex flex-col gap-6">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold mb-1">Settings</h1>
          <p className="text-sm text-md-sys-color-secondary">
            Configure Experience Mode, local/cloud models, and Windows safety permissions.
          </p>
        </div>
        {statusMsg && (
          <span className="px-3 py-1.5 rounded-lg bg-ecos-success-container text-ecos-success text-xs font-bold">
            {statusMsg}
          </span>
        )}
      </header>

      {/* Experience Level */}
      <section className="bg-md-sys-color-surface border border-md-sys-color-outline-variant rounded-xl p-6 flex flex-col gap-4">
        <h2 className="font-bold">Experience Level</h2>
        <div className="grid grid-cols-3 gap-3">
          {(['simple', 'advanced', 'developer'] as ExperienceLevel[]).map((lvl) => (
            <button
              key={lvl}
              onClick={() => updateSetting({ experience_level: lvl })}
              className={`p-3 rounded-lg border text-sm font-bold capitalize ${
                experienceLevel === lvl
                  ? 'border-md-sys-color-primary bg-md-sys-color-primary-container text-md-sys-color-primary'
                  : 'border-md-sys-color-outline-variant bg-md-sys-color-surface-variant'
              }`}
            >
              {lvl}
            </button>
          ))}
        </div>
      </section>

      {/* Models & Providers */}
      <section className="bg-md-sys-color-surface border border-md-sys-color-outline-variant rounded-xl p-6 flex flex-col gap-4">
        <h2 className="font-bold">Models & Providers</h2>
        <div className="text-xs text-md-sys-color-secondary">
          Active primary: <span className="font-mono text-md-sys-color-on-surface">{modelStatus?.active_primary || 'auto'}</span>
        </div>
        <div className="flex gap-2">
          <select
            value={provider}
            onChange={(e) => setProvider(e.target.value)}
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
            placeholder="Enter API key..."
            className="flex-1 bg-md-sys-color-surface-variant border border-md-sys-color-outline-variant rounded-lg px-3 py-2 text-sm"
          />
          <button
            onClick={handleSaveKey}
            className="px-4 py-2 rounded-lg bg-md-sys-color-primary text-md-sys-color-on-primary text-sm font-bold"
          >
            Save Key
          </button>
        </div>
      </section>

      {/* Safety & Permissions */}
      {settings && (
        <section className="bg-md-sys-color-surface border border-md-sys-color-outline-variant rounded-xl p-6 flex flex-col gap-3">
          <h2 className="font-bold mb-1">Safety & Windows Permissions</h2>
          {[
            { key: 'allow_file_read', label: 'Allow reading mounted local folders' },
            { key: 'allow_file_write', label: 'Allow writing to mounted local folders' },
            { key: 'allow_shell', label: 'Allow local shell command execution' },
            { key: 'require_approval_for_destructive', label: 'Require explicit approval before destructive actions' },
          ].map((item) => (
            <label key={item.key} className="flex items-center justify-between p-3 rounded-lg bg-md-sys-color-surface-variant cursor-pointer">
              <span className="text-sm">{item.label}</span>
              <input
                type="checkbox"
                checked={Boolean(settings[item.key])}
                onChange={(e) => updateSetting({ [item.key]: e.target.checked })}
                className="w-4 h-4 accent-md-sys-color-primary"
              />
            </label>
          ))}
        </section>
      )}
    </div>
  );
}
