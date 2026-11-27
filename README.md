# 🎓 IIIT Una Voice Assistant — Deepgram Voice Agent + RAG

A real-time conversational voice agent for **IIIT Una** that answers questions about academics, course credits, fee structure, hostels, campus facilities, and placements — powered by the **Deepgram Voice Agent API** (Nova-3 STT + GPT-4o-mini Think + Aura-2 TTS), **Cohere embeddings**, and **Pinecone** vector search.

Built on FastAPI with full-duplex WebSocket streaming (`/ws/voice`), client-side function calling, and native browser AudioWorklet microphone capture with low-latency PCM16 playback and instant barge-in.

---

## ✨ Features

| Category | What it does |
|---|---|
| **🔍 RAG Knowledge Base** | Retrieves institute-specific context (curriculum PDFs, course credits, fee structure, hostel rules) from Pinecone with branch & semester targeting |
| **🎙️ Deepgram Voice Agent API** | Native WebSocket voice agent orchestration: Nova-3 listening, GPT-4o-mini reasoning, and Aura-2 Thalia speech synthesis |
| **⚡ Client-Side Function Calling** | Server intercepts `FunctionCallRequest` (`get_institute_info`), dispatches RAG asynchronously via `asyncio.to_thread`, and replies with `FunctionCallResponse` |
| **🎧 AudioWorklet & Barge-In** | Browser captures 24kHz PCM16 mic audio and schedules back-to-back audio playback; halts playback immediately on `UserStartedSpeaking` |
| **📝 Personal Assistant Tools** | Manage todos, reminders, and calendar events with local SQLite persistence |

---

## 🏗️ Architecture

```
vapi_personal_assistant_voice_agent/
├── data/                          # Source documents & curriculum PDFs
│   ├── academics/                 # Curriculum PDFs (CSE, ECE, Data Science, Cyber Security, PG)
│   ├── administration/            # Fee structure, campus info
│   └── hostels/                   # Hostel rules & regulations
├── src/
│   ├── api/
│   │   ├── dependencies.py        # DI & DB session generators
│   │   └── routes/
│   │       ├── todo.py            # CRUD endpoints for todos
│   │       ├── reminder.py        # CRUD endpoints for reminders
│   │       ├── calendar_event.py  # CRUD endpoints for calendar events
│   │       └── voice.py           # WebSocket proxy (/ws/voice) <-> Deepgram
│   ├── config/
│   │   └── settings.py            # Pydantic settings (reads .env)
│   ├── models/
│   │   ├── base.py                # SQLAlchemy engine & session factory
│   │   ├── database.py            # Table creation on startup
│   │   ├── domain/                # Pydantic schemas
│   │   └── entities/              # SQLAlchemy ORM models
│   ├── repositories/              # Data access layer
│   ├── services/                  # Business logic (todo, reminder, calendar, session memory)
│   ├── scripts/
│   │   ├── ingest_iiit_una.py     # Seed hardcoded IIIT Una knowledge chunks
│   │   └── ingest_real_files.py   # Ingest PDFs & text files from data/
│   ├── tools/
│   │   └── rag.py                 # Branch & semester targeted Pinecone vector search
│   └── utils/
│       └── helpers.py             # Helper utilities
├── index.html                     # Web UI with AudioWorklet & live transcript stream
├── requirements.txt
├── .env.example
└── .gitignore
```

### How the Voice Agent & RAG Pipeline Works

```
Browser: AudioWorklet 24kHz PCM16 capture
        │   ▲
        │   │ 24kHz PCM16 Audio Stream & JSON Events
        ▼   │
FastAPI Proxy: /ws/voice
  - Authenticates to Deepgram using server-side DEEPGRAM_API_KEY
  - Configures Nova-3 + GPT-4o-mini + Aura-2 Thalia
        │   ▲
        │   │ wss://agent.deepgram.com/v1/agent/converse
        ▼   │
Deepgram Voice Agent API
  - Speech-to-Text: Nova-3
  - LLM Reasoning: GPT-4o-mini
  - FunctionCallRequest ("get_institute_info")
        │   ▲
        │   │ FunctionCallResponse (Curriculum & Institute Context)
        ▼   │
FastAPI ToolDispatcher (asyncio.to_thread)
  - Cohere multi-turn query rewriting
  - Branch detection (Cyber, DS, ECE, CSE, PG) & semester extraction
  - Pinecone vector search with metadata source_file filtering (top_k=30)
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.9+
- A [Deepgram](https://console.deepgram.com) API key
- A [Cohere](https://dashboard.cohere.com/api-keys) API key
- A [Pinecone](https://app.pinecone.io) API key

### 1. Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env` with your actual keys:

```env
DEEPGRAM_API_KEY=your_deepgram_api_key_here
COHERE_API_KEY=your_cohere_api_key_here
PINECONE_API_KEY=your_pinecone_api_key_here
HOST=0.0.0.0
PORT=8000
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the Server

```bash
uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

### 4. Access the Voice Assistant

Open [http://localhost:8000](http://localhost:8000) in your web browser, click the microphone button, and ask questions naturally!
