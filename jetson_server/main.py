#!/usr/bin/env python3
"""
Jetson Nano LLM Server (Flask - Python 3.6 compatible)
Performs LLM inference via Ollama HTTP API.
"""

import sys
import os

# Python 3.6 compatible path addition
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, request, jsonify, Response
import requests
import json

from shared.config import get_config

# Load configuration
config = get_config()

app = Flask(__name__)


@app.route("/health", methods=["GET"])
def health_check():
    """Check Jetson and Ollama status"""
    try:
        response = requests.get("{}/api/tags".format(config.OLLAMA_URL), timeout=5)
        if response.status_code == 200:
            data = response.json()
            model_names = [m['name'] for m in data.get('models', [])]
            return jsonify({
                "status": "online",
                "ollama_status": "running",
                "available_models": model_names
            })
    except Exception as e:
        pass

    return jsonify({
        "status": "online",
        "ollama_status": "not running",
        "available_models": []
    })


@app.route("/chat", methods=["POST"])
def chat():
    """Chat with LLM - streaming response with message history support"""
    data = request.get_json()
    model = data.get("model", "qwen2.5:0.5b")

    # Support both single message and messages array (for history/context)
    messages = data.get("messages", None)
    if messages is None:
        # Backward compatibility: single message format
        message = data.get("message", "")
        messages = [{"role": "user", "content": message}]

    def generate():
        try:
            payload = {
                "model": model,
                "messages": messages,
                "stream": True
            }

            response = requests.post(
                "{}/api/chat".format(config.OLLAMA_URL),
                json=payload,
                stream=True,
                timeout=120
            )

            for line in response.iter_lines():
                if line:
                    chunk = json.loads(line)
                    content = chunk.get('message', {}).get('content', '')
                    if content:
                        yield "data: {}\n\n".format(json.dumps({'content': content}))
                    if chunk.get('done', False):
                        break

            yield "data: [DONE]\n\n"

        except Exception as e:
            yield "data: {}\n\n".format(json.dumps({'error': str(e)}))

    return Response(generate(), mimetype='text/event-stream')


@app.route("/models", methods=["GET"])
def list_models():
    """List available models"""
    try:
        response = requests.get("{}/api/tags".format(config.OLLAMA_URL), timeout=5)
        if response.status_code == 200:
            data = response.json()
            return jsonify({"models": [m['name'] for m in data.get('models', [])]})
    except Exception as e:
        return jsonify({"models": [], "error": str(e)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, threaded=True)
