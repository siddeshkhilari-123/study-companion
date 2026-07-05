# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import contextlib
import os
from collections.abc import AsyncIterator

import google.auth
from a2a.server.tasks import InMemoryTaskStore
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from google.adk.cli.fast_api import get_fast_api_app
from google.adk.runners import Runner
from google.cloud import logging as google_cloud_logging

from app.app_utils import services
from app.app_utils.a2a import attach_a2a_routes
from app.app_utils.reasoning_engine_adapter import (
    attach_reasoning_engine_routes,
)
from app.app_utils.telemetry import (
    setup_agent_engine_telemetry,
    setup_telemetry,
)
from app.app_utils.typing import Feedback

load_dotenv()
setup_telemetry()
# Must run before get_fast_api_app to set the tracer provider resource.
try:
    setup_agent_engine_telemetry()
    _, project_id = google.auth.default()
    logging_client = google_cloud_logging.Client()
    logger = logging_client.logger(__name__)
except Exception as e:
    import logging
    logger = logging.getLogger(__name__)
    logging.basicConfig(level=logging.INFO)
    logger.info("Local logging active: GCP credentials not found (%s)", e)
allow_origins = (
    os.getenv("ALLOW_ORIGINS", "").split(",") if os.getenv("ALLOW_ORIGINS") else None
)

AGENT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Runner for the A2A path, sharing the same session/artifact services as the
    # adk_api and reasoning_engine paths (see services.py). Imported here so the
    # agent is built after env/telemetry setup.
    from app.agent import app as adk_app
    from app.agent import root_agent

    runner = Runner(
        app=adk_app,
        session_service=services.get_session_service(),
        artifact_service=services.get_artifact_service(),
        auto_create_session=True,
    )
    # Shared by the A2A path and the reasoning_engine adapter routes.
    app.state.runner = runner
    app.state.agent_app_name = adk_app.name
    await attach_a2a_routes(
        app,
        agent=root_agent,
        runner=runner,
        task_store=InMemoryTaskStore(),
        rpc_path=f"/a2a/{adk_app.name}",
    )
    yield


app: FastAPI = get_fast_api_app(
    agents_dir=AGENT_DIR,
    web=False,
    artifact_service_uri=services.ARTIFACT_SERVICE_URI,
    allow_origins=allow_origins,
    session_service_uri=services.SESSION_SERVICE_URI,
    otel_to_cloud=False,
    lifespan=lifespan,
)
app.title = "study-companion"
app.description = "API for interacting with the Agent study-companion"



