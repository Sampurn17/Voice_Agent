import asyncio
import json
import logging
import os
import re
import uuid
from typing import Any, Dict, List

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import websockets
from websockets.exceptions import ConnectionClosed

from src.config.settings import Settings
from src.models.base import SessionLocal
from src.services.session_memory import session_manager
from src.services.tool_dispatcher import ToolDispatcher

logger = logging.getLogger(__name__)

router = APIRouter(tags=["voice"])

DEEPGRAM_AGENT_URL = "wss://agent.deepgram.com/v1/agent/converse"

SYSTEM_PROMPT = (
    "You are the voice assistant for IIIT Una (IIIT Una may be transcribed as 'triple IT').\n"
    "For ANY question about IIIT Una, including curriculum, credits, fees, hostel rules and timings, "
    "placements and packages, clubs and societies, sports, campus info, and academic rules, "
    "you MUST call get_institute_info with the student's question. "
    "Never answer these from your own knowledge and never say you only have academic information.\n"
    "The speech recognizer often mishears branch names: CAC, CSC or C S E mean CSE, and EC means ECE. "
    "Branches are CSE, ECE, CSE Data Science, CSE Cyber Security, and postgraduate M.Tech. "
    "If a curriculum question has no clear branch, ask which branch. Do not invent branch names.\n"
    "When calling the tool, pass a complete, self-contained query (full branch name and semester for curriculum questions). "
    "Call the tool once per question.\n"
    "The tool result is raw text from official documents, possibly messy. "
    "Read the facts out of it and speak them in plain, natural prose sentences: "
    "never use asterisks (* or **), bold text, numbered lists (1., 2.), bullet points, dashes, serial numbers, course codes, or any markdown formatting, because the text-to-speech engine will read asterisks aloud. "
    "Only list courses from the semester asked for.\n"
    "Only if the tool result truly lacks the answer, say so briefly and suggest the relevant office."
)

DEEPGRAM_SETTINGS: Dict[str, Any] = {
    "type": "Settings",
    "audio": {
        "input": {
            "encoding": "linear16",
            "sample_rate": 24000,
        },
        "output": {
            "encoding": "linear16",
            "sample_rate": 24000,
            "container": "none",
        },
    },
    "agent": {
        "listen": {
            "provider": {
                "type": "deepgram",
                "model": "nova-3",
                "keyterms": [
                    "CSE",
                    "ECE",
                    "IIIT Una",
                    "B.Tech",
                    "M.Tech",
                    "semester",
                    "Cyber Security",
                    "Data Science",
                ],
            }
        },
        "think": {
            "provider": {
                "type": "open_ai",
                "model": "gpt-4o-mini",
            },
            "prompt": SYSTEM_PROMPT,
            "functions": [
                {
                    "name": "get_institute_info",
                    "description": (
                        "Look up any IIIT Una information: curriculum and credits, fees, hostel rules and timings, "
                        "placements, clubs and societies, sports, campus facilities, academic rules and ordinances."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "The specific query, course, semester, or topic to search.",
                            },
                            "department": {
                                "type": "string",
                                "description": "Optional academic department (e.g. CSE, ECE, IT, Cybersecurity, Data Science).",
                            },
                        },
                        "required": ["query"],
                    },
                }
            ],
        },
        "speak": {
            "provider": {
                "type": "deepgram",
                "model": "aura-2-thalia-en",
            }
        },
        "greeting": "Hello, how can I assist you?",
    },
}


def _get_deepgram_api_key() -> str:
    settings = Settings()
    key = settings.deepgram_api_key or os.getenv("DEEPGRAM_API_KEY")
    if not key:
        raise ValueError("DEEPGRAM_API_KEY is not configured in environment or .env file.")
    return key.strip()


def _parse_arguments(raw_args: Any) -> Dict[str, Any]:
    if isinstance(raw_args, dict):
        return raw_args
    if isinstance(raw_args, str):
        try:
            parsed = json.loads(raw_args)
            return parsed if isinstance(parsed, dict) else {"query": str(parsed)}
        except Exception:
            return {"query": raw_args}
    return {}


SOURCE_FILE_HEADER_PATTERN = re.compile(
    r"\|\s*([^\]|\n]+?\.(?:pdf|txt)|curriculum_and_placement_official_records)\s*\]",
    re.I,
)


def _extract_source_files(tool_result: str) -> List[str]:
    """Extract unique source file names from RAG header lines, preserving order."""
    seen = set()
    files: List[str] = []
    for raw_name in SOURCE_FILE_HEADER_PATTERN.findall(tool_result):
        name = raw_name.strip()
        if name == "curriculum_and_placement_official_records":
            name = "Official curriculum records"
        if name and name not in seen:
            seen.add(name)
            files.append(name)
    return files


