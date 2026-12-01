import { useState, useEffect } from 'react';
import { Routes, Route, useNavigate } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import Home from './pages/Home';
import Workspace from './pages/Workspace';
import Onboarding from './pages/Onboarding';
import ErrorBoundary from './components/ErrorBoundary';
import { useAppStore } from './store';
import { apiUrl } from './lib/api';

import Activity from './pages/Activity';
import Automations from './pages/Automations';
import Memory from './pages/Memory';
import Planner from './pages/Planner';
import Simulator from './pages/Simulator';
import WorldModel from './pages/WorldModel';
import Goals from './pages/Goals';
import Projects from './pages/Projects';
import Agents from './pages/Agents';
import Skills from './pages/Skills';
import Knowledge from './pages/Knowledge';
import Marketplace from './pages/Marketplace';
import Benchmarks from './pages/Benchmarks';
import Settings from './pages/Settings';
import Chat from './pages/Chat';

function App() {
  const [persona, setPersona] = useState<string | null>(localStorage.getItem('eliza_persona'));
  const navigate = useNavigate();
  const connectWebSocket = useAppStore((state) => state.connectWebSocket);
  const loadInitialEvents = useAppStore((state) => state.loadInitialEvents);
  const setExperienceLevel = useAppStore((state) => state.setExperienceLevel);
  const experienceLevel = useAppStore((state) => state.experienceLevel);

  useEffect(() => {
    fetch(apiUrl('/api/settings'))
      .then((r) => (r.ok ? r.json() : null))
      .then((s) => {
        if (s?.experience_level) {
          setExperienceLevel(s.experience_level);
        }
        if (s?.onboarded && !persona) {
          localStorage.setItem('eliza_persona', s.experience_level || 'simple');
          setPersona(s.experience_level || 'simple');
        }
      })
      .catch(() => null);
  }, []);

  useEffect(() => {
    if (!persona) {
      navigate('/onboarding');
    } else if (window.location.pathname === '/onboarding') {
      navigate('/');
    }
  }, [persona, navigate]);

  useEffect(() => {
    if (persona) {
      loadInitialEvents();
      connectWebSocket();
    }
  }, [persona, connectWebSocket, loadInitialEvents]);

  if (!persona) {
    return <Onboarding setPersona={setPersona} />;
  }

  return (
    <div className="flex h-screen bg-md-sys-color-background text-md-sys-color-on-background">
      <Sidebar />
      <div className="flex-1 flex flex-col relative overflow-hidden">
        <header className="h-12 border-b border-md-sys-color-outline-variant flex items-center justify-between px-4 bg-md-sys-color-surface z-10 shrink-0">
          <div className="text-sm font-medium text-md-sys-color-secondary flex items-center gap-2">
            <span className="material-symbols-outlined text-sm">bolt</span>
            E.L.I.Z.A. Personal Intelligence Environment
          </div>
          <div className="flex items-center gap-3">
            <span className="text-xs text-md-sys-color-secondary capitalize">{experienceLevel} mode</span>
            <button
              className="text-xs text-md-sys-color-primary bg-md-sys-color-surface-variant px-2 py-1 rounded hover:opacity-80"
              onClick={() => {
                localStorage.clear();
                setPersona(null);
              }}
            >
              Onboarding
            </button>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto">
          <ErrorBoundary>
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/workspace/:id" element={<Workspace />} />
              <Route path="/onboarding" element={<Onboarding setPersona={setPersona} />} />

              <Route path="/chat" element={<Chat />} />
              <Route path="/projects" element={<Projects />} />
              <Route path="/knowledge" element={<Knowledge />} />
              <Route path="/activity" element={<Activity />} />
              <Route path="/automations" element={<Automations />} />
              <Route path="/goals" element={<Goals />} />
              <Route path="/memory" element={<Memory />} />
              <Route path="/world" element={<WorldModel />} />
              <Route path="/planner" element={<Planner />} />
              <Route path="/simulation" element={<Simulator />} />
              <Route path="/skills" element={<Skills />} />
              <Route path="/agents" element={<Agents />} />
              <Route path="/marketplace" element={<Marketplace />} />
              <Route path="/benchmarks" element={<Benchmarks />} />
              <Route path="/settings" element={<Settings />} />
            </Routes>
          </ErrorBoundary>
        </main>
      </div>
    </div>
  );
}

export default App;
