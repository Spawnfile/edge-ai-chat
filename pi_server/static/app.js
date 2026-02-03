// Health Check - every 5 seconds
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
    const select = document.getElementById('model-select');
    const currentValue = select.value;

    select.innerHTML = '';
    models.forEach(model => {
        const option = document.createElement('option');
        option.value = model;
        option.textContent = model;
        select.appendChild(option);
    });

    if (models.includes(currentValue)) {
        select.value = currentValue;
    }
}

// Chat operations
const messagesDiv = document.getElementById('messages');
const chatForm = document.getElementById('chat-form');
const messageInput = document.getElementById('message-input');
const sendBtn = document.getElementById('send-btn');
const modelSelect = document.getElementById('model-select');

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
    // Add user message
    addMessage(message, 'user');

    // Placeholder for AI response
    const aiMsg = addMessage('', 'assistant');
    const aiP = aiMsg.querySelector('p');

    sendBtn.disabled = true;
    messageInput.disabled = true;

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message: message,
                model: modelSelect.value
            })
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

    } catch (e) {
        aiMsg.className = 'message error';
        aiP.textContent = 'Connection error: ' + e.message;
    }

    sendBtn.disabled = false;
    messageInput.disabled = false;
    messageInput.focus();
}

// Form submit
chatForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const message = messageInput.value.trim();
    if (message) {
        messageInput.value = '';
        sendMessage(message);
    }
});

// Send with Enter
messageInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        chatForm.dispatchEvent(new Event('submit'));
    }
});

// Initialize
updateHealth();
setInterval(updateHealth, 5000);
