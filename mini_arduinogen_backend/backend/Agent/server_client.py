"""
HTTP client de Agent goi lai Server internal endpoints.
"""
import os
import requests
from typing import Optional

SERVER_URL = os.environ.get("SERVER_URL", "http://backend:8000")
INTERNAL_API_KEY = os.environ.get("INTERNAL_API_KEY", "")

_HEADERS = {
    "X-Internal-Key": INTERNAL_API_KEY,
    "Content-Type": "application/json",
}
_TIMEOUT = 10


#// post
def _post(path: str, payload: dict) -> dict:
    try:
        resp = requests.post(f"{SERVER_URL}{path}", json=payload, headers=_HEADERS, timeout=_TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        return {"success": False, "error": str(e)}


#// get
def _get(path: str, params: dict = None) -> dict:
    try:
        resp = requests.get(f"{SERVER_URL}{path}", params=params, headers=_HEADERS, timeout=_TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        return {"success": False, "error": str(e)}


#// patch
def _patch(path: str, payload: dict) -> dict:
    try:
        resp = requests.patch(f"{SERVER_URL}{path}", json=payload, headers=_HEADERS, timeout=_TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        return {"success": False, "error": str(e)}


# ==========================
# Revision operations
# ==========================

#// create revision
def create_revision(user_id: str, session_id: str, code_source: str,
                    prompt: str = None, readme: str = None) -> dict:
    return _post("/internal/revisions", {
        "user_id": user_id,
        "session_id": session_id,
        "code_source": code_source,
        "prompt": prompt,
        "readme": readme,
        "build_status": "pending",
    })


#// update revision
def update_revision(revision_id: int, build_status: str,
                    build_log: str = None, binary_size: int = None,
                    compile_time: int = None) -> dict:
    return _patch(f"/internal/revisions/{revision_id}", {
        "build_status": build_status,
        "build_log": build_log,
        "binary_size": binary_size,
        "compile_time": compile_time,
    })


#// get revisions
def get_revisions(session_id: str, limit: int = 10) -> dict:
    return _get("/internal/revisions", {"session_id": session_id, "limit": limit})


# ==========================
# Message / history
# ==========================

#// get messages
def get_messages(session_id: str) -> list:
    result = _get(f"/internal/sessions/{session_id}/messages")
    return result.get("data", {}).get("messages", [])


# ==========================
# Streaming support (thread-local queue)
# ==========================
import threading
_thread_local = threading.local()

#// Set queue cho thread hiện tại (dùng khi streaming)
def set_stream_queue(q) -> None:
    _thread_local.queue = q


# ==========================
# SSE / Stream Notifications
# ==========================

#// Push step notification.
#// Nếu đang trong streaming context → push vào thread-local queue.
#// Ngược lại fallback sang HTTP POST /internal/notify.
#// noti_type: info | success | warning | retry | error
def push_notification(
    user_id: str,
    session_id: str,
    noti_type: str,
    message: str,
    message_id: str = None,
) -> None:
    q = getattr(_thread_local, "queue", None)
    if q is not None:
        q.put({
            "event": "step",
            "type": noti_type,
            "message": message,
            "message_id": message_id,
            "session_id": session_id,
        })
        return
    # Fallback: HTTP (non-streaming mode)
    _post("/internal/notify", {
        "user_id": user_id,
        "session_id": session_id,
        "message_id": message_id,
        "type": noti_type,
        "message": message,
    })