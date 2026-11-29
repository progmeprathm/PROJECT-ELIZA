document.addEventListener('DOMContentLoaded', () => {
    // Check local storage for settings
    const storedOpenai = localStorage.getItem('eliza_studio_openai');
    const storedGroq = localStorage.getItem('eliza_studio_groq');
    const storedForceLocal = localStorage.getItem('eliza_studio_force_local');

    if (storedOpenai) document.getElementById('set-openai').value = storedOpenai;
    if (storedGroq) document.getElementById('set-groq').value = storedGroq;
    if (storedForceLocal === 'true') document.getElementById('set-local-mode').checked = true;

    // Fetch Interceptor for injecting settings into Headers
    const originalFetch = window.fetch;
    window.fetch = async function(...args) {
        let [resource, config] = args;
        
        if (typeof resource === 'string' && resource.startsWith('/api/')) {
            config = config || {};
            config.headers = config.headers || {};
            
            const openai = localStorage.getItem('eliza_studio_openai');
            const groq = localStorage.getItem('eliza_studio_groq');
            const forceLocal = localStorage.getItem('eliza_studio_force_local');

            if (openai) config.headers['X-OpenAI-Key'] = openai;
            if (groq) config.headers['X-Groq-Key'] = groq;
            if (forceLocal === 'true') config.headers['X-Force-Local'] = 'true';
            config.headers['X-User-ID'] = 'studio-operator';
        }
        
        return originalFetch(resource, config);
    };

    initObservability();
});

// Studio State Engine
const StudioState = {
    runtime_id: "sys",
    goals: [],
    agents: [],
    memory_tiers: [],
    timeline: []
};

async function initObservability() {
    try {
        // 1. Fetch Canonical State Snapshot
        const res = await fetch('/api/state');
        if (res.ok) {
            const data = await res.json();
            StudioState.runtime_id = data.runtime_id;
            StudioState.goals = data.goals || [];
            StudioState.agents = data.agents || [];
            StudioState.memory_tiers = data.memory_tiers || [];
            renderState();
        }
    } catch (e) {
        console.error("Failed to load initial state", e);
    }

    // 2. Connect EventSource for Live Updates
    const eventSource = new EventSource('/api/stream');
    
    eventSource.onmessage = function(e) {
        // Catch-all or unnamed events
    };

    // Example explicit event handlers
    const handleEvent = (e) => {
        const payload = JSON.parse(e.data);
        
        // 1. Log to Terminal
        const log = document.getElementById('activity-log');
        if (log) {
            const entry = document.createElement('div');
            entry.innerHTML = `<span class="text-blue-400">[${e.type}]</span> <span class="text-gray-400">${payload.source || 'Sys'}:</span> ${JSON.stringify(payload.payload)}`;
            log.appendChild(entry);
            log.scrollTop = log.scrollHeight;
        }

        // 2. Add to Timeline UI
        const timeline = document.getElementById('timeline-container');
        if (timeline) {
            const timeStr = new Date().toLocaleTimeString([], {hour12:false});
            let color = "text-white";
            if (e.type.includes("Error") || e.type.includes("Fail")) color = "text-error text-red-400";
            else if (e.type.includes("Completed") || e.type.includes("Success")) color = "text-success";
            else if (e.type.includes("Delegated") || e.type.includes("Started")) color = "text-zinc-400";
            else if (e.type.includes("Model")) color = "text-blue-400";

            const tlEntry = document.createElement('div');
            tlEntry.className = "flex gap-3";
            tlEntry.innerHTML = `
                <span class="text-muted">${timeStr}</span>
                <span class="${color} font-medium">${e.type.toUpperCase().replace(/_/g, ' ')}</span>
            `;
            timeline.prepend(tlEntry);
        }
    };

    eventSource.addEventListener('AgentStateChanged', handleEvent);
    eventSource.addEventListener('TaskDelegated', handleEvent);
    eventSource.addEventListener('ModelRequested', handleEvent);
    eventSource.addEventListener('ModelResponded', handleEvent);
    eventSource.addEventListener('ModelRouterFailover', handleEvent);
    eventSource.addEventListener('GoalTreeUpdated', handleEvent);

    eventSource.onerror = function(e) {
        console.error("SSE connection lost. Reconnecting...");
        // Browser automatically reconnects EventSource
    };
}

