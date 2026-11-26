# Voice Agent Fixes - Curriculum Query Issue

## Problem Identified

When users asked questions about curriculum or PDF content (e.g., "tell me about CSE curriculum" or "tell me about ECE curriculum"), the voice agent would take only a few seconds and then abruptly stop the call. This was caused by multiple issues:

### Root Causes

1. **Overly Brief Responses**: The RAG synthesis prompt was forcing answers to be "2-4 sentences max", which caused:
   - Insufficient information being provided
   - Vapi interpreting the brief response as conversation completion
   - The call ending prematurely

2. **Aggressive Context Truncation**: Multiple layers of truncation:
   - Context was limited to only 3000 characters before synthesis
   - Session memory only stored 500 characters of responses
   - Fallback responses were limited to 400 characters
   - Only 5 chunks were being retrieved from Pinecone

3. **Insufficient Chunking**: PDF chunks were too small (750 chars) with minimal overlap (100 chars), leading to fragmented information retrieval

4. **Limited Token Generation**: Cohere synthesis had no explicit max_tokens setting, potentially defaulting to very short responses

## Fixes Applied

### 1. Enhanced RAG Response Quality (`src/tools/rag.py`)

**Changes:**
- ✅ Removed "2-4 sentences max" constraint from synthesis prompt
- ✅ Updated prompt to request "CLEAR, COMPREHENSIVE, SPOKEN" answers
- ✅ Increased context window from 3000 → 8000 characters
- ✅ Added explicit `max_tokens=800` to allow longer responses
- ✅ Increased temperature from 0.2 → 0.3 for more natural responses
- ✅ Increased Pinecone retrieval from 5 → 8 chunks
- ✅ Improved fallback response length from 400 → 2000 characters

**Before:**
```python
# Only 5 chunks, 3000 char limit, 2-4 sentences max
query_results = index.query(vector=query_vector, top_k=5, include_metadata=True)
message=_SYNTHESIS_PROMPT.format(query=query, context=raw_context[:3000]),
temperature=0.2,
# No max_tokens specified
```

**After:**
```python
# 8 chunks, 8000 char limit, comprehensive answers
query_results = index.query(vector=query_vector, top_k=8, include_metadata=True)
message=_SYNTHESIS_PROMPT.format(query=query, context=raw_context[:8000]),
temperature=0.3,
max_tokens=800,
```

### 2. Improved Session Memory (`src/services/session_memory.py`)

**Changes:**
- ✅ Increased response storage from 500 → 1500 characters
- ✅ Better context preservation for multi-turn conversations

**Before:**
```python
"response": (response or "").strip()[:500],  # keep concise snippet
```

**After:**
```python
"response": (response or "").strip()[:1500],  # keep more context for follow-ups
```

### 3. Better Document Chunking (`src/scripts/ingest_real_files.py`)

**Changes:**
- ✅ Increased chunk size from 750 → 1000 characters
- ✅ Increased chunk overlap from 100 → 150 characters
- ✅ Increased metadata text storage from 1500 → 2500 characters
- ✅ Better preservation of context across chunk boundaries

**Before:**
```python
splitter = RecursiveCharacterTextSplitter(
    chunk_size=750,
    chunk_overlap=100,
)
"text": d.page_content[:1500],
```

**After:**
```python
splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=150,
)
"text": d.page_content[:2500],
```

## How to Apply These Fixes

### Step 1: The code changes have already been applied

All fixes are now in place in your codebase.

### Step 2: Re-ingest Your Data (IMPORTANT!)

Since we changed the chunking strategy and metadata storage, you **MUST re-ingest your PDF documents** to get the improved chunks:

```bash
# Activate your virtual environment first
cd vapi_personal_assistant_voice_agent

# Option 1: Re-ingest all real files from data/ (RECOMMENDED)
python -m src.scripts.ingest_real_files

# Option 2: Re-ingest IIIT Una specific knowledge
python -m src.scripts.ingest_iiit_una
```

**Note:** This will create new chunks with better context and longer text snippets. Your existing Pinecone index will be updated with the new vectors.

### Step 3: Restart Your Server

```bash
# Stop the current server (Ctrl+C) and restart
uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

### Step 4: Test the Improvements

Try asking questions like:
- "Tell me about the CSE curriculum"
- "What are the subjects in ECE?"
- "Tell me about the cyber security curriculum"
- "What is the fee structure?"

The agent should now:
- ✅ Provide comprehensive, detailed answers
- ✅ Stay on the call longer
- ✅ Not abruptly disconnect
- ✅ Speak naturally with complete information

## Expected Improvements

### Before Fixes:
- ❌ Very brief 2-4 sentence answers
- ❌ Call ending after just a few seconds
- ❌ Incomplete curriculum information
- ❌ Fragmented responses

### After Fixes:
- ✅ Comprehensive answers covering all key aspects
- ✅ Natural conversation flow
- ✅ Complete curriculum details with context
- ✅ Longer, more informative responses without being verbose

## Monitoring and Troubleshooting

### Check the Logs

The logs will show:
```
RAG query: 'tell me about cse curriculum' | dept: None
Pinecone matches: 8  # (was 5 before)
Synthesised answer (645 chars)  # (longer than before)
```

### If Issues Persist:

1. **Check Cohere API Limits**: Ensure your Cohere API key has sufficient quota
2. **Verify Pinecone Index**: Confirm data was re-ingested successfully
3. **Check Vapi Configuration**: Ensure Vapi isn't configured with response time limits
4. **Review Logs**: Look for any errors in the synthesis or retrieval process

### Additional Configuration Options

If you need even longer responses, you can further adjust:

```python
# In src/tools/rag.py
max_tokens=1200,  # Increase if needed (default is now 800)
top_k=10,         # Retrieve even more chunks (default is now 8)
context=raw_context[:12000],  # Use even more context (default is now 8000)
```

## Technical Details

### Why This Works:

1. **More Context = Better Synthesis**: The LLM can now see 8000 chars of context instead of 3000, allowing it to synthesize more comprehensive answers

2. **Larger Chunks = Better Retrieval**: With 1000-char chunks and 150-char overlap, related information stays together and important context isn't split

3. **Explicit Token Limits**: Setting `max_tokens=800` ensures Cohere generates substantial responses rather than defaulting to minimal output

4. **Natural Language**: Removing "2-4 sentences max" allows the model to provide complete explanations that sound natural in voice format

5. **Better Follow-ups**: Storing 1500 chars of responses in session memory helps with contextual follow-up questions

## Version Information

- **Date Applied**: 2024
- **Files Modified**:
  - `src/tools/rag.py` (main fix)
  - `src/services/session_memory.py` (context preservation)
  - `src/scripts/ingest_real_files.py` (chunking improvements)

## Contact

If you encounter any issues after applying these fixes, check:
1. Re-ingestion completed successfully
2. Server was restarted
3. Cohere and Pinecone API keys are valid
4. Logs show longer synthesized answers
