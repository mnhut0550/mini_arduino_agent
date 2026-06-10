"""
Internal endpoints — chỉ Agent gọi, bảo vệ bằng X-Internal-Key.
Không expose ra ngoài (không cần auth JWT).
"""
import os
from fastapi import APIRouter, Header, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional

BUILDER_URL = os.environ.get("BUILDER_URL", "http://builder:8003")

from backend.Server.services import service_revision
from backend.Server.services.service_session import get_session_messages
from backend.Server.utils.responses import success
from backend.Server.router.helper import _service_response
from backend.Server import sse_manager

INTERNAL_API_KEY = os.environ.get("INTERNAL_API_KEY", "")

router = APIRouter(prefix="/internal", tags=["Internal"])


#// Verify Internal Key
def verify_internal_key(x_internal_key: str = Header(...)):
    if not INTERNAL_API_KEY or x_internal_key != INTERNAL_API_KEY:
        raise HTTPException(status_code=403, detail="Forbidden")


# ==========================
# Schemas
# ==========================

class CreateRevisionBody(BaseModel):
    user_id: str
    session_id: str
    code_source: str
    prompt: Optional[str] = None
    readme: Optional[str] = None
    build_status: str = "pending"


class UpdateRevisionBody(BaseModel):
    build_status: str
    build_log: Optional[str] = None
    binary_size: Optional[int] = None
    compile_time: Optional[int] = None


# ==========================
# Revision endpoints
# ==========================

@router.post("/revisions", dependencies=[Depends(verify_internal_key)])
#// Create Revision
def create_revision(body: CreateRevisionBody):
    return _service_response(service_revision.create_revision(body.dict()))


@router.patch("/revisions/{revision_id}", dependencies=[Depends(verify_internal_key)])
#// Update Revision
def update_revision(revision_id: int, body: UpdateRevisionBody):
    return _service_response(service_revision.update_build_status({
        "user_id": "agent",
        "revision_id": revision_id,
        **body.dict(),
    }))


@router.get("/revisions", dependencies=[Depends(verify_internal_key)])
#// Get Revisions
def get_revisions(session_id: str, limit: int = 10):
    return _service_response(service_revision.get_revisions_list({
        "user_id": "agent",
        "session_id": session_id,
        "limit": limit,
        "skip": 0,
    }))


# ==========================
# Session / messages
# ==========================

@router.get("/sessions/{session_id}/messages", dependencies=[Depends(verify_internal_key)])
#// Lấy lịch sử messages để Agent load context.
def get_messages(session_id: str):
    return _service_response(get_session_messages({
        "user_id": None,
        "session_id": session_id,
    }))


# ==========================
# SSE Notifications (Agent -> Server -> Frontend)
# ==========================

class NotifyBody(BaseModel):
    user_id: str
    session_id: str
    message_id: Optional[str] = None
    type: str = "info"
    message: str


@router.post("/notify", dependencies=[Depends(verify_internal_key)])
#// Agent pushes step notification -> Server SSE -> Frontend.
async def push_notification(body: NotifyBody):
    sse_manager.push_notification(body.user_id, {
        "session_id": body.session_id,
        "message_id": body.message_id,
        "type": body.type,
        "message": body.message,
    })
    return {"success": True}