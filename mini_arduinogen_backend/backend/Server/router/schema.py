from pydantic import BaseModel, EmailStr, model_validator, Field
from typing import Optional, Generic, TypeVar, List, Literal
from datetime import datetime

T = TypeVar("T")


# ==========================
# BASE RESPONSE
# ==========================

class APIResponse(BaseModel, Generic[T]):
    success: bool
    message: str
    status_code: int
    data: Optional[T] = None
    error: Optional[str] = None


# ==========================
# AUTH & USERS
# ==========================

class RegisterRequest(BaseModel):
    username: str
    password: str
    email: EmailStr
    invite_code: Optional[str] = None



class VerifyRequest(BaseModel):
    email: EmailStr
    code: str


class LoginRequest(BaseModel):
    username: str
    password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: str
    code: str
    new_password: str


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


class ChangePlanRequest(BaseModel):
    plan: str


class CheckAvailabilityRequest(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None

    @model_validator(mode="after")
    #// Check At Least One
    def check_at_least_one(self):
        if not self.username and not self.email:
            raise ValueError("Either username or email is required")
        return self


class ResendOtpRequest(BaseModel):
    email: EmailStr
    purpose: Literal["register", "reset_password"]


class ResetTokenRequest(BaseModel):
    refresh_token: str


class UserInfo(BaseModel):
    username: str
    email: Optional[str] = None
    plan_type: Optional[str] = None
    vip_quota_total: Optional[int] = None
    vip_quota_used: Optional[int] = None
    total_quota_total: Optional[int] = None
    total_quota_used: Optional[int] = None
    model: Optional[str] = None
    fallback_model: Optional[str] = None
    subscription_expired: Optional[bool] = None
    created_at: Optional[str] = None
    last_active: Optional[str] = None


# ==========================
# SESSIONS & MESSAGES
# ==========================

class CreateSessionRequest(BaseModel):
    message: str
    message_id: Optional[str] = None


class SendMessageRequest(BaseModel):
    message: str
    message_id: Optional[str] = None
    silent: bool = False  # True → không lưu user message vào DB


class SessionInfo(BaseModel):
    session_id: str
    title: Optional[str] = None
    created_at: Optional[str] = None
    last_message: Optional[str] = None


class SessionDetail(BaseModel):
    session_id: str
    title: Optional[str] = None
    created_at: str


class MessageInfo(BaseModel):
    id: int
    role: str
    content: str
    created_at: str


class SessionMessagesResponse(BaseModel):
    session: SessionDetail
    messages: List[MessageInfo]


class AssistantMessage(BaseModel):
    message_id: str
    content: str
    files: Optional[list] = []
    metadata: Optional[dict] = {}


class MessageResponse(BaseModel):
    session_id: str
    message_id: str
    content: str
    files: Optional[list] = []
    metadata: Optional[dict] = {}


class CreateSessionResponse(BaseModel):
    session: dict
    assistant_message: AssistantMessage


# ==========================
# REVISIONS
# ==========================

class RevisionResponse(BaseModel):
    id: int
    session_id: str
    revision_number: int
    code_source: str
    code_hash: str
    prompt: Optional[str]
    build_status: str
    build_log: Optional[str]
    binary_size: Optional[int]
    compile_time: Optional[int]
    created_at: datetime
    parent_revision_id: Optional[int]
    created_by: Optional[str]
    creator_name: Optional[str] = None

    class Config:
        from_attributes = True


class RevisionListItem(BaseModel):
    id: int
    revision_number: int
    build_status: str
    prompt: Optional[str]
    created_at: datetime
    binary_size: Optional[int]
    compile_time: Optional[int]

    class Config:
        from_attributes = True


class RevisionListResponse(BaseModel):
    total: int
    revisions: List[RevisionListItem]


class UpdateBuildStatusRequest(BaseModel):
    build_status: str
    build_log: Optional[str] = None
    binary_size: Optional[int] = None
    compile_time: Optional[int] = None


class DiffStats(BaseModel):
    lines_added: int
    lines_removed: int


class DiffRevisionInfo(BaseModel):
    id: int
    revision_number: int
    build_status: str
    created_at: datetime


class DiffResponse(BaseModel):
    from_revision: DiffRevisionInfo
    to_revision: DiffRevisionInfo
    diff: str
    stats: DiffStats


class RevisionStats(BaseModel):
    total: int
    success: int
    failed: int
    pending: int


class RollbackRequest(BaseModel):
    from_revision_id: int


class RollbackResponse(BaseModel):
    message: str
    new_revision: RevisionResponse