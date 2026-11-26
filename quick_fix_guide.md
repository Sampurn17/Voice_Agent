# Quick Fix Guide - "No Info Found" Issue

## The Problem

Your interface says "I don't have that record in the IIIT Una knowledge base" even though:
- ✅ Pinecone has 3,044 vectors
- ✅ RAG pipeline works (tested successfully)
- ✅ All API keys are valid

## Root Cause

**Vapi is NOT calling your local webhook endpoint!**

The HTML interface uses Vapi's cloud service (assistant ID: `537437ba-91d1-4403-ad3f-0a4e35be4059`), but that assistant is either:
1. Not configured to use any tools
2. Not pointing to your local server's webhook
3. Using old/cached configuration

## Solution: Configure Vapi to Use Your Webhook

### Step 1: Start Your Local Server

Open PowerShell/Terminal #1:
```powershell
cd "c:\Users\sampu\OneDrive\Desktop\Voice Agent\vapi_personal_assistant_voice_agent"
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

Wait for: "Uvicorn running on http://0.0.0.0:8000"

### Step 2: Expose Your Server to Internet

Open PowerShell/Terminal #2:
```powershell
cd "c:\Users\sampu\OneDrive\Desktop\Voice Agent\vapi_personal_assistant_voice_agent"
.\ngrok.exe http 8000
```

You'll see output like:
```
Forwarding  https://abcd-1234-5678.ngrok-free.app -> http://localhost:8000
```

**Copy that HTTPS URL** (e.g., `https://abcd-1234-5678.ngrok-free.app`)

### Step 3: Configure Vapi Assistant

1. Go to: https://dashboard.vapi.ai
2. Log in with your account
3. Find assistant ID: `537437ba-91d1-4403-ad3f-0a4e35be4059`
4. Click on the assistant to edit

### Step 4: Add Server URL Tool

In the assistant configuration:

**Option A - Server URL (Recommended):**
1. Scroll to "Model" section
2. Find "Tools" or "Functions"
3. Add a new tool:
   ```json
   {
     "type": "function",
     "function": {
       "name": "get_institute_info",
       "description": "Get information about IIIT Una including academics, curriculum, hostels, fees, placements, and campus life",
       "parameters": {
         "type": "object",
         "properties": {
           "query": {
             "type": "string",
             "description": "The student's question about IIIT Una"
           }
         },
         "required": ["query"]
       }
     },
     "server": {
       "url": "https://YOUR-NGROK-URL/vapi/webhook",
       "timeoutSeconds": 20
     }
   }
   ```

**Replace `YOUR-NGROK-URL`** with your actual ngrok URL from Step 2!

**Option B - Server URL in Assistant Settings:**
1. Look for "Server URL" field at the assistant level
2. Enter: `https://YOUR-NGROK-URL/vapi/webhook`
3. Enable "Forward tool calls to server URL"

### Step 5: Update System Prompt (Important!)

In the assistant's "System Prompt" or "Instructions", add:

```
You are a helpful voice assistant for IIIT Una (Indian Institute of Information Technology Una).

When students ask about:
- Curriculum, subjects, or courses
- Hostel rules or facilities
- Fee structure or payments
- Campus facilities
- Placements or training
- Any institute-related information

You MUST call the get_institute_info function with their question as the query parameter.

Example:
User: "Tell me about the CSE curriculum"
You: [Call get_institute_info with query="Tell me about the CSE curriculum"]

Always use the function to get accurate information from the institute knowledge base.
```

### Step 6: Save and Test

1. **Save** the assistant configuration
2. Wait 10-15 seconds for changes to propagate
3. **Refresh** your browser at http://localhost:8000
4. Click "Start Call"
5. Ask: "Tell me about the CSE curriculum"

## Expected Result

You should now see in your server logs (Terminal #1):
```
--- INCOMING VAPI WEBHOOK PAYLOAD ---
Dispatching tool 'get_institute_info' for session 'xxx'
RAG query: 'Tell me about the CSE curriculum' | dept: None
Pinecone matches: 8
Synthesised answer (645 chars)
Returning direct context to Vapi: The Computer Science and Engineering...
```

And the voice assistant should speak a comprehensive answer!

## Troubleshooting

### Issue: Ngrok URL changes every time
**Solution**: 
- Free ngrok URLs change on restart
- Get a ngrok account for static URLs, OR
- Use Cloudflare Tunnel (comes with your project):
  ```powershell
  .\cloudflared.exe tunnel --url http://localhost:8000
  ```

### Issue: Still saying "no info found"
**Checklist:**
1. ☐ Local server running on port 8000?
2. ☐ Ngrok tunnel active and shows traffic?
3. ☐ Vapi assistant updated with correct webhook URL?
4. ☐ Tool configuration saved in Vapi dashboard?
5. ☐ Waited 15 seconds after saving?
6. ☐ Refreshed the browser page?

### Issue: Webhook getting called but timeout
If you see in logs "Dispatching tool..." but it times out:

**Quick Fix in `src/tools/rag.py`:**
```python
# Reduce max_tokens if timing out
max_tokens=400,  # Instead of 800
```

### Issue: Don't want to use ngrok/cloudflare
You'll need to deploy your server to a cloud platform:
- Railway.app
- Render.com
- Fly.io
- Heroku
- AWS/GCP/Azure

## Alternative: Test Without Vapi Cloud

If you want to test the RAG locally without Vapi:

```powershell
cd vapi_personal_assistant_voice_agent
python test_rag_improvements.py
```

This directly tests your RAG pipeline and shows what responses you'd get.

## Quick Health Check

Run this to verify everything is working:
```powershell
python verify_setup.py
```

All checks should be ✓ PASSED.

---

**Need Help?**
- Check server logs in Terminal #1 for errors
- Check ngrok traffic dashboard: http://127.0.0.1:4040
- Verify Pinecone has data: `python verify_setup.py`