function renderState() {
    // 1. Render Goals
    const goalsContainer = document.getElementById('goals-container');
    if (goalsContainer) {
        goalsContainer.innerHTML = '';
        if (StudioState.goals.length === 0) {
            goalsContainer.innerHTML = '<div class="text-muted italic text-center mt-10">No active goals. System is idle.</div>';
        } else {
            StudioState.goals.forEach(goal => {
                const goalHtml = `
                <div class="border border-subtle rounded-md p-4 mb-4 hover:border-zinc-600 transition-colors cursor-pointer group">
                  <div class="flex justify-between items-start mb-2">
                    <div class="flex items-center gap-3">
                      <div class="w-2 h-2 rounded-full ${goal.status === 'active' ? 'bg-primary animate-pulse' : 'bg-success'}"></div>
                      <span class="font-medium group-hover:text-primary transition-colors">${goal.description}</span>
                    </div>
                    <span class="text-xs font-mono text-muted bg-zinc-800 px-2 py-0.5 rounded">#${goal.id.substring(0,8)}</span>
                  </div>
                  <div class="w-full bg-zinc-800 rounded-full h-1.5 mb-2 mt-4">
                    <div class="bg-primary h-1.5 rounded-full" style="width: ${goal.progress || 0}%"></div>
                  </div>
                  <div class="flex justify-between text-xs text-muted font-mono mt-3">
                    <span>Priority: ${goal.priority}</span>
                    <span>Status: ${goal.status.toUpperCase()}</span>
                  </div>
                </div>`;
                goalsContainer.innerHTML += goalHtml;
            });
        }
    }

    // 2. Render Health
    const healthContainer = document.getElementById('health-container');
    if (healthContainer) {
        healthContainer.innerHTML = `
            <div class="flex justify-between"><span class="text-muted">Runtime ID</span><span class="text-blue-400">${StudioState.runtime_id.substring(0,8)}</span></div>
            <div class="flex justify-between"><span class="text-muted">Active Agents</span><span class="text-white">${StudioState.agents.length}</span></div>
            <div class="flex justify-between"><span class="text-muted">Memory Tiers</span><span class="text-success">${StudioState.memory_tiers.length}</span></div>
            <div class="flex justify-between"><span class="text-muted">Goal Queue</span><span class="text-warning">${StudioState.goals.length}</span></div>
        `;
    }
}

function toggleSettings() {
    const modal = document.getElementById('modal-settings');
    if (modal.classList.contains('hidden')) {
        modal.classList.remove('hidden');
        setTimeout(() => {
            modal.classList.remove('opacity-0');
        }, 10);
    } else {
        modal.classList.add('opacity-0');
        setTimeout(() => {
            modal.classList.add('hidden');
        }, 300);
    }
}

function saveSettings() {
    const openai = document.getElementById('set-openai').value;
    const groq = document.getElementById('set-groq').value;
    const forceLocal = document.getElementById('set-local-mode').checked;

    localStorage.setItem('eliza_studio_openai', openai);
    localStorage.setItem('eliza_studio_groq', groq);
    localStorage.setItem('eliza_studio_force_local', forceLocal);

    const btn = event.target;
    const oldText = btn.innerText;
    btn.innerText = "Settings Saved!";
    btn.classList.add("bg-success", "hover:bg-green-600");
    btn.classList.remove("bg-primary", "hover:bg-blue-600");
    
    setTimeout(() => {
        btn.innerText = oldText;
        btn.classList.remove("bg-success", "hover:bg-green-600");
        btn.classList.add("bg-primary", "hover:bg-blue-600");
        toggleSettings();
    }, 1000);
}

// Live Command Input handler
const cmdInput = document.getElementById('command-input');
if (cmdInput) {
    cmdInput.addEventListener('keypress', async function (e) {
        if (e.key === 'Enter' && this.value.trim() !== '') {
            const cmd = this.value;
            this.value = '';
            
            const log = document.getElementById('activity-log');
            if (log) {
                const newGoal = document.createElement('div');
                newGoal.innerHTML = `<span class="text-white">> MISSION RECEIVED:</span> ${cmd}`;
                log.appendChild(newGoal);
                log.scrollTop = log.scrollHeight;
            }
            
            try {
                const res = await fetch('/api/shell/exec', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ command: cmd })
                });
                
                if (res.ok) {
                    // Refetch state to see the new goal
                    const stateRes = await fetch('/api/state');
                    if (stateRes.ok) {
                        const data = await stateRes.json();
                        StudioState.goals = data.goals || [];
                        renderState();
                    }
                }
            } catch (err) {
                console.error("Shell error:", err);
            }
        }
    });
}