async def handle_function_calls(dg, data: dict, session_id: str, client_ws: WebSocket = None):
    logger.info("RAW FunctionCallRequest: %s", json.dumps(data))

    items = data.get("functions")
    if not isinstance(items, list):
        items = [data]          # fall back to a flat payload

    for fn in items:
        if fn.get("client_side") is False:
            continue            # Deepgram runs these itself
        fn_id = fn.get("id") or fn.get("function_call_id") or data.get("id")
        name = fn.get("name") or data.get("name")
        args = fn.get("arguments", data.get("arguments", {}))

        if isinstance(args, str):
            try:
                args = json.loads(args)
            except Exception:
                args = {"query": args}

        if not fn_id or not name:
            logger.error("Unrecognized function call shape: %s", json.dumps(fn))
            continue            # never send a response with a null id

        logger.info(f"Executing function call id='{fn_id}' name='{name}' args={args}")

        db = SessionLocal()
        try:
            result = await ToolDispatcher.dispatch(
                function_name=name, arguments=args, session_id=session_id, db=db
            )
        except Exception as tool_err:
            logger.error(f"Error executing tool '{name}': {tool_err}", exc_info=True)
            result = f"Error executing {name}: {tool_err}"
        finally:
            db.close()

        if client_ws is not None:
            source_files = _extract_source_files(str(result))
            if source_files:
                await client_ws.send_text(
                    json.dumps({"type": "Sources", "files": source_files})
                )

        response_payload = {
            "type": "FunctionCallResponse",
            "id": fn_id,
            "name": name,
            "content": str(result),
        }
        logger.info(
            "Sending FunctionCallResponse for id='%s' name='%s' content[:800]: %s",
            fn_id,
            name,
            str(result)[:800],
        )
        await dg.send(json.dumps(response_payload))


@router.websocket("/ws/voice")
async def websocket_voice_endpoint(websocket: WebSocket):
    await websocket.accept()

    session_id = f"dg_session_{uuid.uuid4().hex[:12]}"
    logger.info(f"Client connected to /ws/voice. Initialized session: {session_id}")

    try:
        api_key = _get_deepgram_api_key()
    except Exception as err:
        logger.error(f"Cannot initialize Deepgram connection: {err}")
        await websocket.send_text(
            json.dumps({"type": "Error", "description": str(err)})
        )
        await websocket.close(code=1008)
        return

    headers = {"Authorization": f"Token {api_key}"}

    try:
        async with websockets.connect(
            DEEPGRAM_AGENT_URL,
            additional_headers=headers,
        ) as dg_ws:
            logger.info(f"Connected to Deepgram Voice Agent at {DEEPGRAM_AGENT_URL}")

            # Send Settings message immediately on connect
            await dg_ws.send(json.dumps(DEEPGRAM_SETTINGS))
            fn_desc = DEEPGRAM_SETTINGS["agent"]["think"]["functions"][0]["description"]
            logger.info("Sent initial Settings message to Deepgram")
            logger.info("SYSTEM_PROMPT[:200]: %s", SYSTEM_PROMPT[:200])
            logger.info("get_institute_info description: %s", fn_desc)

            # Forward from client to Deepgram
            async def client_to_dg():
                try:
                    while True:
                        msg = await websocket.receive()
                        if "bytes" in msg and msg["bytes"]:
                            # Binary PCM 24kHz audio from client
                            await dg_ws.send(msg["bytes"])
                        elif "text" in msg and msg["text"]:
                            # Control message from client
                            await dg_ws.send(msg["text"])
                        elif msg.get("type") == "websocket.disconnect":
                            break
                except (WebSocketDisconnect, ConnectionClosed, asyncio.CancelledError):
                    pass
                except Exception as e:
                    logger.warning(f"Error in client_to_dg loop: {e}")

            # Forward from Deepgram to client
            async def dg_to_client():
                try:
                    async for raw_msg in dg_ws:
                        if isinstance(raw_msg, bytes):
                            # Binary PCM 24kHz audio from Deepgram TTS
                            await websocket.send_bytes(raw_msg)
                        elif isinstance(raw_msg, str):
                            try:
                                data = json.loads(raw_msg)
                            except Exception:
                                data = {}

                            msg_type = data.get("type")

                            # Handle FunctionCallRequest
                            if msg_type == "FunctionCallRequest":
                                await handle_function_calls(dg_ws, data, session_id, websocket)

                            else:
                                # Forward text events (Welcome, SettingsApplied, UserStartedSpeaking,
                                # AgentStartedSpeaking, AgentAudioDone, ConversationText, etc.) to client
                                await websocket.send_text(raw_msg)

                except (WebSocketDisconnect, ConnectionClosed, asyncio.CancelledError):
                    pass
                except Exception as e:
                    logger.warning(f"Error in dg_to_client loop: {e}")

            # Run both loops until one finishes or disconnects
            done, pending = await asyncio.wait(
                [
                    asyncio.create_task(client_to_dg(), name="client_to_dg"),
                    asyncio.create_task(dg_to_client(), name="dg_to_client"),
                ],
                return_when=asyncio.FIRST_COMPLETED,
            )

            for task in pending:
                task.cancel()

    except WebSocketDisconnect:
        logger.info(f"Client disconnected for session {session_id}")
    except ConnectionClosed as cc:
        logger.warning(f"Deepgram connection closed for session {session_id}: {cc}")
    except Exception as e:
        logger.error(f"WebSocket session error for {session_id}: {e}", exc_info=True)
    finally:
        session_manager.clear_session(session_id)
        logger.info(f"Cleared session memory for {session_id}")
