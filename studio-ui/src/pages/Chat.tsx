import { useEffect, useState, type FormEvent } from 'react';
import { useSearchParams } from 'react-router-dom';
import { apiUrl } from '../lib/api';
import { useAppStore } from '../store';

interface Conversation {
  id: string;
  title: string;
  project_id?: string | null;
}

interface ChatMessage {
  id?: string;
  role: string;
  content: string;
  intent_type?: string;
  metadata_json?: any;
}

export default function Chat() {
  const [searchParams, setSearchParams] = useSearchParams();
  const activeProjectId = useAppStore((s) => s.activeProjectId);
  const events = useAppStore((s) => s.events);

  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | null>(searchParams.get('conversation_id'));
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);

  const loadConversations = async () => {
    const q = activeProjectId ? `?project_id=${encodeURIComponent(activeProjectId)}` : '';
    const res = await fetch(apiUrl(`/api/conversations${q}`));
    if (res.ok) {
      const list = await res.json();
      setConversations(list);
      if (!activeConvId && list.length > 0) {
        setActiveConvId(list[0].id);
      }
    }
  };

  const loadMessages = async (convId: string) => {
    const res = await fetch(apiUrl(`/api/conversations/${convId}/messages`));
    if (res.ok) {
      setMessages(await res.json());
    }
  };

  useEffect(() => {
    loadConversations();
  }, [activeProjectId]);

  useEffect(() => {
    if (activeConvId) {
      loadMessages(activeConvId);
    } else {
      setMessages([]);
    }
  }, [activeConvId]);

  const handleNewConversation = async () => {
    const res = await fetch(apiUrl('/api/conversations'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: 'New Conversation', project_id: activeProjectId }),
    });
    if (res.ok) {
      const conv = await res.json();
      setConversations((prev) => [conv, ...prev]);
      setActiveConvId(conv.id);
      setSearchParams({ conversation_id: conv.id });
    }
  };

  const handleSend = async (e: FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isSending) return;

    const text = input.trim();
    setMessages((prev) => [...prev, { role: 'user', content: text }]);
    setInput('');
    setIsSending(true);

    try {
      const res = await fetch(apiUrl('/api/intent'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: text,
          project_id: activeProjectId,
          conversation_id: activeConvId,
        }),
      });
      const data = await res.json();
      if (data.conversation_id && data.conversation_id !== activeConvId) {
        setActiveConvId(data.conversation_id);
        setSearchParams({ conversation_id: data.conversation_id });
        loadConversations();
      }
      if (data.conversation_id) {
        await loadMessages(data.conversation_id);
      }
    } catch {
      setMessages((prev) => [...prev, { role: 'assistant', content: 'Error connecting to E.L.I.Z.A. Kernel.' }]);
    } finally {
      setIsSending(false);
    }
  };

  const handleApproval = async (approvalId: string, decision: 'APPROVED' | 'REJECTED') => {
    await fetch(apiUrl(`/api/approvals/${approvalId}/resolve`), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ decision }),
    });
    if (activeConvId) {
      await loadMessages(activeConvId);
    }
  };

  const handleSaveToKnowledge = async (content: string) => {
    await fetch(apiUrl('/api/knowledge'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title: `Deliverable (${new Date().toLocaleTimeString()})`,
        content,
        project_id: activeProjectId,
      }),
    });
    setSavedNotice('Saved to Project Knowledge');
    setTimeout(() => setSavedNotice(null), 2500);
  };

  const latestProgress = events.find((ev) => ev.event === 'TaskProgressUpdated');

  return (
    <div className="flex h-full">
      {/* Conversations List */}
      <aside className="w-[240px] border-r border-md-sys-color-outline-variant bg-md-sys-color-surface p-3 flex flex-col gap-3 shrink-0">
        <button
          onClick={handleNewConversation}
          className="w-full py-2 px-3 rounded-lg bg-md-sys-color-primary text-md-sys-color-on-primary text-xs font-bold flex items-center justify-center gap-1"
        >
          <span className="material-symbols-outlined text-sm">add</span>
          New Conversation
        </button>
        <div className="flex-1 overflow-y-auto flex flex-col gap-1">
          {conversations.map((c) => (
            <button
              key={c.id}
              onClick={() => {
                setActiveConvId(c.id);
                setSearchParams({ conversation_id: c.id });
              }}
              className={`text-left px-3 py-2 rounded-lg text-xs truncate ${
                activeConvId === c.id
                  ? 'bg-md-sys-color-primary-container text-md-sys-color-primary font-bold'
                  : 'text-md-sys-color-secondary hover:bg-md-sys-color-surface-variant'
              }`}
            >
              {c.title}
            </button>
          ))}
        </div>
      </aside>

      {/* Main Conversation View */}
      <div className="flex-1 flex flex-col p-6 overflow-hidden">
        {savedNotice && (
          <div className="mb-3 px-4 py-2 rounded-lg bg-ecos-success-container text-ecos-success text-xs font-bold">
            {savedNotice}
          </div>
        )}

        {latestProgress && isSending && (
          <div className="mb-3 px-4 py-2 rounded-lg bg-md-sys-color-surface-variant border border-md-sys-color-primary/40 text-xs font-mono">
            Executing: {latestProgress.data?.step_name} ({latestProgress.data?.progress}%)
          </div>
        )}

        <div className="flex-1 overflow-y-auto flex flex-col gap-4 pr-2">
          {messages.length === 0 && (
            <div className="text-sm text-md-sys-color-secondary m-auto">
              Ask a simple question for an instant answer, or describe a multi-step task to generate an approvable Plan Card.
            </div>
          )}

          {messages.map((m, i) => (
            <div key={m.id || i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div
                className={`max-w-[78%] p-4 rounded-xl text-sm flex flex-col gap-3 ${
                  m.role === 'user'
                    ? 'bg-md-sys-color-primary text-md-sys-color-on-primary'
                    : 'bg-md-sys-color-surface-variant border border-md-sys-color-outline-variant'
                }`}
              >
                <div className="whitespace-pre-wrap">{m.content}</div>

                {/* Inline Plan Card */}
                {m.intent_type === 'plan' && m.metadata_json?.steps && (
                  <div className="p-3 rounded-lg bg-md-sys-color-surface border border-md-sys-color-outline-variant flex flex-col gap-2">
                    <div className="text-xs font-bold uppercase tracking-wider text-md-sys-color-primary">
                      Planned Steps
                    </div>
                    <ul className="text-xs flex flex-col gap-1">
                      {m.metadata_json.steps.map((s: any, idx: number) => (
                        <li key={idx} className="flex items-center gap-2">
                          <span className="material-symbols-outlined text-xs text-md-sys-color-secondary">
                            radio_button_unchecked
                          </span>
                          {s.name}
                        </li>
                      ))}
                    </ul>
                    {m.metadata_json?.approval_id && (
                      <div className="flex gap-2 mt-2">
                        <button
                          onClick={() => handleApproval(m.metadata_json.approval_id, 'APPROVED')}
                          className="px-3 py-1.5 rounded bg-md-sys-color-primary text-md-sys-color-on-primary text-xs font-bold"
                        >
                          Approve & Execute
                        </button>
                        <button
                          onClick={() => handleApproval(m.metadata_json.approval_id, 'REJECTED')}
                          className="px-3 py-1.5 rounded border border-md-sys-color-outline-variant text-xs"
                        >
                          Reject
                        </button>
                      </div>
                    )}
                  </div>
                )}

                {/* Deliverable Card */}
                {m.intent_type === 'deliverable' && (
                  <div className="flex items-center justify-between pt-2 border-t border-md-sys-color-outline-variant">
                    <span className="text-[11px] font-bold text-ecos-success uppercase">Deliverable Complete</span>
                    <button
                      onClick={() => handleSaveToKnowledge(m.content)}
                      className="text-xs text-md-sys-color-primary font-bold hover:underline"
                    >
                      Save to Project Knowledge
                    </button>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>

        <form onSubmit={handleSend} className="mt-4 flex gap-3">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Message E.L.I.Z.A...."
            className="flex-1 bg-md-sys-color-surface border border-md-sys-color-outline-variant rounded-xl px-4 py-3 text-sm focus:outline-none focus:border-md-sys-color-primary"
          />
          <button
            type="submit"
            disabled={isSending}
            className="bg-md-sys-color-primary text-md-sys-color-on-primary px-6 py-3 rounded-xl font-bold disabled:opacity-50"
          >
            {isSending ? 'Working...' : 'Send'}
          </button>
        </form>
      </div>
    </div>
  );
}
