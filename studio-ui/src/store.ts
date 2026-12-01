import { create } from 'zustand';
import { apiUrl, getWsUrl } from './lib/api';

export type ExperienceLevel = 'simple' | 'advanced' | 'developer';

export interface TraceEvent {
  content: string;
  module: string;
}

export interface KernelEvent {
  event: string;
  type?: string;
  module?: string;
  timestamp?: string;
  data?: Record<string, any>;
  content?: string;
}

interface AppState {
  experienceLevel: ExperienceLevel;
  activeProjectId: string | null;
  goals: any[];
  events: KernelEvent[];
  trace: TraceEvent;
  wsConnected: boolean;
  setExperienceLevel: (level: ExperienceLevel) => void;
  setActiveProjectId: (id: string | null) => void;
  setGoals: (goals: any[]) => void;
  addGoal: (goal: any) => void;
  setTrace: (trace: TraceEvent) => void;
  loadInitialEvents: () => Promise<void>;
  connectWebSocket: () => void;
}

let wsInstance: WebSocket | null = null;

export const useAppStore = create<AppState>((set) => ({
  experienceLevel: (localStorage.getItem('eliza_experience_level') as ExperienceLevel) || 'simple',
  activeProjectId: localStorage.getItem('eliza_active_project_id') || null,
  goals: [],
  events: [],
  trace: { content: 'Kernel ready', module: 'System' },
  wsConnected: false,

  setExperienceLevel: (level) => {
    localStorage.setItem('eliza_experience_level', level);
    set({ experienceLevel: level });
  },

  setActiveProjectId: (id) => {
    if (id) localStorage.setItem('eliza_active_project_id', id);
    else localStorage.removeItem('eliza_active_project_id');
    set({ activeProjectId: id });
  },

  setGoals: (goals) => set({ goals }),

  addGoal: (goal) => set((state) => ({ goals: [...state.goals, goal] })),

  setTrace: (trace) => set({ trace }),

  loadInitialEvents: async () => {
    try {
      const res = await fetch(apiUrl('/api/events?limit=50'));
      if (res.ok) {
        const data = await res.json();
        if (Array.isArray(data)) set({ events: data });
      }
    } catch {
      // ignore initial offline error
    }
  },

  connectWebSocket: () => {
    if (wsInstance && (wsInstance.readyState === WebSocket.OPEN || wsInstance.readyState === WebSocket.CONNECTING)) {
      return;
    }
    const ws = new WebSocket(getWsUrl('/ws/stream'));
    wsInstance = ws;

    ws.onopen = () => set({ wsConnected: true });

    ws.onmessage = (event) => {
      try {
        const payload: KernelEvent = JSON.parse(event.data);
        set((state) => {
          const nextEvents = [payload, ...state.events].slice(0, 100);
          let nextTrace = state.trace;
          if (payload.type === 'thought' && payload.content) {
            nextTrace = { content: payload.content, module: payload.module || 'Kernel' };
          } else if (payload.event) {
            const summary =
              payload.data?.step_name ||
              payload.data?.title ||
              payload.data?.tool ||
              payload.event;
            nextTrace = { content: `${payload.event}: ${summary}`, module: payload.module || 'Kernel' };
          }
          return { events: nextEvents, trace: nextTrace };
        });
      } catch (e) {
        console.error('Failed to parse WS msg', e);
      }
    };

    ws.onclose = () => {
      wsInstance = null;
      set({ wsConnected: false });
      setTimeout(() => {
        useAppStore.getState().connectWebSocket();
      }, 5000);
    };
  },
}));
