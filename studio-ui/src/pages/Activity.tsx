import { useEffect } from 'react';
import { useAppStore } from '../store';

export default function Activity() {
  const events = useAppStore((s) => s.events);
  const loadInitialEvents = useAppStore((s) => s.loadInitialEvents);

  useEffect(() => {
    loadInitialEvents();
  }, [loadInitialEvents]);

  return (
    <div className="p-8 max-w-[1100px] mx-auto animate-[fadeIn_0.3s_ease-out] flex flex-col gap-6">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold mb-1">Activity Stream</h1>
          <p className="text-sm text-md-sys-color-secondary">
            Real-time EventBus telemetry across tasks, approvals, memory, and model routing.
          </p>
        </div>
        <button
          onClick={() => loadInitialEvents()}
          className="px-4 py-2 rounded-lg border border-md-sys-color-outline-variant text-xs font-bold hover:border-md-sys-color-primary"
        >
          Refresh
        </button>
      </header>

      <div className="flex flex-col gap-3">
        {events.length === 0 ? (
          <div className="p-8 rounded-xl bg-md-sys-color-surface border border-md-sys-color-outline-variant text-center text-sm text-md-sys-color-secondary">
            No events recorded yet. Run an intent or task to see live telemetry.
          </div>
        ) : (
          events.map((ev, idx) => (
            <div
              key={idx}
              className="p-4 rounded-xl bg-md-sys-color-surface border border-md-sys-color-outline-variant flex flex-col gap-1"
            >
              <div className="flex items-center justify-between text-xs">
                <span className="font-bold text-md-sys-color-primary font-mono">
                  {ev.event || ev.type || 'Event'} · {ev.module || 'Kernel'}
                </span>
                <span className="text-md-sys-color-secondary font-mono">
                  {ev.timestamp ? new Date(ev.timestamp).toLocaleTimeString() : ''}
                </span>
              </div>
              <pre className="text-xs text-md-sys-color-on-surface font-mono whitespace-pre-wrap break-words mt-1">
                {ev.content || JSON.stringify(ev.data || {}, null, 2)}
              </pre>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
