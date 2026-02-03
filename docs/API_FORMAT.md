# API Output Format Documentation

This document describes the API formats expected by the UI. When integrating LangChain/LangGraph, you need to produce output in these formats.

## Chat Endpoint

### Request

```
POST /chat
Content-Type: application/json
```

**Body:**
```json
{
  "message": "User's message",
  "model": "qwen2.5:0.5b"
}
```

### Response (Server-Sent Events)

Response is returned as streaming in `text/event-stream` format.

**Content-Type:** `text/event-stream`

#### Successful Response

Each chunk comes in this format:

```
data: {"content": "response chunk"}\n\n
data: {"content": "continuing response"}\n\n
data: {"content": "last chunk"}\n\n
data: [DONE]\n\n
```

**Example stream:**
```
data: {"content": "Hello"}\n\n
data: {"content": "!"}\n\n
data: {"content": " How"}\n\n
data: {"content": " can"}\n\n
data: {"content": " I"}\n\n
data: {"content": " help"}\n\n
data: {"content": "?"}\n\n
data: [DONE]\n\n
```

#### Error Response

```
data: {"error": "Error message"}\n\n
```

---

## Frontend Parsing Code

Frontend (app.js) parses this format as follows:

```javascript
const response = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, model })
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
                // Stream completed
                continue;
            }

            try {
                const parsed = JSON.parse(data);
                if (parsed.content) {
                    fullResponse += parsed.content;
                    // Update UI
                }
                if (parsed.error) {
                    // Show error
                }
            } catch (e) {
                // JSON parse error, continue
            }
        }
    }
}
```

---

## LangChain/LangGraph Integration

### Required Output Format

When using LangChain streaming, you should produce output in this format:

```python
from flask import Flask, Response
import json

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    message = data.get("message", "")

    def generate():
        # LangChain streaming example
        for chunk in langchain_stream(message):
            # Convert each chunk to SSE format
            yield f"data: {json.dumps({'content': chunk})}\n\n"

        yield "data: [DONE]\n\n"

    return Response(generate(), mimetype='text/event-stream')
```

### LangChain Streaming Example

```python
from langchain.chat_models import ChatOpenAI
from langchain.callbacks.streaming_stdout import StreamingStdOutCallbackHandler

def langchain_stream(message):
    llm = ChatOpenAI(
        streaming=True,
        callbacks=[StreamingStdOutCallbackHandler()]
    )

    for chunk in llm.stream(message):
        yield chunk.content
```

### LangGraph Streaming Example

```python
from langgraph.graph import StateGraph

def langgraph_stream(message):
    # Graph definition
    graph = StateGraph(...)
    app = graph.compile()

    for event in app.stream({"input": message}):
        if "output" in event:
            yield event["output"]
```

---

## Health Endpoint

### Request
```
GET /health
```

### Response
```json
{
  "status": "online",
  "ollama_status": "running",
  "available_models": ["qwen2.5:0.5b", "tinyllama"]
}
```

**UI expects these fields:**
- `status`: "online" | "offline"
- `ollama_status`: "running" | "not running" | "error: ..."
- `available_models`: string[] (model list)

### Health Example for LangChain

```python
@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({
        "status": "online",
        "ollama_status": "running",  # or you can change to "langchain"
        "available_models": ["gpt-3.5-turbo", "gpt-4"]  # available models
    })
```

---

## Models Endpoint

### Request
```
GET /models
```

### Response
```json
{
  "models": ["qwen2.5:0.5b", "tinyllama", "llama2"]
}
```

---

## Summary: Format Expected by UI

| Field | Type | Description |
|-------|------|-------------|
| `content` | string | Streaming response chunk |
| `error` | string | Error message (optional) |
| `[DONE]` | literal | End of stream marker |

### Critical Points

1. **SSE Format:** Each line must start with `data: `
2. **JSON:** Content must always be valid JSON
3. **Newlines:** Double newline `\n\n` after each data line
4. **Stream End:** Must end with `data: [DONE]\n\n`
5. **Content-Type:** Response must be `text/event-stream`

### Minimal Working Example

```python
from flask import Flask, Response, request
import json

app = Flask(__name__)

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    message = data.get("message", "")

    def generate():
        # Replace this with LangChain/LangGraph
        response = "Hello! I am an AI assistant."

        # Streaming simulation
        for word in response.split():
            yield f"data: {json.dumps({'content': word + ' '})}\n\n"

        yield "data: [DONE]\n\n"

    return Response(
        generate(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive'
        }
    )

@app.route("/health", methods=["GET"])
def health():
    return {"status": "online", "ollama_status": "running", "available_models": ["my-model"]}

@app.route("/models", methods=["GET"])
def models():
    return {"models": ["my-model"]}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
```
