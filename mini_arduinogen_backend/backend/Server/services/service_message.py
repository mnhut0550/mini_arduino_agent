import json
import os
import uuid
import asyncio
import requests
import httpx
from concurrent.futures import ThreadPoolExecutor

from backend.Server.core.models import Session as SessionModel, SessionLocal
from fastapi.responses import StreamingResponse
from backend.Server.utils.responses import success, fail
from backend.Server.services.tasks import save_messages_task
from backend.Server import sse_manager

AGENT_API_URL = os.environ.get("AGENT_API_URL", "http://agent:8001")
_executor = ThreadPoolExecutor(max_workers=10)


#// Message
async def message(data: dict):
    user_id = data.get("user_id")
    session_id = data.get("session_id")
    message_content = data.get("message", "").strip()

    if not user_id or not session_id:
        return fail("Missing required fields", code=400)
    if not message_content:
        return fail("Message is required", code=400)
    if len(message_content) > 10000:
        return fail("Message too long", code=422)

    with SessionLocal() as db:
        session = (
            db.query(SessionModel)
            .filter(SessionModel.session_id == session_id, SessionModel.user_id == user_id)
            .first()
        )
        if not session:
            return fail("Session not found", code=404)

    msg_id = data.get("message_id") or str(uuid.uuid4())
    reply = await _call_agent(str(user_id), str(session_id), message_content, msg_id)

    save_messages_task(str(session_id), message_content, reply)

    return success("OK", data={
        "session_id": str(session_id),
        "message_id": msg_id,
        "content": reply,
        "files": [],
        "metadata": {},
    })




#// Stream message — proxies agent /stream, yields SSE events to client
#// silent=True: không lưu user message vào DB (dùng cho compile, rollback, v.v.)
async def message_stream(data: dict):
    user_id = data.get("user_id")
    session_id = data.get("session_id")
    message_content = data.get("message", "").strip()
    silent = data.get("silent", False)

    if not user_id or not session_id:
        return None, fail("Missing required fields", code=400)
    if not message_content:
        return None, fail("Message is required", code=400)
    if len(message_content) > 10000:
        return None, fail("Message too long", code=422)

    with SessionLocal() as db:
        from backend.Server.core.models import Session as SessionModel
        session = db.query(SessionModel).filter(
            SessionModel.session_id == session_id,
            SessionModel.user_id == user_id
        ).first()
        if not session:
            return None, fail("Session not found", code=404)

    msg_id = data.get("message_id") or str(uuid.uuid4())

    async def generate():
        full_content: list[str] = []
        try:
            async with httpx.AsyncClient(timeout=None) as client:
                async with client.stream("POST", f"{AGENT_API_URL}/stream", json={
                    "user_id": str(user_id),
                    "session_id": str(session_id),
                    "message": message_content,
                    "message_id": msg_id,
                }) as resp:
                    async for line in resp.aiter_lines():
                        if not line.startswith("data: "):
                            continue
                        try:
                            event = json.loads(line[6:])
                        except Exception:
                            continue
                        if event.get("event") == "token":
                            full_content.append(event["token"])
                        elif event.get("event") == "done":
                            event["message_id"] = msg_id
                        yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'event': 'error', 'message': str(exc)})}\n\n"
        finally:
            if full_content:
                user_msg_to_save = None if silent else message_content
                save_messages_task(str(session_id), user_msg_to_save, "".join(full_content))

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    ), None

#// Call Agent
async def _call_agent(user_id: str, session_id: str, message: str, message_id: str = None) -> str:
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(
        _executor,
        _call_agent_sync,
        user_id, session_id, message, message_id,
    )


#// Call Agent Sync
def _call_agent_sync(user_id: str, session_id: str, message: str, message_id: str = None) -> str:
    try:
        resp = requests.post(
            f"{AGENT_API_URL}/invoke",
            json={"user_id": user_id, "session_id": session_id, "message": message, "message_id": message_id},
            timeout=120,
        )
        resp.raise_for_status()
        return resp.json().get("reply", "[No reply]")
    except requests.Timeout:
        return "[Agent timeout]"
    except requests.HTTPError as e:
        return f"[Agent error: {e.response.status_code}]"
    except Exception as e:
        return f"[Agent error: {str(e)}]"