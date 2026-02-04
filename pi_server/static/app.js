// ============== State ==============
let currentSessionId = localStorage.getItem('currentSessionId') || null;
let dbAvailable = false;

// ============== DOM Elements ==============
const messagesDiv = document.getElementById('messages');
const chatForm = document.getElementById('chat-form');
const messageInput = document.getElementById('message-input');
const sendBtn = document.getElementById('send-btn');
const modelSelect = document.getElementById('model-select');
const sessionList = document.getElementById('session-list');
const newChatBtn = document.getElementById('new-chat-btn');
const menuBtn = document.getElementById('menu-btn');
const sidebar = document.getElementById('sidebar');
const dbStatus = document.getElementById('db-status');

// ============== Sidebar Toggle ==============
menuBtn.addEventListener('click', () => {
    sidebar.classList.toggle('open');
});

// Close sidebar when clicking outside on mobile
document.addEventListener('click', (e) => {
    if (window.innerWidth <= 768 &&
        !sidebar.contains(e.target) &&
        !menuBtn.contains(e.target) &&
        sidebar.classList.contains('open')) {
        sidebar.classList.remove('open');
    }
});

// ============== Health Check ==============
async function updateHealth() {
    // Pi Health
    try {
        const piRes = await fetch('/api/health/pi');
        const pi = await piRes.json();

        const piStatus = document.getElementById('pi-status');
        const piDot = piStatus.querySelector('.status-dot');

        if (pi.status === 'online') {
            piDot.className = 'status-dot online';
            piStatus.querySelector('span:last-child').textContent = `Pi: ${pi.cpu_percent}%`;

            document.getElementById('pi-cpu').textContent = pi.cpu_percent;
            document.getElementById('pi-ram').textContent = pi.memory_percent;
            document.getElementById('pi-disk').textContent = pi.disk_percent;
            document.getElementById('pi-temp').textContent = pi.temperature || '--';

            // Update DB status
            dbAvailable = pi.db_available || false;
            dbStatus.textContent = dbAvailable ? 'DB: Online' : 'DB: Offline';
            dbStatus.className = dbAvailable ? 'db-status online' : 'db-status offline';
        } else {
            piDot.className = 'status-dot offline';
        }
    } catch (e) {
        console.error('Pi health error:', e);
    }

    // Jetson Health
    try {
        const jetsonRes = await fetch('/api/health/jetson');
        const jetson = await jetsonRes.json();

        const jetsonStatus = document.getElementById('jetson-status');
        const jetsonDot = jetsonStatus.querySelector('.status-dot');

        if (jetson.reachable) {
            jetsonDot.className = 'status-dot online';
            jetsonStatus.querySelector('span:last-child').textContent = 'Jetson: Online';

            document.getElementById('jetson-ollama').textContent = jetson.ollama_status;
            document.getElementById('jetson-models').textContent =
                jetson.available_models?.join(', ') || 'None';

            // Update model list
            if (jetson.available_models?.length > 0) {
                updateModelSelect(jetson.available_models);
            }
        } else {
            jetsonDot.className = 'status-dot offline';
            jetsonStatus.querySelector('span:last-child').textContent = 'Jetson: Offline';
            document.getElementById('jetson-ollama').textContent = 'No connection';
            document.getElementById('jetson-models').textContent = '--';
        }
    } catch (e) {
        console.error('Jetson health error:', e);
    }
}

function updateModelSelect(models) {
    const currentValue = modelSelect.value;

    modelSelect.innerHTML = '';
    models.forEach(model => {
        const option = document.createElement('option');
        option.value = model;
        option.textContent = model;
        modelSelect.appendChild(option);
    });

    if (models.includes(currentValue)) {
        modelSelect.value = currentValue;
    }
}

// ============== Session Management ==============
async function loadSessions() {
    try {
        const res = await fetch('/api/sessions');
        const data = await res.json();

        if (!data.db_available) {
            sessionList.innerHTML = '<div class="no-sessions">DB offline</div>';
            return;
        }

        if (data.sessions.length === 0) {
            sessionList.innerHTML = '<div class="no-sessions">No sessions yet</div>';
            return;
        }

        sessionList.innerHTML = '';
        data.sessions.forEach(session => {
            const item = document.createElement('div');
            item.className = 'session-item' + (session.id === currentSessionId ? ' active' : '');
            item.dataset.id = session.id;

            const title = session.title || 'New Chat';
            const date = new Date(session.updated_at).toLocaleDateString();

            item.innerHTML = `
                <div class="session-info">
                    <span class="session-title">${escapeHtml(title)}</span>
                    <span class="session-date">${date}</span>
                </div>
                <button class="delete-session-btn" title="Delete">&times;</button>
            `;

            // Click to load session
            item.querySelector('.session-info').addEventListener('click', () => {
                loadSession(session.id);
            });

            // Delete button
            item.querySelector('.delete-session-btn').addEventListener('click', (e) => {
                e.stopPropagation();
                deleteSession(session.id);
            });

            sessionList.appendChild(item);
        });
    } catch (e) {
        console.error('Failed to load sessions:', e);
        sessionList.innerHTML = '<div class="no-sessions">Error loading</div>';
    }
}

