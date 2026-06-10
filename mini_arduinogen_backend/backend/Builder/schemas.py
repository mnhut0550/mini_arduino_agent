from pydantic import BaseModel
from typing import Optional, List


class CompileRequest(BaseModel):
    session_id: str
    revision_id: str
    code_source: str
    board: Optional[str] = None


class ArtifactInfo(BaseModel):
    artifact_type: str
    filename: str
    file_size: int          # bytes
    download_url: str


class CompileResponse(BaseModel):
    success: bool
    build_status: str       # "success" | "failed"
    build_log: str
    errors: str             # chỉ phần lỗi — để AI đọc
    binary_size: Optional[float]  # KB
    compile_time: int       # seconds
    artifacts: List[ArtifactInfo]
    was_fixed: bool = False
    fixed_code: Optional[str] = None
    fix_attempts: int = 0