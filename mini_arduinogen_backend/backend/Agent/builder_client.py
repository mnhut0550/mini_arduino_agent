"""
HTTP client để Agent gọi Builder service.
"""
import os
import requests
from typing import Optional

BUILDER_URL = os.environ.get("BUILDER_URL", "http://builder:8003")
_COMPILE_TIMEOUT = 300
_DEFAULT_TIMEOUT = 10


#// Compile code.
#// Returns: { success, build_status, build_log, errors, binary_size, compile_time, artifacts }
def compile(
    session_id: str,
    revision_id: str,
    code_source: str,
    board: Optional[str] = None,
) -> dict:
    try:
        resp = requests.post(
            f"{BUILDER_URL}/compile",
            json={
                "session_id": session_id,
                "revision_id": revision_id,
                "code_source": code_source,
                "board": board,
            },
            timeout=_COMPILE_TIMEOUT,
        )
        resp.raise_for_status()
        return resp.json()
    except requests.Timeout:
        return {"success": False, "build_status": "failed",
                "build_log": "[Builder timeout]", "errors": "[Builder timeout]", "artifacts": []}
    except Exception as e:
        return {"success": False, "build_status": "failed",
                "build_log": str(e), "errors": str(e), "artifacts": []}


#// Lấy errors.log của revision — để AI đọc và fix code.
def get_errors(session_id: str, revision_id: str) -> str:
    try:
        resp = requests.get(
            f"{BUILDER_URL}/sessions/{session_id}/revisions/{revision_id}/errors",
            timeout=_DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
        return resp.json().get("errors", "")
    except Exception as e:
        return str(e)


#// Liệt kê artifacts đã build.
def list_artifacts(session_id: str, revision_id: str) -> list:
    try:
        resp = requests.get(
            f"{BUILDER_URL}/sessions/{session_id}/revisions/{revision_id}/artifacts",
            timeout=_DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception:
        return []


#// Xóa toàn bộ build files khi session bị xóa.
def cleanup_session(session_id: str) -> bool:
    try:
        resp = requests.delete(
            f"{BUILDER_URL}/sessions/{session_id}",
            timeout=_DEFAULT_TIMEOUT,
        )
        return resp.status_code == 200
    except Exception:
        return False