# Custom Premium Dark-Mode Chat UI Route
@app.get("/", response_class=HTMLResponse)
def get_premium_chat_ui():
    return r"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Study Companion - ChatGPT Premium UI</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }
        body {
            font-family: 'Outfit', sans-serif;
            background: radial-gradient(circle at 50% 50%, #0d1527 0%, #070a13 100%);
            color: #f3f4f6;
            height: 100vh;
            display: flex;
            overflow: hidden;
        }
        /* Sidebar */
        .sidebar {
            width: 260px;
            background-color: #080c16;
            border-right: 1px solid rgba(255, 255, 255, 0.08);
            display: flex;
            flex-direction: column;
            padding: 20px;
        }
        .logo {
            font-size: 20px;
            font-weight: 700;
            background: linear-gradient(135deg, #60a5fa 0%, #a78bfa 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 30px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .new-btn {
            background: linear-gradient(135deg, rgba(96, 165, 250, 0.15) 0%, rgba(167, 139, 250, 0.15) 100%);
            border: 1px solid rgba(167, 139, 250, 0.3);
            color: #e9d5ff;
            padding: 12px;
            border-radius: 8px;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.3s ease;
            text-align: center;
            margin-bottom: 20px;
        }
        .new-btn:hover {
            border-color: #a78bfa;
            box-shadow: 0 0 12px rgba(167, 139, 250, 0.4);
            transform: translateY(-1px);
        }
        .history-list {
            flex: 1;
            overflow-y: auto;
        }
        .history-item {
            padding: 10px;
            border-radius: 6px;
            margin-bottom: 8px;
            cursor: pointer;
            font-size: 14px;
            color: #9ca3af;
            transition: all 0.2s;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .history-item:hover, .history-item.active {
            background-color: rgba(255, 255, 255, 0.05);
            color: #f3f4f6;
        }
        /* Main Chat Container */
        .chat-container {
            flex: 1;
            display: flex;
            flex-direction: column;
            height: 100%;
            position: relative;
        }
        .header {
            height: 70px;
            border-bottom: 1px solid rgba(255, 255, 255, 0.08);
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 30px;
            backdrop-filter: blur(12px);
            background-color: rgba(13, 21, 39, 0.4);
        }
        .status {
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 14px;
            color: #10b981;
        }
        .status-dot {
            width: 8px;
            height: 8px;
            background-color: #10b981;
            border-radius: 50%;
            box-shadow: 0 0 8px #10b981;
        }
        .messages {
            flex: 1;
            overflow-y: auto;
            padding: 30px;
            display: flex;
            flex-direction: column;
            gap: 24px;
        }
        .message-row {
            display: flex;
            width: 100%;
        }
        .message-row.user {
            justify-content: flex-end;
        }
        .message-row.assistant {
            justify-content: flex-start;
        }
        .message-bubble {
            max-width: 75%;
            padding: 16px 20px;
            border-radius: 16px;
            line-height: 1.6;
            font-size: 15px;
            animation: fadeInUp 0.3s ease-out;
        }
        .user .message-bubble {
            background-color: #1e293b;
            color: #f3f4f6;
            border-bottom-right-radius: 4px;
            border: 1px solid rgba(255, 255, 255, 0.05);
        }
        .assistant .message-bubble {
            background-color: rgba(30, 41, 59, 0.4);
            backdrop-filter: blur(8px);
            border: 1px solid rgba(96, 165, 250, 0.15);
            border-bottom-left-radius: 4px;
            color: #e5e7eb;
        }
        /* Markdown / HTML formatting */
        h1, h2, h3 {
            margin-top: 12px;
            margin-bottom: 8px;
            color: #ffffff;
        }
        h1 { font-size: 1.5rem; border-bottom: 1px solid rgba(255,255,255,0.1); padding-bottom: 4px; }
        h2 { font-size: 1.25rem; }
        h3 { font-size: 1.1rem; }
        ul, ol { margin-left: 20px; margin-bottom: 10px; }
        li { margin-bottom: 4px; }
        code {
            background-color: rgba(0, 0, 0, 0.3);
            padding: 2px 6px;
            border-radius: 4px;
            font-family: monospace;
            color: #f472b6;
        }
        .spoiler {
            background-color: #4b5563;
            color: #4b5563;
            border-radius: 4px;
            padding: 0 4px;
            cursor: pointer;
            transition: all 0.2s;
        }
        .spoiler.revealed {
            background-color: transparent;
            color: inherit;
            cursor: default;
        }
        /* Input area */
        .input-area {
            padding: 20px 30px 30px 30px;
            background: linear-gradient(180deg, rgba(13, 21, 39, 0) 0%, #0d1527 100%);
        }
        .input-wrapper {
            max-width: 800px;
            margin: 0 auto;
            position: relative;
            background-color: rgba(17, 24, 39, 0.7);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 12px;
            display: flex;
            padding: 10px;
            transition: border-color 0.3s;
        }
        .input-wrapper:focus-within {
            border-color: #a78bfa;
            box-shadow: 0 0 10px rgba(167, 139, 250, 0.2);
        }
        .chat-input {
            flex: 1;
            background: none;
            border: none;
            outline: none;
            color: #f3f4f6;
            font-family: inherit;
            font-size: 15px;
            padding: 10px;
            resize: none;
            height: 44px;
        }
        .send-btn {
            background: linear-gradient(135deg, #60a5fa 0%, #a78bfa 100%);
            border: none;
            color: white;
            width: 44px;
            height: 44px;
            border-radius: 8px;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: transform 0.2s;
        }
        .send-btn:hover {
            transform: scale(1.05);
        }
        .send-btn:active {
            transform: scale(0.95);
        }
        /* Human Review Box */
        .review-box {
            max-width: 800px;
            margin: 0 auto 10px auto;
            background-color: rgba(30, 41, 59, 0.9);
            border: 1px dashed #a78bfa;
            border-radius: 12px;
            padding: 20px;
            display: none;
            flex-direction: column;
            gap: 15px;
            animation: slideInUp 0.4s cubic-bezier(0.16, 1, 0.3, 1);
            box-shadow: 0 0 20px rgba(167, 139, 250, 0.15);
        }
        .review-title {
            font-weight: 600;
            color: #c084fc;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .review-buttons {
            display: flex;
            gap: 12px;
        }
        .approve-btn {
            background-color: #10b981;
            border: none;
            color: white;
            padding: 12px 24px;
            border-radius: 8px;
            font-weight: 600;
            cursor: pointer;
            transition: background 0.2s;
            flex: 1;
        }
        .approve-btn:hover {
            background-color: #059669;
        }
        .revise-input-wrapper {
            display: flex;
            gap: 10px;
            flex: 2;
        }
        .revise-input {
            flex: 1;
            background-color: rgba(0, 0, 0, 0.3);
            border: 1px solid rgba(255, 255, 255, 0.15);
            border-radius: 8px;
            color: white;
            padding: 10px;
            font-family: inherit;
            outline: none;
        }
        .revise-btn {
            background-color: #4b5563;
            border: none;
            color: white;
            padding: 10px 20px;
            border-radius: 8px;
            cursor: pointer;
            transition: background 0.2s;
        }
        .revise-btn:hover {
            background-color: #374151;
        }
        /* Bouncing Dots Loading */
        .typing-indicator {
            display: none;
            align-items: center;
            gap: 4px;
            padding: 12px 18px;
            background-color: rgba(30, 41, 59, 0.3);
            border-radius: 12px;
            border: 1px solid rgba(96, 165, 250, 0.1);
            width: fit-content;
            margin-left: 30px;
            margin-bottom: 10px;
        }
        .dot {
            width: 6px;
            height: 6px;
            background-color: #a78bfa;
            border-radius: 50%;
            animation: bounce 1.4s infinite ease-in-out both;
        }
        .dot:nth-child(1) { animation-delay: -0.32s; }
        .dot:nth-child(2) { animation-delay: -0.16s; }

        @keyframes bounce {
            0%, 80%, 100% { transform: scale(0); }
            40% { transform: scale(1.0); }
        }
        @keyframes fadeInUp {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        @keyframes slideInUp {
            from { opacity: 0; transform: translateY(20px); }
            to { opacity: 1; transform: translateY(0); }
        }
    </style>
</head>
<body>
    <div class="sidebar">
        <div class="logo">
            <span>📚</span> Study Companion
        </div>
        <div class="new-btn" onclick="startNewSession()">+ New Session</div>
        <div class="history-list" id="historyList"></div>
    </div>
    <div class="chat-container">
        <div class="header">
            <h3>Interactive Assistant</h3>
            <div class="status">
                <div class="status-dot"></div>
                Connected
            </div>
        </div>
        <div class="messages" id="messagesContainer">
            <div class="message-row assistant">
                <div class="message-bubble">
                    Hello! I am your Study Companion. Ask me to plan your syllabus study schedules or summarize learning materials.
                </div>
            </div>
        </div>
        
        <div class="typing-indicator" id="typingIndicator">
            <div class="dot"></div>
            <div class="dot"></div>
            <div class="dot"></div>
            <span style="margin-left: 8px; font-size: 14px; color: #a78bfa; font-weight: 500;">Working...</span>
        </div>

        <div class="input-area">
            <div class="review-box" id="reviewBox">
                <div class="review-title">✋ Human Review Required</div>
                <div class="review-buttons">
                    <button class="approve-btn" onclick="submitApprove()">Approve Plan ✅</button>
                    <div class="revise-input-wrapper">
                        <input class="revise-input" id="reviseInput" placeholder="Request changes, e.g. 'make it 3 weeks'...">
                        <button class="revise-btn" onclick="submitRevise()">Revise</button>
                    </div>
                </div>
            </div>
            
            <div class="input-wrapper" id="standardInputWrapper">
                <textarea class="chat-input" id="chatInput" placeholder="Message Study Companion..."></textarea>
                <button class="send-btn" onclick="handleSend()">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none"><path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z" fill="currentColor"/></svg>
                </button>
            </div>
        </div>
    </div>
    
    <script>
        let currentSessionId = '';
        const userSessions = [];

        async function createSession() {
            try {
                const res = await fetch('/apps/app/users/user/sessions', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({}) });
                const data = await res.json();
                currentSessionId = data.id;
                userSessions.push(currentSessionId);
                updateHistoryUI();
            } catch (err) {
                console.error("Error creating session:", err);
            }
        }
        
        function updateHistoryUI() {
            const list = document.getElementById('historyList');
            list.innerHTML = userSessions.map((id, index) => `
                <div class="history-item ${id === currentSessionId ? 'active' : ''}" onclick="selectSession('${id}')">
                    Session #${index + 1} (${id.slice(0,8)})
                </div>
            `).join('');
        }

        function selectSession(id) {
            currentSessionId = id;
            updateHistoryUI();
            document.getElementById('messagesContainer').innerHTML = `
                <div class="message-row assistant">
                    <div class="message-bubble">Switched to Session. Ask me anything!</div>
                </div>
            `;
            hideReviewBox();
        }
        
        function startNewSession() {
            createSession();
            document.getElementById('messagesContainer').innerHTML = `
                <div class="message-row assistant">
                    <div class="message-bubble">New session created. Ready to study!</div>
                </div>
            `;
            hideReviewBox();
        }

        function appendMessage(sender, text) {
            const container = document.getElementById('messagesContainer');
            const row = document.createElement('div');
            row.className = `message-row ${sender}`;
            
            const bubble = document.createElement('div');
            bubble.className = 'message-bubble';
            bubble.innerHTML = formatMarkdown(text);
            
            row.appendChild(bubble);
            container.appendChild(row);
            container.scrollTop = container.scrollHeight;
            return bubble;
        }
        
        function formatMarkdown(text) {
            if (!text) return '';
            let html = text.replace(/\|\|(.*?)\|\|/g, '<span class="spoiler" onclick="this.classList.add(\'revealed\')">$1</span>');
            html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
            html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
            html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');
            html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
            html = html.replace(/^\* (.*$)/gim, '<li>$1</li>');
            html = html.replace(/^- (.*$)/gim, '<li>$1</li>');
            html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
            html = html.replace(/\\n/g, '<br>');
            return html;
        }

        function showReviewBox() {
            document.getElementById('reviewBox').style.display = 'flex';
            document.getElementById('standardInputWrapper').style.opacity = '0.5';
            document.getElementById('chatInput').disabled = true;
        }

        function hideReviewBox() {
            document.getElementById('reviewBox').style.display = 'none';
            document.getElementById('standardInputWrapper').style.opacity = '1';
            document.getElementById('chatInput').disabled = false;
            document.getElementById('chatInput').value = '';
            document.getElementById('reviseInput').value = '';
        }

        async function handleSend() {
            const input = document.getElementById('chatInput');
            const text = input.value.trim();
            if (!text) return;
            
            input.value = '';
            appendMessage('user', text);
            await triggerRun(text);
        }

        async function triggerRun(userText) {
            const typing = document.getElementById('typingIndicator');
            typing.style.display = 'flex';
            
            try {
                const response = await fetch('/run_sse', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        appName: 'app',
                        userId: 'user',
                        sessionId: currentSessionId,
                        newMessage: {
                            role: 'user',
                            parts: [{ text: userText }]
                        },
                        streaming: true
                    })
                });

                const reader = response.body.getReader();
                const decoder = new TextDecoder();
                let buffer = '';
                let assistantBubble = null;
                let fullResponseText = '';

                while (true) {
                    const { value, done } = await reader.read();
                    if (done) break;
                    
                    buffer += decoder.decode(value, { stream: true });
                    const lines = buffer.split('\n');
                    buffer = lines.pop();
                    
                    for (const line of lines) {
                        if (line.startsWith('data: ')) {
                            const dataStr = line.slice(6);
                            try {
                                const event = JSON.parse(dataStr);
                                if (event.content && event.content.parts && event.content.parts[0]) {
                                    const chunkText = event.content.parts[0].text;
                                    if (chunkText) {
                                        typing.style.display = 'none';
                                        fullResponseText += chunkText;
                                        if (!assistantBubble) {
                                            assistantBubble = appendMessage('assistant', fullResponseText);
                                        } else {
                                            assistantBubble.innerHTML = formatMarkdown(fullResponseText);
                                        }
                                    }
                                }
                            } catch (e) {}
                        }
                    }
                }
                
                typing.style.display = 'none';
                
                // If response asks for review, activate HITL review box
                if (fullResponseText.includes("Do you approve") || fullResponseText.includes("DRAFT RESULT")) {
                    showReviewBox();
                }
                
            } catch (err) {
                typing.style.display = 'none';
                appendMessage('assistant', '⚠️ Error: Failed to contact the agent backend.');
                console.error(err);
            }
        }

        async function submitApprove() {
            hideReviewBox();
            appendMessage('user', 'yes');
            await triggerRun('yes');
        }

        async function submitRevise() {
            const revisionText = document.getElementById('reviseInput').value.trim();
            if (!revisionText) return;
            
            hideReviewBox();
            appendMessage('user', revisionText);
            await triggerRun(revisionText);
        }

        // Initialize session on load
        window.onload = createSession;
        
        // Handle enter key in textarea
        document.getElementById('chatInput').addEventListener('keydown', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSend();
            }
        });
    </script>
</body>
</html>
"""


# Proxy routes so the Vertex AI Console Playground (reasoning_engine SDK) can
# talk to this agent alongside the native adk_api routes.
attach_reasoning_engine_routes(app)


@app.post("/feedback")
def collect_feedback(feedback: Feedback) -> dict[str, str]:
    """Collect and log feedback.

    Args:
        feedback: The feedback data to log

    Returns:
        Success message
    """
    logger.log_struct(feedback.model_dump(), severity="INFO")
    return {"status": "success"}


# Main execution
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
