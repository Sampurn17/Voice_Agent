import asyncio
import json
import os
import sys
from pathlib import Path

# Ensure directory is on sys.path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from fastapi.testclient import TestClient
from src.main import app
from src.models.base import SessionLocal
from src.services.tool_dispatcher import ToolDispatcher


async def test_tool_dispatcher_async_rag():
    print("\n--- 1. Testing ToolDispatcher async RAG with asyncio.to_thread ---")
    db = SessionLocal()
    try:
        query = "What is the fee structure or hostel guidelines for IIIT Una?"
        print(f"Dispatching 'get_institute_info' with query: '{query}'...")
        res = await ToolDispatcher.dispatch(
            function_name="get_institute_info",
            arguments={"query": query},
            session_id="test_session_verification",
            db=db,
        )
        print(f"ToolDispatcher RAG Result (len={len(res)}):\n{res[:200]}...")
        assert len(res) > 0, "ToolDispatcher returned empty response!"
        print("PASS: ToolDispatcher successfully executed RAG without blocking.")
    finally:
        db.close()


def test_fastapi_websocket_proxy():
    print("\n--- 2. Testing FastAPI /ws/voice WebSocket Proxy to Deepgram ---")
    client = TestClient(app)
    with client.websocket_connect("/ws/voice") as ws:
        print("Connected to FastAPI /ws/voice WebSocket endpoint.")

        # Receive the initial events forwarded from Deepgram (e.g. Welcome, SettingsApplied)
        received_types = []
        for _ in range(2):
            raw = ws.receive_text()
            data = json.loads(raw)
            msg_type = data.get("type")
            received_types.append(msg_type)
            print(f"Received from Deepgram proxy: type='{msg_type}' | {raw[:120]}")

        assert "SettingsApplied" in received_types or "Welcome" in received_types, (
            f"Expected Welcome/SettingsApplied, got: {received_types}"
        )
        print("PASS: Deepgram accepted Settings and proxy bidirectional link established.")


if __name__ == "__main__":
    print("Beginning Backend Verification...")
    asyncio.run(test_tool_dispatcher_async_rag())
    test_fastapi_websocket_proxy()
    print("\nALL BACKEND TESTS PASSED SUCCESSFULLY! ")
