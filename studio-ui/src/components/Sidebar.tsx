import { useNavigate, useLocation } from 'react-router-dom';
import { useAppStore, type ExperienceLevel } from '../store';

interface NavItem {
  name: string;
  icon: string;
  path: string;
  minLevel: ExperienceLevel;
}

const navItems: NavItem[] = [
  // Simple (P0-P1 Core)
  { name: 'Home', icon: 'home', path: '/', minLevel: 'simple' },
  { name: 'Projects', icon: 'folder', path: '/projects', minLevel: 'simple' },
  { name: 'Conversations', icon: 'forum', path: '/chat', minLevel: 'simple' },
  { name: 'Knowledge', icon: 'menu_book', path: '/knowledge', minLevel: 'simple' },
  { name: 'Activity', icon: 'bolt', path: '/activity', minLevel: 'simple' },
  // Advanced
  { name: 'Automations', icon: 'schedule', path: '/automations', minLevel: 'advanced' },
  { name: 'Agents', icon: 'group', path: '/agents', minLevel: 'advanced' },
  { name: 'Memory', icon: 'memory', path: '/memory', minLevel: 'advanced' },
  { name: 'Skills', icon: 'psychology', path: '/skills', minLevel: 'advanced' },
  // Developer
  { name: 'Workspace', icon: 'dashboard', path: '/workspace/current', minLevel: 'developer' },
  { name: 'Goals', icon: 'track_changes', path: '/goals', minLevel: 'developer' },
  { name: 'World Model', icon: 'public', path: '/world', minLevel: 'developer' },
  { name: 'Planner', icon: 'account_tree', path: '/planner', minLevel: 'developer' },
  { name: 'Simulation', icon: 'science', path: '/simulation', minLevel: 'developer' },
  { name: 'Benchmarks', icon: 'speed', path: '/benchmarks', minLevel: 'developer' },
  // Always visible
  { name: 'Settings', icon: 'settings', path: '/settings', minLevel: 'simple' },
];

const levelRank: Record<ExperienceLevel, number> = {
  simple: 0,
  advanced: 1,
  developer: 2,
};

export default function Sidebar() {
  const navigate = useNavigate();
  const location = useLocation();
  const experienceLevel = useAppStore((s) => s.experienceLevel);
  const wsConnected = useAppStore((s) => s.wsConnected);

  const visibleItems = navItems.filter(
    (item) => levelRank[experienceLevel] >= levelRank[item.minLevel]
  );

  return (
    <aside className="w-[240px] bg-md-sys-color-surface-variant border-r border-md-sys-color-outline-variant flex flex-col h-full shrink-0">
      <div
        className="p-4 border-b border-md-sys-color-outline-variant flex items-center justify-between cursor-pointer hover:text-md-sys-color-primary transition-colors"
        onClick={() => navigate('/')}
      >
        <div className="flex items-center gap-2">
          <span className="material-symbols-outlined text-md-sys-color-primary">bolt</span>
          <span className="font-bold tracking-widest text-lg">ELIZA</span>
        </div>
        <span className="text-[10px] uppercase tracking-wider px-2 py-0.5 rounded bg-md-sys-color-surface text-md-sys-color-secondary">
          {experienceLevel}
        </span>
      </div>

      <nav className="flex-1 overflow-y-auto py-2">
        <ul className="flex flex-col gap-1 px-2">
          {visibleItems.map((item) => {
            const isActive =
              location.pathname === item.path ||
              (item.path !== '/' && location.pathname.startsWith(item.path));
            return (
              <li key={item.name}>
                <button
                  onClick={() => navigate(item.path)}
                  className={`w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-md-sys-color-primary-container text-md-sys-color-primary'
                      : 'text-md-sys-color-secondary hover:bg-md-sys-color-surface hover:text-md-sys-color-on-surface'
                  }`}
                >
                  <span className="material-symbols-outlined text-[20px]">{item.icon}</span>
                  {item.name}
                </button>
              </li>
            );
          })}
        </ul>
      </nav>

      <div className="p-4 border-t border-md-sys-color-outline-variant">
        <div className="flex items-center gap-2 text-xs text-md-sys-color-secondary">
          <span
            className={`w-2 h-2 rounded-full ${
              wsConnected ? 'bg-ecos-success' : 'bg-ecos-warning'
            }`}
          ></span>
          {wsConnected ? 'On-Device Kernel Live' : 'Connecting Kernel...'}
        </div>
      </div>
    </aside>
  );
}
