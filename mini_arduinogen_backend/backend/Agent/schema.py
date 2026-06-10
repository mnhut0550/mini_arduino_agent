from pydantic import BaseModel
from typing import Optional


# ==========================
# Server → Agent
# ==========================

class InvokeRequest(BaseModel):
    user_id: str
    session_id: str
    message: str
    message_id: Optional[str] = None   # ID của message bubble trên frontend


class InvokeResponse(BaseModel):
    reply: str


class GenerateTitleRequest(BaseModel):
    message: str
    reply: str


class GenerateTitleResponse(BaseModel):
    title: str


# ==========================
# Builder → Agent
# ==========================

class FixCodeRequest(BaseModel):
    session_id: str
    code_source: str
    errors: str
    board: Optional[str] = None


class FixCodeResponse(BaseModel):
    fixed_code: Optional[str]   # None nếu Agent không fix được
    explanation: Optional[str]  # Giải thích Agent đã sửa gì


# ==========================
# Agent → Server (internal)
# ==========================

class CreateRevisionRequest(BaseModel):
    session_id: str
    code_source: str
    prompt: Optional[str] = None
    readme: Optional[str] = None
    build_status: str = "pending"


class UpdateRevisionRequest(BaseModel):
    build_status: str                   # pending | success | failed
    build_log: Optional[str] = None
    binary_size: Optional[int] = None
    compile_time: Optional[int] = None