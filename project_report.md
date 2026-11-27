# IIIT Una • Sentinel Voice Assistant: Project Architecture & Flow Report

## 1. Project Overview
The **Sentinel Voice Assistant** (also known as the IIIT Una Campus Intelligence Voice Agent) is a real-time, interactive, conversational AI agent designed specifically for college campuses. It allows students and faculty to ask questions using their voice about departments, curriculum, course credits, fee structure, placements, and hostel regulations, and it responds with low-latency synthesized speech. The system leverages state-of-the-art **Retrieval-Augmented Generation (RAG)** grounded directly in official college curriculum PDFs and institutional records stored in a vector database.

---

## 2. Core Technologies Stack
*   **Frontend UI:** Vanilla HTML, CSS, JavaScript (TailwindCSS, custom CSS keyframes, AudioWorklet microphone capture, queued PCM16 audio playback, barge-in support).
*   **Voice Agent Orchestration:** **Deepgram Voice Agent API** (`wss://agent.deepgram.com/v1/agent/converse`).
    *   **STT (Listen):** Deepgram Nova-3 (`sample_rate: 24000`, `encoding: linear16`).
    *   **LLM (Think):** OpenAI GPT-4o-mini with client-side function calling (`get_institute_info`).
    *   **TTS (Speak):** Deepgram Aura-2 (`aura-2-thalia-en`, raw 24kHz linear16 PCM).
*   **Backend Server:** **FastAPI** (Python). Hosts the bidirectional WebSocket proxy at `/ws/voice`, connects securely to Deepgram with server-side authentication, executes client-side tool calls via `ToolDispatcher`, and serves the frontend.
*   **Vector Database:** **Pinecone**. Stores the embedded chunks of campus documentation and official curriculum PDFs for semantic search.
*   **Embedding Model:** **Cohere** (`embed-english-v3.0`). Converts raw text and user queries into dense 1024-dimensional vectors.
*   **Document Parsing:** **LangChain** (`PyPDFLoader`, `TextLoader`, `RecursiveCharacterTextSplitter`).
*   **Database:** **SQLite & SQLAlchemy**. Local storage for todos, reminders, and calendar events.

---

## 3. System Architecture & Component Flow
The architecture uses a full-duplex WebSocket proxy model:

```
[Browser: AudioWorklet 24kHz PCM16]
          │   ▲
          │   │ 24kHz PCM16 Audio & JSON Events
          ▼   │
[FastAPI Backend Proxy: /ws/voice]
  - Secure Server-Side Auth (DEEPGRAM_API_KEY)
  - Settings Negotiation (Nova-3 + GPT-4o-mini + Aura-2)
          │   ▲
          │   │ wss://agent.deepgram.com/v1/agent/converse
          ▼   │
[Deepgram Voice Agent API]
  - Speech-to-Text: Nova-3
  - LLM Reasoning: GPT-4o-mini
  - FunctionCallRequest ("get_institute_info")
          │   ▲
          │   │ FunctionCallResponse (RAG Context)
          ▼   │
[FastAPI ToolDispatcher]
  - Non-blocking execution via asyncio.to_thread
  - Multi-turn query resolution via Cohere
  - Branch detection (Cyber, DS, ECE, CSE, PG)
  - Semester detection (I - VIII)
  - Pinecone metadata-filtered vector search (top_k=30)
```

### End-to-End Turn Flow:
1.  **User Speech Capture:** The user clicks the mic button in the browser. An inline `AudioWorkletProcessor` captures microphone audio at 24000 Hz, converts Float32 to PCM16, and streams binary buffers over WebSocket to `/ws/voice`.
2.  **WebSocket Proxy Relay:** The FastAPI backend forwards audio frames directly to Deepgram Voice Agent API over a persistent WebSocket authenticated using the server-side `DEEPGRAM_API_KEY`.
3.  **Real-time Transcription & Reasoning:** Deepgram Nova-3 transcribes the audio stream. OpenAI GPT-4o-mini analyzes intent and issues a `FunctionCallRequest` for `get_institute_info`.
4.  **Client-Side Function Execution (RAG):**
    - The backend intercepts `FunctionCallRequest`.
    - It extracts the search query and detects the branch and requested semesters.
    - It embeds the query with Cohere `embed-english-v3.0` and queries Pinecone with `source_file` metadata filtering.
    - Chunks containing semester markers (e.g., `SEMESTER III`) are prioritized.
    - Raw curriculum and institutional context is returned to Deepgram via a `FunctionCallResponse`.
5.  **Voice Synthesis & Streaming Playback:** Deepgram synthesizes the response using the Aura-2 Thalia voice model and streams raw 24kHz PCM16 chunks back through the FastAPI proxy to the browser.
6.  **Queued Playback & Barge-In:** The browser schedules incoming audio buffers back-to-back using `AudioBufferSourceNode`. If the user speaks during playback, a `UserStartedSpeaking` event immediately halts playback (barge-in).

---

## 4. Algorithmic Breakdown

### 4.1 Knowledge Base Ingestion (Data Pipeline)
Official curriculum PDFs (`IIITUGECE24.pdf`, `IIITUGCSE24.pdf`, `IIITUGCSEDS251.pdf`, `IIITUCSECY25.pdf`, `PG Curriculum 2026-27.pdf`) and administrative files were processed via `src/scripts/ingest_real_files.py`:
*   **Document Loading & Splitting:** LangChain loaders read documents and chunk them with overlap to preserve semester course tables intact.
*   **Vector Embedding:** Chunks are embedded with Cohere `embed-english-v3.0` into 1024-dimensional vectors.
*   **Vector Upsertion:** Vectors and metadata (including `source_file` and `branch_title`) are stored in Pinecone (`institute-knowledge-base`).

### 4.2 Retrieval Algorithm (`src/tools/rag.py`)
*   **Branch Detection:** Detects academic branches (`cyber`, `ds`, `ece`, `cse`, `pg`) in strict priority order to prevent ambiguous matching.
*   **Metadata Filtering:** Queries Pinecone with `{"source_file": {"$in": [...]}}` matching the detected branch with a top-k of 30, with automatic fallback if no matches return.
*   **Semester Targeting & Re-ordering:** Identifies target semester Roman numerals (`I` through `VIII`). Chunks containing `SEMESTER <numeral>` are sorted first while maintaining Pinecone score order within each partition.
*   **Direct Context Assembly:** Context chunks are joined with `\n---\n` and capped at 4000 characters without lossy intermediate synthesis.

---

## 5. Frontend & UI/UX Architecture
The web interface (`index.html`) operates using native Web Audio and WebSockets:
*   **AudioContext (24 kHz):** Handles native sample rate matching for both input and output.
*   **Inline AudioWorklet:** Runs real-time Float32-to-Int16 PCM conversion off the main thread.
*   **Queued PCM Audio Engine:** Schedules back-to-back `AudioBufferSourceNode` chunks with a minimal jitter buffer.
*   **Instant Barge-In:** Clears queued buffers immediately when `UserStartedSpeaking` arrives.
*   **Live Transcript Stream:** Displays real-time conversation turns with role badges (`👤 YOU` / `🤖 ASSISTANT`).