async function loadSession(sessionId) {
    try {
        const res = await fetch(`/api/sessions/${sessionId}`);
        const data = await res.json();

        if (data.error) {
            console.error('Failed to load session:', data.error);
            return;
        }

        currentSessionId = sessionId;
        localStorage.setItem('currentSessionId', sessionId);

        // Clear messages and load history
        messagesDiv.innerHTML = '';

        if (data.messages.length === 0) {
            // Show welcome message for empty session
            addMessage("Hello! I'm an AI assistant running on Jetson Nano. How can I help you?", 'assistant');
        } else {
            data.messages.forEach(msg => {
                addMessage(msg.content, msg.role);
            });
        }

        // Update active state in sidebar
        document.querySelectorAll('.session-item').forEach(item => {
            item.classList.toggle('active', item.dataset.id === sessionId);
        });

        // Close sidebar on mobile
        if (window.innerWidth <= 768) {
            sidebar.classList.remove('open');
        }
    } catch (e) {
        console.error('Failed to load session:', e);
    }
}

async function createNewSession() {
    // If DB not available, just clear chat
    if (!dbAvailable) {
        currentSessionId = null;
        localStorage.removeItem('currentSessionId');
        clearChat();
        return;
    }

    try {
        const res = await fetch('/api/sessions', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ model: modelSelect.value })
        });
        const data = await res.json();

        if (data.session) {
            currentSessionId = data.session.id;
            localStorage.setItem('currentSessionId', currentSessionId);
            clearChat();
            await loadSessions();
        }
    } catch (e) {
        console.error('Failed to create session:', e);
    }
}

async function deleteSession(sessionId) {
    if (!confirm('Delete this session?')) return;

    try {
        await fetch(`/api/sessions/${sessionId}`, { method: 'DELETE' });

        // If deleted current session, clear chat
        if (sessionId === currentSessionId) {
            currentSessionId = null;
            localStorage.removeItem('currentSessionId');
            clearChat();
        }

        await loadSessions();
    } catch (e) {
        console.error('Failed to delete session:', e);
    }
}

function clearChat() {
    messagesDiv.innerHTML = '';
    addMessage("Hello! I'm an AI assistant running on Jetson Nano. How can I help you?", 'assistant');
}

// ============== Chat Operations ==============
function addMessage(content, type) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${type}`;
    msgDiv.innerHTML = `<p>${escapeHtml(content)}</p>`;
    messagesDiv.appendChild(msgDiv);
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
    return msgDiv;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

async function sendMessage(message) {
    // If DB available and no session, create one first
    if (dbAvailable && !currentSessionId) {
        await createNewSession();
    }

    // Add user message to UI
    addMessage(message, 'user');

    // Placeholder for AI response
    const aiMsg = addMessage('', 'assistant');
    const aiP = aiMsg.querySelector('p');

    sendBtn.disabled = true;
    messageInput.disabled = true;

    try {
        const payload = {
            message: message,
            model: modelSelect.value
        };

        // Include session_id if available
        if (currentSessionId) {
            payload.session_id = currentSessionId;
        }

        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let fullResponse = '';

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');

            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    const data = line.slice(6);

                    if (data === '[DONE]') {
                        continue;
                    }

                    try {
                        const parsed = JSON.parse(data);
                        if (parsed.content) {
                            fullResponse += parsed.content;
                            aiP.textContent = fullResponse;
                            messagesDiv.scrollTop = messagesDiv.scrollHeight;
                        }
                        if (parsed.error) {
                            aiMsg.className = 'message error';
                            aiP.textContent = 'Error: ' + parsed.error;
                        }
                    } catch (e) {
                        // JSON parse error, continue
                    }
                }
            }
        }

        if (!fullResponse) {
            aiP.textContent = 'No response received.';
            aiMsg.className = 'message error';
        }

        // Refresh session list to update title
        if (dbAvailable) {
            await loadSessions();
        }

    } catch (e) {
        aiMsg.className = 'message error';
        aiP.textContent = 'Connection error: ' + e.message;
    }

    sendBtn.disabled = false;
    messageInput.disabled = false;
    messageInput.focus();
}

// ============== Event Listeners ==============
chatForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const message = messageInput.value.trim();
    if (message) {
        messageInput.value = '';
        sendMessage(message);
    }
});

messageInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        chatForm.dispatchEvent(new Event('submit'));
    }
});

newChatBtn.addEventListener('click', createNewSession);

// ============== Initialize ==============
async function init() {
    await updateHealth();
    await loadSessions();

    // Load last session if exists
    if (currentSessionId && dbAvailable) {
        await loadSession(currentSessionId);
    }
}

init();
setInterval(updateHealth, 5000);
setInterval(loadSessions, 10000); // Refresh sessions list periodically
