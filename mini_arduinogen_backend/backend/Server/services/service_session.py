import json
import uuid
import httpx
from backend.Server.core.models import Session as SessionModel, Message, SessionLocal
from fastapi.responses import StreamingResponse
from backend.Server.utils.responses import success, fail
from backend.Server.services.log_audit import log_audit
from backend.Server.services.service_message import _call_agent, AGENT_API_URL
from backend.Server.services.tasks import save_messages_task
from backend.Server import sse_manager
from sqlalchemy import func


#// Make Title
def _make_title(text: str) -> str:
    text = text.strip()
    return text[:50] + ("..." if len(text) > 50 else "")


#// Create Session
async def create_session(data: dict):
    user_id = data.get("user_id")
    first_message = data.get("message", "").strip()

    if not user_id:
        return fail("Missing user_id", code=400)
    if not first_message:
        return fail("Message is required", code=400)
    if len(first_message) > 10000:
        return fail("Message too long", code=422)

    # Tạo session với title instant (không cần AI)
    title = _make_title(first_message)
    session_id = str(uuid.uuid4())

    with SessionLocal() as db:
        try:
            new_session = SessionModel(
                user_id=user_id,
                title=title,
                session_id=session_id,
            )
            db.add(new_session)
            db.commit()
            db.refresh(new_session)
            log_audit(db, str(user_id), "create_session", f"Created session {session_id}")
            db.commit()
        except Exception as e:
            db.rollback()
            return fail(f"Failed to create session: {str(e)}", code=500)

    # Gọi Agent API — trả về ngay cho user
    msg_id = data.get("message_id") or str(uuid.uuid4())
    reply = await _call_agent(str(user_id), session_id, first_message, msg_id)

    # Fire & forget — lưu messages + generate title đúng
    save_messages_task(session_id, first_message, reply, generate_title=True)

    return success("Session created", data={
        "session": {"session_id": session_id, "title": title},
        "assistant_message": {
            "message_id": msg_id,
            "content": reply,
            "files": [],
            "metadata": {},
        },
    })




#// Stream create session — tạo session trước, rồi stream agent response
async def create_session_stream(data: dict):
    user_id = data.get("user_id")
    first_message = data.get("message", "").strip()

    if not user_id:
        return None, fail("Missing user_id", code=400)
    if not first_message:
        return None, fail("Message is required", code=400)
    if len(first_message) > 10000:
        return None, fail("Message too long", code=422)

    title = _make_title(first_message)
    session_id = str(uuid.uuid4())
    msg_id = data.get("message_id") or str(uuid.uuid4())

    # Tạo session trong DB trước khi stream
    with SessionLocal() as db:
        try:
            new_session = SessionModel(user_id=user_id, title=title, session_id=session_id)
            db.add(new_session)
            db.commit()
            log_audit(db, str(user_id), "create_session", f"Created session {session_id}")
            db.commit()
        except Exception as e:
            db.rollback()
            return None, fail(f"Failed to create session: {str(e)}", code=500)

    async def generate():
        # Event đầu tiên: session info để frontend update UI ngay
        yield f"data: {json.dumps({'event': 'session', 'session': {'session_id': session_id, 'title': title}})}\n\n"

        full_content: list[str] = []
        try:
            async with httpx.AsyncClient(timeout=None) as client:
                async with client.stream("POST", f"{AGENT_API_URL}/stream", json={
                    "user_id": str(user_id),
                    "session_id": session_id,
                    "message": first_message,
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
                save_messages_task(session_id, first_message, "".join(full_content), generate_title=True)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    ), None

#// Get All Sessions
def get_all_sessions(data: dict):
    user_id = data.get("user_id")
    if not user_id:
        return fail("Missing user_id", code=400)

    with SessionLocal() as db:
        last_msg_subq = (
            db.query(Message.session_id, func.max(Message.id).label("last_msg_id"))
            .group_by(Message.session_id)
            .subquery()
        )
        sessions = (
            db.query(
                SessionModel.session_id,
                SessionModel.title,
                SessionModel.created_at,
                Message.content.label("last_message"),
            )
            .outerjoin(last_msg_subq, SessionModel.session_id == last_msg_subq.c.session_id)
            .outerjoin(Message, Message.id == last_msg_subq.c.last_msg_id)
            .filter(SessionModel.user_id == user_id)
            .order_by(SessionModel.created_at.desc())
            .all()
        )

        return success("Sessions fetched", data={"sessions": [
            {
                "session_id": str(s.session_id),
                "title": s.title,
                "created_at": str(s.created_at),
                "last_message": s.last_message,
            }
            for s in sessions
        ]})


#// Get Session Messages
def get_session_messages(data: dict):
    user_id = data.get("user_id")   # None = internal call (agent)
    session_id = data.get("session_id")

    if not session_id:
        return fail("Missing session_id", code=400)

    with SessionLocal() as db:
        q = db.query(SessionModel).filter(SessionModel.session_id == session_id)
        if user_id:  # bypass ownership check for internal calls
            q = q.filter(SessionModel.user_id == user_id)
        session = q.first()

        if not session:
            return fail("Session not found", code=404)

        messages = (
            db.query(Message)
            .filter(Message.session_id == session_id)
            .order_by(Message.created_at.asc())
            .all()
        )

        return success("Session and messages fetched", data={
            "session": {
                "session_id": str(session.session_id),
                "title": session.title,
                "created_at": str(session.created_at),
            },
            "messages": [
                {
                    "id": m.id,
                    "role": m.role,
                    "content": m.content,
                    "created_at": str(m.created_at),
                }
                for m in messages
            ],
        })


#// Delete Session
def delete_session(data: dict):
    import os, requests
    user_id = data.get("user_id")
    session_id = data.get("session_id")

    if not all([user_id, session_id]):
        return fail("Missing required fields", code=400)

    with SessionLocal() as db:
        session = db.query(SessionModel).filter(
            SessionModel.session_id == session_id,
            SessionModel.user_id == user_id,
        ).first()

        if not session:
            return fail("Session not found", code=404)

        db.delete(session)
        log_audit(db, str(user_id), "delete_session", f"Deleted session {session_id}")
        db.commit()

    # Xóa build folder trên Builder (fire & forget)
    builder_url = os.environ.get("BUILDER_URL", "http://builder:8003")
    try:
        requests.delete(f"{builder_url}/sessions/{session_id}", timeout=5)
    except Exception:
        pass  # Builder offline → không crash, chỉ log

    return success("Session deleted")
