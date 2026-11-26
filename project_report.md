# IIIT Una • Sentinel Voice Assistant: Project Architecture & Flow Report

## 1. Project Overview
The **Sentinel Voice Assistant** (also known as the IIIT Una Campus Intelligence Voice) is a real-time, interactive, conversational AI agent designed specifically for college campuses. It allows users to ask questions using their voice about departments, labs, curriculum, and hostel regulations, and it responds intelligently via synthesized speech. The system leverages state-of-the-art **Retrieval-Augmented Generation (RAG)** to ensure responses are factually grounded in actual campus data rather than generic LLM hallucinations.

---

## 2. Core Technologies Stack
*   **Frontend UI:** Vanilla HTML, CSS, JavaScript (TailwindCSS for rapid styling, custom CSS keyframes for dynamic voice animations).
*   **Voice Orchestration Engine:** **Vapi.ai** (Web SDK). Vapi handles the complex pipeline of Speech-to-Text (STT), Large Language Model orchestration, and Text-to-Speech (TTS) streaming.
*   **Backend Server:** **FastAPI** (Python). Serves as the webhook endpoint for Vapi's tool calls and hosts the core backend routing.
*   **Vector Database:** **Pinecone**. Stores the embedded chunks of campus documentation for fast semantic search.
*   **Embedding Model:** **Cohere** (`embed-english-v3.0`). Converts raw text and user queries into dense numerical vectors for similarity matching.
*   **Document Parsing:** **LangChain** (`PyPDFLoader`, `TextLoader`, `RecursiveCharacterTextSplitter`).

---

## 3. System Architecture & Component Flow
The architecture follows an event-driven, webhook-based flow:

1.  **User Input:** The user taps the microphone button on the web interface and speaks a question (e.g., *"What are the mess timings for the hostel?"*).
2.  **Voice to Text:** The frontend Vapi Web SDK streams the audio to Vapi's servers, which transcribes the audio into text using an STT provider.
3.  **LLM Intent & Tool Call:** Vapi routes the transcribed text to its configured LLM (e.g., GPT-4/Claude). The LLM determines it needs campus-specific knowledge to answer the question, triggering a registered "tool call" pointing to the FastAPI backend.
4.  **Backend Webhook Execution:** The FastAPI server receives the webhook payload at `/vapi/webhook`, extracts the `query` parameter, and triggers the RAG retrieval function.
5.  **Vector Search (RAG):** The backend converts the query into a vector using Cohere, queries Pinecone for the top matching document chunks, and returns the contextual text back to Vapi.
6.  **Response Synthesis:** The LLM receives the factual context, formulates a natural, conversational answer, and passes it to Vapi's TTS engine.
7.  **Audio Output:** Vapi streams the synthesized audio back to the frontend, playing the voice to the user while displaying the live text transcript on the dashboard.

---

## 4. Algorithmic Breakdown

### 4.1 Knowledge Base Ingestion (Data Pipeline)
To give the AI its intelligence, unstructured files (PDFs, Markdown, text files) located in the `data/` directory must be mathematically processed. This is handled by `src/scripts/ingest_real_files.py`.

*   **Step 1: Document Loading:** The script crawls the `data/` folder, using LangChain loaders to read files. It tags each file with metadata based on its parent folder (e.g., "Administration", "Hostels").
*   **Step 2: Recursive Text Splitting:** The loaded documents are passed through a `RecursiveCharacterTextSplitter`. 
    *   *Algorithm Setup:* `chunk_size = 1000` characters, `chunk_overlap = 150`. 
    *   *Reasoning:* Splitting ensures that when the database is searched, only the highly relevant specific paragraphs are returned, keeping within the LLM's context window limits. Overlaps prevent sentences from being cut off abruptly.
*   **Step 3: Vector Embedding:** Batches of text chunks are sent to **Cohere**. The `embed-english-v3.0` model converts the semantic meaning of the text into a high-dimensional vector array (1024 dimensions).
*   **Step 4: Vector Upsertion:** The vectors, alongside their original plain-text payloads and metadata, are pushed into the **Pinecone** Serverless vector index (`institute-knowledge-base`).

### 4.2 Retrieval-Augmented Generation (RAG) Algorithm
When a user asks a question, the application must fetch the correct context. This is handled by `src/tools/rag.py`.

*   **Query Embedding:** The incoming user question string is embedded using the exact same Cohere model used in ingestion (`input_type="search_query"`).
*   **Cosine Similarity Search:** The script queries the Pinecone index with the newly generated query vector. Pinecone calculates the "Cosine Similarity" between the query vector and all stored document vectors, ranking them by relevance.
*   **Top-K Retrieval:** The system retrieves the top 8 (`top_k=8`) closest matching chunks with context enrichment. 
*   **Context Assembly:** The raw text from these matches is formatted and returned to the LLM to ground its final response.

### 4.3 Conversational Voice AI Orchestration (Vapi)
The core loop of the voice functionality relies on WebRTC streams maintained by Vapi.
*   **Endpoint:** `/vapi/webhook` routes dynamic tool call events. It handles both direct `apiRequest` payload structures and complex `tool-calls` arrays containing arguments serialized as JSON strings.

---

## 5. Frontend & UI/UX State Machine
The frontend (`index.html`) operates entirely on vanilla JavaScript, listening to WebSocket events emitted by the Vapi SDK to drive a state machine that controls the UI:

*   **Idle:** `isCallActive = false`. Vapi is uninitialized. The UI displays an "Offline" status and a resting microphone icon.
*   **Connecting:** User clicks the mic. `vapi.start(ASSISTANT_ID)` is invoked. The UI transitions to an amber pulse, indicating link establishment.
*   **Listening:** Triggered by the `call-start` event and returning from `speech-end` events. The interface switches to radiating waveform rings, indicating the user's mic is hot and the system is transcribing.
*   **Speaking:** Triggered by the `speech-start` event from Vapi (meaning the Assistant is transmitting audio). The microphone button transforms into an active "Audio Bars" animation with a glowing pulse ring.
*   **Live Transcripts:** The `vapi.on("message")` listener catches incoming `transcript` packet types. Partial transcripts are rendered with lowered opacity and dashed borders. When `msg.transcriptType === 'final'`, the UI locks the message block into a solid state, scrolling automatically.

---

## 6. Directory Structure Overview
*   `index.html`: The main web interface, styling, and Vapi SDK integration.
*   `src/main.py`: The FastAPI application entry point, lifecycle manager, and router configuration.
*   `src/api/routes/vapi_webhook.py`: The critical API bridge linking Vapi's LLM to the local RAG tools.
*   `src/tools/rag.py`: The Semantic Search and Retrieval algorithm logic.
*   `src/scripts/ingest_real_files.py`: The ETL (Extract, Transform, Load) script that processes campus data into Pinecone.
*   `data/`: Directory containing the raw source-of-truth documents.
