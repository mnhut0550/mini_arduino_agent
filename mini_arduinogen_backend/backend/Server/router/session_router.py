from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from backend.Server.services import service_session, service_message
from .helper import _service_response, get_current_user
from typing import List
from .schema import (
    CreateSessionRequest,
    SendMessageRequest,
    APIResponse,
    SessionInfo,
    SessionMessagesResponse,
    CreateSessionResponse,
    MessageResponse,
)

router = APIRouter(prefix="", tags=["Chat Session"])


# ==========================
# SESSIONS
# ==========================

@router.post(
    "/sessions",
    tags=["Chat Session"],
    summary="Create session (streaming SSE)",
    description="Tạo session mới, stream step events + reply tokens qua SSE."
)
#// Create Session Stream
async def create_session(
    payload: CreateSessionRequest,
    current_user: str = Depends(get_current_user),
):
    data = {"user_id": current_user, **payload.dict()}
    streaming_response, err = await service_session.create_session_stream(data)
    if err is not None:
        return JSONResponse(content=err, status_code=err.get("status_code", 400))
    return streaming_response


@router.get(
    "/sessions",
    tags=["Chat Session"],
    response_model=APIResponse[List[SessionInfo]],
    summary="Get all sessions",
    description="Lấy toàn bộ danh sách session của user hiện tại."
)
#// Get All Sessions
async def get_all_sessions(current_user: str = Depends(get_current_user)):
    data = {"user_id": current_user}
    return _service_response(
        service_session.get_all_sessions(data)
    )


@router.get(
    "/sessions/{session_id}/messages",
    tags=["Chat Session"],
    response_model=APIResponse[SessionMessagesResponse],
    summary="Get session messages",
    description="Lấy danh sách tin nhắn trong một session cụ thể."
)
#// Get Session Messages
async def get_session_messages(
    session_id: str,
    current_user: str = Depends(get_current_user)
):
    return _service_response(
        service_session.get_session_messages({
            "user_id": current_user,
            "session_id": session_id
        })
    )


@router.delete(
    "/sessions/{session_id}",
    tags=["Chat Session"],
    response_model=APIResponse[None],
    summary="Delete session",
    description="Xóa một session cụ thể của user."
)
#// Delete Session
async def delete_session(session_id: str, current_user: str = Depends(get_current_user)):
    return _service_response(
        service_session.delete_session(
            {"user_id": current_user, "session_id": session_id}
        )
    )


# ==========================
# MESSAGES
# ==========================
@router.post(
    "/sessions/{session_id}/messages",
    tags=["Chat Session"],
    summary="Send message (streaming SSE)",
    description="Gửi message, stream step events + reply tokens qua SSE."
)
#// Send Message Stream
async def send_message(
    session_id: str,
    payload: SendMessageRequest,
    current_user: str = Depends(get_current_user),
):
    data = {
        "user_id": current_user,
        "session_id": session_id,
        **payload.dict()
    }
    streaming_response, err = await service_message.message_stream(data)
    if err is not None:
        return JSONResponse(content=err, status_code=err.get("status_code", 400))
    return streaming_response