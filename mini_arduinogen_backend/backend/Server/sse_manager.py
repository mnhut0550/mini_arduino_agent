"""
SSE Manager — in-memory queues per user.

2 loại stream:
  - message_stream  : assistant reply  → /messages_stream
  - noti_stream     : step notifications → /messageNoti

Queue keyed by user_id (str).
"""
import asyncio
import json
from typing import AsyncGenerator

# ── Queues ────────────────────────────────────────────────────────────────────
_message_queues: dict[str, asyncio.Queue] = {}
_noti_queues:    dict[str, asyncio.Queue] = {}

_MAX_QUEUE_SIZE = 50


#// Get Or Create
def _get_or_create(store: dict, key: str) -> asyncio.Queue:
    if key not in store:
        store[key] = asyncio.Queue(maxsize=_MAX_QUEUE_SIZE)
    return store[key]


# ── Push (called from sync context via asyncio.run_coroutine_threadsafe) ──────

#// Push assistant reply. Gọi từ sync thread (Celery / service_message).
def push_message(user_id: str, data: dict):
    q = _get_or_create(_message_queues, user_id)
    try:
        q.put_nowait(data)
    except asyncio.QueueFull:
        pass


#// Push step notification. Gọi từ sync thread (Agent nodes).
def push_notification(user_id: str, data: dict):
    q = _get_or_create(_noti_queues, user_id)
    try:
        q.put_nowait(data)
    except asyncio.QueueFull:
        pass


# ── Stream generators (async, for FastAPI StreamingResponse) ─────────────────

#// Sse Event
async def _sse_event(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


#// Yield SSE events từ message queue của user.
async def stream_messages(user_id: str) -> AsyncGenerator[str, None]:
    q = _get_or_create(_message_queues, user_id)
    yield f"data: {json.dumps({'event': 'connected'})}\n\n"
    while True:
        try:
            data = await asyncio.wait_for(q.get(), timeout=30.0)
            yield await _sse_event(data)
        except asyncio.TimeoutError:
            yield ": ping\n\n"   # keep-alive


#// Yield SSE events từ notification queue của user.
async def stream_notifications(user_id: str) -> AsyncGenerator[str, None]:
    q = _get_or_create(_noti_queues, user_id)
    yield f"data: {json.dumps({'event': 'connected'})}\n\n"
    while True:
        try:
            data = await asyncio.wait_for(q.get(), timeout=30.0)
            yield await _sse_event(data)
        except asyncio.TimeoutError:
            yield ": ping\n\n"
