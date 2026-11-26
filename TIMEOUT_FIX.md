# Timeout Fix - "Service Temporarily Unreachable"

## Problem Identified

The voice agent says:
> "I'm not able to fetch the official curriculum details right now because my institute information service is temporarily unreachable."

**Root Cause**: The RAG pipeline (Cohere embedding + Pinecone query + Cohere synthesis) takes more than 20 seconds to complete, causing Vapi to timeout.

## Solutions Applied

### 1. Reduced Response Token Limit
Changed `max_tokens` from 800 → 600 for faster synthesis while maintaining quality.

### 2. Added Explicit Timeout
Added 15-second timeout to Cohere chat API call for faster failure/fallback.

### 3. Vapi Configuration Required

**Go to your Vapi dashboard** and update the tool timeout:

In your `get_institute_info` tool configuration, find the "Server" section and set:

```json
{
  "server": {
    "url": "https://ambiguous-glitzy-fretted.ngrok-free.dev/vapi/webhook",
    "timeoutSeconds": 25
  }
}
```

**Increase from 20 → 25 seconds** to give the RAG pipeline enough time.

## Restart Your Server

After making these changes:

```powershell
# Stop your current server (Ctrl+C in Terminal 1)
# Then restart:
cd "vapi_personal_assistant_voice_agent"
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

Keep ngrok running in Terminal 2 (don't restart it).

## Alternative: Use Faster Model

If timeout persists, you can switch to a faster Cohere model.

In `src/tools/rag.py`, change:

```python
# Faster model (slightly less sophisticated but quicker)
model="command-light"  # Instead of "command-r-08-2024"
```

Or reduce context further:

```python
# Use less context for faster processing
message=_SYNTHESIS_PROMPT.format(query=query, context=raw_context[:5000]),
max_tokens=400,
```

## Testing

After restarting, test again:

1. Ask: "Tell me about the CSE curriculum"
2. You should get a response within 20 seconds
3. Check server logs for timing

**Expected logs:**
```
RAG query: 'Tell me about the CSE curriculum' | dept: None
Pinecone matches: 8
Synthesised answer (450 chars)  ← Should complete in <20 seconds
Returning direct context to Vapi
```

## If Still Timing Out

### Option 1: Skip Synthesis for Speed

Add this at the top of `retrieve_institute_context` in `src/tools/rag.py`:

```python
# Quick response mode - skip synthesis
if True:  # Set to False to enable synthesis
    context = retrieve_institute_context(query=resolved_query, department=dept)
    # Return first 3 chunks directly, formatted for speech
    if retrieved_chunks:
        quick_response = " ".join(retrieved_chunks[:3])
        return quick_response[:1500]
```

### Option 2: Cache Common Queries

Use a simple in-memory cache for frequently asked questions:

```python
# At top of rag.py
_QUERY_CACHE = {}

def retrieve_institute_context(query: str, department: str = None) -> str:
    # Check cache first
    cache_key = query.lower().strip()
    if cache_key in _QUERY_CACHE:
        logger.info("Returning cached response")
        return _QUERY_CACHE[cache_key]
    
    # ... rest of function ...
    
    # Cache before returning
    _QUERY_CACHE[cache_key] = answer
    return answer
```

### Option 3: Async Processing (Advanced)

Make the RAG call asynchronous so Vapi doesn't have to wait:

```python
import asyncio

async def retrieve_institute_context_async(query: str, department: str = None) -> str:
    # Run embedding and synthesis in parallel
    loop = asyncio.get_event_loop()
    
    embed_task = loop.run_in_executor(None, co.embed, ...)
    # ... parallel processing ...
```

## Expected Performance

**Target timing:**
- Embedding query: 1-2 seconds
- Pinecone search: 1-2 seconds
- Cohere synthesis: 8-12 seconds
- **Total: 10-16 seconds** ✅ (under 25 second timeout)

## Monitor Performance

Check your server logs to see timing:

```powershell
# In Terminal 1, you should see timing like:
INFO: RAG query: '...' | dept: None
INFO: Pinecone matches: 8  ← ~2 seconds
INFO: Synthesised answer (450 chars)  ← ~10-15 seconds total
```

If synthesis takes > 15 seconds consistently, use one of the alternatives above.
